import Link from "next/link";
import { CATEGORY_ASSETS, HERO_AFTER_IMG, HERO_BEFORE_IMG } from "@/lib/catalog-assets";
import { MarketingShell } from "@/components/marketing/MarketingChrome";
import { HomeHeroCompare } from "@/components/marketing/HomeHeroCompare";
import { StylesCards } from "@/components/marketing/StylesCards";
import { ExamplesGallery } from "@/components/marketing/ExamplesSection";
import { PricingPacksGrid } from "@/components/marketing/PricingSection";

const CATEGORY_LIST = Object.values(CATEGORY_ASSETS);

const PRESERVATION_ITEMS = [
  { icon: "diamond", label: "Stones and their arrangement" },
  { icon: "palette", label: "Metal colour and finish" },
  { icon: "texture", label: "Motifs and patterns" },
  { icon: "link", label: "Chain structure" },
  { icon: "straighten", label: "Overall proportions", span: true },
];

const BENEFITS = [
  {
    icon: "savings",
    title: "Save photography costs",
    desc: "Produce studio-grade imagery directly from your existing shop or workshop photos.",
  },
  {
    icon: "photo_library",
    title: "Create catalogue-ready images",
    desc: "Remove shop clutter, display stands, and price tags for clean product listings.",
  },
  {
    icon: "view_quilt",
    title: "Consistent presentation",
    desc: "Keep lighting, surface tone, and framing uniform across your entire collection.",
  },
  {
    icon: "share",
    title: "Ready for online and social selling",
    desc: "Export crisp visuals suited for WhatsApp catalogues, marketplaces, and storefronts.",
  },
];

