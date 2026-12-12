"use client";
import Link from "next/link";
import { useState } from "react";
import { MarketingShell } from "@/components/marketing/MarketingChrome";

const CATEGORIES = [
  { key: "all", label: "All" },
  { key: "getting-started", label: "Getting started" },
  { key: "uploading", label: "Uploading photographs" },
  { key: "styles", label: "Photography styles" },
  { key: "generation", label: "Image generation" },
  { key: "preservation", label: "Jewellery design preservation" },
  { key: "credits", label: "Credits and pricing" },
  { key: "downloads", label: "Downloads and usage" },
  { key: "support", label: "Account and support" },
];

const FAQ_ITEMS = [
  {
    cat: "getting-started",
    q: "What is Zevar Studio?",
    a: "Zevar Studio is an AI-powered jewellery product photography platform that transforms ordinary shop or smartphone jewellery photos into studio-quality catalogue images.",
    open: true,
  },
  {
    cat: "getting-started",
    q: "How does AI jewellery photography work?",
    a: "You upload a photo of your jewellery piece, select its category and preferred studio look, and Zevar Studio generates a clean, studio-lit photograph ready for catalogues.",
  },
  {
    cat: "uploading",
    q: "Can I upload smartphone photographs?",
    a: "Yes. Smartphone photos taken inside a jewellery shop or workshop work well when the piece is clearly lit and in focus.",
  },
  {
    cat: "uploading",
    q: "Which jewellery categories are supported?",
    a: "Supported categories include Necklaces, Necklace sets, Earrings, Rings, Bangles, Bracelets, Pendants, Anklets, Maang tikka, and Other.",
  },
  {
    cat: "styles",
    q: "Can I change the background?",
    a: "Yes. Choose from available studio styles such as Marketplace White, Classic Studio, Macro Detail, Luxury Flat Lay, and Shop Display.",
  },
  {
    cat: "preservation",
    q: "Will my original jewellery design remain the same?",
    a: "Zevar Studio is designed to prioritize your original jewellery—retaining stone arrangement, metal colour, motifs, links, and proportions while improving lighting and presentation.",
  },
  {
    cat: "credits",
    q: "How many credits does one image use?",
    a: "One Standard photo uses 1 credit, and one Premium photo uses 2 credits.",
  },
  {
    cat: "credits",
    q: "How do I purchase credits?",
    a: "Open the Credits section in your Zevar Studio dashboard to select a credit pack and complete checkout using supported payment methods.",
  },
  {
    cat: "downloads",
    q: "Can I download my images?",
    a: "Yes. Every generated photograph can be downloaded directly from the result screen or from your My Photos library.",
  },
  {
    cat: "downloads",
    q: "Can I use images commercially?",
    a: "Yes. Images you create from your own jewellery photographs can be used for your online store, marketplaces, catalogues, and social media.",
  },
  {
    cat: "generation",
    q: "What happens if generation fails?",
    a: "Your credit is automatically refunded if generation fails. You can retry with the same or a clearer source photo, or report the issue directly from the result screen.",
  },
  {
    cat: "support",
    q: "How do I contact support?",
    a: "Signed-in users can reach support from the Account Settings section inside the studio dashboard, or report any photo directly from its detail page.",
  },
];

export default function FaqPage() {
  const [cat, setCat] = useState("all");
  const [query, setQuery] = useState("");

  const qNorm = query.trim().toLowerCase();
  const filtered = FAQ_ITEMS.filter((item) => {
    const matchCat = cat === "all" || item.cat === cat;
    const matchQuery = !qNorm || item.q.toLowerCase().includes(qNorm) || item.a.toLowerCase().includes(qNorm);
    return matchCat && matchQuery;
  });

  return (
    <MarketingShell>
      <section className="max-w-4xl mx-auto px-gutter-lg lg:px-12 pt-14 pb-8 lg:pt-20">
        <h1 className="font-headline text-display-lg-mobile lg:text-display-lg text-light-on-surface text-balance mb-4">
          Everything you need to know.
        </h1>
        <p className="font-body text-body-lg text-light-on-surface-variant text-pretty mb-8">
          Find answers about creating professional jewellery photographs with Zevar Studio.
        </p>

        <div className="relative">
          <span
            className="material-symbols-outlined text-title-lg text-light-on-surface-variant absolute left-4 top-1/2 -translate-y-1/2"
            aria-hidden="true"
          >
            search
          </span>
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search questions (e.g., credits, smartphone, design)"
            aria-label="Search FAQ questions"
            className="w-full pl-12 pr-4 py-3.5 rounded-md bg-light-surface-container-lowest border border-light-outline-variant focus:border-champagne-gold focus:ring-1 focus:ring-champagne-gold font-body text-body-md text-light-on-surface placeholder:text-light-on-surface-variant"
          />
        </div>
      </section>

      <section className="max-w-4xl mx-auto px-gutter-lg lg:px-12 pb-section-lg">
        <div className="flex flex-wrap gap-2 mb-8">
          {CATEGORIES.map((c) => {
            const active = cat === c.key;
            return (
              <button
                key={c.key}
                type="button"
                onClick={() => setCat(c.key)}
                className={
                  active
                    ? "px-3 py-1.5 rounded bg-light-primary text-light-on-primary font-label text-label-md"
                    : "px-3 py-1.5 rounded bg-light-surface-container-lowest border border-light-outline-variant text-light-on-surface-variant hover:border-champagne-gold font-label text-label-md"
                }
              >
                {c.label}
              </button>
            );
          })}
        </div>

        {filtered.length > 0 ? (
          <div className="flex flex-col divide-y divide-light-outline-variant border-y border-light-outline-variant">
            {filtered.map((item) => (
              <details key={item.q} className="py-5" open={item.open}>
                <summary className="flex items-center justify-between cursor-pointer list-none font-title text-title-md text-light-on-surface">
                  <span>{item.q}</span>
                  <span className="material-symbols-outlined text-title-lg text-light-on-surface-variant" aria-hidden="true">
                    expand_more
                  </span>
                </summary>
                <p className="pt-3 font-body text-body-md text-light-on-surface-variant">{item.a}</p>
              </details>
            ))}
          </div>
        ) : (
          <div className="py-12 text-center border-y border-light-outline-variant">
            <p className="font-body text-body-md text-light-on-surface-variant mb-4">
              No questions matched your search. Try a different keyword or clear the filter.
            </p>
            <button
              type="button"
              onClick={() => {
                setCat("all");
                setQuery("");
              }}
              className="px-4 py-2 rounded bg-light-primary text-light-on-primary font-label text-label-md"
            >
              Reset filters
            </button>
          </div>
        )}

        <div className="mt-12 bg-light-surface-container-low border border-light-outline-variant rounded-md p-8 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-6">
          <div>
            <h2 className="font-headline text-headline-md text-light-on-surface mb-1">Still have questions?</h2>
            <p className="font-body text-body-md text-light-on-surface-variant">
              Create a free studio account or sign in to message support directly.
            </p>
          </div>
          <Link
            href="/create-account"
            className="px-6 py-3 rounded bg-light-primary text-light-on-primary font-label text-label-lg shrink-0"
          >
            Try it free
          </Link>
        </div>
      </section>
    </MarketingShell>
  );
}
