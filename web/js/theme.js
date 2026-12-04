// Look picker (landing page). The look itself is applied by theme-boot.js; this only draws the control.
// To ship one fixed look to customers, delete the `import "./theme.js"` line in landing.js and
// set the default in theme-boot.js (var pick = "pearl").
import { h } from "./ui.js";

function swatches(colors) {
  return h("span", { class: "sw", "aria-hidden": "true" }, colors.map((c) => h("i", { style: `background:${c}` })));
}

export function initThemePicker() {
  const themes = window.ZEVAR_THEMES;
  if (!themes || !window.ZEVAR_THEME_APPLY || window.ZEVAR_THEME_LOCKED) return;   // the operator can hide the picker in Admin > Settings
  let current = window.ZEVAR_THEME_CURRENT();

  const trigger = h("button", { type: "button", "aria-haspopup": "true", "aria-expanded": "false" },
    h("span", { class: "dot", "aria-hidden": "true" }), h("span", { class: "t" }, "Look: "), h("b", {}, themes[current].name));
  const list = h("ul", { role: "radiogroup", "aria-label": "Website look", hidden: true });
  const root = h("div", { class: "theme-picker" }, list, trigger);

  const paint = () => {
    trigger.lastChild.textContent = themes[current].name;
    trigger.firstChild.style.setProperty("--sw", themes[current].sw[1]);
    list.querySelectorAll("button").forEach((b) => b.setAttribute("aria-checked", String(b.dataset.id === current)));
  };
  const close = () => { list.hidden = true; trigger.setAttribute("aria-expanded", "false"); };

  for (const [id, t] of Object.entries(themes)) {
    const b = h("button", { type: "button", role: "radio", dataset: { id }, "aria-checked": "false" },
      swatches(t.sw), h("b", {}, t.name), h("span", { class: "d" }, t.desc));
    b.addEventListener("click", () => { current = window.ZEVAR_THEME_APPLY(id); paint(); close(); });
    list.append(h("li", {}, b));
  }
  trigger.addEventListener("click", () => {
    const open = list.hidden;
    list.hidden = !open;
    trigger.setAttribute("aria-expanded", String(open));
    if (open) list.querySelector('[aria-checked="true"]')?.focus();
  });
  document.addEventListener("click", (e) => { if (!root.contains(e.target)) close(); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !list.hidden) { close(); trigger.focus(); } });
  paint();
  document.body.append(root);
}
