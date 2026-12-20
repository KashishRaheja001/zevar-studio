"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { loadStudioPrefs, saveStudioPrefs } from "@/lib/catalog-assets";
import { useSession } from "@/lib/session";
import { useSite } from "@/lib/site";

export default function OnboardingPage() {
  const { config } = useSite();
  const { ready, hasToken } = useSession();
  const router = useRouter();
  const [step, setStep] = useState<1 | 2 | 3>(1);
  const [businessName, setBusinessName] = useState("");
  const [businessType, setBusinessType] = useState("Retailer");
  const [country, setCountry] = useState("India");
  const [primaryUseCase, setPrimaryUseCase] = useState("Website catalogue");

  useEffect(() => {
    if (ready && !hasToken) {
      router.replace("/create-account");
      return;
    }
    const p = loadStudioPrefs();
    setBusinessName(p.businessName);
    setBusinessType(p.businessType);
    setCountry(p.country);
    setPrimaryUseCase(p.primaryUseCase);
  }, [ready, hasToken, router]);

  function finishAndGo(target: string) {
    saveStudioPrefs({
      businessName: businessName.trim(),
      businessType,
      country,
      primaryUseCase,
      onboardingDone: true,
    });
    router.push(target);
  }

  const brandName = (config?.brand || "Zevar Studio").toUpperCase();
  const bonus = config?.signup_credits ?? 3;

  return (
    <div className="bg-light-surface text-light-on-surface font-body antialiased min-h-screen flex flex-col">
      <header className="border-b border-light-outline-variant bg-light-surface-container-lowest px-6 py-4">
        <div className="max-w-3xl mx-auto flex items-center justify-between gap-4">
          <Link href="/studio" className="font-label text-title-sm tracking-widest uppercase text-light-on-surface font-semibold">
            {brandName}
          </Link>
          <div className="flex items-center gap-2">
            <span className="font-mono text-mono-sm text-light-on-surface-variant">Step {step} of 3</span>
            <div className="w-28 h-1.5 rounded-full bg-light-surface-container overflow-hidden">
              <div
                className="h-full bg-champagne-gold transition-all"
                style={{ width: `${Math.round((step / 3) * 100)}%` }}
              />
            </div>
          </div>
        </div>
      </header>

      <main className="flex-1 flex items-center justify-center p-6">
        <div className="w-full max-w-2xl bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-8 lg:p-10">
          {step === 1 && (
            <section className="flex flex-col gap-6 items-center text-center">
              <div className="w-full max-w-md aspect-[4/3] rounded overflow-hidden border border-light-outline-variant bg-light-surface-container-low">
                <img
                  src="/img/hero-4.webp"
                  alt="Studio photograph of a 22k gold choker necklace"
                  className="w-full h-full object-cover"
                />
              </div>
              <div className="max-w-md flex flex-col gap-2">
                <h1 className="font-headline text-display-md-mobile lg:text-headline-lg text-light-on-surface">
                  Welcome to {config?.brand || "Zevar Studio"}.
                </h1>
                <p className="font-body text-body-md text-light-on-surface-variant">
                  Let&apos;s prepare your jewellery photography workspace.
                </p>
              </div>
              <button
                type="button"
                onClick={() => setStep(2)}
                className="px-8 py-3 rounded bg-light-primary text-light-on-primary hover:bg-deep-charcoal/90 font-label text-label-lg transition-colors"
              >
                Start
              </button>
            </section>
          )}

          {step === 2 && (
            <section className="flex flex-col gap-6">
              <div>
                <h1 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface mb-1">
                  Tell us about your business.
                </h1>
                <p className="font-body text-body-md text-light-on-surface-variant">
                  Help us tailor your studio defaults. Optional fields can be skipped.
                </p>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="sm:col-span-2">
                  <label htmlFor="ob-bname" className="block font-label text-label-lg text-light-on-surface mb-1.5">
                    Business name <span className="text-light-on-surface-variant font-normal">(optional)</span>
                  </label>
                  <input
                    id="ob-bname"
                    type="text"
                    value={businessName}
                    onChange={(e) => setBusinessName(e.target.value)}
                    placeholder="e.g., Zaveri & Sons Jewellers"
                    className="w-full px-3.5 py-2.5 rounded bg-light-surface border border-light-outline-variant focus:border-champagne-gold focus:ring-1 focus:ring-champagne-gold font-body text-body-md text-light-on-surface"
                  />
                </div>

                <div>
                  <label htmlFor="ob-btype" className="block font-label text-label-lg text-light-on-surface mb-1.5">
                    Business type
                  </label>
                  <select
                    id="ob-btype"
                    value={businessType}
                    onChange={(e) => setBusinessType(e.target.value)}
                    className="w-full px-3.5 py-2.5 rounded bg-light-surface border border-light-outline-variant focus:border-champagne-gold focus:ring-1 focus:ring-champagne-gold font-body text-body-md text-light-on-surface"
                  >
                    <option>Retailer</option>
                    <option>Wholesaler</option>
                    <option>Manufacturer</option>
                    <option>D2C brand</option>
                    <option>Independent jeweller</option>
                    <option>Other</option>
                  </select>
                </div>

                <div>
                  <label htmlFor="ob-country" className="block font-label text-label-lg text-light-on-surface mb-1.5">
                    Country
                  </label>
                  <select
                    id="ob-country"
                    value={country}
                    onChange={(e) => setCountry(e.target.value)}
                    className="w-full px-3.5 py-2.5 rounded bg-light-surface border border-light-outline-variant focus:border-champagne-gold focus:ring-1 focus:ring-champagne-gold font-body text-body-md text-light-on-surface"
                  >
                    <option>India</option>
                    <option>United States</option>
                    <option>United Arab Emirates</option>
                    <option>United Kingdom</option>
                    <option>Singapore</option>
                    <option>Other</option>
                  </select>
                </div>

                <div className="sm:col-span-2">
                  <label htmlFor="ob-use" className="block font-label text-label-lg text-light-on-surface mb-1.5">
                    Primary use case
                  </label>
                  <select
                    id="ob-use"
                    value={primaryUseCase}
                    onChange={(e) => setPrimaryUseCase(e.target.value)}
                    className="w-full px-3.5 py-2.5 rounded bg-light-surface border border-light-outline-variant focus:border-champagne-gold focus:ring-1 focus:ring-champagne-gold font-body text-body-md text-light-on-surface"
                  >
                    <option>Website catalogue</option>
                    <option>Marketplace</option>
                    <option>Instagram</option>
                    <option>WhatsApp catalogue</option>
                    <option>Advertising</option>
                  </select>
                </div>
              </div>

              <div className="pt-4 border-t border-light-outline-variant flex items-center justify-between gap-4">
                <button
                  type="button"
                  onClick={() => setStep(1)}
                  className="px-4 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-label text-label-lg text-light-on-surface hover:bg-light-surface-container"
                >
                  Back
                </button>
                <div className="flex items-center gap-3">
                  <button
                    type="button"
                    onClick={() => setStep(3)}
                    className="px-4 py-2.5 rounded text-light-on-surface-variant hover:text-light-on-surface font-label text-label-lg"
                  >
                    Skip
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      saveStudioPrefs({
                        businessName: businessName.trim(),
                        businessType,
                        country,
                        primaryUseCase,
                      });
                      setStep(3);
                    }}
                    className="px-6 py-2.5 rounded bg-light-primary text-light-on-primary hover:bg-deep-charcoal/90 font-label text-label-lg"
                  >
                    Continue
                  </button>
                </div>
              </div>
            </section>
          )}

          {step === 3 && (
            <section className="flex flex-col gap-6 items-center text-center">
              <div className="w-14 h-14 rounded-full bg-light-success-container text-light-on-success-container flex items-center justify-center">
                <span className="material-symbols-outlined text-headline-md" aria-hidden="true">photo_camera</span>
              </div>
              <div className="max-w-md flex flex-col gap-2">
                <h1 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface">
                  Your studio is ready.
                </h1>
                <p className="font-body text-body-md text-light-on-surface-variant">
                  Upload your first jewellery photograph and see what {config?.brand || "Zevar Studio"} can create.
                </p>
              </div>

              {bonus > 0 && (
                <div className="px-4 py-2.5 rounded bg-light-secondary-container text-light-on-secondary-container border border-champagne-gold/30 font-label text-label-lg">
                  {bonus} free {bonus === 1 ? "credit" : "credits"} ready for your first photos
                </div>
              )}

              <div className="w-full pt-4 border-t border-light-outline-variant flex items-center justify-between gap-4">
                <button
                  type="button"
                  onClick={() => setStep(2)}
                  className="px-4 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-label text-label-lg text-light-on-surface"
                >
                  Back
                </button>
                <div className="flex items-center gap-3">
                  <button
                    type="button"
                    onClick={() => finishAndGo("/studio")}
                    className="px-4 py-2.5 rounded text-light-on-surface-variant hover:text-light-on-surface font-label text-label-lg"
                  >
                    Go to dashboard
                  </button>
                  <button
                    type="button"
                    onClick={() => finishAndGo("/studio/create")}
                    className="inline-flex items-center gap-2 px-6 py-3 rounded bg-light-primary text-light-on-primary hover:bg-deep-charcoal/90 font-label text-label-lg"
                  >
                    <span className="material-symbols-outlined text-title-md" aria-hidden="true">add_photo_alternate</span>
                    Upload jewellery photo
                  </button>
                </div>
              </div>
            </section>
          )}
        </div>
      </main>
    </div>
  );
}
