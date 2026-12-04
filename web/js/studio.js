import { api, auth, downloadJob } from "./api.js";
import { createCompare, imageLayer } from "./compare.js";
import { $, $$, brandMark, h, inr, plural, setBusy, timeAgo, toast } from "./ui.js";

const MAX_FILES = 10;
const MAX_MB = 15;
const MESSAGES = [
  "Studying your piece: the metal, the stones, the shape.",
  "Setting up the light and the scene.",
  "Finishing the details.",
  "Most photos take under a minute. You can leave this page and come back.",
];

const state = {
  config: null,
  user: null,
  sel: { type: null, style: null, format: "catalogue", quality: "standard" },
  files: [],
  cards: new Map(),
  runId: 0,
  gallery: { jobs: [], total: 0 },
};

/* ------------------------------------------------------------------ helpers */

const fmtOf = (key) => state.config.formats.find((f) => f.key === key);
const label = (list, key) => (state.config[list].find((x) => x.key === key) || {}).label || key;
const tier = () => state.config.quality[state.sel.quality];

function setCredits(n) {
  state.user.credits = n;
  $("#credit-count").textContent = String(n);
  updateSummary();
}

async function refreshUser() {
  try { setCredits((await api.me()).credits); } catch { /* keep the old balance */ }
}

function redirectToLogin() {
  auth.clear();
  location.replace("/?login=1");
}

/* ------------------------------------------------------------------ choices */

function pickTile({ name, value, title, sub, hindi, extra, checked, disabled }) {
  const input = h("input", { type: "radio", name, value, checked: !!checked, disabled: !!disabled });
  const face = h("span", { class: "face" }, extra, h("span", { class: "name" }, title), sub ? h("span", { class: "sub" }, sub) : null, hindi ? h("span", { class: "hi", lang: "hi" }, hindi) : null);
  return h("label", { class: `pick${disabled ? " off" : ""}` }, input, face);
}

function renderChoices() {
  const cfg = state.config;
  $("#types").replaceChildren(...cfg.jewellery_types.map((t) => pickTile({ name: "type", value: t.key, title: t.label, sub: t.sub, hindi: t.hindi })));
  $("#looks").replaceChildren(...cfg.styles.map((s) => pickTile({ name: "style", value: s.key, title: s.label, disabled: s.available === false, sub: s.available === false ? "Coming soon" : s.desc })));
  $("#formats").replaceChildren(...cfg.formats.map((f) => {
    const k = 26 / Math.max(f.w, f.h);
    const box = h("span", { class: "ratio-box", style: `width:${Math.round(f.w * k)}px;height:${Math.round(f.h * k)}px` });
    return pickTile({ name: "format", value: f.key, title: f.label, sub: f.ratio, extra: box, checked: f.key === state.sel.format });
  }));
  $("#quality").replaceChildren(...Object.entries(cfg.quality).map(([key, q]) =>
    pickTile({ name: "quality", value: key, title: `${q.label} · ${plural(q.credits, "credit", "credits")}`, sub: q.blurb, checked: key === state.sel.quality })));

  $("#shoot").addEventListener("change", (e) => {
    const t = e.target;
    if (t.name === "type") state.sel.type = t.value;
    if (t.name === "style") state.sel.style = t.value;
    if (t.name === "format") state.sel.format = t.value;
    if (t.name === "quality") state.sel.quality = t.value;
    updateSummary();
  });
}

/* ------------------------------------------------------------------ uploads */

let uploading = 0;
const queue = [];

function pump() {
  while (uploading < 3 && queue.length) {
    const entry = queue.shift();
    uploading += 1;
    api.upload(entry.file)
      .then((res) => { Object.assign(entry, { status: "ready", uploadId: res.upload_id, url: res.url, warnings: res.warnings || [] }); })
      .catch((err) => { Object.assign(entry, { status: "error", error: err.message }); })
      .finally(() => { uploading -= 1; renderUploads(); updateSummary(); pump(); });
  }
}

