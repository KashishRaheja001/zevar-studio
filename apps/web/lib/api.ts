// Typed client for the FastAPI backend. Errors are always `ApiError` whose message comes from `{detail: string}`.
import type {
  AdminJob, AdminOrder, AdminPrompt, AdminSite, AdminStats, AdminUser, AuthResponse, Job, LedgerRow, MyOrder,
  OrderStart, ProviderInfo, ResetLink, ShowcaseItem, SiteConfig, Ticket, UploadResult, User, Pack,
} from "./types";

/** Base URL of the API. Empty = same origin. Set NEXT_PUBLIC_API_URL for a separate API origin (e.g. a tunnel hostname). */
export const API_URL = (process.env.NEXT_PUBLIC_API_URL || "").replace(/\/+$/, "");

/** Media paths from the API ("/media/...") are relative to the API origin, not to this site. */
export function mediaUrl(path: string | null | undefined): string {
  if (!path) return "";
  return /^(https?:|blob:|data:)/.test(path) ? path : `${API_URL}${path}`;
}

const TOKEN_KEY = "zs_token";

export const auth = {
  get token(): string | null {
    try { return localStorage.getItem(TOKEN_KEY); } catch { return null; }
  },
  set(token: string) {
    try { localStorage.setItem(TOKEN_KEY, token); } catch { /* storage blocked */ }
  },
  clear() {
    try { localStorage.removeItem(TOKEN_KEY); } catch { /* ignore */ }
  },
};

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

interface RequestOptions { method?: string; body?: unknown; form?: FormData; signal?: AbortSignal }

async function request<T>(path: string, { method = "GET", body, form, signal }: RequestOptions = {}): Promise<T> {
  const headers: Record<string, string> = {};
  const token = auth.token;
  if (token) headers.Authorization = `Bearer ${token}`;
  let payload: BodyInit | undefined;
  if (form) payload = form;
  else if (body !== undefined) { headers["Content-Type"] = "application/json"; payload = JSON.stringify(body); }

  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, { method, headers, body: payload, signal });
  } catch (e) {
    if (e instanceof DOMException && e.name === "AbortError") throw e;
    throw new ApiError(0, "Can't reach the server. Check your connection and try again.");
  }
  if (res.status === 204) return null as T;
  const isJson = (res.headers.get("content-type") || "").includes("json");
  const data: unknown = isJson ? await res.json().catch(() => null) : null;
  if (!res.ok) {
    const detail = (data as { detail?: unknown } | null)?.detail;
    let message = `Request failed (${res.status})`;
    if (typeof detail === "string") message = detail;
    else if (Array.isArray(detail)) message = detail.map((m: { msg?: string }) => m.msg || "").filter(Boolean).join(". ") || message;
    if (res.status === 401 && token) auth.clear();
    throw new ApiError(res.status, message);
  }
  return data as T;
}

const qs = (params: Record<string, string | number | undefined>) =>
  Object.entries(params).map(([k, v]) => `${k}=${encodeURIComponent(String(v ?? ""))}`).join("&");

