"use client";
import { useCallback, useEffect, useRef, useState } from "react";

const SLIDES = [
  { src: "/img/hero-2.webp", w: 1000, h: 1250, caption: "Temple gold on a bust", alt: "Layered gold temple necklaces on a black bust against a maroon backdrop, with matching earrings" },
  { src: "/img/hero-3.webp", w: 1000, h: 1500, caption: "Bridal set, studio light", alt: "Indian bride in a beige and gold outfit wearing a gold necklace set, maang tikka and bangles" },
  { src: "/img/hero-4.webp", w: 1100, h: 786, caption: "Polki and emerald", alt: "Polki and kundan necklace with green stones on a gold and grey backdrop" },
];

const Arrow = ({ d }: { d: string }) => (
  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={d} /></svg>
);

/** Hero photo carousel (crossfade). Autoplays until the visitor touches it; respects reduced motion. */
export function HeroCarousel() {
  const [index, setIndex] = useState(0);
  const [userActed, setUserActed] = useState(false);
  const [paused, setPaused] = useState(false);
  const startX = useRef<number | null>(null);
  const [reduce, setReduce] = useState(true);   // assume reduced until we know, so nothing animates before mount

  useEffect(() => { setReduce(matchMedia("(prefers-reduced-motion: reduce)").matches); }, []);

  const go = useCallback((i: number, byUser = true) => {
    setIndex((i + SLIDES.length) % SLIDES.length);
    if (byUser) setUserActed(true);
  }, []);

  useEffect(() => {
    if (reduce || userActed || paused) return;
    const t = setInterval(() => setIndex((i) => (i + 1) % SLIDES.length), 6500);
    const onVis = () => setPaused(document.hidden);
    document.addEventListener("visibilitychange", onVis);
    return () => { clearInterval(t); document.removeEventListener("visibilitychange", onVis); };
  }, [reduce, userActed, paused]);

  return (
    <div className="hero-show">
      <div className="arch-frame">
        <div className="carousel" role="region" aria-roledescription="carousel" aria-label="Sample jewellery photography" aria-live={userActed ? "polite" : "off"}
          tabIndex={-1}
          onMouseEnter={() => setPaused(true)} onMouseLeave={() => setPaused(false)}
          onKeyDown={(e) => { if (e.key === "ArrowLeft") go(index - 1); if (e.key === "ArrowRight") go(index + 1); }}
          onPointerDown={(e) => { startX.current = e.clientX; }}
          onPointerUp={(e) => {
            if (startX.current == null) return;
            const dx = e.clientX - startX.current;
            startX.current = null;
            if (Math.abs(dx) > 40) go(index + (dx < 0 ? 1 : -1));
          }}>
          {SLIDES.map((s, n) => (
            <figure key={s.src} className={`slide${n === index ? " is-active" : ""}`} aria-hidden={n !== index}>
              <img src={s.src} width={s.w} height={s.h} alt={s.alt} loading={n === 0 ? "eager" : "lazy"} fetchPriority={n === 0 ? "high" : undefined} />
            </figure>
          ))}
        </div>
      </div>
      <div className="car-ui">
        <button className="car-btn" type="button" aria-label="Previous photo" onClick={() => go(index - 1)}><Arrow d="M15 5l-7 7 7 7" /></button>
        <div className="dots" role="group" aria-label="Choose photo">
          {SLIDES.map((_, n) => (
            <button key={n} type="button" aria-label={`Photo ${n + 1} of ${SLIDES.length}`} aria-current={n === index ? "true" : undefined} onClick={() => go(n)} />
          ))}
        </div>
        <button className="car-btn" type="button" aria-label="Next photo" onClick={() => go(index + 1)}><Arrow d="M9 5l7 7-7 7" /></button>
      </div>
      <p className="car-caption"><span id="hero-caption">{SLIDES[index].caption}</span> <span className="muted-gold">Sample photography</span></p>
    </div>
  );
}