function addFiles(list) {
  const incoming = [...list];
  const room = MAX_FILES - state.files.filter((f) => f.status !== "submitted").length;
  if (incoming.length > room) toast(`You can add up to ${MAX_FILES} photos at a time.`, "error");
  for (const file of incoming.slice(0, Math.max(0, room))) {
    const isImage = /^image\//.test(file.type) || /\.(heic|heif)$/i.test(file.name);
    if (!isImage) { toast(`${file.name} is not an image.`, "error"); continue; }
    if (file.size > MAX_MB * 1024 * 1024) { toast(`${file.name} is larger than ${MAX_MB} MB.`, "error"); continue; }
    const entry = { id: crypto.randomUUID(), file, preview: URL.createObjectURL(file), status: "uploading" };
    state.files.push(entry);
    queue.push(entry);
  }
  renderUploads();
  updateSummary();
  pump();
}

function removeFile(id) {
  const i = state.files.findIndex((f) => f.id === id);
  if (i < 0) return;
  URL.revokeObjectURL(state.files[i].preview);
  state.files.splice(i, 1);
  const q = queue.findIndex((f) => f.id === id);
  if (q >= 0) queue.splice(q, 1);
  renderUploads();
  updateSummary();
}

function renderUploads() {
  const pending = state.files.filter((f) => f.status !== "submitted");
  $("#uploads").replaceChildren(...pending.map((f) => {
    const img = h("img", { src: f.preview, alt: "" });
    img.addEventListener("error", () => { img.style.visibility = "hidden"; }, { once: true });
    const stateText = f.status === "uploading" ? [h("span", { class: "spinner", "aria-hidden": "true" }), "Uploading"]
      : f.status === "error" ? [f.error || "Upload failed"] : ["Ready"];
    return h("li", { class: `up ${f.status}` },
      img,
      f.warnings && f.warnings.length ? h("span", { class: "warn", title: f.warnings[0] }, "Blurry?") : null,
      h("button", { class: "rm", type: "button", "aria-label": "Remove photo", onclick: () => removeFile(f.id) },
        h("span", { "aria-hidden": "true", style: "font-size:1.1rem;line-height:1" }, "×")),
      h("span", { class: "state" }, ...stateText));
  }));
}

/* ------------------------------------------------------------------ summary */

function readyFiles() { return state.files.filter((f) => f.status === "ready"); }

function updateSummary() {
  if (!state.config) return;
  const s = state.sel;
  const rows = [
    ["Piece", s.type ? label("jewellery_types", s.type) : null],
    ["Look", s.style ? label("styles", s.style) : null],
    ["Size", `${label("formats", s.format)} (${fmtOf(s.format).ratio})`],
    ["Quality", tier().label],
    ["Photos", readyFiles().length ? String(readyFiles().length) : null],
  ];
  $("#sum-list").replaceChildren(...rows.map(([k, v]) => h("div", {}, h("dt", {}, k), h("dd", { class: v ? "" : "todo" }, v || "Not chosen yet"))));

  const n = readyFiles().length;
  const need = n * tier().credits;
  const have = state.user ? state.user.credits : 0;
  const low = need > have;
  $("#cost").replaceChildren(
    h("span", { class: "total" }, need ? plural(need, "credit", "credits") : "0 credits"),
    h("span", { class: low ? "low" : "muted" }, low ? `You have ${have}. Add ${need - have} more to continue.` : `You have ${have} credits.`),
  );

  const uploadingNow = state.files.some((f) => f.status === "uploading");
  const ok = s.type && s.style && n > 0 && !uploadingNow && !low;
  $("#make").disabled = !ok;
  $("#make").textContent = n > 1 ? `Create ${n} photos` : "Create photo";
  let hint = "";
  if (!s.type) hint = "Choose the piece to continue.";
  else if (!s.style) hint = "Choose a look to continue.";
  else if (uploadingNow) hint = "Photos are still uploading.";
  else if (!n) hint = "Add at least one photo.";
  else if (low) hint = "Not enough credits.";
  $("#make-hint").textContent = hint;
  if (low && n) $("#make-hint").replaceChildren(h("a", { href: "#credits" }, "Add credits"), " to create these photos.");
}

/* ------------------------------------------------------------------ create + results */

