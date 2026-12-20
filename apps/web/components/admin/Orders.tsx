"use client";
import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { inr, timeAgo } from "@/lib/format";
import type { AdminOrder } from "@/lib/types";
import { CloseButton, Modal } from "@/components/Modal";
import { BusyButton } from "@/components/ui";
import { useToast } from "@/components/Toasts";
import { useGuard } from "./hooks";

const CLS: Record<string, string> = { awaiting_payment: "tag-bad", paid: "tag-ok" };

/** Manual UPI orders: the customer paid your UPI id; press Approve once you have seen the money arrive. */
export function Orders() {
  const guard = useGuard();
  const toast = useToast();
  const [status, setStatus] = useState("awaiting_payment");
  const [rows, setRows] = useState<AdminOrder[] | null>(null);
  const [confirm, setConfirm] = useState<AdminOrder | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => { const r = await guard(() => api.admin.orders(status)); if (r) setRows(r); }, [guard, status]);
  useEffect(() => { void load(); }, [load]);

  async function approve() {
    if (!confirm) return;
    setBusy(true);
    const r = await guard(() => api.admin.approveOrder(confirm.id));
    setBusy(false);
    if (r) { toast("Credits added."); setConfirm(null); void load(); }
  }

  return (
    <section aria-labelledby="orders-h">
      <h1 id="orders-h">Orders</h1>
      <p className="muted">When a customer taps Buy credits, a request appears here as &quot;awaiting payment&quot;. After you see the UPI money arrive, press Approve and the credits are added for you.</p>
      <div className="inline" style={{ marginTop: "1rem" }}>
        <label className="field"><span className="sr-only">Status</span>
          <select value={status} onChange={(e) => setStatus(e.target.value)}>
            <option value="awaiting_payment">Awaiting payment</option><option value="paid">Paid</option><option value="rejected">Rejected</option><option value="">All</option>
          </select>
        </label>
      </div>
      <div className="scroll">
        <table className="grid">
          <thead><tr><th>Customer</th><th>Pack</th><th>Credits</th><th>Amount</th><th>Status</th><th>When</th><th><span className="sr-only">Actions</span></th></tr></thead>
          <tbody>
            {rows && rows.length === 0 && <tr><td colSpan={7} className="muted">Nothing here.</td></tr>}
            {rows?.map((o) => (
              <tr key={o.id}>
                <td>{o.email || "(deleted)"}</td><td>{o.package_key || "–"}</td><td>{o.credits}</td><td>{inr(o.amount_inr)}</td>
                <td><span className={CLS[o.status] || ""}>{o.status.replace("_", " ")}</span>{o.payment_id ? <><br /><span className="muted">{o.payment_id}</span></> : null}</td>
                <td>{timeAgo(o.created_at)}</td>
                <td>
                  {o.status === "awaiting_payment" && (
                    <div className="acts">
                      <button className="btn small" type="button" onClick={() => setConfirm(o)}>Approve</button>
                      <button className="btn ghost small" type="button" onClick={async () => { if (await guard(() => api.admin.rejectOrder(o.id))) { toast("Order rejected."); void load(); } }}>Reject</button>
                    </div>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <Modal open={confirm !== null} onClose={() => setConfirm(null)} labelledBy="approve-title">
        {confirm && (
          <div className="dialog-body">
            <div className="dialog-head"><h2 id="approve-title">Approve this order?</h2><CloseButton onClick={() => setConfirm(null)} /></div>
            <p>Add <b>{confirm.credits} credits</b> to <b>{confirm.email}</b> for {inr(confirm.amount_inr)}? Only do this after the money has arrived.</p>
            <BusyButton className="btn" type="button" busy={busy} busyLabel="Adding" onClick={approve}>Yes, add the credits</BusyButton>
            <button className="btn ghost" type="button" onClick={() => setConfirm(null)}>Not yet</button>
          </div>
        )}
      </Modal>
    </section>
  );
}
