"use client";
import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { inr, plural, timeAgo } from "@/lib/format";
import { useStudio } from "@/lib/studio";
import type { LedgerRow, MyOrder, OrderStart, Pack } from "@/lib/types";
import { CloseButton, Modal } from "@/components/Modal";
import { BusyButton } from "@/components/ui";
import { useToast } from "@/components/Toasts";

const REASONS: Record<string, string> = {
  generation: "Photo created", refund: "Credit returned", signup_bonus: "Welcome credits", purchase: "Credit pack",
  dev_topup: "Test credits (no payment)", admin_grant: "Added by support", admin_adjust: "Adjusted by support",
};
const ORDER_STATUS: Record<string, string> = {
  awaiting_payment: "Waiting for your payment", paid: "Paid, credits added", rejected: "Not accepted", created: "Started",
};

type ManualOrder = Extract<OrderStart, { mode: "manual" }>;

interface RazorpayResponse { razorpay_order_id: string; razorpay_payment_id: string; razorpay_signature: string }
interface RazorpayCtor { new (o: Record<string, unknown>): { open: () => void } }
declare global { interface Window { Razorpay?: RazorpayCtor } }

function loadRazorpay(): Promise<void> {
  if (window.Razorpay) return Promise.resolve();
  return new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.src = "https://checkout.razorpay.com/v1/checkout.js";
    s.onload = () => resolve();
    s.onerror = () => reject(new Error("The payment window could not load. Check your connection."));
    document.head.append(s);
  });
}

