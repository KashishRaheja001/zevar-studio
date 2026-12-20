"use client";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { api } from "@/lib/api";
import { timeAgo } from "@/lib/format";
import type { AdminUser } from "@/lib/types";
import { CloseButton, Modal } from "@/components/Modal";
import { BusyButton, ErrorText } from "@/components/ui";
import { useToast } from "@/components/Toasts";
import { useGuard } from "./hooks";

type Dlg =
  | { kind: "credits"; user: AdminUser }
  | { kind: "edit"; user: AdminUser }
  | { kind: "delete"; user: AdminUser }
  | { kind: "link"; title: string; intro: string; link: string }
  | null;

export function Users() {
  const guard = useGuard();
  const toast = useToast();
  const [q, setQ] = useState("");
  const [applied, setApplied] = useState("");
  const [rows, setRows] = useState<AdminUser[] | null>(null);
  const [dlg, setDlg] = useState<Dlg>(null);

  const load = useCallback(async () => { const r = await guard(() => api.admin.users(applied)); if (r) setRows(r); }, [guard, applied]);
  useEffect(() => { void load(); }, [load]);

  async function addUser(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const f = new FormData(form);
    const r = await guard(() => api.admin.createUser({ email: String(f.get("email") || ""), name: String(f.get("name") || ""), credits: Number(f.get("credits") || 0) }));
    if (!r) return;
    form.reset();
    setDlg({ kind: "link", title: "Account created", intro: `Account created for ${r.email}. Send them this link to choose a password (valid for one hour${r.emailed ? "; also emailed" : ""}):`, link: r.reset_link });
    void load();
  }

  async function passwordLink(u: AdminUser) {
    const r = await guard(() => api.admin.resetLink(u.id));
    if (r) setDlg({ kind: "link", title: "Password link", intro: `Password link for ${u.email} (valid for one hour${r.emailed ? "; also emailed to them" : ""}). Copy it and send it on WhatsApp:`, link: r.reset_link });
  }

  return (
    <section aria-labelledby="users-h">
      <h1 id="users-h">Users</h1>
      <form className="inline" onSubmit={addUser} aria-label="Add a user">
        <label className="field"><span className="sr-only">Email</span><input name="email" type="email" placeholder="New customer's email" required /></label>
        <label className="field"><span className="sr-only">Name</span><input name="name" placeholder="Name (optional)" /></label>
        <label className="field"><span className="sr-only">Credits</span><input name="credits" type="number" min={0} placeholder="Credits" style={{ width: "7rem" }} /></label>
        <button className="btn secondary" type="submit">Add user</button>
      </form>
      <form className="inline" role="search" onSubmit={(e) => { e.preventDefault(); setApplied(q); }}>
        <label className="field"><span className="sr-only">Search by email</span><input type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search by email" /></label>
        <button className="btn secondary" type="submit">Search</button>
      </form>
      <div className="scroll">
        <table className="grid">
          <thead><tr><th>Email</th><th>Credits</th><th>Photos</th><th>Joined</th><th><span className="sr-only">Actions</span></th></tr></thead>
          <tbody>
            {rows && rows.length === 0 && <tr><td colSpan={5} className="muted">No users found.</td></tr>}
            {rows?.map((u) => (
              <tr key={u.id}>
                <td>{u.email}{u.name ? <span className="muted"> · {u.name}</span> : null}{u.is_admin ? <span className="muted"> (admin)</span> : null}{u.suspended ? <span className="tag-bad"> suspended</span> : null}</td>
                <td>{u.credits}</td><td>{u.jobs}</td><td>{timeAgo(u.created_at)}</td>
                <td>
                  <div className="acts">
                    <button className="btn secondary small" type="button" onClick={() => setDlg({ kind: "credits", user: u })}>Add credits</button>
                    <button className="btn ghost small" type="button" onClick={() => setDlg({ kind: "edit", user: u })}>Edit</button>
                    <button className="btn ghost small" type="button" onClick={async () => { if (await guard(() => api.admin.suspend(u.id, !u.suspended))) { toast(u.suspended ? "Account restored." : "Account suspended."); void load(); } }}>{u.suspended ? "Unsuspend" : "Suspend"}</button>
                    <button className="btn ghost small" type="button" onClick={() => passwordLink(u)}>Password link</button>
                    <button className="btn ghost small danger-text" type="button" onClick={() => setDlg({ kind: "delete", user: u })}>Delete</button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <Modal open={dlg !== null} onClose={() => setDlg(null)} labelledBy="user-dlg-title">
        {dlg?.kind === "credits" && <CreditsDialog user={dlg.user} onClose={() => setDlg(null)} onDone={() => { setDlg(null); void load(); }} />}
        {dlg?.kind === "edit" && <EditDialog user={dlg.user} onClose={() => setDlg(null)} onDone={() => { setDlg(null); void load(); }} />}
        {dlg?.kind === "delete" && <DeleteDialog user={dlg.user} onClose={() => setDlg(null)} onDone={() => { setDlg(null); void load(); }} />}
        {dlg?.kind === "link" && (
          <div className="dialog-body">
            <div className="dialog-head"><h2 id="user-dlg-title">{dlg.title}</h2><CloseButton onClick={() => setDlg(null)} /></div>
            <p>{dlg.intro}</p>
            <input className="copybox" readOnly value={dlg.link} aria-label="Password link" onFocus={(e) => e.currentTarget.select()} />
            <button className="btn" type="button" onClick={() => { void navigator.clipboard?.writeText(dlg.link).then(() => toast("Link copied."), () => toast("Select the link and copy it.", "error")); }}>Copy link</button>
          </div>
        )}
      </Modal>
    </section>
  );
}

function CreditsDialog({ user, onClose, onDone }: { user: AdminUser; onClose: () => void; onDone: () => void }) {
  const guard = useGuard();
  const toast = useToast();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const n = Number(f.get("amount"));
    if (!Number.isInteger(n) || n === 0) { setError("Enter a whole number, not zero. Use a minus sign to remove credits."); return; }
    setBusy(true);
    const r = await guard(() => api.admin.grant(user.id, n, String(f.get("note") || "admin")));
    setBusy(false);
    if (r) { toast(`${user.email} now has ${r.credits} credits.`); onDone(); }
  }
  return (
    <form className="dialog-body" onSubmit={submit} noValidate>
      <div className="dialog-head"><h2 id="user-dlg-title">Add credits</h2><CloseButton onClick={onClose} /></div>
      <p>For <b>{user.email}</b> (now {user.credits} credits). Use a negative number to remove credits.</p>
      <label className="field"><span>Credits to add</span><input name="amount" type="number" step={1} defaultValue={5} required /></label>
      <label className="field"><span>Note (optional)</span><input name="note" maxLength={200} placeholder="e.g. paid on WhatsApp" /></label>
      <ErrorText>{error}</ErrorText>
      <BusyButton className="btn" type="submit" busy={busy} busyLabel="Saving">Update credits</BusyButton>
    </form>
  );
}

function EditDialog({ user, onClose, onDone }: { user: AdminUser; onClose: () => void; onDone: () => void }) {
  const toast = useToast();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    setBusy(true);
    setError("");
    try {
      await api.admin.updateUser(user.id, { name: String(f.get("name") || ""), email: String(f.get("email") || ""), is_admin: f.get("is_admin") === "on" });
      toast("User updated.");
      onDone();
    } catch (ex) { setError(ex instanceof Error ? ex.message : "Could not save."); }
    setBusy(false);
  }
  return (
    <form className="dialog-body" onSubmit={submit} noValidate>
      <div className="dialog-head"><h2 id="user-dlg-title">Edit user</h2><CloseButton onClick={onClose} /></div>
      <label className="field"><span>Name</span><input name="name" defaultValue={user.name} maxLength={80} /></label>
      <label className="field"><span>Email</span><input name="email" type="email" defaultValue={user.email} required /></label>
      <label className="check"><input type="checkbox" name="is_admin" defaultChecked={user.is_admin} /><span>Administrator (can open this admin area)</span></label>
      <ErrorText>{error}</ErrorText>
      <BusyButton className="btn" type="submit" busy={busy} busyLabel="Saving">Save changes</BusyButton>
    </form>
  );
}

function DeleteDialog({ user, onClose, onDone }: { user: AdminUser; onClose: () => void; onDone: () => void }) {
  const guard = useGuard();
  const toast = useToast();
  const [typed, setTyped] = useState("");
  const [busy, setBusy] = useState(false);
  const match = typed.trim().toLowerCase() === user.email.toLowerCase();
  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!match) return;
    setBusy(true);
    const r = await guard(() => api.admin.deleteUser(user.id));
    setBusy(false);
    if (r) { toast("User deleted."); onDone(); }
  }
  return (
    <form className="dialog-body" onSubmit={submit} noValidate>
      <div className="dialog-head"><h2 id="user-dlg-title">Delete this user?</h2><CloseButton onClick={onClose} /></div>
      <p>This permanently deletes <b>{user.email}</b>, their photos and their {user.credits} remaining credits. It cannot be undone.</p>
      <label className="field"><span>Type their email to confirm</span><input value={typed} onChange={(e) => setTyped(e.target.value)} autoComplete="off" /></label>
      <BusyButton className="btn danger" type="submit" disabled={!match} busy={busy} busyLabel="Deleting">Delete user</BusyButton>
      <button className="btn ghost" type="button" onClick={onClose}>Cancel</button>
    </form>
  );
}
