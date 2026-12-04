// Hero photo carousel (crossfade) and the horizontal "looks" rail. No dependencies.
import { h } from "./ui.js";

export function initCarousel(root, { dotsHost, prev, next, captionEl, interval = 6500 }) {
  const slides = [...root.querySelectorAll(".slide")];
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let index = 0;
  let timer = null;
  let userActed = false;

  const dots = slides.map((_, i) => {
    const b = h("button", { type: "button", "aria-label": `Photo ${i + 1} of ${slides.length}`, onclick: () => { userActed = true; go(i); restart(); } });
    dotsHost.append(b);
    return b;
  });

  function go(i) {
    index = (i + slides.length) % slides.length;
    slides.forEach((s, n) => {
      s.classList.toggle("is-active", n === index);
      s.setAttribute("aria-hidden", String(n !== index));
      const img = s.querySelector("img");
      if (n === index && img && img.loading === "lazy") img.loading = "eager";
    });
    dots.forEach((d, n) => (n === index ? d.setAttribute("aria-current", "true") : d.removeAttribute("aria-current")));
    if (captionEl) captionEl.textContent = slides[index].dataset.caption || "";
    root.setAttribute("aria-live", userActed ? "polite" : "off");
  }

  function stop() { clearInterval(timer); timer = null; }
  function restart() {
    stop();
    if (!reduce && !userActed) timer = setInterval(() => go(index + 1), interval);
  }

  prev.addEventListener("click", () => { userActed = true; go(index - 1); stop(); });
  next.addEventListener("click", () => { userActed = true; go(index + 1); stop(); });
  root.addEventListener("keydown", (e) => {
    if (e.key === "ArrowLeft") { userActed = true; go(index - 1); stop(); }
    if (e.key === "ArrowRight") { userActed = true; go(index + 1); stop(); }
  });

  // swipe
  let startX = null;
  root.addEventListener("pointerdown", (e) => { startX = e.clientX; });
  root.addEventListener("pointerup", (e) => {
    if (startX == null) return;
    const dx = e.clientX - startX;
    startX = null;
    if (Math.abs(dx) > 40) { userActed = true; go(index + (dx < 0 ? 1 : -1)); stop(); }
  });
  root.addEventListener("mouseenter", stop);
  root.addEventListener("mouseleave", restart);
  document.addEventListener("visibilitychange", () => (document.hidden ? stop() : restart()));

  go(0);
  restart();
}

export function initRail(rail, prev, next) {
  const step = () => Math.max(rail.clientWidth * 0.85, 240);
  const update = () => {
    prev.disabled = rail.scrollLeft < 8;
    next.disabled = rail.scrollLeft + rail.clientWidth >= rail.scrollWidth - 8;
  };
  prev.addEventListener("click", () => rail.scrollBy({ left: -step(), behavior: "smooth" }));
  next.addEventListener("click", () => rail.scrollBy({ left: step(), behavior: "smooth" }));
  rail.addEventListener("scroll", update, { passive: true });
  addEventListener("resize", update);
  rail.addEventListener("keydown", (e) => {
    if (e.key === "ArrowRight") { e.preventDefault(); next.click(); }
    if (e.key === "ArrowLeft") { e.preventDefault(); prev.click(); }
  });
  requestAnimationFrame(update);
}
