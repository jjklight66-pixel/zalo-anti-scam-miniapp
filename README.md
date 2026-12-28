# Lá Chắn Số - Hệ Thống Phòng Chống Lừa Đảo Trên Zalo Mini App

**Đề tài:** Xây dựng hệ thống kiểm tra mã QR/đường dẫn độc hại, phân tích ảnh chụp tin nhắn lừa đảo bằng AI và cảnh báo cộng đồng trên Zalo Mini App.

**Bài toán:** Hệ thống chạy trực tiếp bên trong Zalo giúp người dùng (đặc biệt là sinh viên và người lớn tuổi) kiểm tra nhanh độ an toàn của mã QR hoặc đường dẫn lạ trước khi bấm vào, tải lên ảnh chụp màn hình tin nhắn nghi vấn để AI đọc chữ và phân tích dấu hiệu lừa đảo, đồng thời cho phép tra cứu/báo cáo các số tài khoản ngân hàng, số điện thoại hay đường dẫn lừa đảo.

---

## 1. Thông tin triển khai (Live Demo)

* **Nền tảng:** Zalo Mini App (Mini App ID Testing: `1985364249219681332`)
* **Backend API (Render):** `https://zalo-anti-scam-backend.onrender.com`
  * Health check: `GET /health`
  * API Docs (Swagger): `https://zalo-anti-scam-backend.onrender.com/docs`

---

## 2. Kiến trúc hệ thống

```text
zalo-anti-scam-miniapp/
├── backend/                  # Python FastAPI + SQLite + AI/ML inference
│   ├── app/
│   │   ├── main.py           # Khai báo REST API endpoints
│   │   ├── db.py             # SQLite lưu báo cáo cộng đồng & tra cứu
│   │   ├── models/           # Mô hình ML đã huấn luyện (.joblib)
│   │   └── services/
│   │       ├── url_checker.py      # Kiểm tra URL đa tầng + SSRF protection
│   │       ├── url_features.py     # Trích xuất 14 đặc trưng URL cho ML
│   │       ├── image_analyzer.py   # Phân tích ảnh bằng Gemini Vision
│   │       └── message_analyzer.py # Phân loại tin nhắn ML + Heuristic
│   ├── tests/test_api.py     # Integration tests
│   └── Dockerfile            # Đóng gói chạy trên Render
├── ml/                       # Dữ liệu & script huấn luyện Machine Learning
│   ├── data/
│   │   ├── urls.csv                # 2.000 mẫu URL (benign/malicious)
│   │   └── scam_messages_vi.csv    # 600 mẫu tin nhắn tiếng Việt
│   ├── generate_datasets.py        # Sinh bộ dữ liệu mẫu khởi tạo
│   ├── train_url_model.py          # Train Random Forest phân loại URL
│   └── train_message_model.py      # Train TF-IDF + Logistic Regression
├── miniapp/                  # Zalo Mini App (React + Vite + zmp-sdk)
│   ├── app-config.json       # Cấu hình app & khai báo JS/CSS bundle
│   ├── public/app-config.json
│   └── src/
│       ├── App.jsx           # Giao diện 3 tab (QR/Link, Tin nhắn AI, Tra cứu)
│       ├── api.js            # Gọi API Backend
│       └── utils/zalo.js     # Tích hợp Zalo SDK cho tài khoản cá nhân
└── render.yaml               # Cấu hình deploy Render
```

---

## 3. Công nghệ & Các tính năng cốt lõi

### A. Tận dụng Zalo Mini App SDK (`zmp-sdk`, tương thích tài khoản cá nhân)
* `scanQRCode`: Quét mã QR trực tiếp bằng camera gốc của Zalo.
* `getUserInfo`: Lấy `id`, `name`, `avatar` người dùng Zalo để chào mừng và định danh `reporter_id` khi báo cáo (chống spam).
* `openShareSheet`: Chia sẻ nhanh cảnh báo `WARNING` / `DANGEROUS` vào nhóm chat gia đình, bạn bè trên Zalo.
* `setStorage` / `getStorage` & `showToast`: Lưu lịch sử kiểm tra gần đây và hiển thị thông báo chuẩn Zalo.

