import os
from contextlib import asynccontextmanager
from typing import Literal, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

load_dotenv()

from app.db import create_report, get_recent_alerts, init_db, lookup_target  # noqa: E402
from app.services.image_analyzer import analyze_scam_screenshot  # noqa: E402
from app.services.message_analyzer import analyze_message_text  # noqa: E402
from app.services.url_checker import analyze_url  # noqa: E402


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Zalo Anti-Scam Mini App API",
    version="1.0.0",
    lifespan=lifespan,
)

cors_origins = os.getenv("CORS_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in cors_origins],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class UrlCheckRequest(BaseModel):
    url: str = Field(..., min_length=3, max_length=2048)


class TextAnalyzeRequest(BaseModel):
    text: str = Field(..., min_length=5, max_length=5000)


class ReportRequest(BaseModel):
    target_type: Literal["bank_account", "phone", "url", "domain"]
    target_value: str = Field(..., min_length=3, max_length=500)
    category: str = Field(..., min_length=2, max_length=120)
    description: str = Field(..., min_length=5, max_length=1000)
    reporter_id: str = Field(default="anonymous", max_length=100)


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/api/check-url")
async def check_url_endpoint(payload: UrlCheckRequest):
    return await analyze_url(payload.url)


@app.post("/api/analyze-text")
def analyze_text_endpoint(payload: TextAnalyzeRequest):
    return analyze_message_text(payload.text)


@app.post("/api/analyze-image")
async def analyze_image_endpoint(file: UploadFile = File(...)):
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Vui lòng tải lên tệp hình ảnh hợp lệ.")

    image_bytes = await file.read()
    if len(image_bytes) > 8 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Ảnh quá lớn (tối đa 8MB).")

    res = analyze_scam_screenshot(image_bytes, file.content_type)
    if res["status"] == "error":
        raise HTTPException(status_code=502, detail=res["message"])
    return res["result"]


@app.get("/api/lookup")
def lookup_endpoint(
    q: str = Query(..., min_length=3, max_length=500),
    target_type: Optional[Literal["bank_account", "phone", "url", "domain"]] = None,
):
    return lookup_target(q, target_type)


@app.post("/api/report")
def report_endpoint(payload: ReportRequest):
    report = create_report(
        target_type=payload.target_type,
        target_value=payload.target_value,
        category=payload.category,
        description=payload.description,
        reporter_id=payload.reporter_id,
    )
    return {"message": "Đã ghi nhận báo cáo của bạn để cộng đồng cùng cảnh giác.", "report": report}


@app.get("/api/recent-alerts")
def recent_alerts_endpoint(limit: int = Query(default=10, ge=1, le=50)):
    return {"items": get_recent_alerts(limit=limit)}
