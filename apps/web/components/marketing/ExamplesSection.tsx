"use client";
import { useEffect, useState } from "react";
import { api, mediaUrl } from "@/lib/api";
import { Compare } from "@/components/Compare";

export interface GalleryExample {
  id: string;
  title: string;
  category: string;
  style: string;
  tags: string[];
  after: string;
  before?: string;
  alt: string;
  imgClass?: string;
}

const DEFAULT_EXAMPLES: GalleryExample[] = [
  {
    id: "ex-1",
    title: "22k Polki & Emerald Choker",
    category: "Necklaces",
    style: "Classic Studio",
    tags: ["necklaces", "bridal", "classic-studio", "studio"],
    after: "/img/hero-4.webp",
    before: "/img/hero-2.webp",
    alt: "22k Polki and Emerald Choker in Classic Studio",
  },
  {
    id: "ex-2",
    title: "22k Gold & Pearl Jhumkas",
    category: "Earrings",
    style: "Marketplace White",
    tags: ["earrings", "marketplace-white", "white"],
    after: "/img/look-white.webp",
    before: "/img/cat-earrings.webp",
    alt: "Gold and pearl jhumka earrings on white background",
    imgClass: "object-contain bg-pure-white p-2",
  },
  {
    id: "ex-3",
    title: "Diamond Solitaire & Pavé Rings",
    category: "Rings",
    style: "Macro Detail",
    tags: ["rings", "macro-detail", "macro"],
    after: "/img/look-macro.webp",
    before: "/img/cat-ring.webp",
    alt: "Macro detail of diamond rings",
  },
  {
    id: "ex-4",
    title: "Handcrafted 22k Gold Bangles",
    category: "Bangles",
    style: "Classic Studio",
    tags: ["bangles", "classic-studio", "studio"],
    after: "/img/cat-bangles.webp",
    before: "/img/look-showroom.webp",
    alt: "Handcrafted 22k gold bangles in studio lighting",
  },
  {
    id: "ex-5",
    title: "Kundan & Pearl Bridal Set",
    category: "Bridal",
    style: "Indian Bridal Editorial",
    tags: ["necklaces", "bridal", "classic-studio"],
    after: "/img/look-bridal.webp",
    before: "/img/cat-necklace-set.webp",
    alt: "Kundan and pearl bridal necklace set on silk",
    imgClass: "object-cover object-[50%_25%]",
  },
  {
    id: "ex-6",
    title: "18k Gold Chain Bracelets",
    category: "Bracelets",
    style: "Luxury Flat Lay",
    tags: ["bracelets", "luxury-flat-lay", "studio"],
    after: "/img/look-flatlay.webp",
    before: "/img/cat-bracelet.webp",
    alt: "18k gold bracelets in Luxury Flat Lay",
  },
];

const HOME_FILTERS = [
  { key: "all", label: "All" },
  { key: "necklaces", label: "Necklaces" },
  { key: "earrings", label: "Earrings" },
  { key: "rings", label: "Rings" },
  { key: "bangles", label: "Bangles" },
  { key: "bridal", label: "Bridal" },
  { key: "studio", label: "Studio" },
  { key: "white", label: "White background" },
  { key: "macro", label: "Macro" },
];

const GALLERY_FILTERS = [
  { key: "all", label: "All" },
  { key: "necklaces", label: "Necklaces" },
  { key: "earrings", label: "Earrings" },
  { key: "rings", label: "Rings" },
  { key: "bangles", label: "Bangles" },
  { key: "bracelets", label: "Bracelets" },
  { key: "bridal", label: "Bridal" },
  { key: "marketplace-white", label: "Marketplace White" },
  { key: "classic-studio", label: "Classic Studio" },
  { key: "macro-detail", label: "Macro Detail" },
  { key: "luxury-flat-lay", label: "Luxury Flat Lay" },
];

