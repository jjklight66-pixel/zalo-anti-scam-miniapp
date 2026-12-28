import ipaddress
import os
import socket
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin, urlparse

import httpx
import joblib
import numpy as np

from app.db import lookup_target
from app.services.url_features import (
    IPV4_REGEX,
    RISKY_TLDS,
    SENSITIVE_BRAND_KEYWORDS,
    SUSPICIOUS_PATH_KEYWORDS,
    extract_url_features,
)

SHORTENER_DOMAINS = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly",
    "is.gd", "buff.ly", "cutt.ly", "rb.gy", "s.net.vn", "bom.so",
}

WHITELIST_DOMAINS = {
    # Ngân hàng & ví điện tử VN
    "vietcombank.com.vn", "portal.vietcombank.com.vn",
    "techcombank.com.vn", "techcombank.com",
    "mbbank.com.vn", "bidv.com.vn", "vietinbank.vn",
    "agribank.com.vn", "vpbank.com.vn", "acb.com.vn",
    "tpb.vn", "sacombank.com.vn", "vib.com.vn",
    "momo.vn", "zalopay.vn", "vnpay.vn",
    # Nhà nước & Zalo
    "gov.vn", "chinhphu.vn", "dichvucong.gov.vn", "bocongan.gov.vn",
    "zalo.me", "zalo.vn", "zaloapp.com", "mini.zalo.me",
    # TMĐT & nền tảng lớn
    "shopee.vn", "lazada.vn", "tiki.vn", "tiktok.com",
    "google.com", "google.com.vn", "youtube.com", "facebook.com", "github.com",
}

MULTI_LEVEL_SUFFIXES = (
    ".com.vn", ".gov.vn", ".edu.vn", ".net.vn", ".org.vn", ".info.vn",
    ".co.uk", ".org.uk", ".com.au",
)

MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "url_model.joblib"
_ml_model = None


def _load_ml_model():
    global _ml_model
    if _ml_model is None and MODEL_PATH.exists():
        try:
            _ml_model = joblib.load(MODEL_PATH)
        except Exception:
            _ml_model = False
    return _ml_model if _ml_model not in (None, False) else None


def get_registered_domain(host: str) -> str:
    host = host.lower().strip(".")
    if not host or IPV4_REGEX.match(host):
        return host
    for suffix in MULTI_LEVEL_SUFFIXES:
        if host.endswith(suffix):
            prefix = host[: -len(suffix)]
            parts = prefix.split(".")
            return f"{parts[-1]}{suffix}" if parts[-1] else host
    parts = host.split(".")
    if len(parts) >= 2:
        return ".".join(parts[-2:])
    return host


def is_whitelisted(host: str) -> bool:
    reg = get_registered_domain(host)
    if reg in WHITELIST_DOMAINS or host in WHITELIST_DOMAINS:
        return True
    if host.endswith(".gov.vn"):
        return True
    return False


def _is_safe_public_host(host: str) -> bool:
    """Prevent SSRF by blocking private, loopback, and link-local IP addresses."""
    if not host:
        return False
    try:
        ip = ipaddress.ip_address(host)
        return ip.is_global
    except ValueError:
        pass

    try:
        infos = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
        for info in infos:
            addr = info[4][0]
            ip = ipaddress.ip_address(addr)
            if not ip.is_global:
                return False
        return len(infos) > 0
    except Exception:
        return False


async def unshorten_url(url: str, max_hops: int = 5) -> str:
    current = url
    parsed = urlparse(current)
    host = (parsed.hostname or "").lower()
    if get_registered_domain(host) not in SHORTENER_DOMAINS:
        return current

    async with httpx.AsyncClient(follow_redirects=False, timeout=3.0) as client:
        for _ in range(max_hops):
            p = urlparse(current)
            h = (p.hostname or "").lower()
            if not _is_safe_public_host(h):
                break
            try:
                resp = await client.head(current)
                if resp.status_code in (301, 302, 303, 307, 308) and "location" in resp.headers:
                    current = urljoin(current, resp.headers["location"])
                else:
                    break
            except Exception:
                break
    return current


async def check_google_safe_browsing(url: str) -> Optional[str]:
    api_key = os.getenv("GOOGLE_SAFE_BROWSING_API_KEY", "").strip()
    if not api_key:
        return None
    endpoint = f"https://safebrowsing.googleapis.com/v4/threatMatches:find?key={api_key}"
    payload = {
        "client": {"clientId": "zalo-anti-scam", "clientVersion": "1.0.0"},
        "threatInfo": {
            "threatTypes": ["MALWARE", "SOCIAL_ENGINEERING", "UNWANTED_SOFTWARE"],
            "platformTypes": ["ANY_PLATFORM"],
            "threatEntryTypes": ["URL"],
            "threatEntries": [{"url": url}],
        },
    }
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.post(endpoint, json=payload)
            if resp.status_code == 200:
                data = resp.json()
                matches = data.get("matches", [])
                if matches:
                    return matches[0].get("threatType", "THREAT")
    except Exception:
        return None
    return None


async def fetch_domain_age_days(domain: str) -> Optional[int]:
    if not domain or IPV4_REGEX.match(domain):
        return None
    try:
        async with httpx.AsyncClient(timeout=2.5, follow_redirects=True) as client:
            resp = await client.get(f"https://rdap.org/domain/{domain}")
            if resp.status_code != 200:
                return None
            data = resp.json()
            for ev in data.get("events", []):
                if ev.get("eventAction") == "registration" and ev.get("eventDate"):
                    dt_str = ev["eventDate"].replace("Z", "+00:00")
                    reg_dt = datetime.fromisoformat(dt_str)
                    return max(0, (datetime.now(timezone.utc) - reg_dt).days)
    except Exception:
        return None
    return None


