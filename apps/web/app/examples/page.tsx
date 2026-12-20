import type { Metadata } from "next";
import Link from "next/link";
import { MarketingShell } from "@/components/marketing/MarketingChrome";
import { ExamplesGallery } from "@/components/marketing/ExamplesSection";

export const metadata: Metadata = {
  title: "Examples Gallery",
  description: "Explore professional jewellery photography transformations created with Zevar Studio.",
};

export default function ExamplesPage() {
  return (
    <MarketingShell>
      <section className="max-w-7xl mx-auto px-gutter-lg lg:px-12 pt-14 pb-10 lg:pt-20 lg:pb-12">
        <div className="max-w-3xl flex flex-col gap-4">
          <h1 className="font-headline text-display-lg-mobile lg:text-display-lg text-light-on-surface text-balance">
            See your jewellery in a new light.
          </h1>
          <p className="font-body text-body-lg text-light-on-surface-variant max-w-prose text-pretty">
            Explore professional jewellery photography created using Zevar Studio.
          </p>
        </div>
      </section>

      <section className="max-w-7xl mx-auto px-gutter-lg lg:px-12 pb-section-lg">
        <ExamplesGallery extended />

        <div className="mt-14 bg-light-surface-container-low border border-light-outline-variant rounded-md p-8 lg:p-10 flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
          <div>
            <h2 className="font-headline text-headline-md text-light-on-surface mb-1">
              Ready to transform your own collection?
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
