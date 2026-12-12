"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import { api } from "@/lib/api";
import { useSession } from "@/lib/session";
import { useSite } from "@/lib/site";
import { BrandMark, BusyButton, ErrorText } from "@/components/ui";

export default function SignInPage() {
  const { config } = useSite();
  const { ready, hasToken, signIn } = useSession();
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPw, setShowPw] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (ready && hasToken) router.replace("/studio");
  }, [ready, hasToken, router]);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    const trimmed = email.trim();
    if (!trimmed || !trimmed.includes("@")) {
      setError("Please enter a valid email address.");
      return;
    }
    if (!password) {
      setError("Please enter your password.");
      return;
    }
    setBusy(true);
    try {
      const res = await api.login({ email: trimmed, password });
      signIn(res.token, res.user);
      router.push("/studio");
    } catch (ex) {
      setError(ex instanceof Error ? ex.message : "Could not sign in. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  const brandName = (config?.brand || "Zevar Studio").toUpperCase();

  return (
    <div className="bg-light-surface text-light-on-surface font-body antialiased min-h-screen grid grid-cols-1 lg:grid-cols-12">
      <aside className="lg:col-span-6 bg-light-surface-container-low border-b lg:border-b-0 lg:border-r border-light-outline-variant p-8 lg:p-14 flex flex-col justify-between gap-8">
        <Link href="/" className="flex items-center gap-3 w-fit">
          <BrandMark size={28} />
          <span className="font-label text-title-sm tracking-widest uppercase text-light-on-surface font-semibold">
            {brandName}
          </span>
        </Link>

        <div className="flex flex-col gap-6 max-w-lg">
          <h1 className="font-headline text-display-md-mobile lg:text-display-md text-light-on-surface text-balance">
            Welcome back to your studio.
          </h1>
          <p className="font-body text-body-lg text-light-on-surface-variant text-pretty">
            Your next professional jewellery photograph starts here.
          </p>
          <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-3">
            <img
              src="/img/hero-4.webp"
              alt="Classic studio photograph of a 22k gold necklace"
              className="w-full aspect-[4/3] object-cover rounded"
            />
          </div>
        </div>

        <p className="font-body text-body-sm text-light-on-surface-variant">
          AI-powered jewellery photography studio
        </p>
      </aside>

      <main className="lg:col-span-6 flex items-center justify-center p-6 sm:p-12">
        <div className="w-full max-w-md bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-8 flex flex-col gap-6">
          <div>
            <h2 className="font-headline text-headline-md text-light-on-surface mb-1">Sign in</h2>
            <p className="font-body text-body-sm text-light-on-surface-variant">
              Enter your studio account credentials.
            </p>
          </div>

          <ErrorText>{error}</ErrorText>

          <form onSubmit={onSubmit} className="flex flex-col gap-4" noValidate>
            <div>
              <label htmlFor="login-email" className="block font-label text-label-lg text-light-on-surface mb-1.5">
                Email address
              </label>
              <input
                id="login-email"
                type="email"
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@jewellerybrand.com"
                className="w-full px-3.5 py-2.5 rounded bg-light-surface border border-light-outline-variant focus:border-champagne-gold focus:ring-1 focus:ring-champagne-gold font-body text-body-md text-light-on-surface"
              />
            </div>

            <div>
              <div className="flex items-center justify-between mb-1.5">
                <label htmlFor="login-password" className="font-label text-label-lg text-light-on-surface">
                  Password
                </label>
                <Link href="/forgot-password" className="font-label text-label-md text-light-secondary hover:underline">
                  Forgot password?
                </Link>
              </div>
              <div className="relative">
                <input
                  id="login-password"
                  type={showPw ? "text" : "password"}
                  autoComplete="current-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter your password"
                  className="w-full pl-3.5 pr-11 py-2.5 rounded bg-light-surface border border-light-outline-variant focus:border-champagne-gold focus:ring-1 focus:ring-champagne-gold font-body text-body-md text-light-on-surface"
                />
                <button
                  type="button"
                  aria-label={showPw ? "Hide password" : "Show password"}
                  onClick={() => setShowPw((v) => !v)}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 p-1 text-light-on-surface-variant hover:text-light-on-surface"
                >
                  <span className="material-symbols-outlined text-title-md" aria-hidden="true">
                    {showPw ? "visibility_off" : "visibility"}
                  </span>
                </button>
              </div>
            </div>

            <BusyButton
              type="submit"
              busy={busy}
              busyLabel="Signing in..."
              className="w-full py-3 px-4 rounded bg-light-primary text-light-on-primary hover:bg-deep-charcoal/90 disabled:opacity-60 disabled:cursor-not-allowed font-label text-label-lg transition-colors"
            >
              Sign in
            </BusyButton>
          </form>

          <p className="text-center font-body text-body-sm text-light-on-surface-variant">
            Don&apos;t have an account?{" "}
            <Link href="/create-account" className="font-label text-label-lg text-light-secondary hover:underline">
              Create one.
            </Link>
          </p>
        </div>
      </main>
    </div>
  );
}
