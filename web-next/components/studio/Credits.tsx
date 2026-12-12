"use client";
import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import { api } from "@/lib/api";
import { inr, plural, timeAgo } from "@/lib/format";
import { useStudio } from "@/lib/studio";
import type { LedgerRow, MyOrder } from "@/lib/types";
import { useToast } from "@/components/Toasts";

const REASONS: Record<string, string> = {
  generation: "Photo created",
  refund: "Credit returned",
  signup_bonus: "Welcome credits",
  purchase: "Credit pack",
  dev_topup: "Test credits (no payment)",
  admin_grant: "Added by support",
  admin_adjust: "Adjusted by support",
};

const ORDER_STATUS: Record<string, string> = {
  awaiting_payment: "Waiting for payment",
  paid: "Paid, credits added",
  rejected: "Not accepted",
  created: "Started",
};

export function CreditsView() {
  const { config, user } = useStudio();
  const toast = useToast();
  const [ledger, setLedger] = useState<LedgerRow[]>([]);
  const [orders, setOrders] = useState<MyOrder[]>([]);
  const [txFilter, setTxFilter] = useState<"all" | "purchases" | "usage">("all");

  const loadLedger = useCallback(async () => {
    try {
      setLedger(await api.history());
    } catch (ex) {
      toast(ex instanceof Error ? ex.message : "Could not load the history.", "error");
    }
  }, [toast]);

  const loadOrders = useCallback(async () => {
    try {
      setOrders(await api.myOrders());
    } catch {
      /* optional list */
    }
  }, []);

  useEffect(() => {
    void loadLedger();
    void loadOrders();
  }, [loadLedger, loadOrders]);

  const creditsUsed = useMemo(
    () => ledger.filter((r) => r.delta < 0).reduce((sum, r) => sum + Math.abs(r.delta), 0),
    [ledger]
  );

  const visibleLedger = useMemo(() => {
    if (txFilter === "purchases") return ledger.filter((r) => r.delta > 0);
    if (txFilter === "usage") return ledger.filter((r) => r.delta < 0);
    return ledger;
  }, [ledger, txFilter]);

  return (
    <section aria-labelledby="credits-h" className="flex flex-col gap-8">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 id="credits-h" className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface">
            Your credits
          </h1>
          <p className="font-body text-body-sm text-light-on-surface-variant">
            Standard photograph = 1 credit · Premium photograph = 2 credits
          </p>
        </div>
        <Link
          href="/studio/credits/buy"
          className="px-5 py-2.5 rounded bg-light-primary text-light-on-primary hover:bg-deep-charcoal/90 font-label text-label-lg w-fit"
        >
          Purchase credits
        </Link>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6">
          <span className="font-label text-label-md text-light-on-surface-variant block mb-1">
            Current available credits
          </span>
          <span className="font-headline text-display-md-mobile text-light-on-surface tabular-nums">
            {user.credits}
          </span>
        </div>
        <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6">
          <span className="font-label text-label-md text-light-on-surface-variant block mb-1">
            Credits consumed
          </span>
          <span className="font-headline text-display-md-mobile text-light-on-surface tabular-nums">
            {creditsUsed}
          </span>
        </div>
      </div>

      {orders.length > 0 && (
        <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md overflow-hidden">
          <div className="p-5 border-b border-light-outline-variant">
            <h2 className="font-title text-title-md text-light-on-surface">Your orders</h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-light-outline-variant bg-light-surface-container-low font-label text-label-md text-light-on-surface-variant">
                  <th className="py-3 px-5">Date</th>
                  <th className="py-3 px-5">Package</th>
                  <th className="py-3 px-5">Status</th>
                  <th className="py-3 px-5 text-right">Amount</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-light-outline-variant font-body text-body-sm">
                {orders.map((o) => (
                  <tr key={o.id}>
                    <td className="py-3 px-5 text-light-on-surface-variant">{timeAgo(o.created_at)}</td>
                    <td className="py-3 px-5">
                      {o.package_key
                        ? config.packages.find((p) => p.key === o.package_key)?.name ?? o.package_key
                        : "Credit pack"}{" "}
                      · {plural(o.credits, "credit", "credits")}
                    </td>
                    <td className="py-3 px-5">{ORDER_STATUS[o.status] || o.status}</td>
                    <td className="py-3 px-5 text-right font-mono text-mono-sm tabular-nums">{inr(o.amount_inr)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md overflow-hidden">
        <div className="p-5 border-b border-light-outline-variant flex flex-wrap items-center justify-between gap-3">
          <h2 className="font-title text-title-md text-light-on-surface">Recent credit activity</h2>
          <div className="flex flex-wrap gap-2">
            {(
              [
                { key: "all", label: "All transactions" },
                { key: "purchases", label: "Added" },
                { key: "usage", label: "Usage" },
              ] as const
            ).map((tab) => (
              <button
                key={tab.key}
                type="button"
                onClick={() => setTxFilter(tab.key)}
                className={
                  txFilter === tab.key
                    ? "px-3 py-1 rounded bg-light-primary text-light-on-primary font-label text-label-md"
                    : "px-3 py-1 rounded bg-light-surface border border-light-outline-variant font-label text-label-md text-light-on-surface-variant"
                }
              >
                {tab.label}
              </button>
            ))}
          </div>
        </div>

        {visibleLedger.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-light-outline-variant bg-light-surface-container-low font-label text-label-md text-light-on-surface-variant">
                  <th className="py-3 px-5">Date</th>
                  <th className="py-3 px-5">Description</th>
                  <th className="py-3 px-5">Credits added</th>
                  <th className="py-3 px-5">Credits used</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-light-outline-variant font-body text-body-sm">
                {visibleLedger.map((r, i) => (
                  <tr key={`${r.created_at}-${i}`}>
                    <td className="py-3 px-5 text-light-on-surface-variant">{timeAgo(r.created_at)}</td>
                    <td className="py-3 px-5">{REASONS[r.reason] || r.reason}</td>
                    <td className="py-3 px-5 font-mono text-mono-sm text-light-success tabular-nums">
                      {r.delta > 0 ? `+${r.delta}` : "—"}
                    </td>
                    <td className="py-3 px-5 font-mono text-mono-sm text-light-on-surface tabular-nums">
                      {r.delta < 0 ? String(Math.abs(r.delta)) : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="p-10 text-center flex flex-col items-center gap-2">
            <span className="font-title text-title-sm text-light-on-surface">No credit transactions yet</span>
            <p className="font-body text-body-sm text-light-on-surface-variant">
              Your credit purchases and photo usage will appear here once you begin creating.
            </p>
          </div>
        )}
      </section>
    </section>
  );
}