async function make() {
  const btn = $("#make");
  const err = $("#shoot-error");
  err.textContent = "";
  const files = readyFiles();
  if (!files.length) return;
  setBusy(btn, true, "Starting");
  const started = [];
  for (const f of files) {
    try {
      const job = await api.createJob({
        upload_id: f.uploadId,
        jewellery_type: state.sel.type,
        style: state.sel.style,
        output_format: state.sel.format,
        quality: state.sel.quality,
        notes: $("#notes").value.trim() || null,
      });
      f.status = "submitted";
      started.push({ job, file: f });
    } catch (ex) {
      err.textContent = ex.message;
      if (ex.status === 401) return redirectToLogin();
      break;
    }
  }
  setBusy(btn, false, "Create photos");
  await refreshUser();
  if (started.length) startRun(started);
  renderUploads();
  updateSummary();
}

function startRun(started) {
  state.runId += 1;
  state.cards.clear();
  const host = $("#results");
  host.replaceChildren();
  for (const { job, file } of started) {
    const card = buildCard(job, file);
    state.cards.set(job.id, card);
    host.append(card.el);
  }
  show("results");
  poll(state.runId, 3000);
}

function buildCard(job, file) {
  const fmt = fmtOf(job.output_format);
  const frame = h("div", { class: "frame", style: `aspect-ratio:${fmt.w}/${fmt.h}` });
  const meta = h("div", { class: "meta" });
  const actions = h("div", { class: "actions" });
  const card = { job, file, el: h("article", { class: "card" }, frame, meta, actions), frame, meta, actions, timer: null, msg: 0 };
  paintCard(card);
  return card;
}

function paintCard(card) {
  const { job, frame, meta, actions } = card;
  clearInterval(card.timer);
  const title = `${label("jewellery_types", job.jewellery_type)} · ${label("styles", job.style)}`;
  actions.replaceChildren();

  if (job.status === "completed") {
    const cmp = createCompare({
      before: imageLayer(job.input_url, "Your original photo"),
      after: imageLayer(job.output_full_url, `Finished ${title} photo`),
      beforeLabel: "Your photo", afterLabel: "Finished", start: 30,
    });
    frame.replaceChildren(cmp.el);
    meta.replaceChildren(h("span", {}, title), h("span", {}, job.duration_s ? `${Math.round(job.duration_s)} s` : ""));
    actions.append(downloadButton(job), reportButton(job));
  } else if (job.status === "failed") {
    frame.replaceChildren(h("div", { class: "failed" },
      h("strong", {}, "This photo could not be created"),
      h("span", {}, job.error_message || "Something went wrong."),
      job.refunded ? h("span", { class: "muted" }, "Your credit has been returned.") : null));
    meta.replaceChildren(h("span", {}, title));
    if (card.file && card.file.uploadId) {
      actions.append(h("button", { class: "btn secondary small", type: "button", onclick: (e) => retry(card, e.currentTarget) }, "Try again"));
    }
  } else {
    const bg = h("div", { class: "bg", style: `background-image:url("${job.input_url}")` });
    const text = h("span", {}, MESSAGES[0]);
    frame.replaceChildren(h("div", { class: "working" }, bg, h("div", { class: "sheen" }),
      h("div", { class: "msg" }, h("span", { class: "spinner", "aria-hidden": "true" }), h("strong", {}, job.status === "queued" ? "In the queue" : "Creating"), text)));
    card.timer = setInterval(() => { card.msg = (card.msg + 1) % MESSAGES.length; text.textContent = MESSAGES[card.msg]; }, 6000);
    meta.replaceChildren(h("span", {}, title), h("span", {}, "Usually under a minute"));
  }
}

function downloadButton(job) {
  return h("button", { class: "btn small", type: "button", onclick: async (e) => {
    setBusy(e.currentTarget, true, "Preparing");
    try { await downloadJob(job.id, "original"); } catch (ex) { toast(ex.message, "error"); }
    setBusy(e.currentTarget, false, "Download");
  } }, "Download");
}

let reportJobId = null;
function reportButton(job) {
  return h("button", { class: "btn ghost small", type: "button", onclick: () => { reportJobId = job.id; $("#report-form").reset(); $("#report [data-error]").textContent = ""; $("#report").showModal(); } }, "Report a problem");
}

