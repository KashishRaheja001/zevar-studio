"use client";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { api, auth } from "@/lib/api";
import { useSession } from "@/lib/session";
import { useStudio } from "@/lib/studio";
import { CloseButton, Modal } from "@/components/Modal";
import { BusyButton, ErrorText } from "@/components/ui";
import { useToast } from "@/components/Toasts";

const msg = (ex: unknown, fallback: string) => (ex instanceof Error ? ex.message : fallback);

export function AccountView() {
  return (
    <section aria-labelledby="account-h">
      <div className="view-head"><h1 id="account-h">Account</h1><p className="muted">Your name, email and password.</p></div>
      <div className="account">
        <ProfileForm />
        <PasswordForm />
        <DeleteAccount />
      </div>
    </section>
  );
}

function ProfileForm() {
  const { user, setUser } = useStudio();
  const toast = useToast();
  const [name, setName] = useState(user.name);
  const [email, setEmail] = useState(user.email);
  const [current, setCurrent] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const emailChanged = email.trim().toLowerCase() !== user.email;

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError("");
    if (emailChanged && !current) { setError("Enter your current password to change your email."); return; }
    setBusy(true);
    try {
      const body: { name: string; email?: string; current_password?: string } = { name: name.trim() };
      if (emailChanged) { body.email = email.trim(); body.current_password = current; }
      const u = await api.updateMe(body);
      setUser(u);
      setName(u.name);
      setEmail(u.email);
      setCurrent("");
      toast("Your details are saved.");
    } catch (ex) { setError(msg(ex, "Could not save your details.")); }
    setBusy(false);
  }

  return (
    <form onSubmit={submit} noValidate style={{ display: "grid", gap: "1rem" }} aria-labelledby="profile-h">
      <h2 id="profile-h">Your details</h2>
      <label className="field"><span>Name</span><input name="name" value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" maxLength={80} /></label>
      <label className="field"><span>Email</span><input name="email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" required /></label>
      {emailChanged && (
        <label className="field">
          <span>Current password</span>
          <input name="current_password" type="password" value={current} onChange={(e) => setCurrent(e.target.value)} autoComplete="current-password" required />
          <small>We ask for it only when you change your email.</small>
        </label>
      )}
      <ErrorText>{error}</ErrorText>
      <div><BusyButton className="btn" type="submit" busy={busy} busyLabel="Saving">Save changes</BusyButton></div>
    </form>
  );
}

function PasswordForm() {
  const { setUser } = useStudio();
  const toast = useToast();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const f = new FormData(form);
    const current = String(f.get("current") || "");
    const next = String(f.get("next") || "");
    const again = String(f.get("again") || "");
    setError("");
    if (!current) { setError("Enter your current password."); return; }
    if (next.length < 8) { setError("Use at least 8 characters for the new password."); return; }
    if (next !== again) { setError("The two new passwords are different."); return; }
    setBusy(true);
    try {
      const res = await api.changePassword({ current_password: current, new_password: next });
      auth.set(res.token);   // other devices are signed out; this one gets a fresh session
      setUser(res.user);
      form.reset();
      toast("Password changed. Other devices have been signed out.");
    } catch (ex) { setError(msg(ex, "Could not change the password.")); }
    setBusy(false);
  }

  return (
    <form onSubmit={submit} noValidate style={{ display: "grid", gap: "1rem" }} aria-labelledby="password-h">
      <h2 id="password-h">Change password</h2>
      <label className="field"><span>Current password</span><input name="current" type="password" autoComplete="current-password" required /></label>
      <label className="field"><span>New password</span><input name="next" type="password" autoComplete="new-password" minLength={8} required /><small>At least 8 characters.</small></label>
      <label className="field"><span>Type the new password again</span><input name="again" type="password" autoComplete="new-password" minLength={8} required /></label>
      <ErrorText>{error}</ErrorText>
      <div><BusyButton className="btn secondary" type="submit" busy={busy} busyLabel="Saving">Change password</BusyButton></div>
    </form>
  );
}

function DeleteAccount() {
  const { user } = useStudio();
  const { signOut } = useSession();
  const router = useRouter();
  const toast = useToast();
  const [open, setOpen] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const password = String(new FormData(e.currentTarget).get("password") || "");
    if (!password) { setError("Enter your password to confirm."); return; }
    setBusy(true);
    setError("");
    try {
      await api.deleteMe(password);
      signOut();
      toast("Your account has been deleted.");
      router.replace("/");
    } catch (ex) { setError(msg(ex, "Could not delete the account.")); setBusy(false); }
  }

  return (
    <section className="danger-zone" aria-labelledby="delete-h">
      <h2 id="delete-h">Delete account</h2>
      <p className="muted">This erases your account and all your photos for good. The {user.credits} credits you have left are lost, and this cannot be undone.</p>
      <div><button className="btn danger" type="button" onClick={() => { setError(""); setOpen(true); }}>Delete my account</button></div>
      <Modal open={open} onClose={() => setOpen(false)} labelledBy="delete-title">
        <form className="dialog-body" onSubmit={submit} noValidate>
          <div className="dialog-head"><h2 id="delete-title">Delete your account?</h2><CloseButton onClick={() => setOpen(false)} /></div>
          <p>All your photos and your {user.credits} remaining credits will be erased. Type your password to confirm.</p>
          <label className="field"><span>Password</span><input name="password" type="password" autoComplete="current-password" required /></label>
          <ErrorText>{error}</ErrorText>
          <BusyButton className="btn danger" type="submit" busy={busy} busyLabel="Deleting">Delete everything</BusyButton>
          <button className="btn ghost" type="button" onClick={() => setOpen(false)}>Keep my account</button>
        </form>
      </Modal>
    </section>
  );
}
