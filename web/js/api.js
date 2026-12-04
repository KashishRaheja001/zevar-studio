// Thin fetch wrapper around the JSON API. The token lives in localStorage.
const TOKEN_KEY = "zs_token";

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

export const auth = {
  get token() { try { return localStorage.getItem(TOKEN_KEY); } catch { return null; } },
  set(token) { try { localStorage.setItem(TOKEN_KEY, token); } catch { /* storage blocked */ } },
  clear() { try { localStorage.removeItem(TOKEN_KEY); } catch { /* ignore */ } },
};

async function request(path, { method = "GET", body, form, signal } = {}) {
  const headers = {};
  if (auth.token) headers.Authorization = `Bearer ${auth.token}`;
  let payload;
  if (form) payload = form;
  else if (body !== undefined) { headers["Content-Type"] = "application/json"; payload = JSON.stringify(body); }

  let res;
  try {
    res = await fetch(path, { method, headers, body: payload, signal });
  } catch {
    throw new ApiError(0, "Can't reach the server. Check your connection and try again.");
  }
  if (res.status === 204) return null;
  const isJson = (res.headers.get("content-type") || "").includes("json");
  const data = isJson ? await res.json() : null;
  if (!res.ok) {
    let message = (data && data.detail) || `Request failed (${res.status})`;
    if (Array.isArray(message)) message = message.map((m) => m.msg).join(". ");
    if (res.status === 401 && auth.token) auth.clear();
    throw new ApiError(res.status, message);
  }
  return data;
}

export const api = {
  config: () => request("/api/config"),
  showcase: () => request("/api/public/showcase"),
  signup: (b) => request("/api/auth/signup", { method: "POST", body: b }),
  login: (b) => request("/api/auth/login", { method: "POST", body: b }),
  me: () => request("/api/users/me"),
  forgot: (b) => request("/api/auth/forgot", { method: "POST", body: b }),
  reset: (b) => request("/api/auth/reset", { method: "POST", body: b }),
  updateMe: (b) => request("/api/users/me", { method: "PATCH", body: b }),
  changePassword: (b) => request("/api/users/me/password", { method: "POST", body: b }),
  deleteMe: (password) => request("/api/users/me", { method: "DELETE", body: { password } }),
  deleteJob: (id) => request(`/api/jobs/${id}`, { method: "DELETE" }),
  myOrders: () => request("/api/credits/orders"),
  upload: (file, signal) => { const f = new FormData(); f.append("file", file); return request("/api/uploads", { method: "POST", form: f, signal }); },
  createJob: (b) => request("/api/jobs", { method: "POST", body: b }),
  jobs: (limit = 24, offset = 0) => request(`/api/jobs?limit=${limit}&offset=${offset}`),
  jobStatus: (ids) => request(`/api/jobs/status?ids=${encodeURIComponent(ids.join(","))}`),
  report: (id, message) => request(`/api/jobs/${id}/report`, { method: "POST", body: { message } }),
  order: (pkg) => request("/api/credits/orders", { method: "POST", body: { package: pkg } }),
  verify: (b) => request("/api/credits/verify", { method: "POST", body: b }),
  devTopup: (pkg) => request("/api/credits/dev-topup", { method: "POST", body: { package: pkg } }),
  history: () => request("/api/credits/history"),
  // admin
  admin: {
    stats: () => request("/api/admin/stats"),
    provider: () => request("/api/admin/provider"),
    providerTest: () => request("/api/admin/provider/test", { method: "POST" }),
    users: (q = "") => request(`/api/admin/users?q=${encodeURIComponent(q)}`),
    grant: (user_id, amount, note) => request("/api/admin/users/credits", { method: "POST", body: { user_id, amount, note } }),
    suspend: (user_id, suspended) => request("/api/admin/users/suspend", { method: "POST", body: { user_id, suspended } }),
    jobs: (status = "") => request(`/api/admin/jobs?status=${status}`),
    feature: (id, featured) => request(`/api/admin/jobs/${id}/feature`, { method: "POST", body: { featured } }),
    prompts: () => request("/api/admin/prompts"),
    savePrompt: (b) => request("/api/admin/prompts", { method: "PUT", body: b }),
    resetPrompt: (t, s) => request(`/api/admin/prompts?jewellery_type=${t}&style=${s}`, { method: "DELETE" }),
    previewPrompt: (t, s, f) => request(`/api/admin/prompts/preview?jewellery_type=${t}&style=${s}&output_format=${f}`),
    site: () => request("/api/admin/site"),
    saveSite: (values) => request("/api/admin/site", { method: "PUT", body: { values } }),
    resetSite: () => request("/api/admin/site/reset", { method: "POST" }),
    savePacks: (packs) => request("/api/admin/packs", { method: "PUT", body: { packs } }),
    resetPacks: () => request("/api/admin/packs/reset", { method: "POST" }),
    orders: (status = "") => request(`/api/admin/orders?status=${status}`),
    approveOrder: (id) => request(`/api/admin/orders/${id}/approve`, { method: "POST" }),
    rejectOrder: (id) => request(`/api/admin/orders/${id}/reject`, { method: "POST" }),
    createUser: (b) => request("/api/admin/users", { method: "POST", body: b }),
    updateUser: (id, b) => request(`/api/admin/users/${id}`, { method: "PATCH", body: b }),
    deleteUser: (id) => request(`/api/admin/users/${id}`, { method: "DELETE" }),
    resetLink: (id) => request(`/api/admin/users/${id}/reset-link`, { method: "POST" }),
    deleteJob: (id) => request(`/api/admin/jobs/${id}`, { method: "DELETE" }),
    tickets: () => request("/api/admin/tickets"),
    resolveTicket: (id, refund, resolution) => request(`/api/admin/tickets/${id}/resolve`, { method: "POST", body: { refund, resolution } }),
  },
};

// Authenticated download: fetch as blob so the bearer token is sent, then save.
export async function downloadJob(id, kind = "original", fallbackName = "photo.jpg") {
  const res = await fetch(`/api/jobs/${id}/download?kind=${kind}`, { headers: { Authorization: `Bearer ${auth.token}` } });
  if (!res.ok) throw new ApiError(res.status, "The download failed. Try again.");
  const cd = res.headers.get("content-disposition") || "";
  const match = /filename\*?=(?:UTF-8'')?"?([^";]+)"?/i.exec(cd);
  const blob = await res.blob();
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = match ? decodeURIComponent(match[1]) : fallbackName;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 4000);
}
