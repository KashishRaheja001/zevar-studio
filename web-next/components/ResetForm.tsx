"use client";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState, type FormEvent } from "react";
import { api } from "@/lib/api";
import { firstZodError, resetPasswordSchema } from "@/lib/schemas";
import { useSession } from "@/lib/session";
import { useSite } from "@/lib/site";
import { BrandMark, BusyButton, ErrorText } from "@/components/ui";
import { useToast } from "@/components/Toasts";

function FormBody() {
  const { config } = useSite();
  const { signIn } = useSession();
  const router = useRouter();
  const toast = useToast();
  const token = useSearchParams().get("token") || "";
  const [password, setPassword] = useState("");
  const [confirmPw, setConfirmPw] = useState("");
  const [show1, setShow1] = useState(false);
  const [show2, setShow2] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const brandName = (config?.brand || "Zevar Studio").toUpperCase();

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    const parsed = resetPasswordSchema.safeParse({
      token,
      password,
      confirmPassword: confirmPw,
    });
    if (!parsed.success) {
      setError(firstZodError(parsed.error));
      return;
    }
    setBusy(true);
    try {
      const res = await api.reset({ token: parsed.data.token, password: parsed.data.password });
      signIn(res.token, res.user);
      toast("Your new password is saved.");
      router.replace("/studio");
    } catch (ex) {
      setError(ex instanceof Error ? ex.message : "That reset link is invalid or has expired.");
    } finally {
      setBusy(false);
    }
  }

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
            <h1 className="font-headline text-headline-md text-light-on-surface mb-1">Set a new password</h1>
            <p className="font-body text-body-sm text-light-on-surface-variant">
              Choose a strong password for your Zevar Studio account.
            </p>
          </div>

          {!token ? (
            <div className="flex flex-col gap-4">
              <div className="p-3.5 rounded border border-light-warning bg-light-warning-container text-light-on-warning-container text-body-sm">
                This reset link is missing its token. Please open the link from your email or request a new one.
              </div>
              <Link
                href="/forgot-password"
                className="w-full text-center py-3 px-4 rounded bg-light-primary text-light-on-primary font-label text-label-lg"
              >
                Request a new reset link
              </Link>
            </div>
          ) : (
            <form onSubmit={onSubmit} className="flex flex-col gap-4" noValidate>
              <div>
                <label htmlFor="rp-pw" className="block font-label text-label-lg text-light-on-surface mb-1.5">
                  New password
                </label>
                <div className="relative">
                  <input
                    id="rp-pw"
                    type={show1 ? "text" : "password"}
                    autoComplete="new-password"
                    minLength={8}
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="At least 8 characters"
                    className="w-full pl-3.5 pr-11 py-2.5 rounded bg-light-surface border border-light-outline-variant focus:border-champagne-gold focus:ring-1 focus:ring-champagne-gold font-body text-body-md text-light-on-surface"
                  />
                  <button
                    type="button"
                    aria-label={show1 ? "Hide password" : "Show password"}
                    onClick={() => setShow1((v) => !v)}
                    className="absolute right-2.5 top-1/2 -translate-y-1/2 p-1 text-light-on-surface-variant"
                  >
                    <span className="material-symbols-outlined text-title-md" aria-hidden="true">
                      {show1 ? "visibility_off" : "visibility"}
                    </span>
                  </button>
                </div>
              </div>

              <div>
                <label htmlFor="rp-pw2" className="block font-label text-label-lg text-light-on-surface mb-1.5">
                  Confirm new password
                </label>
                <div className="relative">
                  <input
                    id="rp-pw2"
                    type={show2 ? "text" : "password"}
                    autoComplete="new-password"
                    minLength={8}
                    required
                    value={confirmPw}
                    onChange={(e) => setConfirmPw(e.target.value)}
                    placeholder="Re-enter new password"
                    className="w-full pl-3.5 pr-11 py-2.5 rounded bg-light-surface border border-light-outline-variant focus:border-champagne-gold focus:ring-1 focus:ring-champagne-gold font-body text-body-md text-light-on-surface"
                  />
                  <button
                    type="button"
                    aria-label={show2 ? "Hide password" : "Show password"}
                    onClick={() => setShow2((v) => !v)}
                    className="absolute right-2.5 top-1/2 -translate-y-1/2 p-1 text-light-on-surface-variant"
                  >
                    <span className="material-symbols-outlined text-title-md" aria-hidden="true">
                      {show2 ? "visibility_off" : "visibility"}
                    </span>
                  </button>
                </div>
              </div>

              <ErrorText>{error}</ErrorText>

              <BusyButton
                type="submit"
                busy={busy}
                busyLabel="Updating password..."
                className="w-full py-3 px-4 rounded bg-light-primary text-light-on-primary hover:bg-deep-charcoal/90 font-label text-label-lg transition-colors"
              >
                Reset password
              </BusyButton>
            </form>
          )}
        </main>
      </div>
    </div>
  );
}

export function ResetForm() {
  return (
    <Suspense>
      <FormBody />
    </Suspense>
  );
}
