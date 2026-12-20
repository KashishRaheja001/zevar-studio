import type { Style } from "./types";

export interface CategoryMeta {
  key: string;
  label: string;
  shortDesc: string;
  image: string;
  alt: string;
}

export const CATEGORY_ASSETS: Record<string, CategoryMeta> = {
  necklace: {
    key: "necklace",
    label: "Necklaces",
    shortDesc: "Balanced framing for chains, chokers, and statement collars.",
    image: "/img/hero-4.webp",
    alt: "Polki and emerald collar necklace studio photograph",
  },
  necklace_set: {
    key: "necklace_set",
    label: "Necklace sets",
    shortDesc: "Cohesive presentation for matched haar and earring sets.",
    image: "/img/cat-necklace-set.webp",
    alt: "Kundan necklace set with matching earrings and maang tikka",
  },
  earrings: {
    key: "earrings",
    label: "Earrings",
    shortDesc: "Crisp symmetry for jhumkas, chandbalis, studs, and drops.",
    image: "/img/cat-earrings.webp",
    alt: "Ornate gold and pearl bridal earrings",
  },
  ring: {
    key: "ring",
    label: "Rings",
    shortDesc: "Clean upright angles highlighting prongs and stone facets.",
    image: "/img/cat-ring.webp",
    alt: "Diamond rings photographed in studio light",
  },
  bangles: {
    key: "bangles",
    label: "Bangles",
    shortDesc: "Natural depth for kadas, gold bangles, and stacked sets.",
    image: "/img/cat-bangles.webp",
    alt: "Handcrafted gold bangles",
  },
  bracelet: {
    key: "bracelet",
    label: "Bracelets",
    shortDesc: "Graceful curves for tennis bracelets, cuffs, and fine chains.",
    image: "/img/cat-bracelet.webp",
    alt: "Gold chain bracelets on reflective surface",
  },
  pendant: {
    key: "pendant",
    label: "Pendants",
    shortDesc: "Sharp focus on lockets, mangalsutras, and solitaire drops.",
    image: "/img/cat-pendant.webp",
    alt: "Diamond pendant necklace",
  },
  anklet: {
    key: "anklet",
    label: "Anklets",
    shortDesc: "Full-length clarity for silver payals and fine gold anklets.",
    image: "/img/look-flatlay.webp",
    alt: "Traditional jewellery flat lay",
  },
  maang_tikka: {
    key: "maang_tikka",
    label: "Maang tikka",
    shortDesc: "Editorial styling for bridal headpieces and passa designs.",
    image: "/img/look-bridal.webp",
    alt: "Indian bridal jewellery with maang tikka",
  },
};

export interface StyleMeta {
  key: string;
  label: string;
  desc: string;
  image: string;
  alt: string;
  tags: string[];
  icon: string;
  imgClass?: string;
}

export const STYLE_ASSETS: Record<string, StyleMeta> = {
  white: {
    key: "white",
    label: "Marketplace White",
    desc: "Pure white background with clean product lighting for catalogues and marketplaces.",
    image: "/img/look-white.webp",
    alt: "Kundan necklace and earring set on pure white background",
    tags: ["Earrings", "Rings", "Catalogues"],
    icon: "inventory_2",
    imgClass: "object-contain bg-pure-white p-2",
  },
  studio: {
    key: "studio",
    label: "Classic Studio",
    desc: "Professional studio background with balanced lighting and natural shadows.",
    image: "/img/look-studio.webp",
    alt: "Gold necklaces photographed in studio light",
    tags: ["Necklaces", "Bangles", "Website"],
    icon: "photo_camera",
    imgClass: "object-cover object-center",
  },
  macro: {
    key: "macro",
    label: "Macro Detail",
    desc: "Close-up photography focused on stones, prongs, and fine craftsmanship.",
    image: "/img/look-macro.webp",
    alt: "Macro detail of diamond rings",
    tags: ["Rings", "Pendants", "High-detail"],
    icon: "zoom_in",
    imgClass: "object-cover object-center",
  },
  flatlay: {
    key: "flatlay",
    label: "Luxury Flat Lay",
    desc: "Top-down composition styled on warm stone and premium surfaces.",
    image: "/img/look-flatlay.webp",
    alt: "Luxury flat lay jewellery composition",
    tags: ["Bracelets", "Social", "Lookbook"],
    icon: "layers",
    imgClass: "object-cover object-center",
  },
  showroom: {
    key: "showroom",
    label: "Shop Display",
    desc: "Professional display presentation on clean jewellery busts and stands.",
    image: "/img/look-showroom.webp",
    alt: "Jewellery presented on showroom stands",
    tags: ["Necklaces", "Busts", "Retail"],
    icon: "storefront",
    imgClass: "object-cover object-center",
  },
  bridal: {
    key: "bridal",
    label: "Indian Bridal Editorial",
    desc: "Traditional Indian bridal styling with rich silk fabric and warm composition.",
    image: "/img/look-bridal.webp",
    alt: "Indian bridal jewellery editorial",
    tags: ["Bridal", "Sets", "Campaign"],
    icon: "diamond",
    imgClass: "object-cover object-[50%_25%]",
  },
  lifestyle: {
    key: "lifestyle",
    label: "Modern Lifestyle",
    desc: "Contemporary presentation against minimal sunlit lifestyle surfaces.",
    image: "/img/look-lifestyle.webp",
    alt: "Contemporary lifestyle jewellery styling",
    tags: ["Pendants", "Daily wear", "Social"],
    icon: "wb_sunny",
    imgClass: "object-cover object-[50%_30%]",
  },
  closeup: {
    key: "closeup",
    label: "Close-up Detail",
    desc: "Focused jewellery detail with a premium editorial crop.",
    image: "/img/look-closeup.webp",
    alt: "Close-up editorial crop of gold jhumka",
    tags: ["Earrings", "Detail", "Editorial"],
    icon: "center_focus_strong",
    imgClass: "object-cover object-[50%_30%]",
  },
};

