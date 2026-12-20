"use client";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { api } from "@/lib/api";
import { useSite } from "@/lib/site";
import { applyTheme, isTheme } from "@/lib/theme";
import type { AdminSite, SiteValue } from "@/lib/types";
import { useToast } from "@/components/Toasts";
import { useGuard } from "./hooks";

type Kind = "text" | "number" | "bool" | "theme";
type Field = [key: string, label: string, kind: Kind, placeholder?: string];
interface Group { title: string; hint: string; fields: Field[] }

const THEME_NAMES: Record<string, string> = {
  royal: "Royal: wine, gold, ivory", pearl: "Pearl: modern white and sapphire", blush: "Blush: rose gold on cream", emerald: "Emerald: mint white and emerald",
};

const GROUPS: Group[] = [
  { title: "Payments", hint: "Shown to customers when they tap Buy credits. They pay your UPI id, send you the screenshot, and you approve the order in Orders.", fields: [
    ["pay_upi_id", "Your UPI id", "text", "name@bank"], ["pay_payee", "Name shown with the UPI id", "text"],
    ["pay_whatsapp", "WhatsApp number (with country code)", "text", "919876543210"], ["pay_note", "Extra note shown to buyers (optional)", "text", "e.g. We reply within 2 hours, 10am to 8pm"] ] },
  { title: "Look of the website", hint: "Pick the look every visitor sees first.", fields: [
    ["theme_default", "Default look", "theme"], ["theme_picker", "Let visitors switch the look (shows the Look button)", "bool"] ] },
  { title: "Landing page text", hint: "Leave a box empty to keep the built-in text.", fields: [
    ["hero_title", "Main headline", "text", "Shot at the counter. Printed like a catalogue."], ["hero_text", "Text under the headline", "text"],
    ["promo_enabled", "Show the thin top bar", "bool"], ["promo_text", "Top bar text", "text", "Leave empty for automatic text"] ] },
  { title: "Customers and access", hint: "", fields: [
    ["signup_credits", "Free credits for every new account", "number"],
    ["maintenance", "Pause new photos (maintenance mode)", "bool"], ["maintenance_message", "Message shown while paused", "text"] ] },
  { title: "Brand and support", hint: "", fields: [["brand_name", "Brand name", "text"], ["support_email", "Support email (optional)", "text", "help@yourbrand.in"]] },
];

export function Settings() {
  const guard = useGuard();
  const toast = useToast();
  const { reload, theme } = useSite();
  const [site, setSite] = useState<AdminSite | null>(null);
  const [vals, setVals] = useState<Record<string, SiteValue>>({});
  const [off, setOff] = useState<string[]>([]);

  const apply = useCallback((v: AdminSite) => { setSite(v); setVals({ ...v.settings }); setOff([...v.settings.disabled_styles]); }, []);
  const load = useCallback(async () => { const v = await guard(api.admin.site); if (v) apply(v); }, [guard, apply]);
  useEffect(() => { void load(); }, [load]);

  // Leaving the page drops a look that was only being previewed.
  useEffect(() => () => applyTheme(theme), [theme]);

  if (!site) return <p className="muted">Loading…</p>;

  const set = (key: string, v: SiteValue) => setVals((cur) => ({ ...cur, [key]: v }));

  async function save(e: FormEvent) {
    e.preventDefault();
    if (!site) return;
    const values: Record<string, unknown> = { ...vals, disabled_styles: off };
    for (const g of GROUPS) for (const [k, , kind] of g.fields) if (kind === "number") values[k] = Number(vals[k] || 0);
    const r = await guard(() => api.admin.saveSite(values));
    if (r) { toast("Saved. The website is updated."); apply(r); void reload(); }
  }

  const payments = ({ manual: "manual UPI", razorpay: "Razorpay", dev: "test mode (free credits, not for customers)", off: "not set up" } as Record<string, string>)[site.payments] || site.payments;

  return (
    <section aria-labelledby="settings-h">
      <h1 id="settings-h">Settings</h1>
      <p className="muted">Everything here changes the live website at once. No restart needed.</p>
      <form className="prompt-ed" onSubmit={save} noValidate style={{ maxWidth: "none" }}>
        {GROUPS.map((g) => (
          <fieldset className="prompt-ed" key={g.title} style={{ marginBottom: "1.5rem", border: 0, padding: 0 }}>
            <legend style={{ fontWeight: 600, fontSize: "var(--t-l)" }}>{g.title}</legend>
            {g.hint && <p className="muted">{g.hint}</p>}
            {g.fields.map(([key, label, kind, ph]) => {
              const v = vals[key];
              if (kind === "bool") {
                return <label className="check" key={key}><input type="checkbox" checked={!!v} onChange={(e) => set(key, e.target.checked)} /><span>{label}</span></label>;
              }
              if (kind === "theme") {
                return (
                  <label className="field" key={key}><span>{label}</span>
                    <select value={String(v ?? "royal")} onChange={(e) => { set(key, e.target.value); if (isTheme(e.target.value)) applyTheme(e.target.value); }}>
                      {site.themes.map((t) => <option key={t.key} value={t.key}>{THEME_NAMES[t.key] || t.key}</option>)}
                    </select>
                    <small>You see the look straight away. Nothing is saved until you press Save settings.</small>
                  </label>
                );
              }
              return (
                <label className="field" key={key}><span>{label}</span>
                  <input type={kind === "number" ? "number" : "text"} min={kind === "number" ? 0 : undefined} style={kind === "number" ? { width: "7rem" } : undefined}
                    value={String(v ?? "")} placeholder={ph || ""} onChange={(e) => set(key, e.target.value)} />
                </label>
              );
            })}
          </fieldset>
        ))}
        <fieldset className="prompt-ed" style={{ marginBottom: "1.5rem", border: 0, padding: 0 }}>
          <legend style={{ fontWeight: 600, fontSize: "var(--t-l)" }}>Looks customers can choose</legend>
          <p className="muted">Untick a look to hide it from customers. Looks that need the AI renderer stay off until it is connected.</p>
          {site.styles.map((s) => (
            <label className="check" key={s.key}>
              <input type="checkbox" disabled={!s.supported} checked={s.supported && !off.includes(s.key)}
                onChange={(e) => setOff((cur) => (e.target.checked ? cur.filter((k) => k !== s.key) : [...cur, s.key]))} />
              <span>{s.label}{s.supported ? "" : "  (needs the AI renderer)"}</span>
            </label>
          ))}
        </fieldset>
        <p className="muted">Payments right now: {payments}.</p>
        <div className="inline">
          <button className="btn" type="submit">Save settings</button>
          <button className="btn ghost" type="button" onClick={async () => {
            if (!confirm("Put every setting back to the default?")) return;
            const r = await guard(api.admin.resetSite);
            if (r) { toast("Back to the defaults."); apply(r); void reload(); }
          }}>Back to defaults</button>
        </div>
      </form>
    </section>
  );
}
