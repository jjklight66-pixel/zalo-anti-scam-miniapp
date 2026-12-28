import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  History,
  Image as ImageIcon,
  Link2,
  MessageSquareWarning,
  QrCode,
  Search,
  Share2,
  Shield,
  ShieldAlert,
  Upload,
} from "lucide-react";
import {
  zaloGetReporterInfo,
  zaloLoadStorage,
  zaloSaveStorage,
  zaloScanQR,
  zaloShareWarning,
  zaloShowToast,
} from "./utils/zalo";
import {
  analyzeImage,
  analyzeText,
  checkUrl,
  fetchRecentAlerts,
  lookupCommunity,
  submitReport,
} from "./api";

const LEVEL_LABELS = {
  SAFE: "AN TOÀN",
  WARNING: "CẦN CẢNH GIÁC",
  DANGEROUS: "NGUY HIỂM - LỪA ĐẢO",
};

const HISTORY_KEY = "zalo_antiscam_url_history";

function VerdictCard({ level, score, reasons = [], advice, extra, onShare }) {
  const Icon =
    level === "SAFE"
      ? CheckCircle2
      : level === "WARNING"
      ? AlertTriangle
      : ShieldAlert;

  return (
    <div className={`verdict ${level}`}>
      <div className="verdict-header">
        <div className="verdict-badge">
          <Icon size={22} />
          <span>{LEVEL_LABELS[level] || level}</span>
        </div>
        {typeof score === "number" && (
          <span className="verdict-score">Rủi ro: {score}/100</span>
        )}
      </div>
      {extra}
      {reasons.length > 0 && (
        <ul className="verdict-list">
          {reasons.map((r, i) => (
            <li key={i}>{r}</li>
          ))}
        </ul>
      )}
      {advice && <div className="advice-box">Lời khuyên: {advice}</div>}
      {onShare && level !== "SAFE" && (
        <button
          type="button"
          className="btn btn-outline"
          style={{ width: "100%", marginTop: 10 }}
          onClick={onShare}
        >
          <Share2 size={16} />
          Chia sẻ cảnh báo cho người thân qua Zalo
        </button>
      )}
    </div>
  );
}

