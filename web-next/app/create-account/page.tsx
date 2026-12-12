"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import { api } from "@/lib/api";
import { useSession } from "@/lib/session";
import { useSite } from "@/lib/site";
import { BrandMark, BusyButton, ErrorText } from "@/components/ui";

export default function CreateAccountPage() {
  const { config } = useSite();
  const { ready, hasToken, signIn } = useSession();
  const router = useRouter();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPw, setConfirmPw] = useState("");
  const [accepted, setAccepted] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (ready && hasToken) router.replace("/studio");
  }, [ready, hasToken, router]);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    const n = name.trim();
    const em = email.trim();
    if (!n) {
      setError("Please enter your name.");
      return;
    }
    if (!em || !em.includes("@")) {
      setError("Please enter a valid email address.");
      return;
    }
    if (password.length < 8) {
      setError("Use at least 8 characters for your password.");
      return;
    }
    if (password !== confirmPw) {
      setError("Passwords do not match.");
      return;
    }
    if (!accepted) {
      setError("Please accept the Terms of Service and Privacy Policy.");
      return;
    }
    setBusy(true);
    try {
      const res = await api.signup({ name: n, email: em, password });
      signIn(res.token, res.user);
      router.push("/onboarding");
    } catch (ex) {
      setError(ex instanceof Error ? ex.message : "Could not create account. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  const brandName = (config?.brand || "Zevar Studio").toUpperCase();
  const bonus = config?.signup_credits ?? 3;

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
            Create your photography studio.
          </h1>
          <p className="font-body text-body-lg text-light-on-surface-variant text-pretty">
            Join Zevar Studio and turn ordinary jewellery photographs into professional product images.
          </p>
          <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-3">
            <img
              src="/img/look-bridal.webp"
              alt="Bridal kundan necklace set on silk"
              className="w-full aspect-[4/3] object-cover rounded"
            />
          </div>
        </div>

        <p className="font-body text-body-sm text-light-on-surface-variant">
          {bonus > 0 ? `Start with ${bonus} free photos · No credit card required` : "Professional studio photography"}
        </p>
      </aside>

      <main className="lg:col-span-6 flex items-center justify-center p-6 sm:p-12">
        <div className="w-full max-w-md bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-8 flex flex-col gap-5">
          <div>
            <h2 className="font-headline text-headline-md text-light-on-surface mb-1">Create account</h2>
            <p className="font-body text-body-sm text-light-on-surface-variant">
              Set up your workspace in under a minute.
            </p>
          </div>

          <ErrorText>{error}</ErrorText>

          <form onSubmit={onSubmit} className="flex flex-col gap-4" noValidate>
            <div>
              <label htmlFor="reg-name" className="block font-label text-label-lg text-light-on-surface mb-1.5">
                Full name
              </label>
              <input
                id="reg-name"
                type="text"
                autoComplete="name"
                maxLength={80}
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Ananya Mehta"
                className="w-full px-3.5 py-2.5 rounded bg-light-surface border border-light-outline-variant focus:border-champagne-gold focus:ring-1 focus:ring-champagne-gold font-body text-body-md text-light-on-surface"
              />
            </div>

            <div>
              <label htmlFor="reg-email" className="block font-label text-label-lg text-light-on-surface mb-1.5">
                Email address
              </label>
              <input
                id="reg-email"
                type="email"
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="ananya@mehtajewels.com"
                className="w-full px-3.5 py-2.5 rounded bg-light-surface border border-light-outline-variant focus:border-champagne-gold focus:ring-1 focus:ring-champagne-gold font-body text-body-md text-light-on-surface"
              />
            </div>

            <div>
              <label htmlFor="reg-pw" className="block font-label text-label-lg text-light-on-surface mb-1.5">
                Password
              </label>
              <input
                id="reg-pw"
                type="password"
                autoComplete="new-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="At least 8 characters"
                className="w-full px-3.5 py-2.5 rounded bg-light-surface border border-light-outline-variant focus:border-champagne-gold focus:ring-1 focus:ring-champagne-gold font-body text-body-md text-light-on-surface"
              />
              <p className="mt-1.5 font-body text-body-sm text-light-on-surface-variant">
                Use 8+ characters with a mix of letters and numbers.
              </p>
            </div>

            <div>
              <label htmlFor="reg-pw2" className="block font-label text-label-lg text-light-on-surface mb-1.5">
                Confirm password
              </label>
              <input
                id="reg-pw2"
                type="password"
                autoComplete="new-password"
                value={confirmPw}
                onChange={(e) => setConfirmPw(e.target.value)}
                placeholder="Re-enter password"
                className="w-full px-3.5 py-2.5 rounded bg-light-surface border border-light-outline-variant focus:border-champagne-gold focus:ring-1 focus:ring-champagne-gold font-body text-body-md text-light-on-surface"
              />
            </div>

            <label className="flex items-start gap-2.5 cursor-pointer pt-1">
              <input
                type="checkbox"
                checked={accepted}
                onChange={(e) => setAccepted(e.target.checked)}
                className="mt-0.5 rounded border-light-outline-variant text-light-primary focus:ring-champagne-gold"
              />
              <span className="font-body text-body-sm text-light-on-surface-variant">
                I agree to the{" "}
                <Link href="/faq" className="text-light-on-surface underline">
                  Terms of Service
                </Link>{" "}
                and{" "}
                <Link href="/faq" className="text-light-on-surface underline">
                  Privacy Policy
                </Link>
                .
              </span>
            </label>

            <BusyButton
              type="submit"
              busy={busy}
              busyLabel="Creating account..."
              className="w-full py-3 px-4 rounded bg-light-primary text-light-on-primary hover:bg-deep-charcoal/90 disabled:opacity-60 font-label text-label-lg transition-colors"
            >
              Create account
            </BusyButton>
          </form>

          <p className="text-center font-body text-body-sm text-light-on-surface-variant">
            Already registered?{" "}
            <Link href="/sign-in" className="font-label text-label-lg text-light-secondary hover:underline">
              Sign in
            </Link>
          </p>
        </div>
      </main>
    </div>
  );
}