export const FALLBACK_STYLES: Style[] = [
  { key: "white", label: "Marketplace white", desc: STYLE_ASSETS.white.desc, available: true },
  { key: "studio", label: "Studio", desc: STYLE_ASSETS.studio.desc, available: true },
  { key: "macro", label: "Macro", desc: STYLE_ASSETS.macro.desc, available: true },
  { key: "flatlay", label: "Flat lay", desc: STYLE_ASSETS.flatlay.desc, available: true },
  { key: "showroom", label: "Shop display", desc: STYLE_ASSETS.showroom.desc, available: true },
  { key: "bridal", label: "Indian bridal", desc: STYLE_ASSETS.bridal.desc, available: false },
  { key: "lifestyle", label: "Modern wear", desc: STYLE_ASSETS.lifestyle.desc, available: false },
  { key: "closeup", label: "Close-up", desc: STYLE_ASSETS.closeup.desc, available: false },
];

export const FORMAT_META: Record<string, { title: string; ratio: string; boxClass: string }> = {
  catalogue: { title: "Catalogue", ratio: "3:4", boxClass: "w-10 h-14" },
  square: { title: "Instagram Square", ratio: "1:1", boxClass: "w-12 h-12" },
  landscape: { title: "Lookbook", ratio: "16:9", boxClass: "w-16 h-9" },
  story: { title: "Story", ratio: "9:16", boxClass: "w-8 h-14" },
};

export function aspectClassForFormat(formatKey: string | undefined): string {
  switch (formatKey) {
    case "catalogue":
      return "aspect-[3/4] max-w-lg mx-auto";
    case "square":
      return "aspect-square max-w-xl mx-auto";
    case "landscape":
      return "aspect-video";
    case "story":
      return "aspect-[9/16] max-w-sm mx-auto";
    default:
      return "aspect-[4/3]";
  }
}

export const HERO_BEFORE_IMG = "/img/hero-2.webp";
export const HERO_AFTER_IMG = "/img/hero-4.webp";

export interface StudioProfilePrefs {
  businessName: string;
  businessType: string;
  country: string;
  primaryUseCase: string;
  currency: "INR" | "USD";
  language: string;
  onboardingDone: boolean;
}

const PREFS_KEY = "zevar_studio_prefs_v1";

export const DEFAULT_PREFS: StudioProfilePrefs = {
  businessName: "",
  businessType: "Retailer",
  country: "India",
  primaryUseCase: "Website catalogue",
  currency: "INR",
  language: "English",
  onboardingDone: false,
};

export function loadStudioPrefs(): StudioProfilePrefs {
  try {
    const raw = localStorage.getItem(PREFS_KEY);
    if (!raw) return DEFAULT_PREFS;
    return { ...DEFAULT_PREFS, ...(JSON.parse(raw) as Partial<StudioProfilePrefs>) };
  } catch {
    return DEFAULT_PREFS;
  }
}

export function saveStudioPrefs(patch: Partial<StudioProfilePrefs>): StudioProfilePrefs {
  const next = { ...loadStudioPrefs(), ...patch };
  try {
    localStorage.setItem(PREFS_KEY, JSON.stringify(next));
  } catch {
    /* ignore storage errors */
  }
  return next;
}
