import math
import re
from collections import Counter
from typing import List
from urllib.parse import urlparse

RISKY_TLDS = {
    "xyz", "top", "click", "icu", "vip", "cc", "site", "online",
    "info", "club", "work", "tk", "ml", "ga", "cf", "gq", "buzz",
}

SENSITIVE_BRAND_KEYWORDS = (
    "vietcombank", "techcombank", "mbbank", "bidv", "vietinbank",
    "agribank", "vpbank", "tpbank", "sacombank", "acb", "vneid",
    "dichvucong", "congan", "bocongan", "thue", "evn", "shopee",
    "lazada", "tiki", "tiktok", "zalopay", "momo", "vnpay",
)

SUSPICIOUS_PATH_KEYWORDS = (
    "login", "signin", "verify", "otp", "xacthuc", "capnhat",
    "khoa", "nhanthuong", "trungthuong", "apk", "download", "bank",
)

IPV4_REGEX = re.compile(r"^\d{1,3}(\.\d{1,3}){3}$")


def shannon_entropy(text: str) -> float:
    if not text:
        return 0.0
    counts = Counter(text)
    length = len(text)
    return -sum((c / length) * math.log2(c / length) for c in counts.values())


def extract_url_features(url: str) -> List[float]:
    """Extract numeric lexical features from a URL for ML classification."""
    normalized = url.strip()
    if not normalized.startswith(("http://", "https://")):
        normalized = "http://" + normalized

    parsed = urlparse(normalized)
    host = (parsed.hostname or "").lower()
    path_and_query = (parsed.path or "") + ("?" + parsed.query if parsed.query else "")

    url_len = float(len(normalized))
    host_len = float(len(host))
    path_len = float(len(path_and_query))
    dot_count = float(host.count("."))
    hyphen_count = float(host.count("-"))
    digit_count = float(sum(ch.isdigit() for ch in normalized))
    special_count = float(sum(normalized.count(ch) for ch in ("@", "?", "=", "&", "%", "_", "~")))
    has_ip = 1.0 if IPV4_REGEX.match(host) else 0.0
    is_https = 1.0 if parsed.scheme == "https" else 0.0

    tld = host.rsplit(".", 1)[-1] if "." in host else ""
    is_risky_tld = 1.0 if tld in RISKY_TLDS else 0.0

    lower_url = normalized.lower()
    has_brand_kw = 1.0 if any(kw in host for kw in SENSITIVE_BRAND_KEYWORDS) else 0.0
    has_suspicious_path = 1.0 if any(kw in lower_url for kw in SUSPICIOUS_PATH_KEYWORDS) else 0.0
    ends_with_apk = 1.0 if parsed.path.lower().endswith(".apk") else 0.0
    host_entropy = shannon_entropy(host)

    return [
        url_len,
        host_len,
        path_len,
        dot_count,
        hyphen_count,
        digit_count,
        special_count,
        has_ip,
        is_https,
        is_risky_tld,
        has_brand_kw,
        has_suspicious_path,
        ends_with_apk,
        host_entropy,
    ]