export function ExamplesGallery({ extended = false }: { extended?: boolean }) {
  const [filter, setFilter] = useState("all");
  const [examples, setExamples] = useState<GalleryExample[]>(DEFAULT_EXAMPLES);
  const [activeModal, setActiveModal] = useState<GalleryExample | null>(null);

  useEffect(() => {
    let live = true;
    api
      .showcase()
      .then((res) => {
        if (!live || !res.images?.length) return;
        const featured = res.images
          .filter((img) => img.display_url)
          .slice(0, 6)
          .map((img, i) => ({
            id: `featured-${i}`,
            title: `${img.piece || "Jewellery"} · Studio`,
            category: img.piece || "Jewellery",
            style: "Classic Studio",
            tags: [(img.piece || "").toLowerCase(), "classic-studio", "studio"].filter(Boolean),
            after: mediaUrl(img.display_url),
            before: mediaUrl(img.input_url),
            alt: `Featured ${img.piece || "jewellery"} studio transformation`,
          }));
        if (featured.length > 0) {
          setExamples([...featured, ...DEFAULT_EXAMPLES].slice(0, 6));
        }
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, []);

  const filters = extended ? GALLERY_FILTERS : HOME_FILTERS;
  const visible = examples.filter((item) => filter === "all" || item.tags.includes(filter));

  return (
    <>
      <div role="tablist" aria-label="Filter example transformations" className="flex flex-wrap items-center gap-2 mb-8">
        {filters.map((f) => {
          const active = filter === f.key;
          return (
            <button
              key={f.key}
              type="button"
              role="tab"
              aria-selected={active}
              onClick={() => setFilter(f.key)}
              className={
                active
                  ? "px-4 py-2 rounded bg-light-primary text-light-on-primary font-label text-label-md transition-colors duration-state-change"
                  : "px-4 py-2 rounded bg-light-surface-container-lowest text-light-on-surface-variant border border-light-outline-variant hover:border-champagne-gold font-label text-label-md transition-colors duration-state-change"
              }
            >
              {f.label}
            </button>
          );
        })}
      </div>

      {visible.length > 0 ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
          {visible.map((item) => (
            <div
              key={item.id}
              className="group text-left bg-light-surface-container-lowest border border-light-outline-variant hover:border-champagne-gold rounded-md overflow-hidden flex flex-col transition-colors duration-state-change"
            >
              <div className="aspect-[4/3] w-full overflow-hidden bg-light-surface-container-low">
                <img src={item.after} alt={item.alt} loading="lazy" className={`w-full h-full ${item.imgClass ?? "object-cover"}`} />
              </div>
              <div className="p-4 flex items-center justify-between gap-2 w-full">
                <div>
                  <span className="font-title text-title-sm text-light-on-surface block">{item.category}</span>
                  <span className="font-body text-body-sm text-light-on-surface-variant">{item.style}</span>
                </div>
                <button
                  type="button"
                  onClick={() => setActiveModal(item)}
                  className="px-3 py-1.5 rounded border border-light-outline-variant bg-light-surface-container-lowest hover:bg-light-surface-container font-label text-label-md text-light-on-surface"
                >
                  {item.before ? "View transformation" : "Preview"}
                </button>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="py-16 text-center border border-light-outline-variant rounded-md bg-light-surface-container-lowest mt-6">
          <span className="material-symbols-outlined text-headline-md text-light-on-surface-variant mb-2" aria-hidden="true">
            photo_library
          </span>
          <h3 className="font-title text-title-md text-light-on-surface mb-1">No matching examples</h3>
          <p className="font-body text-body-sm text-light-on-surface-variant mb-4">
            Try selecting another jewellery category or photography style.
          </p>
          <button
            type="button"
            onClick={() => setFilter("all")}
            className="px-4 py-2 rounded bg-light-primary text-light-on-primary font-label text-label-lg"
          >
            Show all examples
          </button>
        </div>
      )}

      {activeModal && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="gallery-modal-title"
          className="fixed inset-0 z-50 bg-deep-charcoal/70 flex items-center justify-center p-gutter-lg"
          onClick={(e) => {
            if (e.target === e.currentTarget) setActiveModal(null);
          }}
        >
          <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md max-w-2xl w-full overflow-hidden shadow-lg">
            <div className="flex items-center justify-between px-6 py-4 border-b border-light-outline-variant">
              <div>
                <h3 id="gallery-modal-title" className="font-title text-title-lg text-light-on-surface">
                  {activeModal.title}
                </h3>
                <p className="font-body text-body-sm text-light-on-surface-variant">
                  {activeModal.category} · {activeModal.style}
                </p>
              </div>
              <button
                type="button"
                aria-label="Close preview"
                onClick={() => setActiveModal(null)}
                className="w-9 h-9 rounded border border-light-outline-variant flex items-center justify-center text-light-on-surface hover:bg-light-surface-container"
              >
                <span className="material-symbols-outlined text-title-md" aria-hidden="true">close</span>
              </button>
            </div>
            <div className="p-6 bg-light-surface">
              {activeModal.before ? (
                <Compare
                  before={activeModal.before}
                  after={activeModal.after}
                  beforeAlt="Original jewellery photograph"
                  afterAlt={activeModal.alt}
                  beforeLabel="Original"
                  afterLabel="Studio result"
                />
              ) : (
                <img
                  src={activeModal.after}
                  alt={activeModal.alt}
                  className="w-full max-h-96 object-contain rounded bg-light-surface-container-lowest border border-light-outline-variant"
                />
              )}
            </div>
          </div>
        </div>
      )}
    </>
  );
}
