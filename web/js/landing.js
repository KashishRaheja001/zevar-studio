import { api, auth } from "./api.js";
import { openAuth } from "./auth-dialog.js";
import { initCarousel, initRail } from "./carousel.js";
import { createCompare, imageLayer } from "./compare.js";
import { $, $$, brandMark, h, inr, plural } from "./ui.js";
import { initThemePicker } from "./theme.js";

// Sample photography for each look (real stock photos, see docs/IMAGE-CREDITS.md). Labels come from the API when available.
const LOOK_ART = {
  white: ["/img/look-white.webp", "Kundan necklace and earring set on a pure white background with a soft shadow"],
  studio: ["/img/look-studio.webp", "Gold necklaces with pendants on a white marble surface"],
  macro: ["/img/look-macro.webp", "Close-up of rings resting on a dark velvet box"],
  flatlay: ["/img/look-flatlay.webp", "Bridal jewellery flat lay with pearls and crystals on fabric"],
  bridal: ["/img/look-bridal.webp", "Indian bride in a red and gold outfit wearing a bridal necklace"],
  lifestyle: ["/img/look-lifestyle.webp", "Layered gold necklaces worn with a white top"],
  showroom: ["/img/look-showroom.webp", "Gold jewellery displayed on black stands in a jewellery store"],
  closeup: ["/img/look-closeup.webp", "Gold jhumka earring on a woman's ear"],
};
const FALLBACK_LOOKS = [
  { key: "white", label: "Marketplace white", desc: "Pure white background for Amazon, Flipkart, Meesho" },
  { key: "studio", label: "Studio", desc: "Clean studio product shot" },
  { key: "macro", label: "Macro", desc: "Extreme detail, piece only" },
  { key: "flatlay", label: "Flat lay", desc: "Top-down on a styled surface" },
  { key: "bridal", label: "Indian bridal", desc: "Traditional bridal editorial" },
  { key: "lifestyle", label: "Modern wear", desc: "Contemporary lifestyle styling" },
  { key: "showroom", label: "Shop display", desc: "In-store display presentation" },
  { key: "closeup", label: "Close-up", desc: "Tight crop on the detail" },
];

let config = null;

function renderLooks(styles) {
  // Looks that need the AI renderer stay visible, after the ones customers can use today, marked "Coming soon".
  const shown = styles.filter((s) => LOOK_ART[s.key]);
  shown.sort((a, b) => (b.available !== false) - (a.available !== false));
  $("#look-rail").replaceChildren(...shown.map((s) => {
    const [src, alt] = LOOK_ART[s.key];
    return h("li", { class: "look" },
      h("img", { src, alt, width: "900", height: "1200", loading: "lazy", decoding: "async" }),
      s.available === false ? h("span", { class: "soon" }, "Coming soon") : null,
      h("div", { class: "look-text" }, h("h3", {}, s.label), h("p", {}, s.desc)));
  }));
}

function priceCell(p) {
  return h("td", { class: "price" },
    p.list_price_inr ? h("s", { class: "was", "aria-label": `Original price ${inr(p.list_price_inr)}` }, inr(p.list_price_inr)) : null,
    h("span", {}, inr(p.amount_inr)),
    p.discount_pct ? h("small", { class: "off-tag" }, `Save ${p.discount_pct}%`) : null);
}

function renderPricing(cfg) {
  const popular = cfg.packages.find((p) => /most/i.test(p.badge || ""));
  $("#price-body").replaceChildren(...cfg.packages.map((p) => h("tr", { class: p === popular ? "popular" : "" },
    h("td", { class: "pack" }, p.name, p.badge ? h("small", {}, p.badge) : null),
    h("td", {}, plural(p.credits, "credit", "credits")),
    h("td", {}, `${inr(p.amount_inr / p.credits)} each`),
    priceCell(p),
    h("td", { class: "buy" }, h("button", { class: p === popular ? "btn small" : "btn secondary small", type: "button", "data-start": "" }, "Get started")),
  )));
  const free = cfg.signup_credits > 0;
  $("#free-note").textContent = free ? `New accounts start with ${plural(cfg.signup_credits, "free credit", "free credits")}, no card needed.` : "";
  // The operator can switch the top bar off, or write their own text, in Admin > Settings.
  const promo = $(".promo");
  if (promo) promo.hidden = cfg.promo_enabled === false;
  $("#promo-text").textContent = cfg.promo_text
    || (free ? `Your first ${plural(cfg.signup_credits, "photo is", "photos are")} free. No card needed.` : "Catalogue-grade photos from a single phone photo.");
  if (cfg.hero_title) $("#hero-title").textContent = cfg.hero_title;
  if (cfg.hero_text) $("#hero-text").textContent = cfg.hero_text;
  if (!free) $$("[data-start]").forEach((n) => { if (n.textContent === "Try it free") n.textContent = "Get started"; });
}

async function renderWork() {
  let data;
  try { data = await api.showcase(); } catch { return; }
  const items = (data.images || []).filter((i) => i.display_url).slice(0, 6);
  if (!items.length) return;
  $("#work-grid").replaceChildren(...items.map((i) => createCompare({
    before: imageLayer(i.input_url, "Original photo"), after: imageLayer(i.display_url, "Finished photo"),
    beforeLabel: "Original", afterLabel: "Finished", start: 50, aria: "Compare the original with the finished photo",
  }).el));
  $("#work").hidden = false;
}

function goStudio() { location.href = "/studio.html"; }

function start(mode) {
  if (auth.token) { goStudio(); return; }
  openAuth({ brand: config?.brand, signupCredits: config?.signup_credits, mode, onAuthed: goStudio });
}

async function main() {
  initThemePicker();
  $("[data-mark]").append(brandMark());
  try { config = await api.config(); } catch { config = null; }

  if (config) {
    document.title = `${config.brand} — Catalogue photos of your jewellery from one phone photo`;
    $$("[data-brand]").forEach((n) => { n.textContent = config.brand; });
    renderPricing(config);
  }
  renderLooks(config ? config.styles : FALLBACK_LOOKS);
  initRail($("#look-rail"), $("#rail-prev"), $("#rail-next"));

  const root = $("#hero-carousel");
  initCarousel(root, { dotsHost: $("#hero-dots"), prev: $("[data-prev]"), next: $("[data-next]"), captionEl: $("#hero-caption") });
  renderWork();

  document.addEventListener("click", (e) => {
    const t = e.target.closest("[data-start], [data-login]");
    if (!t) return;
    start(t.hasAttribute("data-login") ? "login" : "signup");
  });

  // Sent here by the studio when the session expired or is missing.
  if (new URLSearchParams(location.search).has("login") && !auth.token) start("login");

  if (auth.token) {
    $$("[data-login]").forEach((n) => n.remove());
    $$("[data-start]").forEach((n) => { if (n.id === "hero-cta" || n.closest(".nav-right")) n.textContent = "Open studio"; });
  }
}

main();
