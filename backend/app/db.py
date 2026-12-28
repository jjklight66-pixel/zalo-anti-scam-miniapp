import os
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

DB_PATH = os.getenv("DATABASE_PATH", "anti_scam.db")


def normalize_target(target_type: str, raw_value: str) -> str:
    """Normalize bank account, phone number, domain, or URL for consistent lookup."""
    value = raw_value.strip()
    if target_type in ("bank_account", "phone"):
        digits = re.sub(r"[\s\-\.\+]", "", value)
        if target_type == "phone" and digits.startswith("84") and len(digits) >= 10:
            digits = "0" + digits[2:]
        return digits
    if target_type == "domain":
        return value.lower().lstrip("www.")
    if target_type == "url":
        if not value.startswith(("http://", "https://")):
            value = "https://" + value
        parsed = urlparse(value)
        host = (parsed.hostname or "").lower()
        path = parsed.path.rstrip("/")
        return f"{host}{path}" if host else value.lower()
    return value.lower()


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    """Create tables and seed initial demo scam records if empty."""
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                target_type TEXT NOT NULL,
                target_value TEXT NOT NULL,
                normalized_value TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT NOT NULL,
                reporter_id TEXT NOT NULL DEFAULT 'anonymous',
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_reports_norm ON reports (target_type, normalized_value)"
        )

        existing = conn.execute("SELECT COUNT(*) AS cnt FROM reports").fetchone()["cnt"]
        if existing == 0:
            now = datetime.now(timezone.utc).isoformat()
            seed_rows = [
                (
                    "url",
                    "http://vneid-capnhat-thongtin.xyz/login",
                    "vneid-capnhat-thongtin.xyz/login",
                    "Giả danh cơ quan nhà nước / VNeID",
                    "[Dữ liệu mẫu] Link giả mạo cổng cập nhật VNeID, dụ cài file .apk chiếm quyền điện thoại.",
                    "system_seed_1",
                    "verified",
                    now,
                ),
                (
                    "domain",
                    "vietcombank-xacthuc.top",
                    "vietcombank-xacthuc.top",
                    "Giả danh ngân hàng",
                    "[Dữ liệu mẫu] Tên miền giả mạo ngân hàng yêu cầu nhập OTP để mở khóa tài khoản.",
                    "system_seed_2",
                    "verified",
                    now,
                ),
                (
                    "bank_account",
                    "190399998888",
                    "190399998888",
                    "Lừa đảo chuyển khoản / Shipper",
                    "[Dữ liệu mẫu] Số tài khoản bị nhiều người báo cáo giả danh shipper thu phí đơn hàng.",
                    "system_seed_3",
                    "verified",
                    now,
                ),
                (
                    "phone",
                    "0999888777",
                    "0999888777",
                    "Giả danh công an / Viện kiểm sát",
                    "[Dữ liệu mẫu] Số điện thoại gọi hù dọa liên quan vụ án rửa tiền, yêu cầu chuyển tiền xác minh.",
                    "system_seed_4",
                    "verified",
                    now,
                ),
            ]
            conn.executemany(
                """
                INSERT INTO reports (
                    target_type, target_value, normalized_value,
                    category, description, reporter_id, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                seed_rows,
            )


def create_report(
    target_type: str,
    target_value: str,
    category: str,
    description: str,
    reporter_id: str = "anonymous",
) -> Dict[str, Any]:
    norm = normalize_target(target_type, target_value)
    now = datetime.now(timezone.utc).isoformat()
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO reports (
                target_type, target_value, normalized_value,
                category, description, reporter_id, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, 'pending', ?)
            """,
            (target_type, target_value.strip(), norm, category.strip(), description.strip(), reporter_id, now),
        )
        report_id = cur.lastrowid
    return {
        "id": report_id,
        "target_type": target_type,
        "target_value": target_value.strip(),
        "normalized_value": norm,
        "category": category.strip(),
        "status": "pending",
        "created_at": now,
    }


def lookup_target(query: str, target_type: Optional[str] = None) -> Dict[str, Any]:
    q_raw = query.strip()
    if not target_type:
        if q_raw.startswith(("http://", "https://")) or "/" in q_raw:
            target_type = "url"
        elif "." in q_raw and not q_raw.replace(".", "").isdigit():
            target_type = "domain"
        elif q_raw.startswith(("0", "+84", "84")) and 9 <= len(re.sub(r"\D", "", q_raw)) <= 11:
            target_type = "phone"
        else:
            target_type = "bank_account"

    norm = normalize_target(target_type, q_raw)
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT id, target_type, target_value, category, description, reporter_id, status, created_at
            FROM reports
            WHERE normalized_value = ? OR normalized_value LIKE ?
            ORDER BY id DESC
            LIMIT 20
            """,
            (norm, f"%{norm}%"),
        ).fetchall()

    items = [dict(r) for r in rows]
    total_reports = len(items)
    verified_count = sum(1 for r in items if r["status"] == "verified")
    unique_reporters = len({r["reporter_id"] for r in items})

    if verified_count > 0 or unique_reporters >= 3:
        risk_level = "DANGEROUS"
        summary = f"Cảnh báo cao: Đã có {total_reports} lượt báo cáo (trong đó {verified_count} lượt đã xác thực)."
    elif total_reports > 0:
        risk_level = "WARNING"
        summary = f"Cần cảnh giác: Đang có {total_reports} lượt báo cáo từ cộng đồng (đang chờ xác minh thêm)."
    else:
        risk_level = "SAFE"
        summary = "Chưa ghi nhận báo cáo lừa đảo nào trong CSDL cộng đồng."

    return {
        "query": q_raw,
        "detected_type": target_type,
        "normalized_value": norm,
        "risk_level": risk_level,
        "total_reports": total_reports,
        "verified_count": verified_count,
        "summary": summary,
        "reports": items,
    }


def get_recent_alerts(limit: int = 10) -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT id, target_type, target_value, category, description, status, created_at
            FROM reports
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]
