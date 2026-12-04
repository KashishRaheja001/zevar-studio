// Sign in / create account dialog, shared by the landing page and the studio.
import { api, auth } from "./api.js";
import { $, setBusy, toast } from "./ui.js";

let dialog;

function build(brand, signupCredits) {
  dialog = document.createElement("dialog");
  dialog.id = "auth-dialog";
  dialog.setAttribute("aria-labelledby", "auth-title");
  dialog.innerHTML = `
    <div class="dialog-body">
      <div class="dialog-head">
        <h2 id="auth-title"></h2>
        <button class="icon-btn" type="button" data-close aria-label="Close">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M6 6l12 12M18 6L6 18"/></svg>
        </button>
      </div>
      <div class="tabs" role="tablist">
        <button type="button" role="tab" id="tab-signup" aria-selected="true" data-mode="signup">Create account</button>
        <button type="button" role="tab" id="tab-login" aria-selected="false" data-mode="login">Sign in</button>
      </div>
      <form novalidate style="display:grid;gap:1rem">
        <label class="field" data-only="signup"><span>Your name</span><input name="name" autocomplete="name" maxlength="80"></label>
        <label class="field"><span>Email</span><input name="email" type="email" autocomplete="email" required></label>
        <label class="field"><span>Password</span><input name="password" type="password" autocomplete="new-password" minlength="8" required><small data-only="signup">At least 8 characters.</small></label>
        <p class="error-text" role="alert" data-error></p>
        <button class="btn" type="submit" data-submit>Create account</button>
        <button class="btn ghost small" type="button" data-only="login" data-forgot>Forgot your password?</button>
        <button class="btn ghost small" type="button" data-only="forgot" data-back>Back to sign in</button>
        <p class="muted" style="font-size:var(--t-s)" data-only="signup" data-bonus></p>
      </form>
    </div>`;
  // Server-provided values are inserted as text, never parsed as HTML.
  $("#auth-title", dialog).textContent = `Welcome to ${brand}`;
  const bonus = Number(signupCredits) || 0;
  $("[data-bonus]", dialog).textContent = bonus > 0 ? `You get ${bonus} free photo ${bonus === 1 ? "credit" : "credits"} when you sign up.` : "";
  document.body.append(dialog);

  const form = $("form", dialog);
  const err = $("[data-error]", dialog);
  const submit = $("[data-submit]", dialog);
  let mode = "signup";

  const setMode = (m) => {
    mode = m;
    dialog.querySelectorAll("[role=tab]").forEach((t) => t.setAttribute("aria-selected", String(t.dataset.mode === m)));
    dialog.querySelectorAll("[data-only]").forEach((n) => { n.hidden = n.dataset.only !== m; });
    form.password.autocomplete = m === "signup" ? "new-password" : "current-password";
    form.password.closest("label").hidden = m === "forgot";
    form.password.required = m !== "forgot";
    submit.textContent = m === "signup" ? "Create account" : m === "forgot" ? "Email me a reset link" : "Sign in";
    err.textContent = "";
  };
  dialog.setMode = setMode;
  dialog.querySelectorAll("[role=tab]").forEach((t) => t.addEventListener("click", () => setMode(t.dataset.mode)));
  dialog.querySelector("[data-close]").addEventListener("click", () => dialog.close());
  dialog.querySelector("[data-forgot]").addEventListener("click", () => setMode("forgot"));
  dialog.querySelector("[data-back]").addEventListener("click", () => setMode("login"));
  dialog.addEventListener("click", (e) => { if (e.target === dialog) dialog.close(); });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    err.textContent = "";
    const body = { email: form.email.value.trim(), password: form.password.value };
    if (mode === "signup") body.name = form.name.value.trim();
    if (mode === "forgot") {
      if (!body.email) { err.textContent = "Enter your email."; return; }
      setBusy(submit, true, "Sending");
      try { const r = await api.forgot({ email: body.email }); toast(r.message); setMode("login"); }
      catch (ex) { err.textContent = ex.message; }
      finally { setBusy(submit, false, "Email me a reset link"); }
      return;
    }
    if (!body.email || !body.password) { err.textContent = "Enter your email and password."; return; }
    setBusy(submit, true, mode === "signup" ? "Creating account" : "Signing in");
    try {
      const res = await (mode === "signup" ? api.signup(body) : api.login(body));
      auth.set(res.token);
      dialog.close();
      dialog.dispatchEvent(new CustomEvent("authed", { detail: res.user }));
    } catch (ex) {
      err.textContent = ex.message;
    } finally {
      setBusy(submit, false, mode === "signup" ? "Create account" : "Sign in");
    }
  });
  setMode("signup");
}

export function openAuth({ brand = "us", signupCredits = 3, mode = "signup", onAuthed } = {}) {
  if (!dialog) build(brand, signupCredits);
  dialog.setMode(mode);
  if (onAuthed) dialog.addEventListener("authed", (e) => onAuthed(e.detail), { once: true });
  dialog.showModal();
  setTimeout(() => (mode === "signup" ? dialog.querySelector("[name=name]") : dialog.querySelector("[name=email]")).focus(), 30);
}
