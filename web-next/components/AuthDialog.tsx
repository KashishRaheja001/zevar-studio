"use client";
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type FormEvent, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { authDialogSignupSchema, firstZodError, forgotPasswordSchema, loginSchema } from "@/lib/schemas";
import { useSession } from "@/lib/session";
import { useSite } from "@/lib/site";
import { CloseButton, Modal } from "./Modal";
import { BusyButton, ErrorText } from "./ui";
import { useToast } from "./Toasts";

type Mode = "signup" | "login" | "forgot";
interface OpenOptions { mode?: Mode; onAuthed?: () => void }
const Ctx = createContext<(o?: OpenOptions) => void>(() => {});
export const useAuthDialog = () => useContext(Ctx);

/** Sign in / create account / forgot password. Mounted once; open it with `useAuthDialog()`. */
export function AuthDialogProvider({ children }: { children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const [mode, setMode] = useState<Mode>("signup");
  const after = useRef<(() => void) | undefined>(undefined);

  const openDialog = useCallback((o: OpenOptions = {}) => {
    setMode(o.mode ?? "signup");
    after.current = o.onAuthed;
    setOpen(true);
  }, []);

  const value = useMemo(() => openDialog, [openDialog]);
  return (
    <Ctx.Provider value={value}>
      {children}
      <AuthDialog open={open} mode={mode} setMode={setMode} onClose={() => setOpen(false)} onAuthed={() => after.current?.()} />
    </Ctx.Provider>
  );
}

function AuthDialog({ open, mode, setMode, onClose, onAuthed }: {
  open: boolean; mode: Mode; setMode: (m: Mode) => void; onClose: () => void; onAuthed: () => void;
}) {
  const { config } = useSite();
  const { signIn } = useSession();
  const router = useRouter();
  const toast = useToast();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const emailRef = useRef<HTMLInputElement>(null);
  const nameRef = useRef<HTMLInputElement>(null);
  const brand = config?.brand ?? "us";
  const bonus = config?.signup_credits ?? 0;

  useEffect(() => { setError(""); }, [mode, open]);
  useEffect(() => {
    if (!open) return;
    const t = setTimeout(() => (mode === "signup" ? nameRef.current : emailRef.current)?.focus(), 30);
    return () => clearTimeout(t);
  }, [open, mode]);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError("");
    const f = new FormData(e.currentTarget);
    const email = String(f.get("email") || "");
    const password = String(f.get("password") || "");
    if (mode === "forgot") {
      const parsed = forgotPasswordSchema.safeParse({ email });
      if (!parsed.success) { setError(firstZodError(parsed.error)); return; }
      setBusy(true);
      try { const r = await api.forgot(parsed.data); toast(r.message); setMode("login"); }
      catch (ex) { setError(ex instanceof Error ? ex.message : "Something went wrong."); }
      finally { setBusy(false); }
      return;
    }
    if (mode === "signup") {
      const parsed = authDialogSignupSchema.safeParse({
        name: String(f.get("name") || ""),
        email,
        password,
      });
      if (!parsed.success) { setError(firstZodError(parsed.error)); return; }
      setBusy(true);
      try {
        const res = await api.signup(parsed.data);
        signIn(res.token, res.user);
        onClose();
        if (onAuthed) onAuthed(); else router.push("/studio");
      } catch (ex) {
        setError(ex instanceof Error ? ex.message : "Something went wrong.");
      } finally {
        setBusy(false);
      }
      return;
    }
    const parsed = loginSchema.safeParse({ email, password });
    if (!parsed.success) { setError(firstZodError(parsed.error)); return; }
    setBusy(true);
    try {
      const res = await api.login(parsed.data);
      signIn(res.token, res.user);
      onClose();
      if (onAuthed) onAuthed(); else router.push("/studio");
    } catch (ex) {
      setError(ex instanceof Error ? ex.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  }

  const submitLabel = mode === "signup" ? "Create account" : mode === "forgot" ? "Email me a reset link" : "Sign in";
  const busyLabel = mode === "signup" ? "Creating account" : mode === "forgot" ? "Sending" : "Signing in";

  return (
    <Modal open={open} onClose={onClose} labelledBy="auth-title">
      <div className="dialog-body">
        <div className="dialog-head">
          <h2 id="auth-title">{mode === "forgot" ? "Reset your password" : `Welcome to ${brand}`}</h2>
          <CloseButton onClick={onClose} />
        </div>
        {mode !== "forgot" && (
          <div className="tabs" role="tablist">
            <button type="button" role="tab" id="tab-signup" aria-selected={mode === "signup"} onClick={() => setMode("signup")}>Create account</button>
            <button type="button" role="tab" id="tab-login" aria-selected={mode === "login"} onClick={() => setMode("login")}>Sign in</button>
          </div>
        )}
        <form noValidate onSubmit={submit} style={{ display: "grid", gap: "1rem" }}>
          {mode === "signup" && (
            <label className="field"><span>Your name</span><input ref={nameRef} name="name" autoComplete="name" maxLength={80} /></label>
          )}
          <label className="field"><span>Email</span><input ref={emailRef} name="email" type="email" autoComplete="email" required /></label>
          {mode !== "forgot" && (
            <label className="field">
              <span>Password</span>
              <input name="password" type="password" autoComplete={mode === "signup" ? "new-password" : "current-password"} minLength={8} required />
              {mode === "signup" && <small>At least 8 characters.</small>}
            </label>
          )}
          <ErrorText>{error}</ErrorText>
          <BusyButton className="btn" type="submit" busy={busy} busyLabel={busyLabel}>{submitLabel}</BusyButton>
          {mode === "login" && <button className="btn ghost small" type="button" onClick={() => setMode("forgot")}>Forgot your password?</button>}
          {mode === "forgot" && <button className="btn ghost small" type="button" onClick={() => setMode("login")}>Back to sign in</button>}
          {mode === "signup" && bonus > 0 && (
            <p className="muted" style={{ fontSize: "var(--t-s)" }}>You get {bonus} free photo {bonus === 1 ? "credit" : "credits"} when you sign up.</p>
          )}
        </form>
      </div>
    </Modal>
  );
}
