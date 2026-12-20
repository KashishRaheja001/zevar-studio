"use client";
import { StartButton } from "./Start";
import { useSite } from "@/lib/site";
import { inr, plural } from "@/lib/format";
import type { Pack } from "@/lib/types";

function PriceCell({ p }: { p: Pack }) {
  return (
    <td className="price">
      {p.list_price_inr ? <s className="was" aria-label={`Original price ${inr(p.list_price_inr)}`}>{inr(p.list_price_inr)}</s> : null}
      <span>{inr(p.amount_inr)}</span>
      {p.discount_pct ? <small className="off-tag">Save {p.discount_pct}%</small> : null}
    </td>
  );
}

export function PricingTable() {
  const { config, error } = useSite();
  const packs = config?.packages ?? [];
  const popular = packs.find((p) => /most/i.test(p.badge || ""));
  return (
    <>
      <table className="price-table">
        <caption className="sr-only">Credit packs</caption>
        <thead>
          <tr>
            <th scope="col">Pack</th><th scope="col">Credits</th><th scope="col">Per photo</th>
            <th scope="col" className="num">Price</th><th scope="col"><span className="sr-only">Buy</span></th>
          </tr>
        </thead>
        <tbody id="price-body">
          {!config && (
            <tr><td colSpan={5}>{error ? "Prices could not be loaded. Please refresh the page." : "Loading prices…"}</td></tr>
          )}
          {packs.map((p) => (
            <tr key={p.key} className={p === popular ? "popular" : ""}>
              <td className="pack">{p.name}{p.badge ? <small>{p.badge}</small> : null}</td>
              <td>{plural(p.credits, "credit", "credits")}</td>
              <td>{inr(p.amount_inr / p.credits)} each</td>
              <PriceCell p={p} />
              <td className="buy"><StartButton className={p === popular ? "btn small" : "btn secondary small"}>Get started</StartButton></td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="pricing-sub" id="free-note">
        {config && config.signup_credits > 0 ? `New accounts start with ${plural(config.signup_credits, "free credit", "free credits")}, no card needed.` : ""}
      </p>
    </>
  );
}