export default function App() {
  const [tab, setTab] = useState("url"); // 'url' | 'image' | 'community'

  // Tab 1: QR / URL
  const [urlInput, setUrlInput] = useState("");
  const [urlLoading, setUrlLoading] = useState(false);
  const [urlResult, setUrlResult] = useState(null);
  const [urlError, setUrlError] = useState("");
  const [urlHistory, setUrlHistory] = useState([]);
  const [reporter, setReporter] = useState({ id: "anonymous", name: "Khách", avatar: "" });

  // Tab 2: Screenshot & Text AI
  const [imgFile, setImgFile] = useState(null);
  const [imgPreview, setImgPreview] = useState("");
  const [imgLoading, setImgLoading] = useState(false);
  const [msgText, setMsgText] = useState("");
  const [textLoading, setTextLoading] = useState(false);
  const [imgResult, setImgResult] = useState(null);
  const [imgError, setImgError] = useState("");

  // Tab 3: Community Lookup & Report
  const [lookupQuery, setLookupQuery] = useState("");
  const [lookupLoading, setLookupLoading] = useState(false);
  const [lookupResult, setLookupResult] = useState(null);
  const [recentAlerts, setRecentAlerts] = useState([]);
  const [reportType, setReportType] = useState("bank_account");
  const [reportValue, setReportValue] = useState("");
  const [reportCategory, setReportCategory] = useState("Giả danh ngân hàng");
  const [reportDesc, setReportDesc] = useState("");
  const [reportMsg, setReportMsg] = useState("");
  const [reportError, setReportError] = useState("");

  useEffect(() => {
    fetchRecentAlerts(5)
      .then((res) => setRecentAlerts(res.items || []))
      .catch(() => {});
    zaloLoadStorage(HISTORY_KEY, []).then(setUrlHistory);
    zaloGetReporterInfo().then(setReporter);
  }, []);

  function saveHistory(entry) {
    const updated = [entry, ...urlHistory.filter((h) => h.url !== entry.url)].slice(0, 5);
    setUrlHistory(updated);
    zaloSaveStorage(HISTORY_KEY, updated);
  }

  async function handleCheckUrl(targetUrl = urlInput) {
    if (!targetUrl.trim()) return;
    setUrlLoading(true);
    setUrlError("");
    setUrlResult(null);
    try {
      const data = await checkUrl(targetUrl.trim());
      setUrlResult(data);
      saveHistory({
        url: data.input_url,
        risk_level: data.risk_level,
        risk_score: data.risk_score,
      });
    } catch (err) {
      setUrlError(err.message);
    } finally {
      setUrlLoading(false);
    }
  }

  async function handleScanQR() {
    setUrlError("");
    try {
      const content = await zaloScanQR();
      if (content) {
        setUrlInput(content);
        await handleCheckUrl(content);
      }
    } catch {
      setUrlError(
        "Tính năng quét camera hoạt động trong Zalo App / Mini App Studio. Trên trình duyệt web, bạn hãy dán đường dẫn trực tiếp vào ô bên trên."
      );
    }
  }

  function handleSelectImage(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    setImgFile(file);
    setImgResult(null);
    setImgError("");
    setImgPreview(URL.createObjectURL(file));
  }

  async function handleAnalyzeImage() {
    if (!imgFile) return;
    setImgLoading(true);
    setImgError("");
    setImgResult(null);
    try {
      const data = await analyzeImage(imgFile);
      setImgResult(data);
    } catch (err) {
      setImgError(err.message);
    } finally {
      setImgLoading(false);
    }
  }

  async function handleAnalyzeText(sample = msgText) {
    if (!sample.trim()) return;
    setTextLoading(true);
    setImgError("");
    setImgResult(null);
    try {
      const data = await analyzeText(sample.trim());
      setImgResult(data);
    } catch (err) {
      setImgError(err.message);
    } finally {
      setTextLoading(false);
    }
  }

  async function handleLookup(sample = lookupQuery) {
    if (!sample.trim()) return;
    setLookupLoading(true);
    setLookupResult(null);
    try {
      const data = await lookupCommunity(sample.trim());
      setLookupResult(data);
    } catch (err) {
      setReportError(err.message);
    } finally {
      setLookupLoading(false);
    }
  }

  async function handleSubmitReport(e) {
    e.preventDefault();
    setReportMsg("");
    setReportError("");
    try {
      const res = await submitReport({
        target_type: reportType,
        target_value: reportValue,
        category: reportCategory,
        description: reportDesc,
        reporter_id: reporter.id,
      });
      setReportMsg(res.message);
      zaloShowToast("Đã gửi báo cáo thành công!");
      setReportValue("");
      setReportDesc("");
      fetchRecentAlerts(5)
        .then((r) => setRecentAlerts(r.items || []))
        .catch(() => {});
    } catch (err) {
      setReportError(err.message);
    }
  }

  return (
    <div className="app-shell">
      <header className="header">
        <div className="header-title">
          <Shield size={24} />
          <span>Lá Chắn Số - Chống Lừa Đảo</span>
        </div>
        <div className="header-sub">
          Kiểm tra QR/Link, ảnh tin nhắn AI &amp; tra cứu cảnh báo cộng đồng
        </div>
        <div
          style={{
            marginTop: 10,
            display: "flex",
            alignItems: "center",
            gap: 8,
            fontSize: 13,
            background: "rgba(255,255,255,0.16)",
            padding: "6px 10px",
            borderRadius: 10,
          }}
        >
          {reporter.avatar && (
            <img
              src={reporter.avatar}
              alt={reporter.name}
              style={{ width: 24, height: 24, borderRadius: "50%", objectFit: "cover" }}
            />
          )}
          <span>
            Xin chào, <strong>{reporter.name}</strong>
          </span>
        </div>
      </header>

      <main className="content">
        {tab === "url" && (
          <>
            <section className="card">
              <div className="card-title">
                <Link2 size={18} color="#0068ff" />
                <span>Kiểm tra Mã QR / Đường dẫn lạ</span>
              </div>
              <p className="card-desc">
                Quét mã QR hoặc dán đường dẫn nhận được từ tin nhắn trước khi bấm vào.
              </p>
              <input
                className="input"
                placeholder="Ví dụ: http://vneid-capnhat-thongtin.xyz/login"
                value={urlInput}
                onChange={(e) => setUrlInput(e.target.value)}
              />
              <div className="chip-row">
                <button
                  type="button"
                  className="chip-btn"
                  onClick={() => {
                    const u = "http://vneid-capnhat-thongtin.xyz/login";
                    setUrlInput(u);
                    handleCheckUrl(u);
                  }}
                >
                  Thử link giả VNeID
                </button>
                <button
                  type="button"
                  className="chip-btn"
                  onClick={() => {
                    const u = "https://vietcombank.com.vn";
                    setUrlInput(u);
                    handleCheckUrl(u);
                  }}
                >
                  Thử Vietcombank thật
                </button>
              </div>
              <div className="btn-row">
                <button className="btn btn-outline" onClick={handleScanQR} type="button">
                  <QrCode size={18} />
                  Quét mã QR
                </button>
                <button
                  className="btn btn-primary"
                  onClick={() => handleCheckUrl()}
                  disabled={urlLoading || !urlInput.trim()}
                  type="button"
                >
                  <Search size={18} />
                  {urlLoading ? "Đang kiểm tra..." : "Kiểm tra ngay"}
                </button>
              </div>
            </section>

            {urlError && <div className="error-box">{urlError}</div>}

            {urlResult && (
              <VerdictCard
                level={urlResult.risk_level}
                score={urlResult.risk_score}
                reasons={urlResult.reasons}
                advice={urlResult.advice}
                onShare={() =>
                  zaloShareWarning(
                    `Cảnh báo link ${LEVEL_LABELS[urlResult.risk_level]}`,
                    `Link ${urlResult.domain}: ${urlResult.reasons?.[0] || urlResult.advice}`
                  ).then((r) => r === "copied" && zaloShowToast("Đã sao chép nội dung cảnh báo!"))
                }
                extra={
                  <div style={{ fontSize: 13, marginBottom: 6 }}>
                    <div>
                      <strong>Tên miền gốc:</strong> {urlResult.domain}
                    </div>
                    {urlResult.domain_age_days !== null && (
                      <div>
                        <strong>Tuổi tên miền:</strong> {urlResult.domain_age_days} ngày
                      </div>
                    )}
                    {urlResult.ml_probability !== null && (
                      <div>
                        <strong>Đánh giá AI/ML:</strong> {(urlResult.ml_probability * 100).toFixed(0)}%
                      </div>
                    )}
                  </div>
                }
              />
            )}

            {urlHistory.length > 0 && (
              <section className="card">
                <div className="card-title">
                  <History size={17} color="#0068ff" />
                  <span>Kiểm tra gần đây</span>
                </div>
                {urlHistory.map((h, idx) => (
                  <div
                    key={idx}
                    className="alert-item"
                    style={{ cursor: "pointer" }}
                    onClick={() => {
                      setUrlInput(h.url);
                      handleCheckUrl(h.url);
                    }}
                  >
                    <span className="tag">{LEVEL_LABELS[h.risk_level] || h.risk_level}</span>
                    <span style={{ wordBreak: "break-all" }}>{h.url}</span>
                  </div>
                ))}
              </section>
            )}
          </>
        )}

        {tab === "image" && (
          <>
            <section className="card">
              <div className="card-title">
                <ImageIcon size={18} color="#0068ff" />
                <span>Phân tích ảnh chụp tin nhắn (Gemini AI)</span>
              </div>
              <p className="card-desc">
                Tải lên ảnh chụp màn hình tin nhắn SMS, Zalo, Facebook nghi ngờ để AI đọc chữ và tìm dấu hiệu lừa đảo.
              </p>
              <label className="btn btn-outline" style={{ width: "100%" }}>
                <Upload size={18} />
                <span>{imgFile ? "Chọn ảnh khác" : "Chọn ảnh chụp màn hình"}</span>
                <input
                  type="file"
                  accept="image/*"
                  onChange={handleSelectImage}
                  style={{ display: "none" }}
                />
              </label>

              {imgPreview && (
                <img src={imgPreview} alt="Xem trước ảnh" className="preview-img" />
              )}

              <div className="btn-row">
                <button
                  className="btn btn-primary"
                  onClick={handleAnalyzeImage}
                  disabled={!imgFile || imgLoading}
                  type="button"
                >
                  {imgLoading ? "AI đang đọc & phân tích..." : "Phân tích ảnh bằng Gemini AI"}
                </button>
              </div>
            </section>

            <section className="card">
              <div className="card-title">
                <MessageSquareWarning size={18} color="#0068ff" />
                <span>Hoặc dán nội dung tin nhắn</span>
              </div>
              <textarea
                className="textarea"
                placeholder="Dán nội dung tin nhắn nghi ngờ vào đây để kiểm tra nhanh..."
                value={msgText}
                onChange={(e) => setMsgText(e.target.value)}
              />
              <div className="chip-row">
                <button
                  type="button"
                  className="chip-btn"
                  onClick={() => {
                    const txt =
                      "Cong an thong bao CCCD cua ban lien quan vu an rua tien. Bam http://congan-hoso.icu va chuyen tien xac minh ngay!";
                    setMsgText(txt);
                    handleAnalyzeText(txt);
                  }}
                >
                  Thử tin giả Công an
                </button>
                <button
                  type="button"
                  className="chip-btn"
                  onClick={() => {
                    const txt =
                      "Me oi con moi chuyen khoan 3 trieu tien an thang nay vao tai khoan me roi nhe.";
                    setMsgText(txt);
                    handleAnalyzeText(txt);
                  }}
                >
                  Thử tin nhắn bình thường
                </button>
              </div>
              <div className="btn-row">
                <button
                  className="btn btn-primary"
                  onClick={() => handleAnalyzeText()}
                  disabled={!msgText.trim() || textLoading}
                  type="button"
                >
                  {textLoading ? "Đang phân tích..." : "Kiểm tra nội dung tin nhắn"}
                </button>
              </div>
            </section>

            {imgError && <div className="error-box">{imgError}</div>}

            {imgResult && (
              <VerdictCard
                level={imgResult.risk_level || "WARNING"}
                score={imgResult.risk_score}
                reasons={imgResult.red_flags || []}
                advice={imgResult.advice}
                onShare={() =>
                  zaloShareWarning(
                    `Cảnh báo tin nhắn: ${imgResult.scam_category}`,
                    imgResult.advice || "Hãy cẩn trọng với tin nhắn có dấu hiệu lừa đảo."
                  ).then((r) => r === "copied" && zaloShowToast("Đã sao chép nội dung cảnh báo!"))
                }
                extra={
                  <div style={{ fontSize: 13.5, marginBottom: 8 }}>
                    <div>
                      <strong>Phân loại:</strong> {imgResult.scam_category}
                    </div>
                    {imgResult.extracted_text && (
                      <div style={{ marginTop: 4 }}>
                        <strong>Nội dung đọc được:</strong> {imgResult.extracted_text}
                      </div>
                    )}
                  </div>
                }
              />
            )}
          </>
        )}

        {tab === "community" && (
          <>
            <section className="card">
              <div className="card-title">
                <Search size={18} color="#0068ff" />
                <span>Tra cứu STK / SĐT / Link lừa đảo</span>
              </div>
              <p className="card-desc">
                Nhập số tài khoản ngân hàng, số điện thoại hoặc đường dẫn để kiểm tra cảnh báo từ cộng đồng.
              </p>
              <input
                className="input"
                placeholder="VD: 190399998888 hoặc 0999888777"
                value={lookupQuery}
                onChange={(e) => setLookupQuery(e.target.value)}
              />
              <div className="chip-row">
                <button
                  type="button"
                  className="chip-btn"
                  onClick={() => {
                    setLookupQuery("190399998888");
                    handleLookup("190399998888");
                  }}
                >
                  Thử STK 190399998888
                </button>
                <button
                  type="button"
                  className="chip-btn"
                  onClick={() => {
                    setLookupQuery("0999888777");
                    handleLookup("0999888777");
                  }}
                >
                  Thử SĐT 0999888777
                </button>
              </div>
              <div className="btn-row">
                <button
                  className="btn btn-primary"
                  onClick={() => handleLookup()}
                  disabled={lookupLoading || !lookupQuery.trim()}
                  type="button"
                >
                  {lookupLoading ? "Đang tra cứu..." : "Tra cứu ngay"}
                </button>
              </div>
            </section>

            {lookupResult && (
              <VerdictCard
                level={lookupResult.risk_level}
                reasons={[
                  lookupResult.summary,
                  ...(lookupResult.reports || []).map(
                    (r) => `[${r.category}] ${r.description}`
                  ),
                ]}
                onShare={() =>
                  zaloShareWarning(
                    `Cảnh báo tra cứu: ${lookupResult.query}`,
                    lookupResult.summary
                  ).then((r) => r === "copied" && zaloShowToast("Đã sao chép nội dung cảnh báo!"))
                }
                advice={
                  lookupResult.risk_level === "SAFE"
                    ? "Chưa có báo cáo trong hệ thống, nhưng bạn vẫn nên kiểm tra kỹ trước khi chuyển khoản."
                    : "Tuyệt đối không chuyển tiền hoặc giao dịch với đối tượng này!"
                }
              />
            )}

            <section className="card">
              <div className="card-title">
                <ShieldAlert size={18} color="#dc2626" />
                <span>Báo cáo lừa đảo mới</span>
              </div>
              <form
                onSubmit={handleSubmitReport}
                style={{ display: "flex", flexDirection: "column", gap: 10 }}
              >
                <select
                  className="select"
                  value={reportType}
                  onChange={(e) => setReportType(e.target.value)}
                >
                  <option value="bank_account">Số tài khoản ngân hàng</option>
                  <option value="phone">Số điện thoại</option>
                  <option value="url">Đường dẫn (Link)</option>
                  <option value="domain">Tên miền</option>
                </select>
                <input
                  className="input"
                  placeholder="Nhập STK / SĐT / Link lừa đảo"
                  value={reportValue}
                  onChange={(e) => setReportValue(e.target.value)}
                  required
                />
                <select
                  className="select"
                  value={reportCategory}
                  onChange={(e) => setReportCategory(e.target.value)}
                >
                  <option value="Giả danh ngân hàng">Giả danh ngân hàng</option>
                  <option value="Giả danh công an / VNeID">Giả danh công an / VNeID</option>
                  <option value="Lừa đảo chuyển khoản / Shipper">
                    Lừa đảo chuyển khoản / Shipper
                  </option>
                  <option value="Việc nhẹ lương cao">Việc nhẹ lương cao</option>
                  <option value="Khác">Khác</option>
                </select>
                <textarea
                  className="textarea"
                  placeholder="Mô tả ngắn gọn thủ đoạn để mọi người cảnh giác..."
                  value={reportDesc}
                  onChange={(e) => setReportDesc(e.target.value)}
                  required
                />
                <button className="btn btn-danger" type="submit">
                  Gửi báo cáo cộng đồng
                </button>
              </form>
              {reportMsg && (
                <div className="success-box" style={{ marginTop: 10 }}>
                  {reportMsg}
                </div>
              )}
              {reportError && (
                <div className="error-box" style={{ marginTop: 10 }}>
                  {reportError}
                </div>
              )}
            </section>

            <section className="card">
              <div className="card-title">Cảnh báo mới nhất</div>
              {recentAlerts.length === 0 ? (
                <p className="card-desc">Chưa có cảnh báo nào.</p>
              ) : (
                recentAlerts.map((item) => (
                  <div key={item.id} className="alert-item">
                    <div>
                      <span className="tag">{item.category}</span>
                      <strong>{item.target_value}</strong>
                    </div>
                    <div style={{ color: "#5a6578", marginTop: 3 }}>
                      {item.description}
                    </div>
                  </div>
                ))
              )}
            </section>
          </>
        )}
      </main>

      <nav className="bottom-nav">
        <button
          className={`nav-item ${tab === "url" ? "active" : ""}`}
          onClick={() => setTab("url")}
          type="button"
        >
          <QrCode size={20} />
          <span>QR / Link</span>
        </button>
        <button
          className={`nav-item ${tab === "image" ? "active" : ""}`}
          onClick={() => setTab("image")}
          type="button"
        >
          <ImageIcon size={20} />
          <span>Tin nhắn AI</span>
        </button>
        <button
          className={`nav-item ${tab === "community" ? "active" : ""}`}
          onClick={() => setTab("community")}
          type="button"
        >
          <Search size={20} />
          <span>Tra cứu</span>
        </button>
      </nav>
    </div>
  );
}
