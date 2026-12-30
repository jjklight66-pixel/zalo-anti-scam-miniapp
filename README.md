# Zalo Anti-Scam Mini App (Kính lúp QR & AI Chống Lừa Đảo)

> **Đề tài đồ án kỹ sư:** *Xây dựng hệ thống kiểm tra mã QR/đường dẫn độc hại, phân tích ảnh chụp tin nhắn lừa đảo bằng AI và cảnh báo cộng đồng trên nền tảng Zalo Mini App*

---

## 1. Bối cảnh & Bài toán

Hiện nay, người dùng Zalo (đặc biệt là sinh viên và người lớn tuổi) thường xuyên trở thành mục tiêu của các chiêu trò lừa đảo trực tuyến: gửi đường dẫn giả mạo ngân hàng/đơn vị vận chuyển, mã QR độc hại, mã VietQR lừa chuyển khoản, hoặc tin nhắn giả danh công an/người thân/tuyển cộng tác viên. Tuy nhiên, người dùng chưa có công cụ kiểm tra nhanh và cảnh báo trực quan ngay bên trong Zalo trước khi bấm vào link hoặc chuyển tiền.

**Ràng buộc thực tế của dự án:**
- Phát triển dưới tư cách **tài khoản cá nhân** (không KYC doanh nghiệp, không dùng cổng thanh toán/ZaloPay, không gửi ZNS doanh nghiệp).
- Tận dụng tối đa các API và dữ liệu mà Zalo Mini App cấp cho cá nhân (và tài khoản tester/developer trong quá trình phát triển & demo).

---

## 2. Hệ thống giúp gì cho người dùng?

1. **Kiểm tra mã QR & đường dẫn lạ (`scanQRCode`):** Quét mã QR hoặc dán link bất kỳ để kiểm tra độ an toàn (bóc tách URL đích qua chuỗi chuyển hướng, kiểm tra tuổi tên miền, SSL, phát hiện tên miền giả mạo, giải mã VietQR kiểm tra số tài khoản lừa đảo) trước khi người dùng truy cập.
2. **Phân tích ảnh chụp tin nhắn nghi vấn bằng AI (`chooseImage`):** Người dùng tải ảnh chụp màn hình tin nhắn, email hoặc hóa đơn chuyển khoản lên; hệ thống chạy OCR đọc chữ, trích xuất thực thể (SĐT, số tài khoản, URL) và dùng AI phân tích ngữ cảnh lừa đảo, trả về điểm rủi ro (0–100) kèm khuyến nghị xử lý.
3. **Cảnh báo cộng đồng & lan tỏa gia đình (`getUserInfo`, `getLocation`, `openShareSheet`, `saveImageToGallery`):** Cho phép tra cứu và báo cáo các link/số tài khoản lừa đảo theo cơ chế đồng thuận chống báo cáo sai; thống kê thủ đoạn lừa đảo theo Tỉnh/Thành phố; xuất thẻ cảnh báo trực quan lưu về máy hoặc gửi thẳng vào nhóm chat gia đình cho người thân phòng tránh.

---

## 3. Khai thác API & Dữ liệu Zalo Mini App (`zmp-sdk`)

| API (`zmp-sdk`) | Dữ liệu / Quyền khai thác | Mục đích sử dụng trong hệ thống |
| :--- | :--- | :--- |
| `getUserInfo` / `getAccessToken` | `id`, `name`, `avatar` | Đăng nhập 1 chạm không cần mật khẩu; định danh người đóng góp báo cáo và tính điểm uy tín (`Trust Score`). |
| `scanQRCode` | Camera quét mã QR tích hợp | Dùng làm "Kính lúp kiểm tra QR" — đọc nội dung QR/VietQR để kiểm tra an toàn trước khi mở. |
| `chooseImage` | Ảnh chụp từ camera / thư viện | Tải ảnh chụp màn hình tin nhắn/hóa đơn nghi vấn lên Server chạy OCR + AI phân tích. |
| `getLocation` | `location token` (giải mã ở Backend) | Quy đổi ra cấp Tỉnh/Thành phố để thống kê xu hướng lừa đảo theo khu vực (không lưu tọa độ nhà riêng). |
| `openShareSheet` | Chia sẻ thẻ vào Chat/Nhóm/Nhật ký | Gửi nhanh thẻ cảnh báo lừa đảo vào Group Chat gia đình hoặc bạn bè. |
| `saveImageToGallery` | Lưu ảnh vào thư viện máy | Lưu thẻ cảnh báo trực quan (chữ to, dễ đọc cho người lớn tuổi) về điện thoại. |
| `setStorage` / `getStorage` | Lưu trữ cục bộ trên thiết bị | Lưu lịch sử tra cứu và danh sách thủ đoạn phổ biến để xem nhanh khi mạng yếu. |
| `createShortcut` | Tạo lối tắt màn hình chính | Ghim Mini App ra màn hình chính để người lớn tuổi mở nhanh chỉ với 1 chạm. |