### B. Kiểm tra mã QR & Đường dẫn đa tầng (`POST /api/check-url`)
1. **Tiền xử lý & Unshorten:** Giải mã link rút gọn (`bit.ly`, `tinyurl.com`, `s.net.vn`...) có kiểm soát chống SSRF (chặn IP nội bộ).
2. **Whitelist & Blacklist cộng đồng:** Đối chiếu tên miền chính thống tại Việt Nam (`.gov.vn`, ngân hàng, ví điện tử) và CSDL báo cáo cộng đồng.
3. **Google Safe Browsing (tùy chọn):** Kiểm tra nếu cấu hình `GOOGLE_SAFE_BROWSING_API_KEY`.
4. **Heuristic & RDAP:** Phát hiện IP trực tiếp, Punycode (`xn--`), đuôi tên miền rủi ro (`.xyz`, `.top`, `.icu`...), link tải `.apk`, giả mạo thương hiệu và tra tuổi tên miền qua giao thức RDAP.
5. **Machine Learning (Random Forest):** Trích xuất 14 đặc trưng từ URL để dự đoán xác suất độc hại (`ml_probability`).

### C. Phân tích ảnh chụp & nội dung tin nhắn (`POST /api/analyze-image`, `POST /api/analyze-text`)
* **Ảnh chụp màn hình:** Sử dụng **Gemini (`gemini-3.5-flash-lite`)** đọc chữ tiếng Việt (OCR), phân loại kịch bản lừa đảo (giả danh công an/VNeID, ngân hàng, shipper, việc nhẹ lương cao, và cả chiêu trò số lạ mạo danh người quen làm quen) và đưa ra lời khuyên dễ hiểu.
* **Văn bản dán trực tiếp:** Dùng mô hình **TF-IDF + Logistic Regression** kết hợp bộ luật Heuristic trích xuất URL/SĐT/STK và cảnh báo ngay trong vài mili-giây.

### D. Tra cứu & Báo cáo cộng đồng (`GET /api/lookup`, `POST /api/report`, `GET /api/recent-alerts`)
* Chuẩn hóa số tài khoản, số điện thoại, tên miền, URL để tra cứu chính xác.
* Cơ chế phân tách trạng thái `pending` / `verified` và đếm số người báo cáo khác nhau để hạn chế báo cáo sai.

---

## 4. Hướng dẫn cài đặt & chạy Local

### Backend (FastAPI)
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Điền GEMINI_API_KEY vào file .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
Chạy kiểm thử tích hợp:
```bash
cd backend
.venv/bin/python -m unittest discover -s tests -v
```

### Huấn luyện lại mô hình Machine Learning
```bash
cd ml
../backend/.venv/bin/python generate_datasets.py
../backend/.venv/bin/python train_url_model.py
../backend/.venv/bin/python train_message_model.py
```
*(Để dùng dữ liệu thật từ Kaggle/PhishTank, thay thế file `ml/data/urls.csv` theo định dạng 2 cột `url,label` rồi chạy lại `train_url_model.py`.)*

### Zalo Mini App (Frontend)
```bash
cd miniapp
npm install
cp .env.example .env
# Cấu hình VITE_API_BASE_URL=http://localhost:8000 (hoặc URL HTTPS Backend)
npm run dev
```
Deploy bản Testing lên Zalo Mini App:
```bash
npx zmp-cli login
npm run deploy:zalo
```

---

## 5. Hạn chế hiện tại & Hướng phát triển
* **Dữ liệu ML:** Hai bộ dữ liệu khởi tạo hiện là dữ liệu tổng hợp; cần bổ sung thêm dữ liệu thực tế từ PhishTank/Kaggle và dữ liệu thu thập cộng đồng.
* **Lưu trữ & Cold Start:** Gói Render Free có độ trễ khởi động lại sau khi ngủ (~20–30 giây) và dùng SQLite trên ổ đĩa tạm; khi vận hành chính thức cần chuyển sang **PostgreSQL** và bổ sung trang Admin duyệt báo cáo.
* **Phân tích trang đích sâu:** Có thể mở rộng worker dùng headless browser trong sandbox để kiểm tra giao diện/HTML của trang đích với các tên miền đáng ngờ.
