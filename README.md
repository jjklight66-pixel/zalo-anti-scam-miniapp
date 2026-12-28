# Zalo Anti-Scam Mini App

Hệ thống kiểm tra mã QR/đường dẫn độc hại, phân tích ảnh chụp tin nhắn lừa đảo bằng AI và cảnh báo cộng đồng trên **Zalo Mini App**.

## Kiến trúc dự án

```text
zalo-anti-scam-miniapp/
├── backend/          # Python FastAPI: Kiểm tra URL đa tầng, AI Vision (Gemini), CSDL cộng đồng
├── ml/               # Machine Learning: Trích xuất đặc trưng & train mô hình phân loại URL (Random Forest / XGBoost)
└── miniapp/          # Zalo Mini App (React + Vite + zmp-sdk + zmp-ui)
```

## 1. Chạy Backend (FastAPI)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Điền GEMINI_API_KEY vào file .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API Docs sau khi chạy: `http://localhost:8000/docs`

## 2. Huấn luyện mô hình ML phân loại URL

```bash
cd ml
python3 train_url_model.py
```

Script sẽ sinh/đọc dữ liệu mẫu (hoặc dataset Kaggle nếu bạn đặt vào `ml/data/`), trích xuất các đặc trưng URL và lưu mô hình vào `backend/app/models/url_model.joblib`.

## 3. Chạy Zalo Mini App (Frontend)

```bash
cd miniapp
npm install
npm run dev
```

Mở **Zalo Mini App Studio** (hoặc trình duyệt ở `http://localhost:3000`) để xem giao diện. Để kết nối tới Backend khi test trên điện thoại thật, cấu hình `VITE_API_BASE_URL` trỏ tới domain HTTPS của Backend.
