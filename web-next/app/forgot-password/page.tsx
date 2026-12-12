"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { api } from "@/lib/api";
import { firstZodError, forgotPasswordSchema } from "@/lib/schemas";
import { useSite } from "@/lib/site";
import { BrandMark, BusyButton, ErrorText } from "@/components/ui";

export default function ForgotPasswordPage() {
  const { config } = useSite();
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    const parsed = forgotPasswordSchema.safeParse({ email });
    if (!parsed.success) {
      setError(firstZodError(parsed.error));
      return;
    }
    setBusy(true);
    try {
      await api.forgot(parsed.data);
      router.push(`/check-your-inbox?email=${encodeURIComponent(parsed.data.email)}`);
    } catch (ex) {
      setError(ex instanceof Error ? ex.message : "Could not send reset link.");
    } finally {
      setBusy(false);
    }
  }

  const brandName = (config?.brand || "Zevar Studio").toUpperCase();

  return (
    <div className="bg-light-surface text-light-on-surface font-body antialiased min-h-screen flex flex-col items-center justify-center p-6">
      <div className="w-full max-w-md flex flex-col gap-8">
        <Link href="/" className="flex items-center justify-center gap-3">
          <BrandMark size={28} />
          <span className="font-label text-title-sm tracking-widest uppercase text-light-on-surface font-semibold">
            {brandName}
          </span>
        </Link>

        <main className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-8 flex flex-col gap-6">
          <div>
            <h1 className="font-headline text-headline-md text-light-on-surface mb-2">Forgot your password?</h1>
            <p className="font-body text-body-md text-light-on-surface-variant">
              Enter your registered email address and we&apos;ll help you reset your password.
            </p>
          </div>

          <ErrorText>{error}</ErrorText>

          <form onSubmit={onSubmit} className="flex flex-col gap-4" noValidate>
            <div>
              <label htmlFor="fp-email" className="block font-label text-label-lg text-light-on-surface mb-1.5">
                Email address
              </label>
              <input
                id="fp-email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@jewellerybrand.com"
                className="w-full px-3.5 py-2.5 rounded bg-light-surface border border-light-outline-variant focus:border-champagne-gold focus:ring-1 focus:ring-champagne-gold font-body text-body-md text-light-on-surface"
              />
            </div>
            <BusyButton
              type="submit"
              busy={busy}
              busyLabel="Sending..."
              className="w-full py-3 px-4 rounded bg-light-primary text-light-on-primary hover:bg-deep-charcoal/90 font-label text-label-lg transition-colors"
            >
              Send reset link
            </BusyButton>
          </form>

          <Link
            href="/sign-in"
            className="inline-flex items-center justify-center gap-1.5 font-label text-label-lg text-light-on-surface-variant hover:text-light-on-surface"
          >
            <span className="material-symbols-outlined text-title-md" aria-hidden="true">arrow_back</span>
            Back to sign in
          </Link>
        </main>
      </div>
    </div>
  );
}
