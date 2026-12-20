import type { Metadata } from "next";
import Link from "next/link";
import { MarketingShell } from "@/components/marketing/MarketingChrome";
import { StylesCards } from "@/components/marketing/StylesCards";

export const metadata: Metadata = {
  title: "Photography Styles",
  description: "Explore Zevar Studio photography styles from Marketplace White to Macro Detail and Indian Bridal Editorial.",
};

export default function StylesPage() {
  return (
    <MarketingShell>
      <section className="max-w-7xl mx-auto px-gutter-lg lg:px-12 pt-14 pb-10 lg:pt-20 lg:pb-14">
        <div className="max-w-3xl flex flex-col gap-4">
          <span className="font-label text-label-md uppercase tracking-widest text-light-secondary">
            EXPLORE PHOTOGRAPHY STYLES
          </span>
          <h1 className="font-headline text-display-lg-mobile lg:text-display-lg text-light-on-surface text-balance">
            One jewellery piece. Endless possibilities.
          </h1>
          <p className="font-body text-body-lg text-light-on-surface-variant max-w-prose text-pretty">
            Choose a professional photography look that brings out the best in your jewellery.
          </p>
        </div>
      </section>

      <section id="styles-grid" className="max-w-7xl mx-auto px-gutter-lg lg:px-12 pb-section-lg">
        <StylesCards detailed />

        <div className="mt-14 bg-light-surface-container-low border border-light-outline-variant rounded-md p-8 lg:p-10 flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
          <div>
            <h2 className="font-headline text-headline-md text-light-on-surface mb-1">
              Ready to try these looks on your jewellery?
            </h2>
            <p className="font-body text-body-md text-light-on-surface-variant">
              Start with 3 free photos. No credit card required.
            </p>
          </div>
          <Link
            href="/create-account"
            className="inline-flex items-center justify-center px-6 py-3 rounded bg-light-primary text-light-on-primary hover:bg-deep-charcoal/90 font-label text-label-lg shrink-0"
          >
            Create your first photo
          </Link>
        </div>
      </section>
    </MarketingShell>
  );
}
