"use client";
import { useCallback, useEffect, useState } from "react";
import { api, mediaUrl } from "@/lib/api";
import { inr } from "@/lib/format";
import type { AdminStats, ProviderInfo } from "@/lib/types";
import { useGuard } from "./hooks";

export function Overview() {
  const guard = useGuard();
  const [stats, setStats] = useState<AdminStats | null>(null);
  const [provider, setProvider] = useState<ProviderInfo | null>(null);
  const [testing, setTesting] = useState(false);
  const [result, setResult] = useState<{ ok: boolean; text: string; url?: string } | null>(null);

  const loadProvider = useCallback(async () => { const p = await guard(api.admin.provider); if (p) setProvider(p); }, [guard]);
  useEffect(() => {
    void (async () => { const s = await guard(api.admin.stats); if (s) setStats(s); })();
    void loadProvider();
  }, [guard, loadProvider]);

  async function runTest() {
    setTesting(true);
    setResult({ ok: true, text: "Rendering, this can take up to a minute…" });
    try {
      const r = await api.admin.providerTest();
      const qa = r.qa.skipped ? "match check skipped" : `match ${r.qa.score}/10${r.qa.issues.length ? ` (${r.qa.issues.join("; ")})` : ""}`;
      setResult({ ok: true, text: `Worked: ${r.provider} in ${r.seconds} s, ${qa}.`, url: mediaUrl(r.url) });
    } catch (ex) {
      setResult({ ok: false, text: ex instanceof Error ? ex.message : "The test failed." });
    }
    setTesting(false);
    void loadProvider();
  }

  const items: [string, string | number][] = stats ? [
    ["Users", stats.users_total], ["New this week", stats.signups_7d], ["Photos made", stats.jobs_total], ["Photos this week", stats.jobs_7d],
    ["Failed this week", stats.failed_7d], ["Working now", stats.active_now], ["Revenue", inr(stats.revenue_inr)], ["Average time", `${Math.round(stats.avg_duration_s)} s`],
  ] : [];

  const rows: [string, string][] = provider ? [
    ["Active chain", provider.chain.join(" → ")],
    ["Gemini image model", `${provider.models.gemini_image}${provider.configured.gemini ? "" : " (no key)"}`],
    ["fal model", `${provider.models.fal}${provider.configured.fal ? "" : " (no key)"}`],
    ["Match check", provider.qa_active ? `On (${provider.models.gemini_qa})` : "Off"],
    ...Object.entries(provider.health).map(([name, h]): [string, string] => [`${name} so far`, `${h.ok} ok, ${h.failed} failed${h.last_error ? `. Last error: ${h.last_error}` : ""}`]),
  ] : [];

  return (
    <section aria-labelledby="ov-h">
      <h1 id="ov-h">Overview</h1>
      <div className="stats">
        {items.map(([k, v]) => <div className="stat" key={k}><b>{String(v)}</b><span>{k}</span></div>)}
      </div>
      <h2 className="sub">Photos by provider</h2>
      <p className="muted">{stats ? (stats.providers.map((p) => `${p.provider}: ${p.n}`).join("  ·  ") || "No photos yet.") : ""}</p>
      <h2 className="sub">Image model</h2>
      {provider && (
        <>
          {provider.warning ? <p className="tag-bad" role="status">{provider.warning}</p> : <p className="tag-ok">Real image model is active.</p>}
          <div className="stats">
            {rows.map(([k, v]) => <div className="stat" key={k}><b style={{ fontSize: "var(--t-l)" }}>{v}</b><span>{k}</span></div>)}
          </div>
        </>
      )}
      <div className="inline" style={{ marginTop: "1rem" }}>
        <button className="btn secondary" type="button" disabled={testing} onClick={runTest}>Run a test render</button>
        <span className="muted">Sends one small placeholder image through the live model. It costs one provider call.</span>
      </div>
      <div aria-live="polite">
        {result && <p className={result.ok ? (result.url ? "tag-ok" : "muted") : "tag-bad"} role={result.ok ? undefined : "alert"}>{result.text}</p>}
        {result?.url && <img src={result.url} alt="Test render" style={{ maxWidth: "18rem", borderRadius: 6, marginTop: ".6rem" }} />}
      </div>
    </section>
  );
}
