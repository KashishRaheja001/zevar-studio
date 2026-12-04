import { api, auth } from "./api.js";
import { $, $$, brandMark, h, inr, timeAgo, toast } from "./ui.js";

let config;

function showView(name) {
  $("#msg").hidden = true;
  $$("[data-view]").forEach((s) => { s.hidden = s.dataset.view !== name; });
  $$("[data-nav]").forEach((a) => { if (a.dataset.nav === name) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current"); });
  ({ overview, orders, users, jobs, prompts, tickets, pricing, settings }[name] || overview)();
}

async function guard(fn) { try { return await fn(); } catch (e) { toast(e.message, "error"); } }

async function overview() {
  const s = await guard(api.admin.stats);
  if (!s) return;
  const items = [
    ["Users", s.users_total], ["New this week", s.signups_7d], ["Photos made", s.jobs_total], ["Photos this week", s.jobs_7d],
    ["Failed this week", s.failed_7d], ["Working now", s.active_now], ["Revenue", inr(s.revenue_inr)], ["Average time", `${Math.round(s.avg_duration_s)} s`],
  ];
  $("#stats").replaceChildren(...items.map(([k, v]) => h("div", { class: "stat" }, h("b", {}, String(v)), h("span", {}, k))));
  $("#providers").replaceChildren(h("p", { class: "muted" }, s.providers.map((p) => `${p.provider}: ${p.n}`).join("  ·  ") || "No photos yet."));
  providerPanel();
}

async function providerPanel() {
  const p = await guard(api.admin.provider);
  if (!p) return;
  const rows = [
    ["Active chain", p.chain.join(" → ")],
    ["Gemini image model", `${p.models.gemini_image}${p.configured.gemini ? "" : " (no key)"}`],
    ["fal model", `${p.models.fal}${p.configured.fal ? "" : " (no key)"}`],
    ["Match check", p.qa_active ? `On (${p.models.gemini_qa})` : "Off"],
  ];
  for (const [name, hth] of Object.entries(p.health)) {
    rows.push([`${name} so far`, `${hth.ok} ok, ${hth.failed} failed${hth.last_error ? `. Last error: ${hth.last_error}` : ""}`]);
  }
  $("#provider").replaceChildren(
    p.warning ? h("p", { class: "tag-bad", role: "status" }, p.warning) : h("p", { class: "tag-ok" }, "Real image model is active."),
    h("div", { class: "stats" }, ...rows.map(([k, v]) => h("div", { class: "stat" }, h("b", { style: "font-size:var(--t-l)" }, v), h("span", {}, k)))),
  );
}

async function users(q = "") {
  const rows = await guard(() => api.admin.users(q));
  if (!rows) return;
  $("#users-body").replaceChildren(...rows.map((u) => h("tr", {},
    h("td", {}, u.email, u.is_admin ? h("span", { class: "muted" }, " (admin)") : null, u.suspended ? h("span", { class: "tag-bad" }, " suspended") : null),
    h("td", {}, String(u.credits)), h("td", {}, String(u.jobs)), h("td", {}, timeAgo(u.created_at)),
    h("td", {}, h("div", { class: "acts" },
      h("button", { class: "btn secondary small", type: "button", onclick: async () => {
        const raw = prompt(`Credits to add to ${u.email} (negative to remove):`, "5");
        const n = Number(raw);
        if (!raw || !Number.isInteger(n) || n === 0) return;
        const r = await guard(() => api.admin.grant(u.id, n, "admin"));
        if (r) { toast(`${u.email} now has ${r.credits} credits.`); users($("#user-search").q.value); }
      } }, "Add credits"),
      h("button", { class: "btn ghost small", type: "button", onclick: async () => {
        if (await guard(() => api.admin.suspend(u.id, !u.suspended))) users($("#user-search").q.value);
      } }, u.suspended ? "Unsuspend" : "Suspend"),
      h("button", { class: "btn ghost small", type: "button", onclick: async () => {
        const r = await guard(() => api.admin.resetLink(u.id));
        if (r) prompt(`Password link for ${u.email} (valid for one hour${r.emailed ? "; also emailed to them" : ""}). Copy it and send it on WhatsApp:`, r.reset_link);
      } }, "Password link"),
      h("button", { class: "btn ghost small", type: "button", onclick: async () => {
        const typed = prompt(`This permanently deletes ${u.email}, their photos and their ${u.credits} remaining credits.
Type their email to confirm:`);
        if (typed && typed.trim().toLowerCase() === u.email.toLowerCase()) {
          if (await guard(() => api.admin.deleteUser(u.id))) { toast("User deleted."); users($("#user-search").q.value); }
        }
      } }, "Delete")))))
  );
}

async function orders() {
  const rows = await guard(() => api.admin.orders($("#order-filter").status.value));
  if (!rows) return;
  const cls = { awaiting_payment: "tag-bad", paid: "tag-ok" };
  $("#orders-body").replaceChildren(...(rows.length ? rows.map((o) => h("tr", {},
    h("td", {}, o.email || "(deleted)"), h("td", {}, o.package_key || "–"), h("td", {}, String(o.credits)), h("td", {}, inr(o.amount_inr)),
    h("td", {}, h("span", { class: cls[o.status] || "" }, o.status.replace("_", " ")), o.payment_id ? h("br") : null, o.payment_id ? h("span", { class: "muted" }, o.payment_id) : null),
    h("td", {}, timeAgo(o.created_at)),
    h("td", {}, o.status === "awaiting_payment" ? h("div", { class: "acts" },
      h("button", { class: "btn small", type: "button", onclick: async () => {
        if (!confirm(`Add ${o.credits} credits to ${o.email} for ${inr(o.amount_inr)}? Only do this after the money has arrived.`)) return;
        if (await guard(() => api.admin.approveOrder(o.id))) { toast("Credits added."); orders(); }
      } }, "Approve"),
      h("button", { class: "btn ghost small", type: "button", onclick: async () => { if (await guard(() => api.admin.rejectOrder(o.id))) orders(); } }, "Reject")) : null)))
    : [h("tr", {}, h("td", { colspan: "7", class: "muted" }, "Nothing here."))]));
}

async function jobs() {
  const rows = await guard(() => api.admin.jobs($("#job-filter").status.value));
  if (!rows) return;
  $("#jobs-body").replaceChildren(...rows.map((j) => {
    let qa = null;
    try { qa = j.qa_json ? JSON.parse(j.qa_json) : null; } catch { /* ignore */ }
    return h("tr", {},
      h("td", {}, h("img", { src: j.output_thumb_url || j.input_url, alt: "", loading: "lazy" })),
      h("td", {}, j.email, h("br"), h("span", { class: "muted" }, timeAgo(j.created_at))),
      h("td", {}, `${j.jewellery_type} · ${j.style}`, h("br"), h("span", { class: "muted" }, `${j.output_format} · ${j.quality}`)),
      h("td", {}, h("span", { class: j.status === "failed" ? "tag-bad" : j.status === "completed" ? "tag-ok" : "" }, j.status),
        h("br"), h("span", { class: "muted" }, [j.provider, j.duration_s ? `${Math.round(j.duration_s)} s` : null, qa && qa.score != null ? `match ${qa.score}/10` : null].filter(Boolean).join(" · ")),
        j.error_message ? h("br") : null, j.error_message ? h("span", { class: "muted" }, j.error_message) : null),
      h("td", {}, j.status === "completed" ? h("button", { class: "btn ghost small", type: "button", onclick: async () => {
        if (await guard(() => api.admin.feature(j.id, !j.featured))) { toast(j.featured ? "Removed from the landing page." : "Featured on the landing page."); jobs(); }
      } }, j.featured ? "Unfeature" : "Feature") : null));
  }));
}

/* ---- prompts ---- */
async function prompts() {
  if (!config) config = await api.config();
  const fill = (sel, items) => { if (!sel.options.length) sel.replaceChildren(...items.map((i) => h("option", { value: i.key }, i.label))); };
  fill($("#p-type"), config.jewellery_types); fill($("#p-style"), config.styles); fill($("#p-format"), config.formats);
  await loadPrompt();
}

async function loadPrompt() {
  const list = await guard(api.admin.prompts);
  if (!list) return;
  const t = $("#p-type").value, s = $("#p-style").value;
  const p = list.find((x) => x.jewellery_type === t && x.style === s);
  $("#p-text").value = p.scene_text;
  $("#p-state").textContent = p.overridden ? `(custom, version ${p.version})` : "(default)";
  $("#p-full").hidden = true;
}

/* ---- tickets ---- */
async function tickets() {
  const rows = await guard(api.admin.tickets);
  if (!rows) return;
  $("#tickets").replaceChildren(...(rows.length ? rows.map((t) => h("div", { class: "ticket" },
    h("p", {}, h("b", {}, t.email), ` · ${timeAgo(t.created_at)} · `, h("span", { class: t.status === "open" ? "tag-bad" : "tag-ok" }, t.status)),
    h("p", {}, t.message),
    t.status === "open" ? h("div", { class: "acts" },
      h("button", { class: "btn small", type: "button", onclick: async () => { if (await guard(() => api.admin.resolveTicket(t.id, true, "Credit returned"))) tickets(); } }, "Return credit"),
      h("button", { class: "btn secondary small", type: "button", onclick: async () => { if (await guard(() => api.admin.resolveTicket(t.id, false, "Reviewed, no refund"))) tickets(); } }, "Close without refund"))
      : h("p", { class: "muted" }, t.resolution || ""))) : [h("p", { class: "muted" }, "No reports yet.")]));
}

/* ---- pricing: credit packs, with an optional original price for a "sale" look ---- */
let packRows = [];

const THEME_NAMES = { royal: "Royal: wine, gold, ivory", pearl: "Pearl: modern white and sapphire", blush: "Blush: rose gold on cream", emerald: "Emerald: mint white and emerald" };

function packInput(row, field, attrs = {}) {
  const input = h("input", { value: row[field] ?? "", ...attrs });
  input.addEventListener("input", () => { row[field] = attrs.type === "number" ? input.value : input.value; paintPackMath(); });
  return input;
}

function packCheck(row, field) {
  const box = h("input", { type: "checkbox" });
  box.checked = !!row[field];
  box.addEventListener("change", () => { row[field] = box.checked; });
  return box;
}

function paintPackMath() {
  $$("#packs-body tr").forEach((tr, i) => {
    const r = packRows[i];
    if (!r) return;
    const price = Number(r.amount_inr), credits = Number(r.credits), listed = Number(r.list_price_inr);
    const per = price > 0 && credits > 0 ? inr(price / credits) : "–";
    const off = listed > price && price > 0 ? ` · ${Math.round((1 - price / listed) * 100)}% off` : "";
    tr.querySelector("[data-math]").textContent = per + off;
  });
}

function renderPacks() {
  $("#packs-body").replaceChildren(...packRows.map((r, i) => h("tr", {},
    h("td", {}, packInput(r, "name", { maxlength: "40", "aria-label": "Pack name" })),
    h("td", {}, packInput(r, "credits", { type: "number", min: "1", style: "width:5.5rem", "aria-label": "Credits" })),
    h("td", {}, packInput(r, "amount_inr", { type: "number", min: "1", style: "width:6.5rem", "aria-label": "Selling price" })),
    h("td", {}, packInput(r, "list_price_inr", { type: "number", min: "1", style: "width:6.5rem", placeholder: "none", "aria-label": "Original price" })),
    h("td", {}, packInput(r, "badge", { maxlength: "40", placeholder: "e.g. Most chosen", "aria-label": "Badge" })),
    h("td", {}, packCheck(r, "intro")), h("td", {}, packCheck(r, "active")),
    h("td", { "data-math": "", class: "muted" }),
    h("td", {}, h("div", { class: "acts" },
      h("button", { class: "btn ghost small", type: "button", "aria-label": "Move up", disabled: i === 0, onclick: () => { [packRows[i - 1], packRows[i]] = [packRows[i], packRows[i - 1]]; renderPacks(); } }, "↑"),
      h("button", { class: "btn ghost small", type: "button", "aria-label": "Move down", disabled: i === packRows.length - 1, onclick: () => { [packRows[i + 1], packRows[i]] = [packRows[i], packRows[i + 1]]; renderPacks(); } }, "↓"),
      h("button", { class: "btn ghost small", type: "button", "aria-label": "Remove pack", onclick: () => { packRows.splice(i, 1); renderPacks(); } }, "Remove")))
  )));
  paintPackMath();
}

async function pricing() {
  const v = await guard(api.admin.site);
  if (!v) return;
  packRows = v.packs.map((p) => ({ ...p }));
  renderPacks();
}

/* ---- settings: payment details, look, text, switches ---- */
const SETTINGS_GROUPS = [
  { title: "Payments", hint: "Shown to customers when they tap Buy credits. They pay your UPI id, send you the screenshot, and you add credits in Users.", fields: [
    ["pay_upi_id", "Your UPI id", "text", "name@bank"], ["pay_payee", "Name shown with the UPI id", "text", ""],
    ["pay_whatsapp", "WhatsApp number (with country code)", "text", "919876543210"], ["pay_note", "Extra note shown to buyers (optional)", "text", "e.g. We reply within 2 hours, 10am to 8pm"] ] },
  { title: "Look of the website", hint: "Pick the look every visitor sees first.", fields: [
    ["theme_default", "Default look", "theme"], ["theme_picker", "Let visitors switch the look (shows the Look button)", "bool"] ] },
  { title: "Landing page text", hint: "Leave a box empty to keep the built-in text.", fields: [
    ["hero_title", "Main headline", "text", "Shot at the counter. Printed like a catalogue."], ["hero_text", "Text under the headline", "text", ""],
    ["promo_enabled", "Show the thin top bar", "bool"], ["promo_text", "Top bar text", "text", "Leave empty for automatic text"] ] },
  { title: "Customers and access", hint: "", fields: [
    ["signup_credits", "Free credits for every new account", "number", ""],
    ["maintenance", "Pause new photos (maintenance mode)", "bool"], ["maintenance_message", "Message shown while paused", "text", ""] ] },
  { title: "Brand and support", hint: "", fields: [["brand_name", "Brand name", "text", ""], ["support_email", "Support email (optional)", "text", "help@yourbrand.in"]] },
];

async function settings() {
  const v = await guard(api.admin.site);
  if (!v) return;
  const form = $("#settings-form");
  const state = { ...v.settings };
  const get = {};
  const groups = SETTINGS_GROUPS.map((g) => h("fieldset", { class: "prompt-ed", style: "margin-bottom:1.5rem" },
    h("legend", { style: "font-weight:600;font-size:var(--t-l)" }, g.title),
    g.hint ? h("p", { class: "muted" }, g.hint) : null,
    ...g.fields.map(([key, label, kind, ph]) => {
      let input;
      if (kind === "bool") {
        input = h("input", { type: "checkbox" }); input.checked = !!state[key]; get[key] = () => input.checked;
        return h("label", { class: "inline", style: "gap:.6rem;align-items:center" }, input, h("span", {}, label));
      }
      if (kind === "theme") {
        input = h("select", {}, ...v.themes.map((t) => h("option", { value: t.key }, THEME_NAMES[t.key] || t.key)));
        input.value = state[key];
        input.addEventListener("change", () => window.ZEVAR_THEME_PREVIEW?.(input.value));   // see it right away, nothing saved yet
      } else {
        input = h("input", { type: kind === "number" ? "number" : "text", value: state[key] ?? "", placeholder: ph || "" });
        if (kind === "number") { input.min = "0"; input.style.width = "7rem"; }
      }
      get[key] = () => (kind === "number" ? Number(input.value || 0) : input.value);
      return h("label", { class: "field" }, h("span", {}, label), input);
    })));

  // which looks customers can use
  const lookBoxes = v.styles.map((s) => {
    const box = h("input", { type: "checkbox" });
    box.checked = s.supported && !state.disabled_styles.includes(s.key);
    box.disabled = !s.supported;
    return [s, box];
  });
  groups.push(h("fieldset", { class: "prompt-ed", style: "margin-bottom:1.5rem" },
    h("legend", { style: "font-weight:600;font-size:var(--t-l)" }, "Looks customers can choose"),
    h("p", { class: "muted" }, "Untick a look to hide it from customers. Looks that need the AI renderer stay off until it is connected."),
    ...lookBoxes.map(([s, box]) => h("label", { class: "inline", style: "gap:.6rem;align-items:center" }, box,
      h("span", {}, s.label, s.supported ? "" : "  (needs the AI renderer)")))));

  form.replaceChildren(...groups,
    h("p", { class: "muted" }, `Payments right now: ${({ manual: "manual UPI", razorpay: "Razorpay", dev: "test mode (free credits, not for customers)", off: "not set up" })[v.payments] || v.payments}.`),
    h("div", { class: "inline" },
      h("button", { class: "btn", type: "submit" }, "Save settings"),
      h("button", { class: "btn ghost", type: "button", onclick: async () => {
        if (!confirm("Put every setting back to the default?")) return;
        if (await guard(api.admin.resetSite)) { toast("Back to the defaults."); window.ZEVAR_THEME_RESET?.(); settings(); }
      } }, "Back to defaults")));

  form.onsubmit = async (e) => {
    e.preventDefault();
    const values = Object.fromEntries(Object.entries(get).map(([k, fn]) => [k, fn()]));
    values.disabled_styles = lookBoxes.filter(([s, box]) => s.supported && !box.checked).map(([s]) => s.key);
    const r = await guard(() => api.admin.saveSite(values));
    if (r) { toast("Saved. The website is updated."); settings(); }
  };
}

async function boot() {
  if (!auth.token) { location.replace("/?login=1"); return; }
  $("[data-mark]").append(brandMark());
  let me;
  try { me = await api.me(); } catch { location.replace("/?login=1"); return; }
  if (!me.is_admin) { $("#msg").textContent = "This area is for administrators. Set ADMIN_EMAILS to include your email, then sign in again."; return; }

  $("#provider-test").addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    btn.disabled = true;
    $("#provider-result").replaceChildren(h("p", { class: "muted" }, "Rendering, this can take up to a minute…"));
    try {
      const r = await api.admin.providerTest();
      const qa = r.qa.skipped ? "match check skipped" : `match ${r.qa.score}/10${r.qa.issues.length ? ` (${r.qa.issues.join("; ")})` : ""}`;
      $("#provider-result").replaceChildren(
        h("p", { class: "tag-ok" }, `Worked: ${r.provider} in ${r.seconds} s, ${qa}.`),
        h("img", { src: r.url, alt: "Test render", style: "max-width:18rem;border-radius:6px;margin-top:.6rem" }));
    } catch (ex) {
      $("#provider-result").replaceChildren(h("p", { class: "tag-bad", role: "alert" }, ex.message));
    } finally { btn.disabled = false; providerPanel(); }
  });
  $("#pack-add").addEventListener("click", () => { packRows.push({ name: "", credits: 10, amount_inr: 999, list_price_inr: "", badge: "", intro: false, active: true }); renderPacks(); });
  $("#packs-save").addEventListener("click", async () => {
    const payload = packRows.map((r) => ({ ...r, credits: Number(r.credits), amount_inr: Number(r.amount_inr), list_price_inr: r.list_price_inr === "" || r.list_price_inr == null ? null : Number(r.list_price_inr) }));
    const r = await guard(() => api.admin.savePacks(payload));
    if (r) { toast("Prices saved. The website is updated."); pricing(); }
  });
  $("#packs-reset").addEventListener("click", async () => {
    if (!confirm("Replace your packs with the four default ones?")) return;
    if (await guard(api.admin.resetPacks)) { toast("Default packs restored."); pricing(); }
  });
  $("#order-filter").addEventListener("change", orders);
  $("#user-add").addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = e.currentTarget;
    const r = await guard(() => api.admin.createUser({ email: f.email.value, name: f.name.value, credits: Number(f.credits.value || 0) }));
    if (!r) return;
    f.reset();
    prompt(`Account created for ${r.email}. Send them this link to choose a password (valid for one hour${r.emailed ? "; also emailed" : ""}):`, r.reset_link);
    users();
  });
  $("#user-search").addEventListener("submit", (e) => { e.preventDefault(); users(e.currentTarget.q.value); });
  $("#job-filter").addEventListener("change", jobs);
  ["#p-type", "#p-style"].forEach((s) => $(s).addEventListener("change", loadPrompt));
  $("#p-save").addEventListener("click", async () => {
    const r = await guard(() => api.admin.savePrompt({ jewellery_type: $("#p-type").value, style: $("#p-style").value, scene_text: $("#p-text").value, note: $("#p-note").value }));
    if (r) { toast(`Saved as version ${r.version}.`); loadPrompt(); }
  });
  $("#p-reset").addEventListener("click", async () => {
    if (await guard(() => api.admin.resetPrompt($("#p-type").value, $("#p-style").value))) { toast("Back to the default scene."); loadPrompt(); }
  });
  $("#p-preview").addEventListener("click", async () => {
    const r = await guard(() => api.admin.previewPrompt($("#p-type").value, $("#p-style").value, $("#p-format").value));
    if (r) { $("#p-full").textContent = r.prompt; $("#p-full").hidden = false; }
  });

  const go = () => showView((location.hash || "#overview").slice(1));
  window.addEventListener("hashchange", go);
  go();
}

boot();
