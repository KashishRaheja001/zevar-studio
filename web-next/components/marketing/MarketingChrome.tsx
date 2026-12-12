"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState, type ReactNode } from "react";
import { BrandMark } from "@/components/ui";
import { useSession } from "@/lib/session";
import { useSite } from "@/lib/site";

const NAV_ITEMS = [
  { href: "/how-it-works", label: "How it works" },
  { href: "/styles", label: "Jewellery styles" },
  { href: "/examples", label: "Examples" },
  { href: "/pricing", label: "Pricing" },
  { href: "/faq", label: "FAQ" },
];

export function MarketingShell({ children }: { children: ReactNode }) {
  const { config } = useSite();
  const { ready, hasToken } = useSession();
  const pathname = usePathname();
  const [menuOpen, setMenuOpen] = useState(false);

  const brandName = (config?.brand || "Zevar Studio").toUpperCase();
  const promoEnabled = config ? config.promo_enabled !== false : true;
  const promoText =
    config?.promo_text ||
    (config?.signup_credits === 0
      ? "Professional jewellery photography from your phone."
      : `Your first ${config?.signup_credits ?? 3} photos are free. No card needed.`);

  return (
    <div className="min-h-screen flex flex-col bg-light-surface text-light-on-surface">
      <a className="skip" href="#main">
        Skip to content
      </a>

      {promoEnabled && (
        <div className="bg-light-surface-container border-b border-light-outline-variant py-2 px-gutter-md text-center">
          <p className="font-body text-body-sm text-light-on-surface flex items-center justify-center gap-2">
            <span className="inline-block w-1.5 h-1.5 rounded-full bg-champagne-gold" aria-hidden="true" />
            <span>{promoText}</span>
          </p>
        </div>
      )}

      <header className="sticky top-0 z-40 bg-light-surface border-b border-light-outline-variant">
        <div className="max-w-7xl mx-auto px-gutter-lg lg:px-12 h-20 flex items-center justify-between gap-gutter-lg">
          <Link
            href="/"
            className="flex items-center gap-3 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-champagne-gold rounded-sm"
          >
            <BrandMark size={28} />
            <span className="font-label text-title-sm tracking-widest uppercase text-light-on-surface font-semibold">
              {brandName}
            </span>
          </Link>

          <nav aria-label="Primary navigation" className="hidden lg:flex items-center gap-8">
            {NAV_ITEMS.map((item) => {
              const active = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  aria-current={active ? "page" : undefined}
                  className={
                    active
                      ? "font-label text-label-lg text-light-on-surface font-semibold border-b-2 border-champagne-gold pb-0.5"
                      : "font-label text-label-lg text-light-on-surface-variant hover:text-light-on-surface transition-colors duration-state-change"
                  }
                >
                  {item.label}
                </Link>
              );
            })}
          </nav>

          <div className="hidden md:flex items-center gap-3">
            {ready && hasToken ? (
              <Link
                href="/studio"
                className="inline-flex items-center justify-center px-5 py-2.5 rounded bg-light-primary text-light-on-primary hover:bg-deep-charcoal/90 font-label text-label-lg transition-colors duration-state-change"
              >
                Open studio
              </Link>
            ) : (
              <>
                <Link
                  href="/sign-in"
                  className="inline-flex items-center justify-center px-4 py-2 rounded text-light-on-surface hover:bg-light-surface-container font-label text-label-lg transition-colors duration-state-change"
                >
                  Sign in
                </Link>
                <Link
                  href="/create-account"
                  className="inline-flex items-center justify-center px-5 py-2.5 rounded bg-light-primary text-light-on-primary hover:bg-deep-charcoal/90 font-label text-label-lg transition-colors duration-state-change"
                >
                  Try it free
                </Link>
              </>
            )}
          </div>

          <button
            type="button"
            aria-label={menuOpen ? "Close navigation menu" : "Open navigation menu"}
            aria-expanded={menuOpen}
            onClick={() => setMenuOpen((o) => !o)}
            className="lg:hidden inline-flex items-center justify-center w-10 h-10 rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface"
          >
            <span className="material-symbols-outlined text-title-lg" aria-hidden="true">
              {menuOpen ? "close" : "menu"}
            </span>
          </button>
        </div>

        {menuOpen && (
          <div className="lg:hidden border-t border-light-outline-variant bg-light-surface-container-lowest px-gutter-lg py-gutter-md">
            <nav className="flex flex-col gap-3">
              {NAV_ITEMS.map((item) => {
                const active = pathname === item.href;
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    onClick={() => setMenuOpen(false)}
                    className={`py-2 font-label text-label-lg text-light-on-surface ${active ? "font-semibold" : ""}`}
                  >
                    {item.label}
                  </Link>
                );
              })}
              <div className="pt-3 border-t border-light-outline-variant flex items-center gap-3">
                {ready && hasToken ? (
                  <Link
                    href="/studio"
                    onClick={() => setMenuOpen(false)}
                    className="flex-1 text-center py-2.5 px-4 rounded bg-light-primary font-label text-label-lg text-light-on-primary"
                  >
                    Open studio
                  </Link>
                ) : (
                  <>
                    <Link
                      href="/sign-in"
                      onClick={() => setMenuOpen(false)}
                      className="flex-1 text-center py-2.5 px-4 rounded border border-light-outline-variant bg-light-surface-container-lowest font-label text-label-lg text-light-on-surface"
                    >
                      Sign in
                    </Link>
                    <Link
                      href="/create-account"
                      onClick={() => setMenuOpen(false)}
                      className="flex-1 text-center py-2.5 px-4 rounded bg-light-primary font-label text-label-lg text-light-on-primary"
                    >
                      Try it free
                    </Link>
                  </>
                )}
              </div>
            </nav>
          </div>
        )}
      </header>

      <main id="main" className="flex-1">
        {children}
      </main>

      <footer className="bg-light-surface-container-low border-t border-light-outline-variant py-12">
        <div className="max-w-7xl mx-auto px-gutter-lg lg:px-12 flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
          <div className="flex flex-col gap-2">
            <span className="font-label text-title-sm tracking-widest uppercase text-light-on-surface font-semibold">
              {brandName}
            </span>
            <p className="font-body text-body-sm text-light-on-surface-variant">
              AI-powered jewellery product photography studio.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-6 font-label text-label-md text-light-on-surface-variant">
            {NAV_ITEMS.map((item) => (
              <Link key={item.href} href={item.href} className="hover:text-light-on-surface">
                {item.label}
              </Link>
            ))}
          </div>
        </div>
      </footer>
    </div>
  );
}