async def analyze_url(raw_url: str) -> Dict[str, Any]:
    url = raw_url.strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    final_url = await unshorten_url(url)
    parsed = urlparse(final_url)
    host = (parsed.hostname or "").lower()
    reg_domain = get_registered_domain(host)

    reasons: List[str] = []
    score = 0

    if final_url != url:
        reasons.append(f"Link rút gọn đã được giải mã thành: {final_url}")

    # 1. Whitelist check
    if is_whitelisted(host):
        return {
            "input_url": raw_url,
            "final_url": final_url,
            "domain": reg_domain,
            "risk_level": "SAFE",
            "risk_score": 0,
            "reasons": [f"Tên miền chính thống ({reg_domain}) nằm trong danh sách an toàn."],
            "advice": "Đường dẫn thuộc tổ chức/nền tảng uy tín. Tuy nhiên vẫn không chia sẻ mã OTP cho bất kỳ ai.",
            "domain_age_days": None,
            "ml_probability": 0.0,
        }

    # 2. Community Blacklist check
    url_lookup = lookup_target(final_url, "url")
    domain_lookup = lookup_target(reg_domain, "domain")
    if url_lookup["risk_level"] == "DANGEROUS" or domain_lookup["risk_level"] == "DANGEROUS":
        score += 80
        reasons.append("Đường dẫn/tên miền này đã bị cộng đồng báo cáo lừa đảo và xác thực.")
    elif url_lookup["total_reports"] > 0 or domain_lookup["total_reports"] > 0:
        score += 40
        reasons.append("Đường dẫn/tên miền này đang có báo cáo nghi vấn từ cộng đồng.")

    # 3. Google Safe Browsing (optional)
    gsb_threat = await check_google_safe_browsing(final_url)
    if gsb_threat:
        score += 85
        reasons.append(f"Google Safe Browsing cảnh báo mối đe dọa: {gsb_threat}.")

    # 4. Punycode / Homograph check
    if "xn--" in host:
        score += 30
        reasons.append("Tên miền sử dụng mã hóa Punycode (có thể giả mạo ký tự giống chữ Việt/Anh).")

    # 5. Heuristic rules
    if IPV4_REGEX.match(host):
        score += 45
        reasons.append("Đường dẫn trỏ trực tiếp tới địa chỉ IP thay vì tên miền chính thức.")

    tld = host.rsplit(".", 1)[-1] if "." in host else ""
    if tld in RISKY_TLDS:
        score += 20
        reasons.append(f"Sử dụng đuôi tên miền (.{tld}) thường bị lợi dụng để tạo trang giả mạo.")

    matched_brands = [kw for kw in SENSITIVE_BRAND_KEYWORDS if kw in host]
    if matched_brands:
        score += 45
        reasons.append(f"Tên miền chứa từ khóa thương hiệu/cơ quan ({', '.join(matched_brands)}) nhưng không phải trang chính thức.")

    if parsed.path.lower().endswith(".apk"):
        score += 55
        reasons.append("Cảnh báo: Link dẫn trực tiếp tới file cài đặt Android (.apk), nguy cơ cao là mã độc chiếm quyền điện thoại.")

    if any(kw in final_url.lower() for kw in SUSPICIOUS_PATH_KEYWORDS):
        score += 15
        reasons.append("Đường dẫn chứa từ khóa nhạy cảm (đăng nhập, xác thực, nhận thưởng, OTP...).")

    if host.count(".") >= 3:
        score += 15
        reasons.append("Tên miền lồng quá nhiều subdomain bất thường.")

    if parsed.scheme == "http":
        score += 10
        reasons.append("Trang web không dùng kết nối bảo mật HTTPS.")

    # 6. RDAP domain age
    domain_age_days = await fetch_domain_age_days(reg_domain)
    if domain_age_days is not None and domain_age_days <= 30:
        score += 30
        reasons.append(f"Tên miền mới được đăng ký cách đây {domain_age_days} ngày (rất hay gặp ở trang lừa đảo).")

    # 7. ML Model inference
    ml_prob: Optional[float] = None
    model = _load_ml_model()
    if model is not None:
        feats = np.array([extract_url_features(final_url)])
        ml_prob = float(model.predict_proba(feats)[0][1])
        if ml_prob >= 0.75:
            score += 30
            reasons.append(f"Mô hình Machine Learning đánh giá xác suất độc hại cao ({ml_prob:.0%}).")
        elif ml_prob >= 0.50:
            score += 15
            reasons.append(f"Mô hình Machine Learning phát hiện dấu hiệu bất thường ({ml_prob:.0%}).")

    score = min(100, score)
    if score >= 60:
        risk_level = "DANGEROUS"
        advice = "KHÔNG bấm vào đường dẫn này, không tải file và tuyệt đối không nhập mật khẩu hay mã OTP."
    elif score >= 25:
        risk_level = "WARNING"
        advice = "Cần hết sức cảnh giác. Hãy kiểm tra lại qua kênh chính thức trước khi cung cấp thông tin cá nhân."
    else:
        risk_level = "SAFE"
        if not reasons:
            reasons.append("Chưa phát hiện dấu hiệu lừa đảo rõ ràng từ cấu trúc URL và CSDL hiện có.")
        advice = "Chưa thấy dấu hiệu nguy hiểm rõ ràng, nhưng vẫn cần thận trọng nếu trang yêu cầu chuyển tiền hoặc nhập OTP."

    return {
        "input_url": raw_url,
        "final_url": final_url,
        "domain": reg_domain,
        "risk_level": risk_level,
        "risk_score": score,
        "reasons": reasons,
        "advice": advice,
        "domain_age_days": domain_age_days,
        "ml_probability": round(ml_prob, 3) if ml_prob is not None else None,
    }
