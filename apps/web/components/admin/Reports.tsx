"use client";
import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { timeAgo } from "@/lib/format";
import type { Ticket } from "@/lib/types";
import { useGuard } from "./hooks";

export function Reports() {
  const guard = useGuard();
  const [rows, setRows] = useState<Ticket[] | null>(null);
  const load = useCallback(async () => { const r = await guard(api.admin.tickets); if (r) setRows(r); }, [guard]);
  useEffect(() => { void load(); }, [load]);

  return (
    <section aria-labelledby="tickets-h">
      <h1 id="tickets-h">Reported photos</h1>
      {rows && rows.length === 0 && <p className="muted">No reports yet.</p>}
      {rows?.map((t) => (
        <div className="ticket" key={t.id}>
          <p><b>{t.email}</b> · {timeAgo(t.created_at)} · <span className={t.status === "open" ? "tag-bad" : "tag-ok"}>{t.status}</span></p>
          <p>{t.message}</p>
          {t.status === "open" ? (
            <div className="acts" style={{ display: "flex", gap: ".5rem", flexWrap: "wrap" }}>
              <button className="btn small" type="button" onClick={async () => { if (await guard(() => api.admin.resolveTicket(t.id, true, "Credit returned"))) void load(); }}>Return credit</button>
              <button className="btn secondary small" type="button" onClick={async () => { if (await guard(() => api.admin.resolveTicket(t.id, false, "Reviewed, no refund"))) void load(); }}>Close without refund</button>
            </div>
          ) : <p className="muted">{t.resolution || ""}</p>}
        </div>
      ))}
    </section>
  );
}