async function retry(card, button) {
  setBusy(button, true, "Starting");
  try {
    const job = await api.createJob({
      upload_id: card.file.uploadId, jewellery_type: card.job.jewellery_type, style: card.job.style,
      output_format: card.job.output_format, quality: card.job.quality, notes: null,
    });
    state.cards.delete(card.job.id);
    const fresh = buildCard(job, card.file);
    state.cards.set(job.id, fresh);
    card.el.replaceWith(fresh.el);
    await refreshUser();
    poll(state.runId, 3000);
  } catch (ex) {
    toast(ex.message, "error");
    setBusy(button, false, "Try again");
  }
}

async function poll(runId, delay) {
  if (runId !== state.runId) return;
  const active = [...state.cards.values()].filter((c) => c.job.status === "queued" || c.job.status === "processing");
  updateRunHeader();
  if (!active.length) { refreshUser(); return; }
  let next = 3000;
  try {
    const res = await api.jobStatus(active.map((c) => c.job.id));
    for (const j of res.jobs) {
      const card = state.cards.get(j.id);
      if (!card) continue;
      const changed = card.job.status !== j.status;
      card.job = { ...card.job, ...j };
      if (changed) paintCard(card);
    }
  } catch (ex) {
    if (ex.status === 401) return redirectToLogin();
    next = Math.min(delay * 2, 20000);
  }
  setTimeout(() => poll(runId, next), next);
}

function updateRunHeader() {
  const cards = [...state.cards.values()];
  const done = cards.filter((c) => c.job.status === "completed").length;
  const failed = cards.filter((c) => c.job.status === "failed").length;
  const total = cards.length;
  const working = total - done - failed;
  $("#res-h").textContent = working ? "Creating your photos" : "Your photos are ready";
  $("#res-sub").textContent = `${done} of ${total} ready${failed ? `, ${failed} failed` : ""}${working ? "" : ". Find them any time in My photos."}`;
}

/* ------------------------------------------------------------------ my photos */

async function loadGallery(reset) {
  if (reset) state.gallery = { jobs: [], total: 0 };
  try {
    const res = await api.jobs(24, state.gallery.jobs.length);
    state.gallery.jobs.push(...res.jobs);
    state.gallery.total = res.total;
  } catch (ex) { toast(ex.message, "error"); }
  renderGallery();
}

function renderGallery() {
  const { jobs, total } = state.gallery;
  $("#gallery-empty").hidden = jobs.length > 0;
  $("#more").hidden = jobs.length >= total;
  $("#gallery").replaceChildren(...jobs.map((j) => {
    const src = j.output_thumb_url || j.input_url;
    const bad = j.status === "failed";
    const text = j.status === "completed" ? timeAgo(j.created_at) : bad ? "Failed" : "Working";
    return h("button", { class: "thumb", type: "button", onclick: () => openViewer(j), "aria-label": `${label("jewellery_types", j.jewellery_type)}, ${label("styles", j.style)}, ${text}` },
      h("img", { src, alt: "", loading: "lazy", decoding: "async" }),
      h("span", { class: `badge ${bad ? "bad" : ""}` }, text));
  }));
}

function openViewer(job) {
  const dlg = $("#viewer");
  const fmt = fmtOf(job.output_format) || { w: 3, h: 4 };
  $("#viewer-title").textContent = `${label("jewellery_types", job.jewellery_type)} · ${label("styles", job.style)}`;
  const body = $("#viewer-body");
  if (job.status === "completed") {
    const cmp = createCompare({ before: imageLayer(job.input_url), after: imageLayer(job.output_full_url), beforeLabel: "Your photo", afterLabel: "Finished", start: 30 });
    body.replaceChildren(
      h("div", { class: "frame", style: `aspect-ratio:${fmt.w}/${fmt.h}` }, cmp.el),
      h("div", { class: "actions" }, downloadButton(job), reportButton(job)),
      h("p", { class: "muted", style: "margin-top:.7rem;font-size:var(--t-s)" }, `Created ${timeAgo(job.created_at)}`));
  } else {
    body.replaceChildren(h("p", {}, job.status === "failed" ? (job.error_message || "This photo could not be created.") : "This photo is still being created. Check back in a minute."),
      job.status === "failed" && job.refunded ? h("p", { class: "muted" }, "Your credit was returned.") : null);
  }
  dlg.showModal();
}

