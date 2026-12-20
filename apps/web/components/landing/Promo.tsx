"use client";
import { useSite } from "@/lib/site";
import { plural } from "@/lib/format";

/** Thin top bar. The operator can switch it off or write their own text in Admin > Settings. */
export function Promo() {
  const { config } = useSite();
  if (config && config.promo_enabled === false) return null;
  const free = (config?.signup_credits ?? 3) > 0;
  const text = config?.promo_text
    || (free ? `Your first ${plural(config?.signup_credits ?? 3, "photo is", "photos are")} free. No card needed.` : "Catalogue-grade photos from a single phone photo.");
  return <div className="promo"><span id="promo-text">{text}</span></div>;
}

export function HeroTitle() {
  const { config } = useSite();
  return <h1 id="hero-title">{config?.hero_title || "Shot at the counter. Printed like a catalogue."}</h1>;
}

export function HeroText() {
  const { config } = useSite();
  return <p className="lede" id="hero-text">{config?.hero_text || "Upload a phone photo of any piece. We rebuild the scene around it, and the stones, the metal and the design stay exactly as they are."}</p>;
}
