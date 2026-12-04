"use client";
import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { useSession } from "@/lib/session";
import { BusyButton, ErrorText } from "./ui";

/** "Choose a new password": the link in the email carries a one-time token in ?token=... */
export function ResetForm() {
  const router = useRouter();
  const { signIn } = useSession();
  // The token is single use. Read it once, then take it out of the address bar and the browser history.
  const token = useRef<string | null>(null);
  const [checked, setChecked] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const read = useRef(false);   // React Strict Mode runs effects twice in development; the second run must not lose the token

  useEffect(() => {
    if (!read.current) {
      read.current = true;
      token.current = new URLSearchParams(location.search).get("token");
      history.replaceState(null, "", location.pathname);
    }
    setChecked(true);
  }, []);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const password = String(f.get("password") || "");
    setError("");
    if (password.length < 8) { setError("Use at least 8 characters."); return; }
    if (password !== String(f.get("again") || "")) { setError("The two passwords are different."); return; }
    setBusy(true);
    try {
      const res = await api.reset({ token: token.current || "", password });
      signIn(res.token, res.user);
      router.replace("/studio");
    } catch (ex) {
      setError(ex instanceof Error ? ex.message : "Could not save the password.");
      setBusy(false);
    }
  }

  const missing = checked && !token.current;

  return (
    <>
      <h1>Choose a new password</h1>
      <p className="muted" id="note">
        {missing
          ? "This link is not complete. Open the link from your email again, or ask for a new one on the sign-in screen."
          : "At least 8 characters. After saving you are signed in."}
      </p>
      {!missing && (
        <form onSubmit={submit} noValidate style={{ display: "grid", gap: "1rem", marginTop: "1.5rem" }}>
          <label className="field"><span>New password</span><input name="password" type="password" autoComplete="new-password" minLength={8} required /></label>
          <label className="field"><span>Type it again</span><input name="again" type="password" autoComplete="new-password" minLength={8} required /></label>
          <ErrorText>{error}</ErrorText>
          <BusyButton className="btn" type="submit" busy={busy} busyLabel="Saving" disabled={!checked}>Save password</BusyButton>
        </form>
      )}
      <p style={{ marginTop: "1.5rem" }}><Link href="/">Back to the website</Link></p>
    </>
  );
}