/* ------------------------------------------------------------------ credits */

const REASONS = {
  generation: "Photo created", refund: "Credit returned", signup_bonus: "Welcome credits", purchase: "Credit pack",
  dev_topup: "Test credits (no payment)", admin_grant: "Added by support", admin_adjust: "Adjusted by support",
};

function renderPacks() {
  const showIntro = !state.user.has_purchased;
  const packs = state.config.packages.filter((p) => showIntro || !p.intro);
  $("#credits-sub").textContent = `You have ${plural(state.user.credits, "credit", "credits")}. One credit makes one Standard photo.${state.config.payments === "dev" ? " Test mode: packs are added without payment." : ""}`;
  $("#packs").replaceChildren(...packs.map((p) => h("div", { class: "pack" },
    h("h3", {}, p.name),
    h("span", { class: "badge" }, p.badge || ""),
    h("span", { class: "big" }, p.list_price_inr ? h("s", { class: "was" }, inr(p.list_price_inr)) : null, inr(p.amount_inr)),
    p.discount_pct ? h("span", { class: "off-tag" }, `Save ${p.discount_pct}%`) : null,
    h("span", { class: "each" }, `${plural(p.credits, "credit", "credits")} · ${inr(p.amount_inr / p.credits)} each`),
    h("button", { class: "btn secondary", type: "button", onclick: (e) => buy(p, e.currentTarget) }, "Buy credits"))));
}

async function loadLedger() {
  try {
    const rows = await api.history();
    $("#ledger").replaceChildren(...rows.map((r) => h("tr", {},
      h("td", {}, timeAgo(r.created_at)),
      h("td", {}, REASONS[r.reason] || r.reason),
      h("td", { class: `num ${r.delta > 0 ? "plus" : ""}` }, r.delta > 0 ? `+${r.delta}` : String(r.delta)))));
  } catch (ex) { toast(ex.message, "error"); }
}

function loadRazorpay() {
  if (window.Razorpay) return Promise.resolve();
  return new Promise((resolve, reject) => {
    const s = h("script", { src: "https://checkout.razorpay.com/v1/checkout.js" });
    s.onload = resolve;
    s.onerror = () => reject(new Error("The payment window could not load. Check your connection."));
    document.head.append(s);
  });
}

// No payment gateway: show the UPI details; the operator adds the credits after the payment arrives.
function showManualPay(order) {
  const note = `${state.config.brand} ${order.reference}`;
  const upi = `upi://pay?pa=${encodeURIComponent(order.upi_id)}&pn=${encodeURIComponent(order.payee)}&am=${order.amount_inr}&cu=INR&tn=${encodeURIComponent(note)}`;
  const msg = `Hi, I paid ${inr(order.amount_inr)} for the ${order.reference}. Please add my credits.`;
  const extra = order.note ? h("p", { class: "muted" }, order.note) : null;
  const dlg = h("dialog", { "aria-labelledby": "mp-title" },
    h("div", { class: "dialog-body" },
      h("div", { class: "dialog-head" }, h("h2", { id: "mp-title" }, `Pay ${inr(order.amount_inr)} by UPI`),
        h("button", { class: "icon-btn", type: "button", "aria-label": "Close", onclick: () => dlg.close() }, "✕")),
      h("ol", { class: "muted", style: "display:grid;gap:.6rem;padding-left:1.2rem" },
        h("li", {}, "Pay ", h("b", {}, inr(order.amount_inr)), " to UPI ID ", h("b", { style: "user-select:all" }, order.upi_id), ` (${order.payee}).`),
        h("li", {}, "In the payment note write your email: ", h("b", {}, state.user.email), "."),
        h("li", {}, order.whatsapp ? "Send us the payment screenshot on WhatsApp." : "Send us the payment screenshot."),
        h("li", {}, `We add ${plural(order.credits, "credit", "credits")} to your account, usually within a few hours.`)),
      extra,
      h("a", { class: "btn", href: upi }, "Open my UPI app"),
      order.whatsapp ? h("a", { class: "btn secondary", target: "_blank", rel: "noopener", href: `https://wa.me/${order.whatsapp}?text=${encodeURIComponent(msg)}` }, "Send screenshot on WhatsApp") : null));
  dlg.addEventListener("close", () => dlg.remove());
  document.body.append(dlg);
  dlg.showModal();
}

