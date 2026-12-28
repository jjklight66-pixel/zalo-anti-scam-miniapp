import json
import os
from typing import Any, Dict

from google import genai
from google.genai import types

SYSTEM_PROMPT = """Bạn là chuyên gia an toàn thông tin tại Việt Nam, chuyên giúp sinh viên và người lớn tuổi nhận diện tin nhắn lừa đảo.
Hãy đọc toàn bộ chữ trong ảnh chụp màn hình (OCR) và phân tích xem đây có phải tin nhắn lừa đảo hay không.

Trả về DUY NHẤT một JSON object hợp lệ theo cấu trúc sau (không bọc markdown):
{
  "extracted_text": "Tóm tắt hoặc trích nguyên văn nội dung chính đọc được từ ảnh",
  "scam_category": "Một trong các loại: Giả danh công an / VNeID | Giả danh ngân hàng | Giả danh shipper / đơn hàng | Việc nhẹ lương cao | Đầu tư / vay tiền | Trúng thưởng / tặng quà | Bình thường / Không phải lừa đảo",
  "risk_level": "SAFE hoặc WARNING hoặc DANGEROUS",
  "risk_score": 0 đến 100,
  "red_flags": ["Danh sách các dấu hiệu đáng ngờ bằng tiếng Việt ngắn gọn, dễ hiểu"],
  "extracted_entities": {
    "urls": ["các đường dẫn nếu có"],
    "phone_numbers": ["các số điện thoại nếu có"],
    "bank_accounts": ["các số tài khoản ngân hàng nếu có"]
  },
  "advice": "Lời khuyên hành động cụ thể, dễ hiểu cho người lớn tuổi và sinh viên"
}"""


def analyze_scam_screenshot(image_bytes: bytes, mime_type: str) -> Dict[str, Any]:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "your_gemini_api_key_here":
        return {
            "status": "error",
            "message": "Chưa cấu hình GEMINI_API_KEY trong backend/.env.",
        }

    model_name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
    client = genai.Client(api_key=api_key)

    try:
        response = client.models.generate_content(
            model=model_name,
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                SYSTEM_PROMPT,
            ],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.1,
            ),
        )
        raw_text = (response.text or "").strip()
        parsed = json.loads(raw_text)
        return {"status": "ok", "result": parsed}
    except Exception as exc:
        return {
            "status": "error",
            "message": f"Không thể phân tích ảnh bằng Gemini AI: {exc}",
        }
