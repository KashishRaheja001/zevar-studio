import type { Metadata } from "next";
import Link from "next/link";
import { HERO_AFTER_IMG, HERO_BEFORE_IMG } from "@/lib/catalog-assets";
import { Compare } from "@/components/Compare";
import { MarketingShell } from "@/components/marketing/MarketingChrome";

export const metadata: Metadata = {
  title: "How It Works",
  description: "Transform everyday jewellery photographs into studio-quality images in three straightforward steps.",
};

export default function HowItWorksPage() {
  return (
    <MarketingShell>
      {/* Hero */}
      <section className="max-w-7xl mx-auto px-gutter-lg lg:px-12 pt-14 pb-12 lg:pt-20 lg:pb-16">
        <div className="max-w-3xl flex flex-col gap-4">
          <span className="font-label text-label-md uppercase tracking-widest text-light-secondary">
            SIMPLE. FAST. PROFESSIONAL.
          </span>
          <h1 className="font-headline text-display-lg-mobile lg:text-display-lg text-light-on-surface text-balance">
            Your jewellery photoshoot, simplified.
          </h1>
          <p className="font-body text-body-lg text-light-on-surface-variant max-w-prose text-pretty">
            Transform everyday jewellery photographs into professional studio-quality images in three straightforward steps.
          </p>
        </div>
      </section>

      {/* Step 1: Upload */}
      <section className="bg-light-surface-container-low border-y border-light-outline-variant py-section-sm lg:py-section-lg">
        <div className="max-w-7xl mx-auto px-gutter-lg lg:px-12 grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-5 flex flex-col gap-4">
            <span className="font-mono text-mono-sm text-light-secondary">Step 1 — Upload</span>
            <h2 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface">
              Start with an ordinary smartphone photo.
            </h2>
            <p className="font-body text-body-md text-light-on-surface-variant text-pretty">
              Upload a photograph taken on your phone inside your shop or workshop. Even if the photo includes a display
              stand, uneven lighting, or a small price tag, Zevar Studio uses it as the reference for your piece.
            </p>
          </div>

          <div className="lg:col-span-7 bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 grid grid-cols-1 sm:grid-cols-2 gap-6 items-center">
            <div className="border border-dashed border-champagne-gold rounded bg-light-surface p-6 flex flex-col items-center justify-center text-center gap-3 min-h-48">
              <span className="material-symbols-outlined text-headline-md text-light-secondary" aria-hidden="true">cloud_upload</span>
              <span className="font-title text-title-sm text-light-on-surface">Drag your jewellery photo here</span>
              <span className="font-body text-body-sm text-light-on-surface-variant">Or browse JPG, PNG, WEBP</span>
            </div>
            <div className="flex flex-col gap-2">
              <img
                src={HERO_BEFORE_IMG}
                alt="Original smartphone photograph of a gold necklace on a display stand"
                className="w-full aspect-[4/3] object-cover rounded border border-light-outline-variant"
              />
              <span className="font-label text-label-md text-light-on-surface-variant">Uploaded shop photograph</span>
            </div>
          </div>
        </div>
      </section>

      {/* Step 2: Customize */}
      <section className="max-w-7xl mx-auto px-gutter-lg lg:px-12 py-section-sm lg:py-section-lg grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
        <div className="lg:col-span-7 order-2 lg:order-1 bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 flex flex-col gap-6">
          <div>
            <span className="font-label text-label-md text-light-on-surface-variant block mb-3">1. Select jewellery category</span>
            <div className="grid grid-cols-3 gap-3">
              <div className="p-3 rounded border-2 border-champagne-gold bg-light-surface flex flex-col items-center gap-1.5">
                <span className="font-title text-title-sm text-light-on-surface">Necklace</span>
                <span className="font-label text-label-md text-light-secondary">Selected</span>
              </div>
              <div className="p-3 rounded border border-light-outline-variant bg-light-surface-container-lowest flex flex-col items-center gap-1.5">
                <span className="font-title text-title-sm text-light-on-surface-variant">Earrings</span>
                <span className="font-label text-label-md text-light-on-surface-variant">Category</span>
              </div>
              <div className="p-3 rounded border border-light-outline-variant bg-light-surface-container-lowest flex flex-col items-center gap-1.5">
                <span className="font-title text-title-sm text-light-on-surface-variant">Rings</span>
                <span className="font-label text-label-md text-light-on-surface-variant">Category</span>
              </div>
            </div>
          </div>
          <div>
            <span className="font-label text-label-md text-light-on-surface-variant block mb-3">2. Select photography style</span>
            <div className="grid grid-cols-2 gap-3">
              <div className="p-3 rounded border-2 border-champagne-gold bg-light-surface flex items-center gap-3">
                <img src="/img/look-studio.webp" alt="Classic Studio style" className="w-12 h-12 rounded object-cover" />
                <div>
                  <span className="font-title text-title-sm text-light-on-surface block">Classic Studio</span>
                  <span className="font-label text-label-md text-light-secondary">Selected</span>
                </div>
              </div>
              <div className="p-3 rounded border border-light-outline-variant bg-light-surface-container-lowest flex items-center gap-3">
                <img src="/img/look-white.webp" alt="Marketplace White style" className="w-12 h-12 rounded object-cover" />
                <div>
                  <span className="font-title text-title-sm text-light-on-surface-variant block">Marketplace White</span>
                  <span className="font-label text-label-md text-light-on-surface-variant">Pure white</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div className="lg:col-span-5 order-1 lg:order-2 flex flex-col gap-4">
          <span className="font-mono text-mono-sm text-light-secondary">Step 2 — Customize</span>
          <h2 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface">
            Choose your category and studio look.
          </h2>
          <p className="font-body text-body-md text-light-on-surface-variant text-pretty">
            Tell Zevar Studio what type of jewellery you are photographing and pick the studio presentation you want—such
            as Classic Studio for your website or Marketplace White for catalogue listings.
          </p>
        </div>
      </section>

      {/* Step 3: Generate */}
      <section className="bg-light-surface-container-low border-y border-light-outline-variant py-section-sm lg:py-section-lg">
        <div className="max-w-7xl mx-auto px-gutter-lg lg:px-12 grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-5 flex flex-col gap-4">
            <span className="font-mono text-mono-sm text-light-secondary">Step 3 — Generate</span>
            <h2 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface">
              Review and download your studio photo.
            </h2>
            <p className="font-body text-body-md text-light-on-surface-variant text-pretty">
              Once processing finishes, inspect your studio photograph against the original side by side, then download the
              high-resolution image for your online store, WhatsApp catalogue, or print brochure.
            </p>
          </div>

          <div className="lg:col-span-7 bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 flex flex-col sm:flex-row items-center gap-6">
            <img
              src={HERO_AFTER_IMG}
              alt="Generated Classic Studio photograph of the necklace"
              className="w-full sm:w-64 aspect-[4/3] object-cover rounded border border-champagne-gold"
            />
            <div className="flex-1 flex flex-col gap-3">
              <span className="px-2.5 py-0.5 rounded bg-light-success-container text-light-on-success-container font-label text-label-md w-fit">
                Ready to download
              </span>
              <h3 className="font-title text-title-lg text-light-on-surface">22k Polki Choker · Classic Studio</h3>
              <p className="font-body text-body-sm text-light-on-surface-variant">
                Clean studio backdrop, balanced lighting, and original stone arrangement preserved.
              </p>
              <div className="pt-2">
                <Link
                  href="/create-account"
                  className="inline-flex items-center gap-2 px-4 py-2 rounded bg-light-primary text-light-on-primary font-label text-label-lg w-fit"
                >
                  Create your first photo
                </Link>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Interactive Before & After */}
      <section className="max-w-5xl mx-auto px-gutter-lg lg:px-12 py-section-sm lg:py-section-lg">
        <div className="text-center max-w-2xl mx-auto mb-10 flex flex-col gap-3">
          <h2 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface">
            See the difference in detail.
          </h2>
          <p className="font-body text-body-md text-light-on-surface-variant">
            Slide to compare the original shop photograph with the finished Classic Studio result.
          </p>
        </div>
        <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-3">
          <Compare
            before={HERO_BEFORE_IMG}
            after={HERO_AFTER_IMG}
            beforeAlt="Original necklace photo"
            afterAlt="Studio result necklace"
          />
        </div>
      </section>
    </MarketingShell>
  );
}
