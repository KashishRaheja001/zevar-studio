"use client";
import { useEffect, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { useAuthDialog } from "@/components/AuthDialog";
import { useSession } from "@/lib/session";
import { useSite } from "@/lib/site";

/** Opens the sign-up dialog, or the studio when the visitor is already signed in. */
export function StartButton({ className, children, mode = "signup", variant }: {
  className: string; children?: ReactNode; mode?: "signup" | "login";
  /** "cta" buttons read "Open studio" once signed in; plain ones keep their text. */
  variant?: "cta";
}) {
  const open = useAuthDialog();
  const router = useRouter();
  const { hasToken } = useSession();
  const { config } = useSite();
  const free = (config?.signup_credits ?? 1) > 0;
  const text = variant === "cta" && hasToken ? "Open studio" : (children ?? (free ? "Try it free" : "Get started"));
  return (
    <button className={className} type="button"
      onClick={() => (hasToken ? router.push("/studio") : open({ mode, onAuthed: () => router.push("/studio") }))}>
      {text}
    </button>
  );
}

/** "Sign in" in the top bar; gone once signed in. */
export function SignInButton() {
  const open = useAuthDialog();
  const router = useRouter();
  const { hasToken } = useSession();
  if (hasToken) return null;
  return <button className="btn ghost small" type="button" onClick={() => open({ mode: "login", onAuthed: () => router.push("/studio") })}>Sign in</button>;
}

/** The studio sends people here with ?login=1 when their session ended. */
export function LoginFromQuery() {
  const open = useAuthDialog();
  const router = useRouter();
  const { ready, hasToken } = useSession();
  useEffect(() => {
    if (ready && !hasToken && new URLSearchParams(location.search).has("login")) {
      open({ mode: "login", onAuthed: () => router.push("/studio") });
    }
  }, [ready, hasToken, open, router]);
  return null;
}

export function BrandName() {
  const { config } = useSite();
  return <>{config?.brand ?? "Zevar Studio"}</>;
}
