"use client";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { inr, plural } from "@/lib/format";
import { useStudio } from "@/lib/studio";
import type { OrderStart, Pack } from "@/lib/types";
import { BusyButton } from "@/components/ui";
import { useToast } from "@/components/Toasts";

type ManualOrder = Extract<OrderStart, { mode: "manual" }>;

interface RazorpayResponse {
  razorpay_order_id: string;
  razorpay_payment_id: string;
  razorpay_signature: string;
}
interface RazorpayCtor {
  new (o: Record<string, unknown>): { open: () => void };
}
declare global {
  interface Window {
    Razorpay?: RazorpayCtor;
  }
}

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

export function BuyCreditsView() {
  return (
    <Suspense>
      <BuyCreditsInner />
    </Suspense>
  );
}

function BuyCreditsInner() {
  const { config, user, setUser } = useStudio();
  const params = useSearchParams();
  const toast = useToast();

  const packs = config.packages.filter((p) => !user.has_purchased || !p.intro);
  const initialKey = params.get("pack");
  const [selectedKey, setSelectedKey] = useState<string>(packs[0]?.key ?? "");
  const [busy, setBusy] = useState(false);
  const [payState, setPayState] = useState<{ kind: "info" | "success" | "error" | "warning"; text: string } | null>(null);
  const [manual, setManual] = useState<ManualOrder | null>(null);

  useEffect(() => {
    if (initialKey && packs.some((p) => p.key === initialKey)) {
      setSelectedKey(initialKey);
    } else if (!packs.some((p) => p.key === selectedKey) && packs[0]) {
      setSelectedKey(packs[0].key);
    }
  }, [initialKey, packs, selectedKey]);

  const selected: Pack | undefined = packs.find((p) => p.key === selectedKey) ?? packs[0];

  async function checkout() {
    if (!selected) return;
    setBusy(true);
    setPayState({ kind: "info", text: "Starting checkout..." });
    try {
      const order = await api.order(selected.key);
      if (order.mode === "manual") {
        setManual(order);
        setPayState({ kind: "info", text: "Follow the UPI instructions to complete your order." });
      } else if (order.mode === "dev") {
        const r = await api.devTopup(selected.key);
        setUser({ ...user, credits: r.credits, has_purchased: true });
        setPayState({
          kind: "success",
          text: `${plural(selected.credits, "credit", "credits")} added (test mode, nothing was charged).`,
        });
        toast(`Added ${plural(selected.credits, "credit", "credits")}.`);
      } else {
        await loadRazorpay();
        const Rz = window.Razorpay!;
        new Rz({
          key: order.key_id,
          amount: order.amount,
          currency: order.currency,
          order_id: order.order_id,
          name: config.brand,
          description: `${selected.name} pack`,
          prefill: { name: user.name, email: user.email },
          theme: { color: "#242321" },
          handler: async (resp: RazorpayResponse) => {
            try {
              const v = await api.verify({ ...resp });
              setUser({ ...user, credits: v.credits, has_purchased: true });
              setPayState({
                kind: "success",
                text: `Payment confirmed. ${plural(selected.credits, "credit", "credits")} added to your studio.`,
              });
              toast(`${plural(selected.credits, "credit", "credits")} added. Thank you.`);
            } catch (ex) {
              setPayState({
                kind: "error",
                text: ex instanceof Error ? ex.message : "Could not confirm the payment.",
              });
            }
          },
        }).open();
      }
    } catch (ex) {
      setPayState({
        kind: "error",
        text: ex instanceof Error ? ex.message : "Could not start the purchase.",
      });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col gap-8">
      <div className="flex items-center justify-between gap-4">
        <Link
          href="/studio/credits"
          className="inline-flex items-center gap-2 font-label text-label-lg text-light-on-surface hover:text-light-secondary"
        >
          <span className="material-symbols-outlined text-title-md" aria-hidden="true">arrow_back</span>
          Back to credits
        </Link>
        <span className="px-3 py-1.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-mono text-mono-sm">
          INR (₹)
        </span>
      </div>

      <div>
        <h1 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface mb-1">
          Get more credits.
        </h1>
        <p className="font-body text-body-md text-light-on-surface-variant">
          Keep your jewellery photography workflow moving.
          {config.payments === "dev" ? " Test mode: packs are added without payment." : ""}
          {config.payments === "off" ? " Purchasing credits is currently disabled." : ""}
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        <div className="lg:col-span-7 flex flex-col gap-4">
          {packs.map((p) => {
            const active = p.key === selected?.key;
            return (
              <button
                key={p.key}
                type="button"
                onClick={() => setSelectedKey(p.key)}
                className={`text-left bg-light-surface-container-lowest rounded-md p-5 flex items-center justify-between gap-4 transition-colors ${
                  active
                    ? "border-2 border-champagne-gold"
                    : "border border-light-outline-variant hover:border-champagne-gold"
                }`}
              >
                <div>
                  <div className="flex items-center gap-2 mb-1">
                    <h2 className="font-title text-title-md text-light-on-surface">{p.name}</h2>
                    {p.badge && (
                      <span className="px-2 py-0.5 rounded bg-light-secondary-container text-light-on-secondary-container font-label text-label-md">
                        {p.badge}
                      </span>
                    )}
                  </div>
                  <p className="font-body text-body-sm text-light-on-surface-variant">
                    {plural(p.credits, "credit", "credits")} · {inr(Math.round(p.amount_inr / p.credits))} per Standard
                    photo
                  </p>
                </div>
                <div className="text-right shrink-0">
                  <span className="font-headline text-headline-md text-light-on-surface tabular-nums block">
                    {inr(p.amount_inr)}
                  </span>
                  {p.list_price_inr ? (
                    <s className="font-mono text-mono-sm text-light-on-surface-variant tabular-nums">
                      {inr(p.list_price_inr)}
                    </s>
                  ) : null}
                </div>
              </button>
            );
          })}
        </div>

        <div className="lg:col-span-5 bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 flex flex-col gap-4">
          <h2 className="font-title text-title-md text-light-on-surface pb-2 border-b border-light-outline-variant">
            Order summary
          </h2>
          {selected && (
            <>
              <div className="flex justify-between text-body-sm">
                <span className="text-light-on-surface-variant">Selected package</span>
                <span className="font-label">{selected.name}</span>
              </div>
              <div className="flex justify-between text-body-sm">
                <span className="text-light-on-surface-variant">Credits included</span>
                <span className="font-mono text-mono-sm tabular-nums">{selected.credits} credits</span>
              </div>
              <div className="flex justify-between text-body-sm">
                <span className="text-light-on-surface-variant">Currency</span>
                <span className="font-mono text-mono-sm">INR (₹)</span>
              </div>
              <div className="pt-3 border-t border-light-outline-variant flex justify-between font-title text-title-sm">
                <span>Payable amount</span>
                <span className="font-mono text-mono-sm tabular-nums">{inr(selected.amount_inr)}</span>
              </div>
            </>
          )}

          {payState && (
            <div
              className={`p-3 rounded border text-body-sm ${
                payState.kind === "success"
                  ? "border-light-success bg-light-success-container text-light-on-success-container"
                  : payState.kind === "error"
                  ? "border-light-error bg-light-error-container text-light-on-error-container"
                  : payState.kind === "warning"
                  ? "border-light-warning bg-light-warning-container text-light-on-warning-container"
                  : "border-light-info bg-light-info-container text-light-on-info-container"
              }`}
            >
              {payState.text}
            </div>
          )}

          <BusyButton
            type="button"
            busy={busy}
            busyLabel="Processing..."
            disabled={!selected || config.payments === "off"}
            onClick={checkout}
            className="w-full py-3 rounded bg-light-primary text-light-on-primary hover:bg-deep-charcoal/90 disabled:opacity-45 font-label text-label-lg"
          >
            Proceed to payment
          </BusyButton>
        </div>
      </div>

      {manual && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="mp-title"
          className="fixed inset-0 z-50 bg-deep-charcoal/70 flex items-center justify-center p-6"
          onClick={(e) => {
            if (e.target === e.currentTarget) setManual(null);
          }}
        >
          <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md max-w-md w-full p-6 flex flex-col gap-4 shadow-lg">
            <div className="flex items-center justify-between">
              <h2 id="mp-title" className="font-headline text-headline-md text-light-on-surface">
                Pay {inr(manual.amount_inr)} by UPI
              </h2>
              <button
                type="button"
                aria-label="Close"
                onClick={() => setManual(null)}
                className="p-1 text-light-on-surface-variant"
              >
                <span className="material-symbols-outlined" aria-hidden="true">close</span>
              </button>
            </div>
            <ol className="list-decimal pl-5 flex flex-col gap-2 font-body text-body-sm text-light-on-surface-variant">
              <li>
                Pay <strong className="text-light-on-surface">{inr(manual.amount_inr)}</strong> to UPI ID{" "}
                <strong className="text-light-on-surface select-all">{manual.upi_id}</strong> ({manual.payee}).
              </li>
              <li>
                In the payment note write your email: <strong className="text-light-on-surface">{user.email}</strong>.
              </li>
              <li>
                {manual.whatsapp
                  ? "Send us the payment screenshot on WhatsApp."
                  : "Send us the payment screenshot."}
              </li>
              <li>We add {plural(manual.credits, "credit", "credits")} to your account, usually within a few hours.</li>
            </ol>
            {manual.note && <p className="font-body text-body-sm text-light-on-surface-variant">{manual.note}</p>}
            <div className="flex flex-col gap-2">
              <a
                href={`upi://pay?pa=${encodeURIComponent(manual.upi_id)}&pn=${encodeURIComponent(manual.payee)}&am=${
                  manual.amount_inr
                }&cu=INR&tn=${encodeURIComponent(`${config.brand} ${manual.reference}`)}`}
                className="w-full text-center py-2.5 px-4 rounded bg-light-primary text-light-on-primary font-label text-label-lg"
              >
                Open my UPI app
              </a>
              {manual.whatsapp && (
                <a
                  target="_blank"
                  rel="noopener noreferrer"
                  href={`https://wa.me/${manual.whatsapp}?text=${encodeURIComponent(
                    `Hi, I paid ${inr(manual.amount_inr)} for ${manual.reference}. Please add my credits.`
                  )}`}
                  className="w-full text-center py-2.5 px-4 rounded border border-light-outline-variant bg-light-surface-container-lowest font-label text-label-lg text-light-on-surface"
                >
                  Send screenshot on WhatsApp
                </a>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
