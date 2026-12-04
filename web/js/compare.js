// Before/after slider. Pass nodes for the two layers (images or SVG). Keyboard accessible via a hidden range input.
import { h } from "./ui.js";

const SVG_NS = "http://www.w3.org/2000/svg";

export function createCompare({ before, after, beforeLabel = "Your photo", afterLabel = "Finished", start = 50, className = "", aria = "Compare before and after" }) {
  const root = h("div", { class: `compare ${className}` });
  const input = h("input", { type: "range", min: "0", max: "100", step: "0.5", value: String(start), "aria-label": aria });
  const set = (v) => root.style.setProperty("--pos", `${v}%`);
  set(start);
  input.addEventListener("input", () => set(input.value));

  const grip = document.createElementNS(SVG_NS, "svg");
  grip.setAttribute("viewBox", "0 0 24 24");
  grip.setAttribute("width", "18");
  grip.setAttribute("height", "18");
  grip.innerHTML = '<path d="M9 6l-6 6 6 6M15 6l6 6-6 6" fill="none" stroke="#4a0e25" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>';

  root.append(
    h("div", { class: "layer before" }, before),
    h("div", { class: "layer after" }, after),
    h("div", { class: "bar" }),
    h("span", { class: "tag l" }, beforeLabel),
    h("span", { class: "tag r" }, afterLabel),
    input,
    h("div", { class: "grip" }, grip),
  );

  return {
    el: root,
    // animate the reveal once (used by the hero); respects reduced motion
    reveal(from = 100, to = 50, ms = 1500) {
      if (matchMedia("(prefers-reduced-motion: reduce)").matches) { input.value = String(to); set(to); return; }
      const t0 = performance.now();
      input.value = String(from); set(from);
      const tick = (t) => {
        const p = Math.min(1, (t - t0) / ms);
        const e = 1 - Math.pow(1 - p, 3);
        const v = from + (to - from) * e;
        if (!root.dataset.touched) { input.value = String(v); set(v); }
        if (p < 1 && !root.dataset.touched) requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
      input.addEventListener("pointerdown", () => { root.dataset.touched = "1"; }, { once: true });
    },
  };
}

export function imageLayer(src, alt = "") {
  return h("img", { src, alt, loading: "lazy", decoding: "async", draggable: "false" });
}
