// Shapes returned by the FastAPI backend (see docs/API.md and /api/docs in dev mode).

export type ThemeKey = "royal" | "pearl" | "blush" | "emerald";

export interface Pack {
  key: string;
  name: string;
  credits: number;
  amount_inr: number;
  list_price_inr: number | null;
  discount_pct: number;
  badge: string | null;
  intro: boolean;
  active: boolean;
}

export interface JewelleryType { key: string; label: string; sub: string; hindi: string }
export interface Style { key: string; label: string; desc: string; available: boolean }
export interface Format { key: string; label: string; ratio: string; w: number; h: number }
export interface QualityTier { label: string; credits: number; blurb: string; [extra: string]: unknown }

export type PaymentsMode = "manual" | "razorpay" | "dev" | "off";

export interface ManualPay { upi_id: string; payee: string; whatsapp: string | null; note: string | null }

export interface SiteConfig {
  brand: string;
  env: string;
  signup_credits: number;
  razorpay_key_id: string | null;
  payments: PaymentsMode;
  manual_pay: ManualPay | null;
  provider: string;
  hero_title: string | null;
  hero_text: string | null;
  promo_text: string | null;
  promo_enabled: boolean;
  theme: ThemeKey;
  theme_picker: boolean;
  support_email: string | null;
  maintenance: { on: boolean; message: string } | null;
  jewellery_types: JewelleryType[];
  styles: Style[];
  /** Looks that offer "Exact piece". Empty when AI is off or the cut-out is not installed. */
  exact_piece_styles: string[];
  /** Outside AI services that receive photos with the current settings. */
  ai_services: string[];
  formats: Format[];
  quality: Record<string, QualityTier>;
  packages: Pack[];
}

export interface User {
  id: string;
  email: string;
  name: string;
  credits: number;
  is_admin: boolean;
  has_purchased: boolean;
}

export interface AuthResponse { token: string; user: User }

export type JobStatus = "queued" | "processing" | "completed" | "failed";

export interface Job {
  id: string;
  status: JobStatus;
  jewellery_type: string;
  style: string;
  output_format: string;
  quality: string;
  exact_piece: boolean;
  /** The exact cut-out replaced an AI picture that did not match closely enough. */
  exact_fallback: boolean;
  extra_upload_ids?: string[];
  input_url: string;
  output_full_url: string | null;
  output_thumb_url: string | null;
  credits_used: number;
  refunded: boolean;
  error_message: string | null;
  created_at: string;
  completed_at: string | null;
  duration_s: number | null;
}

export interface UploadResult {
  upload_id: string; url: string; width: number; height: number; warnings: string[];
  quality_score?: number; subject_coverage?: number | null;
}
export interface LedgerRow { delta: number; reason: string; ref: string | null; created_at: string }

export interface MyOrder {
  id: string; package_key: string | null; credits: number; amount_inr: number;
  status: string; kind: string | null; created_at: string; paid_at: string | null;
}

export type OrderStart =
  | { mode: "manual"; order_id: string; package: string; credits: number; amount_inr: number; upi_id: string; payee: string; whatsapp: string | null; note: string | null; reference: string }
  | { mode: "dev" }
  | { mode: "razorpay"; key_id: string; order_id: string; amount: number; currency: string };

export interface ShowcaseItem { input_url: string; display_url: string; thumb_url: string; piece: string }

/* ---- admin ---- */
export interface AdminStats {
  users_total: number; signups_7d: number; jobs_total: number; jobs_7d: number; failed_7d: number; active_now: number;
  revenue_inr: number; avg_duration_s: number; providers: { provider: string; n: number }[];
}
export interface ProviderInfo {
  chain: string[]; models: { gemini_image: string; fal: string; gemini_qa: string };
  configured: { gemini: boolean; fal: boolean }; qa_active: boolean; warning?: string | null;
  health: Record<string, { ok: number; failed: number; last_error?: string | null }>;
}
export interface AdminUser {
  id: string; email: string; name: string; credits: number; is_admin: boolean; suspended: boolean;
  has_purchased: boolean; created_at: string; jobs: number;
}
export interface AdminOrder {
  id: string; user_id: string; email: string | null; package_key: string | null; credits: number; amount_inr: number;
  status: string; kind: string | null; payment_id: string | null; created_at: string; paid_at: string | null;
}
export interface AdminJob {
  id: string; email: string; status: string; jewellery_type: string; style: string; output_format: string; quality: string;
  provider: string | null; duration_s: number | null; error_message: string | null; created_at: string; featured: number | boolean;
  input_url: string; output_thumb_url: string | null; qa_json: string | null;
}
export interface AdminPrompt { jewellery_type: string; style: string; scene_text: string; overridden: boolean; version: number }
export interface Ticket { id: string; email: string; message: string; status: string; resolution: string | null; created_at: string }

export type SiteValue = string | number | boolean | string[];
export interface SiteSettings { [key: string]: SiteValue; disabled_styles: string[] }
export interface AdminSite {
  settings: SiteSettings;
  defaults: SiteSettings;
  packs: Pack[];
  themes: { key: ThemeKey }[];
  styles: { key: string; label: string; supported: boolean }[];
  payments: PaymentsMode;
}
export interface ResetLink { reset_link: string; emailed: boolean }
