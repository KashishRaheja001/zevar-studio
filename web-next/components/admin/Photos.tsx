"use client";
import { useCallback, useEffect, useState } from "react";
import { api, mediaUrl } from "@/lib/api";
import { timeAgo } from "@/lib/format";
import type { AdminJob } from "@/lib/types";
import { useToast } from "@/components/Toasts";
import { useGuard } from "./hooks";

export function Photos() {
  const guard = useGuard();
  const toast = useToast();
  const [status, setStatus] = useState("");
  const [rows, setRows] = useState<AdminJob[] | null>(null);

  const load = useCallback(async () => { const r = await guard(() => api.admin.jobs(status)); if (r) setRows(r); }, [guard, status]);
  useEffect(() => { void load(); }, [load]);

  return (
    <section aria-labelledby="jobs-h">
      <h1 id="jobs-h">Photos</h1>
      <div className="inline">
        <label className="field"><span className="sr-only">Status</span>
          <select value={status} onChange={(e) => setStatus(e.target.value)}>
            <option value="">All statuses</option><option>completed</option><option>failed</option><option>processing</option><option>queued</option>
          </select>
        </label>
      </div>
      <div className="scroll">
        <table className="grid">
          <thead><tr><th>Photo</th><th>User</th><th>Request</th><th>Result</th><th><span className="sr-only">Actions</span></th></tr></thead>
          <tbody>
            {rows && rows.length === 0 && <tr><td colSpan={5} className="muted">Nothing here.</td></tr>}
            {rows?.map((j) => {
              let qa: { score?: number } | null = null;
              try { qa = j.qa_json ? JSON.parse(j.qa_json) : null; } catch { /* ignore */ }
              const meta = [j.provider, j.duration_s ? `${Math.round(j.duration_s)} s` : null, qa && qa.score != null ? `match ${qa.score}/10` : null].filter(Boolean).join(" · ");
              return (
                <tr key={j.id}>
                  <td><img src={mediaUrl(j.output_thumb_url || j.input_url)} alt="" loading="lazy" /></td>
                  <td>{j.email}<br /><span className="muted">{timeAgo(j.created_at)}</span></td>
                  <td>{j.jewellery_type} · {j.style}<br /><span className="muted">{j.output_format} · {j.quality}</span></td>
                  <td>
                    <span className={j.status === "failed" ? "tag-bad" : j.status === "completed" ? "tag-ok" : ""}>{j.status}</span>
                    <br /><span className="muted">{meta}</span>
                    {j.error_message ? <><br /><span className="muted">{j.error_message}</span></> : null}
                  </td>
                  <td>
                    {j.status === "completed" && (
                      <button className="btn ghost small" type="button" onClick={async () => {
                        if (await guard(() => api.admin.feature(j.id, !j.featured))) { toast(j.featured ? "Removed from the landing page." : "Featured on the landing page."); void load(); }
                      }}>{j.featured ? "Unfeature" : "Feature"}</button>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}
