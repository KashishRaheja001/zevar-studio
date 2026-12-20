"use client";
import Link from "next/link";
import { inr, plural } from "@/lib/format";
import { useSession } from "@/lib/session";
import { useSite } from "@/lib/site";

export function PricingPacksGrid() {
  const { config, error } = useSite();
  const { hasToken } = useSession();

  const ctaHref = hasToken ? "/studio/credits/buy" : "/create-account";

  if (!config) {
    return (
      <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-8 text-center">
        <p className="font-body text-body-md text-light-on-surface-variant">
          {error || "Loading live credit packages from your studio configuration..."}
        </p>
      </div>
    );
  }

  const packs = config.packages || [];

  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-6 items-stretch">
      {packs.map((pack, idx) => {
        const recommended = pack.badge?.toLowerCase().includes("popular") || idx === 1;
        const perCredit = pack.credits > 0 ? Math.round(pack.amount_inr / pack.credits) : pack.amount_inr;
        return (
          <article
            key={pack.key}
            className={`bg-light-surface-container-lowest border ${
              recommended ? "border-champagne-gold" : "border-light-outline-variant"
            } rounded-md p-6 flex flex-col justify-between gap-6`}
          >
            <div className="flex flex-col gap-3">
              <div className="flex items-center justify-between gap-2">
                <h3 className="font-title text-title-lg text-light-on-surface">{pack.name}</h3>
                {pack.badge ? (
                  <span className="px-2.5 py-0.5 rounded bg-light-secondary-container text-light-on-secondary-container font-label text-label-md">
                    {pack.badge}
                  </span>
                ) : null}
              </div>
              <p className="font-mono text-mono-sm text-light-secondary tabular-nums">
                {plural(pack.credits, "credit", "credits")}
              </p>
              <div className="flex items-baseline gap-2.5">
                <p className="font-headline text-headline-md text-light-on-surface tabular-nums">
                  {inr(pack.amount_inr)}
                </p>
                {pack.list_price_inr ? (
                  <s className="font-mono text-mono-sm text-light-on-surface-variant tabular-nums">
                    {inr(pack.list_price_inr)}
                  </s>
                ) : null}
              </div>
              <p className="font-body text-body-sm text-light-on-surface-variant">
                {inr(perCredit)} per Standard photo
                {pack.discount_pct ? ` · Save ${pack.discount_pct}%` : ""}
              </p>
            </div>

            <footer className="pt-4 border-t border-light-outline-variant">
              <Link
                href={hasToken ? `/studio/credits/buy?pack=${encodeURIComponent(pack.key)}` : ctaHref}
                className={`block w-full text-center py-2.5 px-4 rounded font-label text-label-lg transition-colors ${
                  recommended
                    ? "bg-light-primary text-light-on-primary hover:bg-deep-charcoal/90"
                    : "bg-light-surface-container-lowest text-light-on-surface border border-light-outline-variant hover:bg-light-surface-container"
                }`}
              >
                {hasToken ? `Purchase ${pack.name}` : "Get started"}
              </Link>
            </footer>
          </article>
        );
      })}
    </div>
  );
}