export function CreditsView() {
  const { config, user, setUser } = useStudio();
  const toast = useToast();
  const [ledger, setLedger] = useState<LedgerRow[]>([]);
  const [orders, setOrders] = useState<MyOrder[]>([]);
  const [busyKey, setBusyKey] = useState<string | null>(null);
  const [manual, setManual] = useState<ManualOrder | null>(null);

  const loadLedger = useCallback(async () => {
    try { setLedger(await api.history()); } catch (ex) { toast(ex instanceof Error ? ex.message : "Could not load the history.", "error"); }
  }, [toast]);
  const loadOrders = useCallback(async () => {
    try { setOrders(await api.myOrders()); } catch { /* the list is a nicety; the packs still work */ }
  }, []);
  useEffect(() => { void loadLedger(); void loadOrders(); }, [loadLedger, loadOrders]);

  const packs = config.packages.filter((p) => !user.has_purchased || !p.intro);

  async function buy(pack: Pack) {
    setBusyKey(pack.key);
    try {
      const order = await api.order(pack.key);
      if (order.mode === "manual") {
        setManual(order);
        void loadOrders();
      } else if (order.mode === "dev") {
        const r = await api.devTopup(pack.key);
        setUser({ ...user, credits: r.credits, has_purchased: true });
        toast(`Added ${plural(pack.credits, "credit", "credits")} (test mode, nothing was charged).`);
        void loadLedger();
      } else {
        await loadRazorpay();
        const Rz = window.Razorpay!;
        new Rz({
          key: order.key_id, amount: order.amount, currency: order.currency, order_id: order.order_id,
          name: config.brand, description: `${pack.name} pack`,
          prefill: { name: user.name, email: user.email },
          theme: { color: "#6e1736" },
          handler: async (resp: RazorpayResponse) => {
            try {
              const v = await api.verify({ ...resp });
              setUser({ ...user, credits: v.credits, has_purchased: true });
              toast(`${plural(pack.credits, "credit", "credits")} added. Thank you.`);
              void loadLedger(); void loadOrders();
            } catch (ex) { toast(ex instanceof Error ? ex.message : "Could not confirm the payment.", "error"); }
          },
        }).open();
      }
    } catch (ex) {
      toast(ex instanceof Error ? ex.message : "Could not start the purchase.", "error");
    } finally { setBusyKey(null); }
  }

  return (
    <section aria-labelledby="credits-h">
      <div className="view-head">
        <h1 id="credits-h">Credits</h1>
        <p className="muted">
          You have {plural(user.credits, "credit", "credits")}. One credit makes one Standard photo.
          {config.payments === "dev" ? " Test mode: packs are added without payment." : ""}
          {config.payments === "off" ? " Buying credits is not open yet." : ""}
        </p>
      </div>
      <div className="packs">
        {packs.map((p) => (
          <div className="pack-card" key={p.key}>
            <h3>{p.name}</h3>
            <span className="badge">{p.badge || ""}</span>
            <span className="big">
              {p.list_price_inr ? <s className="was" aria-label={`Original price ${inr(p.list_price_inr)}`}>{inr(p.list_price_inr)}</s> : null}
              {inr(p.amount_inr)}
            </span>
            {p.discount_pct ? <span className="off-tag">Save {p.discount_pct}%</span> : null}
            <span className="each">{plural(p.credits, "credit", "credits")} · {inr(p.amount_inr / p.credits)} each</span>
            <BusyButton className="btn secondary" type="button" busy={busyKey === p.key} busyLabel="One moment" disabled={config.payments === "off"} onClick={() => buy(p)}>Buy credits</BusyButton>
          </div>
        ))}
      </div>

      {orders.length > 0 && (
        <>
          <h2 className="ledger-h">Your orders</h2>
          <table className="ledger">
            <caption className="sr-only">Your orders</caption>
            <thead><tr><th scope="col">When</th><th scope="col">Pack</th><th scope="col">Status</th><th scope="col" className="num">Amount</th></tr></thead>
            <tbody>
              {orders.map((o) => (
                <tr key={o.id}>
                  <td>{timeAgo(o.created_at)}</td>
                  <td>{o.package_key ? (config.packages.find((p) => p.key === o.package_key)?.name ?? o.package_key) : "Credit pack"} · {plural(o.credits, "credit", "credits")}</td>
                  <td>{ORDER_STATUS[o.status] || o.status}</td>
                  <td className="num">{inr(o.amount_inr)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}

      <h2 className="ledger-h">History</h2>
      <table className="ledger">
        <caption className="sr-only">Credit history</caption>
        <thead><tr><th scope="col">When</th><th scope="col">What</th><th scope="col" className="num">Credits</th></tr></thead>
        <tbody>
          {ledger.map((r, i) => (
            <tr key={i}>
              <td>{timeAgo(r.created_at)}</td>
              <td>{REASONS[r.reason] || r.reason}</td>
              <td className={`num${r.delta > 0 ? " plus" : ""}`}>{r.delta > 0 ? `+${r.delta}` : String(r.delta)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <Modal open={manual !== null} onClose={() => setManual(null)} labelledBy="mp-title">
        {manual && <ManualPayBody order={manual} email={user.email} brand={config.brand} onClose={() => setManual(null)} />}
      </Modal>
    </section>
  );
}

/** No payment gateway: show the UPI details. The operator adds the credits when the payment arrives (Admin > Orders). */
function ManualPayBody({ order, email, brand, onClose }: { order: ManualOrder; email: string; brand: string; onClose: () => void }) {
  const note = `${brand} ${order.reference}`;
  const upi = `upi://pay?pa=${encodeURIComponent(order.upi_id)}&pn=${encodeURIComponent(order.payee)}&am=${order.amount_inr}&cu=INR&tn=${encodeURIComponent(note)}`;
  const msg = `Hi, I paid ${inr(order.amount_inr)} for the ${order.reference}. Please add my credits.`;
  return (
    <div className="dialog-body">
      <div className="dialog-head"><h2 id="mp-title">Pay {inr(order.amount_inr)} by UPI</h2><CloseButton onClick={onClose} /></div>
      <ol className="muted" style={{ display: "grid", gap: ".6rem", paddingLeft: "1.2rem" }}>
        <li>Pay <b>{inr(order.amount_inr)}</b> to UPI ID <b style={{ userSelect: "all" }}>{order.upi_id}</b> ({order.payee}).</li>
        <li>In the payment note write your email: <b>{email}</b>.</li>
        <li>{order.whatsapp ? "Send us the payment screenshot on WhatsApp." : "Send us the payment screenshot."}</li>
        <li>We add {plural(order.credits, "credit", "credits")} to your account, usually within a few hours.</li>
      </ol>
      {order.note ? <p className="muted">{order.note}</p> : null}
      <a className="btn" href={upi}>Open my UPI app</a>
      {order.whatsapp ? <a className="btn secondary" target="_blank" rel="noopener noreferrer" href={`https://wa.me/${order.whatsapp}?text=${encodeURIComponent(msg)}`}>Send screenshot on WhatsApp</a> : null}
    </div>
  );
}
