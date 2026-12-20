"use client";
import Link from "next/link";
import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { api } from "@/lib/api";
import { useSite } from "@/lib/site";
import { BrandMark } from "@/components/ui";
import { useToast } from "@/components/Toasts";

function CheckInboxInner() {
  const { config } = useSite();
  const params = useSearchParams();
  const toast = useToast();
  const email = params.get("email") || "";
  const [cooldown, setCooldown] = useState(0);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (cooldown <= 0) return;
    const t = setTimeout(() => setCooldown((c) => c - 1), 1000);
    return () => clearTimeout(t);
  }, [cooldown]);

  async function resend() {
    if (!email || cooldown > 0 || busy) return;
    setBusy(true);
    try {
      await api.forgot({ email });
      setCooldown(30);
      toast("Reset instructions sent again.");
    } catch (ex) {
      toast(ex instanceof Error ? ex.message : "Could not resend email.", "error");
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

        <main className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-8 flex flex-col items-center text-center gap-5">
          <div className="w-12 h-12 rounded-full bg-light-secondary-container text-light-on-secondary-container flex items-center justify-center">
            <span className="material-symbols-outlined text-headline-md" aria-hidden="true">mark_email_read</span>
          </div>

          <div className="flex flex-col gap-2">
            <h1 className="font-headline text-headline-md text-light-on-surface">Check your inbox</h1>
            <p className="font-body text-body-md text-light-on-surface-variant text-pretty">
              If an account matches{" "}
              {email ? <span className="font-medium text-light-on-surface">{email}</span> : "your email address"},
              password recovery instructions have been sent. Please check your inbox and spam folder.
            </p>
          </div>

          {email ? (
            <button
              type="button"
              disabled={cooldown > 0 || busy}
              onClick={resend}
              className="w-full py-2.5 px-4 rounded border border-light-outline-variant bg-light-surface-container-lowest hover:bg-light-surface-container disabled:opacity-60 disabled:cursor-not-allowed font-label text-label-lg text-light-on-surface transition-colors"
            >
              {cooldown > 0 ? `Resend available in ${cooldown}s` : busy ? "Sending..." : "Resend instructions"}
            </button>
          ) : null}

          <Link
            href="/sign-in"
            className="inline-flex items-center justify-center gap-1.5 font-label text-label-lg text-light-secondary hover:underline"
          >
            <span className="material-symbols-outlined text-title-md" aria-hidden="true">arrow_back</span>
            Back to sign in
          </Link>
        </main>
      </div>
    </div>
  );
}

export default function CheckYourInboxPage() {
  return (
    <Suspense>
      <CheckInboxInner />
    </Suspense>
  );
}
