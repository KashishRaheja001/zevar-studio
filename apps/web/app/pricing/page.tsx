import type { Metadata } from "next";
import Link from "next/link";
import { MarketingShell } from "@/components/marketing/MarketingChrome";
import { PricingPacksGrid } from "@/components/marketing/PricingSection";

export const metadata: Metadata = {
  title: "Pricing",
  description: "Simple pay-as-you-go credit packages for Zevar Studio jewellery photography.",
};

export default function PricingPage() {
  return (
    <MarketingShell>
      <section className="max-w-7xl mx-auto px-gutter-lg lg:px-12 pt-14 pb-10 lg:pt-20 lg:pb-12">
        <div className="max-w-3xl flex flex-col gap-4">
          <span className="font-label text-label-md uppercase tracking-widest text-light-secondary">
            SIMPLE, TRANSPARENT PRICING
          </span>
          <h1 className="font-headline text-display-lg-mobile lg:text-display-lg text-light-on-surface text-balance">
            Pay for photos, not subscriptions.
          </h1>
          <p className="font-body text-body-lg text-light-on-surface-variant max-w-prose text-pretty">
            Buy credits when you need them and use them to create professional jewellery photographs.
          </p>
        </div>
      </section>

      <section className="max-w-7xl mx-auto px-gutter-lg lg:px-12 pb-12">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 flex items-start gap-4">
            <span className="material-symbols-outlined text-headline-md text-light-secondary" aria-hidden="true">photo</span>
            <div className="flex flex-col gap-1">
              <h2 className="font-title text-title-lg text-light-on-surface">Standard photo = 1 credit</h2>
              <p className="font-body text-body-sm text-light-on-surface-variant">
                Ideal for clean catalogue images, marketplace listings, and everyday social sharing.
              </p>
            </div>
          </div>
          <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 flex items-start gap-4">
            <span className="material-symbols-outlined text-headline-md text-light-secondary" aria-hidden="true">auto_awesome</span>
            <div className="flex flex-col gap-1">
              <h2 className="font-title text-title-lg text-light-on-surface">Premium photo = 2 credits</h2>
              <p className="font-body text-body-sm text-light-on-surface-variant">
                Higher-detail studio output suited for hero banners, bridal collections, and macro shots.
              </p>
            </div>
          </div>
        </div>
      </section>

      <section id="packs" className="bg-light-surface-container-low border-y border-light-outline-variant py-section-sm lg:py-section-lg">
        <div className="max-w-7xl mx-auto px-gutter-lg lg:px-12">
          <div className="mb-8">
            <h2 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface mb-2">
              Credit packages
            </h2>
            <p className="font-body text-body-md text-light-on-surface-variant">
              Live credit quantities and pricing loaded from your studio configuration.
            </p>
          </div>
          <PricingPacksGrid />
        </div>
      </section>

      <section className="max-w-7xl mx-auto px-gutter-lg lg:px-12 py-section-sm lg:py-section-lg">
        <h2 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface mb-8">
          How credits work
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          <article className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 flex flex-col gap-2">
            <h3 className="font-title text-title-md text-light-on-surface">Credit consumption</h3>
            <p className="font-body text-body-sm text-light-on-surface-variant">
              Credits are deducted only when you confirm generation in the final review step (1 credit for Standard, 2
              credits for Premium).
            </p>
          </article>
          <article className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 flex flex-col gap-2">
            <h3 className="font-title text-title-md text-light-on-surface">Credit expiration policy</h3>
            <p className="font-body text-body-sm text-light-on-surface-variant">
              Under the current offer, purchased credits do not expire so you can use them across seasonal collections.
            </p>
          </article>
          <article className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 flex flex-col gap-2">
            <h3 className="font-title text-title-md text-light-on-surface">Insufficient credits</h3>
            <p className="font-body text-body-sm text-light-on-surface-variant">
              If your balance is below the required amount, Zevar Studio prompts you to top up before starting generation.
            </p>
          </article>
          <article className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 flex flex-col gap-2 md:col-span-2 lg:col-span-3">
            <h3 className="font-title text-title-md text-light-on-surface">Payment &amp; refund policy</h3>
            <p className="font-body text-body-sm text-light-on-surface-variant">
              Payments are processed securely through our configured payment gateway. If a technical generation error or
              design mismatch occurs, your credit is refunded automatically or via support review.
            </p>
          </article>
        </div>
      </section>

      <section className="max-w-4xl mx-auto px-gutter-lg lg:px-12 pb-section-lg">
        <h2 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface mb-6">
          Pricing questions
        </h2>
        <div className="flex flex-col divide-y divide-light-outline-variant border-y border-light-outline-variant">
          <details className="py-4" open>
            <summary className="flex items-center justify-between cursor-pointer list-none font-title text-title-md text-light-on-surface">
              <span>Do I need a monthly subscription?</span>
              <span className="material-symbols-outlined text-title-lg text-light-on-surface-variant" aria-hidden="true">expand_more</span>
            </summary>
            <p className="pt-3 font-body text-body-md text-light-on-surface-variant">
              No. Zevar Studio uses pay-as-you-go credit packs with no recurring monthly fee.
            </p>
          </details>
          <details className="py-4">
            <summary className="flex items-center justify-between cursor-pointer list-none font-title text-title-md text-light-on-surface">
              <span>Do I get free photos to test the studio?</span>
              <span className="material-symbols-outlined text-title-lg text-light-on-surface-variant" aria-hidden="true">expand_more</span>
            </summary>
            <p className="pt-3 font-body text-body-md text-light-on-surface-variant">
              Yes, new accounts start with 3 free photos under the active promotion, with no credit card required.
            </p>
          </details>
        </div>
      </section>

      <section className="bg-light-surface-container-low border-t border-light-outline-variant py-section-sm lg:py-section-lg text-center">
        <div className="max-w-3xl mx-auto px-gutter-lg flex flex-col items-center gap-6">
          <h2 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface text-balance">
            Ready to create your next jewellery catalogue?
          </h2>
          <Link
            href="/create-account"
            className="inline-flex items-center justify-center px-6 py-3.5 rounded bg-light-primary text-light-on-primary hover:bg-deep-charcoal/90 font-label text-label-lg transition-colors"
          >
            Get started
          </Link>
        </div>
      </section>
    </MarketingShell>
  );
}