---

## 4. Kiến trúc hệ thống

```text
[Zalo Mini App (React + TS + zmp-sdk)]
   │  (access_token, location_token, QR payload, ảnh chụp)
   ▼
[Backend API Gateway (Python FastAPI)] ──► [Zalo Open API] (xác thực user, giải mã location)
   │
   ├──► [1. URL & QR Analyzer Engine]
   │      (Decode VietQR EMVCo, Redirect Tracer, WHOIS/RDAP, SSL, Typosquatting, Blacklist)
   ├──► [2. Image OCR & AI Risk Engine]
   │      (PaddleOCR + Regex Extractor + NLP/LLM phân tích kịch bản lừa đảo)
   └──► [3. Community & Geo Alert Service]
          (Trust Score, Đồng thuận báo cáo, Thống kê theo Tỉnh/TP)
   │
   ▼
[PostgreSQL + Redis] (Lưu Blacklist, Báo cáo, Lịch sử, Cache kết quả quét)
```

---

## 5. Tech Stack đề xuất

- **Frontend (Mini App):** React, TypeScript, Vite, `zmp-ui`, `zmp-sdk`
- **Backend & AI Service:** Python (FastAPI)
- **OCR & AI:** PaddleOCR (tiếng Việt), LLM API / PhoBERT (phân loại ngữ cảnh lừa đảo)
- **Database & Cache:** PostgreSQL, Redis
- **Security Checks:** Google Safe Browsing / OpenPhish / PhishTank, WHOIS/RDAP, bảo vệ chống SSRF khi theo dõi redirect URL

---

## 6. Thiết kế CSDL cốt lõi

1. `users`: `id` (Zalo user ID), `name`, `avatar`, `trust_score`, `created_at`
2. `scan_history`: `id`, `user_id`, `scan_type` (`QR` | `URL` | `IMAGE`), `raw_target`, `risk_score`, `risk_level`, `ai_explanation`, `created_at`
3. `scam_entities`: `id`, `entity_type` (`URL` | `BANK_ACCOUNT` | `PHONE`), `entity_value`, `category`, `status` (`PENDING` | `VERIFIED` | `REJECTED`), `report_count`
4. `community_reports`: `id`, `user_id`, `entity_id`, `description`, `evidence_image_url`, `province_code`, `created_at`
5. `regional_alerts`: `id`, `province_code`, `scam_type`, `alert_count`, `updated_at`

---

## 7. Lưu ý bảo mật & Chính sách Zalo

- **Chống SSRF (Server-Side Request Forgery):** Khi Backend theo dõi chuỗi redirect của URL người dùng gửi lên, bắt buộc chặn các dải IP nội bộ (`127.0.0.1`, `10.0.0.0/8`, `192.168.0.0/16`, `169.254.169.254`).
- **Quyền riêng tư dữ liệu:** Ảnh chụp tin nhắn chỉ xử lý tạm thời để trích xuất thông tin rồi xóa (hoặc làm mờ thông tin cá nhân); vị trí chỉ lưu ở cấp Tỉnh/Thành phố.
- **Xin quyền đúng ngữ cảnh:** Chỉ gọi `authorize(["scope.userLocation"])` khi người dùng chủ động mở tính năng *"Cảnh báo khu vực"* hoặc *"Gửi báo cáo"*.

---

## 8. Lộ trình thực hiện dự kiến

- [ ] **Giai đoạn 1:** Khởi tạo project Zalo Mini App (`zmp-cli`), tích hợp đăng nhập `getUserInfo` + Backend FastAPI.
- [ ] **Giai đoạn 2:** Xây dựng module Kính lúp QR & URL Analyzer (giải mã VietQR, check redirect, domain age, typosquatting, chống SSRF).
- [ ] **Giai đoạn 3:** Tích hợp PaddleOCR + AI phân tích ảnh chụp tin nhắn lừa đảo (`chooseImage`).
- [ ] **Giai đoạn 4:** Xây dựng phân hệ cảnh báo cộng đồng, thống kê khu vực (`getLocation`), tạo thẻ cảnh báo (`saveImageToGallery`, `openShareSheet`).
- [ ] **Giai đoạn 5:** Kiểm thử bảo mật, tối ưu hiệu năng (Redis cache) và hoàn thiện báo cáo đồ án.