export default function LandingPage() {
  return (
    <MarketingShell>
      {/* Hero Split */}
      <section className="max-w-7xl mx-auto px-gutter-lg lg:px-12 py-14 lg:py-20">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 lg:gap-14 items-center">
          <div className="lg:col-span-6 flex flex-col gap-6">
            <span className="font-label text-label-md uppercase tracking-widest text-light-secondary">
              AI JEWELLERY PHOTOGRAPHY STUDIO
            </span>
            <h1 className="font-headline text-display-lg-mobile lg:text-display-lg text-light-on-surface text-balance">
              Your jewellery deserves a better photograph.
            </h1>
            <p className="font-body text-body-lg text-light-on-surface-variant max-w-prose text-pretty">
              Turn everyday jewellery photos into professional studio-quality catalogue images. No photography studio,
              expensive equipment, or complicated editing required.
            </p>

            <div className="flex flex-wrap items-center gap-4 pt-2">
              <Link
                href="/create-account"
                className="inline-flex items-center justify-center gap-2 px-6 py-3.5 rounded bg-light-primary text-light-on-primary hover:bg-deep-charcoal/90 font-label text-label-lg transition-colors duration-state-change"
              >
                Create your first photo
              </Link>
              <Link
                href="/examples"
                className="inline-flex items-center justify-center gap-2 px-6 py-3.5 rounded bg-light-surface-container-lowest text-light-on-surface border border-light-outline-variant hover:bg-light-surface-container font-label text-label-lg transition-colors duration-state-change"
              >
                Explore the transformations
              </Link>
            </div>

            <div className="pt-4 border-t border-light-outline-variant grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div className="flex items-center gap-2 text-light-on-surface-variant">
                <span className="material-symbols-outlined text-title-md text-light-secondary" aria-hidden="true">check_circle</span>
                <span className="font-body text-body-sm">3 free photos to start</span>
              </div>
              <div className="flex items-center gap-2 text-light-on-surface-variant">
                <span className="material-symbols-outlined text-title-md text-light-secondary" aria-hidden="true">credit_card_off</span>
                <span className="font-body text-body-sm">No credit card required</span>
              </div>
              <div className="flex items-center gap-2 text-light-on-surface-variant">
                <span className="material-symbols-outlined text-title-md text-light-secondary" aria-hidden="true">storefront</span>
                <span className="font-body text-body-sm">Designed for jewellery retailers</span>
              </div>
            </div>
          </div>

          <div className="lg:col-span-6">
            <HomeHeroCompare />
          </div>
        </div>
      </section>

      {/* Jewellery Categories */}
      <section className="bg-light-surface-container-low border-y border-light-outline-variant py-section-sm lg:py-section-lg">
        <div className="max-w-7xl mx-auto px-gutter-lg lg:px-12">
          <div className="max-w-2xl mb-10">
            <h2 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface text-balance mb-3">
              Every piece deserves its own spotlight.
            </h2>
            <p className="font-body text-body-md text-light-on-surface-variant text-pretty">
              From everyday essentials to intricate bridal jewellery, create professional imagery for your collection.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5 items-stretch">
            {CATEGORY_LIST.map((cat) => (
              <article
                key={cat.key}
                className="bg-light-surface-container-lowest border border-light-outline-variant hover:border-champagne-gold rounded-md p-4 flex items-center gap-4 transition-colors duration-state-change"
              >
                <img
                  src={cat.image}
                  alt={cat.alt}
                  loading="lazy"
                  className="w-20 h-20 rounded object-cover shrink-0 bg-light-surface-container-low"
                />
                <div className="flex flex-col gap-1">
                  <h3 className="font-title text-title-md text-light-on-surface">{cat.label}</h3>
                  <p className="font-body text-body-sm text-light-on-surface-variant">{cat.shortDesc}</p>
                </div>
              </article>
            ))}
          </div>
        </div>
      </section>

      {/* Photography Styles */}
      <section id="styles" className="max-w-7xl mx-auto px-gutter-lg lg:px-12 py-section-sm lg:py-section-lg">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-10">
          <div className="max-w-2xl">
            <h2 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface text-balance mb-3">
              One photograph. Different studio looks.
            </h2>
            <p className="font-body text-body-md text-light-on-surface-variant text-pretty">
              Choose the presentation that suits your catalogue, marketplace, or brand.
            </p>
          </div>
          <Link href="/styles" className="font-label text-label-lg text-light-secondary hover:underline shrink-0">
            Explore all styles
          </Link>
        </div>

        <StylesCards />
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="bg-light-surface-container-low border-y border-light-outline-variant py-section-sm lg:py-section-lg">
        <div className="max-w-7xl mx-auto px-gutter-lg lg:px-12">
          <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-12">
            <h2 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface text-balance max-w-2xl">
              From shop photo to studio image in three steps.
            </h2>
            <Link href="/how-it-works" className="font-label text-label-lg text-light-secondary hover:underline shrink-0">
              See full walkthrough
            </Link>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 items-stretch">
            <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 flex flex-col gap-5">
              <div className="h-36 rounded bg-light-surface border border-dashed border-champagne-gold flex flex-col items-center justify-center gap-2 p-4 text-center">
                <span className="material-symbols-outlined text-headline-md text-light-secondary" aria-hidden="true">add_photo_alternate</span>
                <span className="font-label text-label-md text-light-on-surface">Drop phone or shop photo</span>
              </div>
              <div className="flex flex-col gap-2">
                <span className="font-mono text-mono-sm text-light-secondary">Step 1 — Upload your jewellery</span>
                <p className="font-body text-body-md text-light-on-surface-variant text-pretty">
                  Choose a photo from your phone or computer. Even an ordinary shop photograph can work.
                </p>
              </div>
            </div>

            <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 flex flex-col gap-5">
              <div className="h-36 rounded bg-light-surface border border-light-outline-variant p-4 flex flex-col justify-center gap-2">
                <div className="flex items-center justify-between px-3 py-2 rounded bg-light-surface-container-lowest border border-champagne-gold">
                  <span className="font-label text-label-md text-light-on-surface">Classic Studio</span>
                  <span className="material-symbols-outlined text-title-sm text-light-secondary" aria-hidden="true">check</span>
                </div>
                <div className="flex items-center justify-between px-3 py-2 rounded bg-light-surface-container-lowest border border-light-outline-variant">
                  <span className="font-label text-label-md text-light-on-surface-variant">3:4 Catalogue</span>
                  <span className="font-mono text-mono-sm text-light-on-surface-variant">1 credit</span>
                </div>
              </div>
              <div className="flex flex-col gap-2">
                <span className="font-mono text-mono-sm text-light-secondary">Step 2 — Choose your look</span>
                <p className="font-body text-body-md text-light-on-surface-variant text-pretty">
                  Select your preferred photography style and image format.
                </p>
              </div>
            </div>

            <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 flex flex-col gap-5">
              <div className="h-36 rounded bg-light-surface border border-light-outline-variant p-4 flex items-center justify-between gap-4">
                <img src="/img/cat-ring.webp" alt="Finished studio ring photo" className="w-24 h-24 rounded object-cover border border-light-outline-variant" />
                <div className="flex-1 flex flex-col gap-2">
                  <span className="font-label text-label-md text-light-on-surface">Ready for catalogue</span>
                  <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded bg-light-primary text-light-on-primary font-label text-label-md w-fit">
                    <span className="material-symbols-outlined text-title-sm" aria-hidden="true">download</span>
                    Download
                  </span>
                </div>
              </div>
              <div className="flex flex-col gap-2">
                <span className="font-mono text-mono-sm text-light-secondary">Step 3 — Generate and download</span>
                <p className="font-body text-body-md text-light-on-surface-variant text-pretty">
                  Review your finished image and download it for your catalogue, website, or social media.
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Jewellery Design Preservation */}
      <section className="max-w-7xl mx-auto px-gutter-lg lg:px-12 py-section-sm lg:py-section-lg">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
          <div className="lg:col-span-6 grid grid-cols-2 gap-4">
            <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-3 flex flex-col gap-2">
              <img src={HERO_BEFORE_IMG} alt="Original jewellery shop photograph" className="w-full aspect-[4/3] object-cover rounded" />
              <span className="font-label text-label-md text-light-on-surface-variant">Original jewellery</span>
            </div>
            <div className="bg-light-surface-container-lowest border border-champagne-gold rounded-md p-3 flex flex-col gap-2">
              <img src={HERO_AFTER_IMG} alt="Generated studio result preserving original jewellery" className="w-full aspect-[4/3] object-cover rounded" />
              <span className="font-label text-label-md text-light-secondary">Studio result</span>
            </div>
          </div>

          <div className="lg:col-span-6 flex flex-col gap-6">
            <h2 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface text-balance">
              Beautiful photography. Your original design.
            </h2>
            <p className="font-body text-body-lg text-light-on-surface-variant text-pretty">
              Your jewellery is the product. The photography should enhance its presentation, not change what makes it unique.
            </p>
            <ul className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2">
              {PRESERVATION_ITEMS.map((item) => (
                <li
                  key={item.label}
                  className={`flex items-center gap-3 p-3 rounded bg-light-surface-container-lowest border border-light-outline-variant ${
                    item.span ? "sm:col-span-2" : ""
                  }`}
                >
                  <span className="material-symbols-outlined text-title-lg text-light-secondary" aria-hidden="true">{item.icon}</span>
                  <span className="font-label text-label-lg text-light-on-surface">{item.label}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      {/* Benefits */}
      <section className="bg-light-surface-container-low border-y border-light-outline-variant py-section-sm lg:py-section-lg">
        <div className="max-w-7xl mx-auto px-gutter-lg lg:px-12">
          <div className="max-w-2xl mb-10">
            <h2 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface text-balance">
              A professional photoshoot, without the studio.
            </h2>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 items-stretch">
            {BENEFITS.map((b) => (
              <article key={b.title} className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 flex flex-col gap-3">
                <span className="material-symbols-outlined text-headline-md text-light-secondary" aria-hidden="true">{b.icon}</span>
                <h3 className="font-title text-title-md text-light-on-surface">{b.title}</h3>
                <p className="font-body text-body-sm text-light-on-surface-variant">{b.desc}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      {/* Examples Gallery */}
      <section id="examples" className="max-w-7xl mx-auto px-gutter-lg lg:px-12 py-section-sm lg:py-section-lg">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-6">
          <h2 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface text-balance">
            See what Zevar Studio can create.
          </h2>
          <Link href="/examples" className="font-label text-label-lg text-light-secondary hover:underline shrink-0">
            Open full gallery
          </Link>
        </div>
        <ExamplesGallery />
      </section>

      {/* Pricing */}
      <section id="pricing" className="bg-light-surface-container-low border-y border-light-outline-variant py-section-sm lg:py-section-lg">
        <div className="max-w-7xl mx-auto px-gutter-lg lg:px-12">
          <div className="max-w-2xl mb-10">
            <h2 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface text-balance mb-3">
              Pay for photos, not subscriptions.
            </h2>
            <p className="font-body text-body-md text-light-on-surface-variant text-pretty">
              Choose the credits you need. Create images when your business needs them.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-10">
            <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-5 flex items-start gap-3">
              <span className="material-symbols-outlined text-title-lg text-light-secondary" aria-hidden="true">photo</span>
              <div>
                <span className="font-title text-title-sm text-light-on-surface block">Standard photo</span>
                <span className="font-body text-body-sm text-light-on-surface-variant">Uses 1 credit per image</span>
              </div>
            </div>
            <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-5 flex items-start gap-3">
              <span className="material-symbols-outlined text-title-lg text-light-secondary" aria-hidden="true">auto_awesome</span>
              <div>
                <span className="font-title text-title-sm text-light-on-surface block">Premium photo</span>
                <span className="font-body text-body-sm text-light-on-surface-variant">Uses 2 credits per image</span>
              </div>
            </div>
            <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-5 flex items-start gap-3">
              <span className="material-symbols-outlined text-title-lg text-light-secondary" aria-hidden="true">all_inclusive</span>
              <div>
                <span className="font-title text-title-sm text-light-on-surface block">No expiry</span>
                <span className="font-body text-body-sm text-light-on-surface-variant">Credits do not expire under the current offer</span>
              </div>
            </div>
          </div>

          <PricingPacksGrid />
        </div>
      </section>

      {/* FAQ */}
      <section id="faq" className="max-w-4xl mx-auto px-gutter-lg lg:px-12 py-section-sm lg:py-section-lg">
        <div className="flex items-end justify-between gap-4 mb-8">
          <h2 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface text-balance">
            Frequently asked questions
          </h2>
          <Link href="/faq" className="font-label text-label-lg text-light-secondary hover:underline shrink-0">
            View all FAQs
          </Link>
        </div>

        <div className="flex flex-col divide-y divide-light-outline-variant border-y border-light-outline-variant">
          <details className="py-5 group" open>
            <summary className="flex items-center justify-between cursor-pointer list-none font-title text-title-md text-light-on-surface">
              <span>Does Zevar Studio change the design of my jewellery?</span>
              <span className="material-symbols-outlined text-title-lg text-light-on-surface-variant" aria-hidden="true">expand_more</span>
            </summary>
            <p className="pt-3 font-body text-body-md text-light-on-surface-variant text-pretty">
              The original jewellery piece remains the priority. Zevar Studio focuses on improving the background, lighting,
              and photographic presentation while retaining your stone arrangement, metal colour, motifs, and proportions.
            </p>
          </details>
          <details className="py-5 group">
            <summary className="flex items-center justify-between cursor-pointer list-none font-title text-title-md text-light-on-surface">
              <span>What kind of photos can I upload?</span>
              <span className="material-symbols-outlined text-title-lg text-light-on-surface-variant" aria-hidden="true">expand_more</span>
            </summary>
            <p className="pt-3 font-body text-body-md text-light-on-surface-variant text-pretty">
              You can upload smartphone photos taken inside a shop, images on a display bust, or photos with a cluttered
              background or price tag. Clear, well-lit source photos give the cleanest results.
            </p>
          </details>
          <details className="py-5 group">
            <summary className="flex items-center justify-between cursor-pointer list-none font-title text-title-md text-light-on-surface">
              <span>How do credits work?</span>
              <span className="material-symbols-outlined text-title-lg text-light-on-surface-variant" aria-hidden="true">expand_more</span>
            </summary>
            <p className="pt-3 font-body text-body-md text-light-on-surface-variant text-pretty">
              You start with 3 free photos with no card required. One Standard photo uses 1 credit, and one Premium photo
              uses 2 credits. Purchased credits do not expire under the current offer.
            </p>
          </details>
        </div>
      </section>
    </MarketingShell>
  );
}