export const api = {
  config: () => request<SiteConfig>("/api/config"),
  showcase: () => request<{ jewellers: number; images: ShowcaseItem[] }>("/api/public/showcase"),
  signup: (b: { email: string; password: string; name: string }) => request<AuthResponse>("/api/auth/signup", { method: "POST", body: b }),
  login: (b: { email: string; password: string }) => request<AuthResponse>("/api/auth/login", { method: "POST", body: b }),
  forgot: (b: { email: string }) => request<{ ok: boolean; message: string }>("/api/auth/forgot", { method: "POST", body: b }),
  reset: (b: { token: string; password: string }) => request<AuthResponse>("/api/auth/reset", { method: "POST", body: b }),

  me: () => request<User>("/api/users/me"),
  updateMe: (b: { name?: string; email?: string; current_password?: string }) => request<User>("/api/users/me", { method: "PATCH", body: b }),
  changePassword: (b: { current_password: string; new_password: string }) => request<AuthResponse>("/api/users/me/password", { method: "POST", body: b }),
  deleteMe: (password: string) => request<{ ok: boolean }>("/api/users/me", { method: "DELETE", body: { password } }),

  upload: (file: File, signal?: AbortSignal) => { const f = new FormData(); f.append("file", file); return request<UploadResult>("/api/uploads", { method: "POST", form: f, signal }); },
  createJob: (b: { upload_id: string; extra_upload_ids?: string[]; jewellery_type: string; style: string; output_format: string; quality: string; exact_piece?: boolean; notes: string | null }) =>
    request<Job>("/api/jobs", { method: "POST", body: b }),
  jobs: (limit = 24, offset = 0) => request<{ jobs: Job[]; total: number }>(`/api/jobs?${qs({ limit, offset })}`),
  job: (id: string) => request<Job>(`/api/jobs/${id}`),
  jobStatus: (ids: string[]) => request<{ jobs: Job[] }>(`/api/jobs/status?ids=${encodeURIComponent(ids.join(","))}`),
  report: (id: string, message: string) => request<{ ok: boolean }>(`/api/jobs/${id}/report`, { method: "POST", body: { message } }),
  deleteJob: (id: string) => request<{ ok: boolean }>(`/api/jobs/${id}`, { method: "DELETE" }),

  order: (pkg: string) => request<OrderStart>("/api/credits/orders", { method: "POST", body: { package: pkg } }),
  myOrders: () => request<MyOrder[]>("/api/credits/orders"),
  verify: (b: Record<string, string>) => request<{ credits: number }>("/api/credits/verify", { method: "POST", body: b }),
  devTopup: (pkg: string) => request<{ credits: number }>("/api/credits/dev-topup", { method: "POST", body: { package: pkg } }),
  history: () => request<LedgerRow[]>("/api/credits/history"),

  admin: {
    stats: () => request<AdminStats>("/api/admin/stats"),
    provider: () => request<ProviderInfo>("/api/admin/provider"),
    providerTest: () => request<{ provider: string; seconds: number; url: string; qa: { skipped?: boolean; score?: number; issues: string[] } }>("/api/admin/provider/test", { method: "POST" }),
    users: (q = "") => request<AdminUser[]>(`/api/admin/users?${qs({ q })}`),
    createUser: (b: { email: string; name: string; credits: number }) => request<{ id: string; email: string; reset_link: string; emailed: boolean }>("/api/admin/users", { method: "POST", body: b }),
    updateUser: (id: string, b: { name?: string; email?: string; is_admin?: boolean }) => request<unknown>(`/api/admin/users/${id}`, { method: "PATCH", body: b }),
    deleteUser: (id: string) => request<{ ok: boolean }>(`/api/admin/users/${id}`, { method: "DELETE" }),
    grant: (user_id: string, amount: number, note: string) => request<{ credits: number }>("/api/admin/users/credits", { method: "POST", body: { user_id, amount, note } }),
    suspend: (user_id: string, suspended: boolean) => request<{ ok: boolean }>("/api/admin/users/suspend", { method: "POST", body: { user_id, suspended } }),
    resetLink: (id: string) => request<ResetLink>(`/api/admin/users/${id}/reset-link`, { method: "POST" }),
    orders: (status = "") => request<AdminOrder[]>(`/api/admin/orders?${qs({ status })}`),
    approveOrder: (id: string) => request<{ ok: boolean }>(`/api/admin/orders/${id}/approve`, { method: "POST" }),
    rejectOrder: (id: string) => request<{ ok: boolean }>(`/api/admin/orders/${id}/reject`, { method: "POST" }),
    jobs: (status = "") => request<AdminJob[]>(`/api/admin/jobs?${qs({ status })}`),
    feature: (id: string, featured: boolean) => request<{ ok: boolean }>(`/api/admin/jobs/${id}/feature`, { method: "POST", body: { featured } }),
    deleteJob: (id: string) => request<{ ok: boolean }>(`/api/admin/jobs/${id}`, { method: "DELETE" }),
    prompts: () => request<AdminPrompt[]>("/api/admin/prompts"),
    savePrompt: (b: { jewellery_type: string; style: string; scene_text: string; note: string }) => request<{ version: number }>("/api/admin/prompts", { method: "PUT", body: b }),
    resetPrompt: (t: string, s: string) => request<unknown>(`/api/admin/prompts?${qs({ jewellery_type: t, style: s })}`, { method: "DELETE" }),
    previewPrompt: (t: string, s: string, f: string) => request<{ prompt: string }>(`/api/admin/prompts/preview?${qs({ jewellery_type: t, style: s, output_format: f })}`),
    tickets: () => request<Ticket[]>("/api/admin/tickets"),
    resolveTicket: (id: string, refund: boolean, resolution: string) => request<unknown>(`/api/admin/tickets/${id}/resolve`, { method: "POST", body: { refund, resolution } }),
    site: () => request<AdminSite>("/api/admin/site"),
    saveSite: (values: Record<string, unknown>) => request<AdminSite>("/api/admin/site", { method: "PUT", body: { values } }),
    resetSite: () => request<AdminSite>("/api/admin/site/reset", { method: "POST" }),
    savePacks: (packs: Partial<Pack>[]) => request<AdminSite>("/api/admin/packs", { method: "PUT", body: { packs } }),
    resetPacks: () => request<AdminSite>("/api/admin/packs/reset", { method: "POST" }),
  },
};

/** Authenticated download: fetched as a blob so the bearer token is sent, then saved. */
export async function downloadJob(id: string, kind: "original" | "full" = "original", baseName = "photo"): Promise<void> {
  const res = await fetch(`${API_URL}/api/jobs/${id}/download?kind=${kind}`, { headers: { Authorization: `Bearer ${auth.token ?? ""}` } });
  if (!res.ok) throw new ApiError(res.status, "The download failed. Try again.");
  // Content-Disposition is not readable across origins (the API does not expose it), so name the file ourselves.
  const cd = res.headers.get("content-disposition") || "";
  const match = /filename\*?=(?:UTF-8'')?"?([^";]+)"?/i.exec(cd);
  const blob = await res.blob();
  const ext = blob.type === "image/png" ? "png" : blob.type === "image/webp" ? "webp" : "jpg";
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = match ? decodeURIComponent(match[1]) : `${baseName}.${ext}`;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 4000);
}
