// "Choose a new password" page: the link in the email carries a one-time token in ?token=...
import { api, auth } from "./api.js";
import { $, setBusy } from "./ui.js";

const token = new URLSearchParams(location.search).get("token");
history.replaceState(null, "", location.pathname);   // keep the token out of the address bar and history

if (!token) {
  $("#reset-form").hidden = true;
  $("#note").textContent = "This link is not complete. Open the link from your email again, or ask for a new one on the sign-in screen.";
}

$("#reset-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = e.currentTarget, err = $("#err"), btn = $("#go");
  err.textContent = "";
  if (f.password.value.length < 8) { err.textContent = "Use at least 8 characters."; return; }
  if (f.password.value !== f.again.value) { err.textContent = "The two passwords are different."; return; }
  setBusy(btn, true, "Saving");
  try {
    const res = await api.reset({ token, password: f.password.value });
    auth.set(res.token);
    location.replace("/studio.html");
  } catch (ex) {
    err.textContent = ex.message;
    setBusy(btn, false, "Save password");
  }
});
