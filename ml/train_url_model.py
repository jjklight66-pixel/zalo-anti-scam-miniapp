"""Train a Machine Learning URL classifier (RandomForest) and export to backend/app/models/url_model.joblib."""

import csv
import random
import sys
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.services.url_features import extract_url_features  # noqa: E402

DATA_CSV = Path(__file__).resolve().parent / "data" / "urls.csv"
MODEL_OUT = BACKEND_DIR / "app" / "models" / "url_model.joblib"


def build_curated_dataset() -> tuple[list[str], list[int]]:
    """Build a starter dataset of benign & phishing/scam URLs (especially VN patterns)."""
    benign_bases = [
        "https://www.vietcombank.com.vn/ca-nhan",
        "https://techcombank.com.vn/khach-hang-ca-nhan",
        "https://www.mbbank.com.vn/26/223/0/san-pham",
        "https://www.bidv.com.vn/vn/ca-nhan",
        "https://dichvucong.gov.vn/p/home/dvc-trang-chu.html",
        "https://chinhphu.vn/tin-tuc",
        "https://zalo.me/pc",
        "https://mini.zalo.me/docs",
        "https://shopee.vn/flash_sale",
        "https://tiki.vn/dien-gia-dung",
        "https://www.lazada.vn/shop-online",
        "https://www.google.com/search?q=thoi+tiet",
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        "https://github.com/fastapi/fastapi",
        "https://vnexpress.net/thoi-su",
        "https://tuoitre.vn/cong-nghe.htm",
        "https://momo.vn/huong-dan",
        "https://zalopay.vn/khuyen-mai",
        "https://acb.com.vn/the",
        "https://vpbank.com.vn/ca-nhan",
    ]

    malicious_bases = [
        "http://vneid-capnhat-thongtin.xyz/login",
        "http://vietcombank-xacthuc.top/otp-verify",
        "https://mbbank-khoataikhoan.icu/signin",
        "http://103.45.67.89/app-vneid.apk",
        "http://dichvucong-bocongan.click/xacthuc.apk",
        "https://shopee-nhanthuong2026.vip/claim?id=99812",
        "http://bidv.login.auth-verify.site/bank/otp",
        "https://techcombank-support.cc/capnhat-sinh-trac-hoc",
        "http://xn--vitcombank-81a.xyz/login",
        "http://evn-thanhtoan-dien.online/check-bill?user=123",
        "https://tiktok-viecnhe-luongcao.buzz/register",
        "http://sacombank-verify-info.tk/auth/login.php",
        "http://198.51.100.22/download/dichvucong.apk",
        "https://zalopay-trungthuong.work/nhan-qua",
        "http://agribank-hoantien.info/verify?token=abc123xyz",
        "http://thue-tncn-hoantien.site/nhap-otp",
        "https://acb-xacthuc-nhanh.club/login/step2",
        "http://vpbank.check-account.gq/verify",
        "https://momo-tangqua-tri-an.xyz/dang-nhap",
        "http://congan-trieutap-online.icu/hoso.apk",
    ]

    rng = random.Random(42)
    urls: list[str] = []
    labels: list[int] = []

    for i in range(250):
        b = rng.choice(benign_bases)
        suffix = f"?ref=home_{i}" if "?" not in b else f"&item={i}"
        urls.append(b + (suffix if i % 2 == 0 else ""))
        labels.append(0)

        m = rng.choice(malicious_bases)
        m_suffix = f"?sid={rng.randint(1000, 99999)}" if "?" not in m else f"&sid={rng.randint(1000, 99999)}"
        urls.append(m + (m_suffix if i % 2 == 0 else ""))
        labels.append(1)

    return urls, labels


def load_dataset() -> tuple[list[str], list[int]]:
    if DATA_CSV.exists():
        print(f"Loading dataset from {DATA_CSV}...")
        urls, labels = [], []
        with DATA_CSV.open("r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                u = row.get("url", "").strip()
                raw_label = str(row.get("label", "")).strip().lower()
                if not u:
                    continue
                y = 0 if raw_label in ("0", "benign", "safe", "legitimate") else 1
                urls.append(u)
                labels.append(y)
        return urls, labels

    print("No external ml/data/urls.csv found; using curated VN/global starter dataset...")
    return build_curated_dataset()


def main():
    urls, labels = load_dataset()
    X = np.array([extract_url_features(u) for u in urls])
    y = np.array(labels)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    clf = RandomForestClassifier(
        n_estimators=150,
        max_depth=12,
        random_state=42,
        n_jobs=-1,
    )
    clf.fit(X_train, y_train)

    y_pred = clf.predict(X_test)
    print("\n=== Evaluation Report ===")
    print(classification_report(y_test, y_pred, target_names=["Benign (0)", "Malicious (1)"]))

    MODEL_OUT.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(clf, MODEL_OUT)
    print(f"Saved trained model to: {MODEL_OUT}")


if __name__ == "__main__":
    main()
