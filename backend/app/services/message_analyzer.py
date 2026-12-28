import re
from pathlib import Path
from typing import Any, Dict, List

import joblib

MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "message_model.joblib"
_msg_model = None

URL_REGEX = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)
PHONE_REGEX = re.compile(r"(?:\+?84|0)(?:\d[\s\.\-]?){8,10}\d")
BANK_REGEX = re.compile(r"\b\d{8,16}\b")

SCAM_RED_FLAG_RULES = [
    (
        ("cong an", "công an", "vien kiem sat", "viện kiểm sát", "dieu tra", "điều tra", "rua tien", "rửa tiền"),
        "Giả danh cơ quan công an / viện kiểm sát đe dọa liên quan vụ án.",
    ),
    (
        ("vneid", "sinh trac hoc", "sinh trắc học", "dinh danh", "định danh"),
        "Yêu cầu cập nhật VNeID hoặc sinh trắc học qua đường dẫn lạ.",
    ),
    (
        ("otp", "mat khau", "mật khẩu", "ma pin", "mã pin", "khoa tai khoan", "khóa tài khoản"),
        "Thúc ép nhập mã OTP, mật khẩu hoặc đe dọa khóa tài khoản ngân hàng.",
    ),
    (
        ("chuyen truoc", "chuyển trước", "dong phi", "đóng phí", "phi van chuyen", "phí vận chuyển", "tam giu", "tạm giữ", "nap truoc", "nạp trước"),
        "Yêu cầu chuyển tiền trước, đóng phí hồ sơ hoặc chuyển vào tài khoản tạm giữ.",
    ),
    (
        ("viec nhe", "việc nhẹ", "luong cao", "lương cao", "hoa hong", "hoa hồng", "tha tim", "thả tim", "nhiem vu", "nhiệm vụ"),
        "Dấu hiệu lừa đảo tuyển cộng tác viên 'việc nhẹ lương cao', làm nhiệm vụ.",
    ),
    (
        (".apk",),
        "Dụ cài đặt file .apk ngoài kho ứng dụng chính thức (nguy cơ mã độc).",
    ),
]

SOFT_SOCIAL_ENGINEERING_RULES = [
    (
        ("ban cua", "bạn của", "duoc gioi thieu", "được giới thiệu", "muon gioi thieu", "muốn giới thiệu", "lam quen", "làm quen", "nhan nham", "nhắn nhầm"),
        "Số lạ tự nhận là bạn/người quen giới thiệu để làm quen — kịch bản mở đầu phổ biến của lừa đảo tình cảm hoặc dẫn dụ đầu tư.",
    ),
    (
        ("khong co trong danh sach lien he", "không có trong danh sách liên hệ"),
        "Tin nhắn đến từ người gửi lạ chưa có trong danh bạ.",
    ),
]


def _load_message_model():
    global _msg_model
    if _msg_model is None and MODEL_PATH.exists():
        try:
            _msg_model = joblib.load(MODEL_PATH)
        except Exception:
            _msg_model = False
    return _msg_model if _msg_model not in (None, False) else None


def analyze_message_text(text: str) -> Dict[str, Any]:
    cleaned = text.strip()
    lower = cleaned.lower()

    urls = URL_REGEX.findall(cleaned)
    phones = list({re.sub(r"[\s\.\-]", "", p) for p in PHONE_REGEX.findall(cleaned)})
    banks = [b for b in BANK_REGEX.findall(cleaned) if b not in phones and len(b) >= 9]

    red_flags: List[str] = []
    for keywords, description in SCAM_RED_FLAG_RULES:
        if any(kw in lower for kw in keywords):
            red_flags.append(description)

    soft_flags: List[str] = []
    for keywords, description in SOFT_SOCIAL_ENGINEERING_RULES:
        if any(kw in lower for kw in keywords):
            soft_flags.append(description)

    ml_prob = None
    model = _load_message_model()
    if model is not None:
        ml_prob = float(model.predict_proba([cleaned])[0][1])

    score = len(red_flags) * 28 + len(soft_flags) * 25
    if not red_flags and soft_flags:
        score = max(score, 45)
    red_flags.extend(soft_flags)
    if urls:
        score += 15
    if ml_prob is not None and not soft_flags:
        score = max(score, int(round(ml_prob * 100)))
    elif ml_prob is not None:
        score = max(score, int(round(ml_prob * 100)))
    score = min(100, score)

    if score >= 60:
        risk_level = "DANGEROUS"
        scam_category = "Tin nhắn có dấu hiệu lừa đảo cao"
        advice = "KHÔNG bấm link, KHÔNG chuyển tiền, KHÔNG cài file lạ và tuyệt đối không đọc mã OTP cho bất kỳ ai."
    elif score >= 30:
        risk_level = "WARNING"
        scam_category = "Tin nhắn cần cảnh giác"
        advice = "Hãy gọi trực tiếp số tổng đài chính thức của ngân hàng hoặc người thân để xác minh trước khi làm theo."
    else:
        risk_level = "SAFE"
        scam_category = "Bình thường / Chưa thấy dấu hiệu lừa đảo"
        if not red_flags:
            red_flags.append("Chưa phát hiện từ khóa hay kịch bản lừa đảo phổ biến trong nội dung này.")
        advice = "Nội dung có vẻ bình thường, nhưng luôn cảnh giác nếu có người yêu cầu chuyển khoản gấp."

    return {
        "extracted_text": cleaned,
        "scam_category": scam_category,
        "risk_level": risk_level,
        "risk_score": score,
        "ml_probability": round(ml_prob, 3) if ml_prob is not None else None,
        "red_flags": red_flags,
        "extracted_entities": {
            "urls": urls,
            "phone_numbers": phones,
            "bank_accounts": banks,
        },
        "advice": advice,
    }
