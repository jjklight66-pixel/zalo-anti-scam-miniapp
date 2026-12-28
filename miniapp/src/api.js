const API_BASE = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000").replace(/\/$/, "");

async function handleResponse(res) {
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || `Lỗi máy chủ (${res.status})`);
  }
  return data;
}

export async function checkUrl(url) {
  const res = await fetch(`${API_BASE}/api/check-url`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url }),
  });
  return handleResponse(res);
}

export async function analyzeImage(file) {
  const formData = new FormData();
  formData.append("file", file);
  const res = await fetch(`${API_BASE}/api/analyze-image`, {
    method: "POST",
    body: formData,
  });
  return handleResponse(res);
}

export async function analyzeText(text) {
  const res = await fetch(`${API_BASE}/api/analyze-text`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });
  return handleResponse(res);
}

export async function lookupCommunity(query, targetType = "") {
  const params = new URLSearchParams({ q: query });
  if (targetType) params.set("target_type", targetType);
  const res = await fetch(`${API_BASE}/api/lookup?${params.toString()}`);
  return handleResponse(res);
}

export async function submitReport(payload) {
  const res = await fetch(`${API_BASE}/api/report`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return handleResponse(res);
}

export async function fetchRecentAlerts(limit = 5) {
  const res = await fetch(`${API_BASE}/api/recent-alerts?limit=${limit}`);
  return handleResponse(res);
}
