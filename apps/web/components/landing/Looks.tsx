"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { useSite } from "@/lib/site";
import type { Style } from "@/lib/types";

// Sample photography for each look (stock photos, see docs/IMAGE-CREDITS.md).
const LOOK_ART: Record<string, [string, string]> = {
  white: ["/img/look-white.webp", "Kundan necklace and earring set on a pure white background with a soft shadow"],
  studio: ["/img/look-studio.webp", "Gold necklaces with pendants on a white marble surface"],
  macro: ["/img/look-macro.webp", "Close-up of rings resting on a dark velvet box"],
  flatlay: ["/img/look-flatlay.webp", "Bridal jewellery flat lay with pearls and crystals on fabric"],
  bridal: ["/img/look-bridal.webp", "Indian bride in a red and gold outfit wearing a bridal necklace"],
  lifestyle: ["/img/look-lifestyle.webp", "Layered gold necklaces worn with a white top"],
  showroom: ["/img/look-showroom.webp", "Gold jewellery displayed on black stands in a jewellery store"],
  closeup: ["/img/look-closeup.webp", "Gold jhumka earring on a woman's ear"],
};

const FALLBACK: Style[] = [
  { key: "white", label: "Marketplace white", desc: "Pure white background for Amazon, Flipkart, Meesho", available: true },
  { key: "studio", label: "Studio", desc: "Clean studio product shot", available: true },
  { key: "macro", label: "Macro", desc: "Extreme detail, piece only", available: true },
  { key: "flatlay", label: "Flat lay", desc: "Top-down on a styled surface", available: true },
  { key: "bridal", label: "Indian bridal", desc: "Traditional bridal editorial", available: false },
  { key: "lifestyle", label: "Modern wear", desc: "Contemporary lifestyle styling", available: false },
  { key: "showroom", label: "Shop display", desc: "In-store display presentation", available: true },
  { key: "closeup", label: "Close-up", desc: "Tight crop on the detail", available: false },
];

const Arrow = ({ d }: { d: string }) => (
  <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={d} /></svg>
);

/** The looks rail. Looks that need the AI renderer stay visible, after the ones customers can use today, marked "Coming soon". */
export function LooksRail() {
  const { config } = useSite();
  const rail = useRef<HTMLUListElement>(null);
  const [atStart, setAtStart] = useState(true);
  const [atEnd, setAtEnd] = useState(false);

  const styles = (config ? config.styles : FALLBACK).filter((s) => LOOK_ART[s.key]);
  styles.sort((a, b) => Number(b.available !== false) - Number(a.available !== false));

  const update = useCallback(() => {
    const el = rail.current;
    if (!el) return;
    setAtStart(el.scrollLeft < 8);
    setAtEnd(el.scrollLeft + el.clientWidth >= el.scrollWidth - 8);
  }, []);
  useEffect(() => {
    update();
    addEventListener("resize", update);
    return () => removeEventListener("resize", update);
  }, [update, config]);

  const scroll = (dir: 1 | -1) => {
    const el = rail.current;
    if (el) el.scrollBy({ left: dir * Math.max(el.clientWidth * 0.85, 240), behavior: "smooth" });
  };

  return (
    <div className="rail-wrap">
      <button className="rail-btn" type="button" aria-label="Previous looks" disabled={atStart} onClick={() => scroll(-1)}><Arrow d="M15 5l-7 7 7 7" /></button>
      <ul className="rail" ref={rail} tabIndex={0} aria-label="Looks, scroll sideways" onScroll={update}
        onKeyDown={(e) => {
          if (e.key === "ArrowRight") { e.preventDefault(); scroll(1); }
          if (e.key === "ArrowLeft") { e.preventDefault(); scroll(-1); }
        }}>
        {styles.map((s) => {
          const [src, alt] = LOOK_ART[s.key];
          return (
            <li className="look" key={s.key}>
              <img src={src} alt={alt} width={900} height={1200} loading="lazy" decoding="async" />
              {s.available === false ? <span className="soon">Coming soon</span> : null}
              <div className="look-text"><h3>{s.label}</h3><p>{s.desc}</p></div>
            </li>
          );
        })}
      </ul>
      <button className="rail-btn" type="button" aria-label="Next looks" disabled={atEnd} onClick={() => scroll(1)}><Arrow d="M9 5l7 7-7 7" /></button>
    </div>
  );
}