async function buy(pack, button) {
  setBusy(button, true, "One moment");
  try {
    const order = await api.order(pack.key);
    if (order.mode === "manual") {
      showManualPay(order);
    } else if (order.mode === "dev") {
      const r = await api.devTopup(pack.key);
      setCredits(r.credits);
      toast(`Added ${plural(pack.credits, "credit", "credits")} (test mode, nothing was charged).`);
      state.user.has_purchased = true;
      renderPacks(); loadLedger();
    } else {
      await loadRazorpay();
      const rz = new window.Razorpay({
        key: order.key_id, amount: order.amount, currency: order.currency, order_id: order.order_id,
        name: state.config.brand, description: `${pack.name} pack`,
        prefill: { name: state.user.name, email: state.user.email },
        theme: { color: "#6e1736" },
        handler: async (resp) => {
          try {
            const v = await api.verify(resp);
            setCredits(v.credits);
            state.user.has_purchased = true;
            toast(`${plural(pack.credits, "credit", "credits")} added. Thank you.`);
            renderPacks(); loadLedger();
          } catch (ex) { toast(ex.message, "error"); }
        },
      });
      rz.open();
    }
  } catch (ex) {
    toast(ex.message, "error");
  } finally {
    setBusy(button, false, "Buy credits");
  }
}

/* ------------------------------------------------------------------ router */

function show(name) {
  $("#boot").hidden = true;
  $$("[data-view]").forEach((s) => { s.hidden = s.dataset.view !== name; });
  const navName = name === "results" ? "create" : name;
  $$("[data-nav]").forEach((a) => { if (a.dataset.nav === navName) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current"); });
  const titles = { create: "New photoshoot", results: "Your photos", photos: "My photos", credits: "Credits" };
  document.title = `${titles[name]} — ${state.config.brand}`;
  if (name === "photos") loadGallery(true);
  if (name === "credits") { renderPacks(); loadLedger(); }
  window.scrollTo({ top: 0 });
}

function route() {
  const name = (location.hash || "#create").slice(1);
  if (name === "results" && !state.cards.size) return show("create");
  show(["create", "photos", "credits", "results"].includes(name) ? name : "create");
}

/* ------------------------------------------------------------------ boot */

async function boot() {
  if (!auth.token) return redirectToLogin();
  $("[data-mark]").append(brandMark());
  try {
    [state.config, state.user] = await Promise.all([api.config(), api.me()]);
  } catch (ex) {
    if (ex.status === 401) return redirectToLogin();
    $("#boot").textContent = ex.message;
    return;
  }
  $$("[data-brand]").forEach((n) => { n.textContent = state.config.brand; });
  $("#credit-count").textContent = String(state.user.credits);
  $("#admin-link").hidden = !state.user.is_admin;
  $("#signout").addEventListener("click", () => { auth.clear(); location.href = "/"; });

  renderChoices();
  $("#file-input").addEventListener("change", (e) => { addFiles(e.target.files); e.target.value = ""; });
  const drop = $("#drop");
  ["dragenter", "dragover"].forEach((ev) => drop.addEventListener(ev, () => drop.classList.add("over")));
  ["dragleave", "drop"].forEach((ev) => drop.addEventListener(ev, () => drop.classList.remove("over")));
  $("#make").addEventListener("click", make);
  $("#again").addEventListener("click", () => { state.runId += 1; state.cards.clear(); location.hash = "#create"; });
  $("#more").addEventListener("click", () => loadGallery(false));
  $$("dialog [data-close]").forEach((b) => b.addEventListener("click", () => b.closest("dialog").close()));
  $$("dialog").forEach((d) => d.addEventListener("click", (e) => { if (e.target === d) d.close(); }));

  $("#report-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const form = e.currentTarget;
    const err = $("#report [data-error]");
    err.textContent = "";
    try {
      await api.report(reportJobId, form.message.value.trim());
      $("#report").close();
      toast("Thanks. We will review this photo and get back to you.");
    } catch (ex) { err.textContent = ex.message; }
  });

  updateSummary();
  window.addEventListener("hashchange", route);
  route();
}

boot();
