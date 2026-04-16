const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";
let authToken = null;

async function handleJson(res) {
  if (!res.ok) {
    let detail = "Request failed";
    try {
      const raw = await res.json();
      detail = raw.detail || JSON.stringify(raw);
    } catch {
      detail = await res.text();
    }
    throw new Error(detail || "Request failed");
  }
  return res.json();
}

function authHeaders() {
  return authToken ? { Authorization: `Bearer ${authToken}` } : {};
}

export async function demoLogin() {
  const res = await fetch(`${API_BASE}/api/auth/demo`, { method: "POST" });
  const data = await handleJson(res);
  authToken = data.access_token;
  return data;
}

export async function registerUser(payload) {
  const res = await fetch(`${API_BASE}/api/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await handleJson(res);
  authToken = data.access_token;
  return data;
}

export async function loginUser(payload) {
  const res = await fetch(`${API_BASE}/api/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await handleJson(res);
  authToken = data.access_token;
  return data;
}

export async function saveProfile(payload) {
  const res = await fetch(`${API_BASE}/api/profile`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: JSON.stringify(payload),
  });
  return handleJson(res);
}

export async function uploadTransactions(file) {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${API_BASE}/api/transactions/upload`, {
    method: "POST",
    headers: { ...authHeaders() },
    body: form,
  });
  return handleJson(res);
}

export async function runCheckup() {
  const res = await fetch(`${API_BASE}/api/checkup/run`, {
    method: "POST",
    headers: { ...authHeaders() },
  });
  return handleJson(res);
}

export async function getLatest() {
  const res = await fetch(`${API_BASE}/api/checkup/latest`, { headers: { ...authHeaders() } });
  return handleJson(res);
}

export async function getHistory() {
  const res = await fetch(`${API_BASE}/api/checkup/history`, { headers: { ...authHeaders() } });
  return handleJson(res);
}

export async function trainMlModel() {
  const res = await fetch(`${API_BASE}/api/ml/train`, { method: "POST", headers: { ...authHeaders() } });
  return handleJson(res);
}

export async function getMlMetrics() {
  const res = await fetch(`${API_BASE}/api/ml/metrics`, { headers: { ...authHeaders() } });
  return handleJson(res);
}

export async function getAnalytics() {
  const res = await fetch(`${API_BASE}/api/dashboard/analytics`, { headers: { ...authHeaders() } });
  return handleJson(res);
}

export async function askChat(message) {
  const res = await fetch(`${API_BASE}/api/chat/ask`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: JSON.stringify({ message }),
  });
  return handleJson(res);
}

export async function getChatHistory() {
  const res = await fetch(`${API_BASE}/api/chat/history`, { headers: { ...authHeaders() } });
  return handleJson(res);
}

export async function getChatStatus() {
  const res = await fetch(`${API_BASE}/api/chat/status`, { headers: { ...authHeaders() } });
  return handleJson(res);
}
