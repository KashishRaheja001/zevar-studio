"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import { api, auth } from "@/lib/api";
import {
  changePasswordSchema,
  deleteAccountSchema,
  firstZodError,
  profileUpdateSchema,
} from "@/lib/schemas";
import { loadStudioPrefs, saveStudioPrefs } from "@/lib/catalog-assets";
import { useSession } from "@/lib/session";
import { useStudio } from "@/lib/studio";
import { BusyButton, ErrorText } from "@/components/ui";
import { useToast } from "@/components/Toasts";

type Tab = "profile" | "business" | "prefs" | "security" | "support";

const TABS: { id: Tab; label: string }[] = [
  { id: "profile", label: "Personal profile" },
  { id: "business", label: "Business details" },
  { id: "prefs", label: "Preferences" },
  { id: "security", label: "Security" },
  { id: "support", label: "Support" },
];

export function AccountView() {
  const [tab, setTab] = useState<Tab>("profile");

  return (
    <section aria-labelledby="account-h" className="max-w-4xl w-full flex flex-col gap-6">
      <h1 id="account-h" className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface">
        Settings
      </h1>

      <div role="tablist" className="flex flex-wrap gap-2 border-b border-light-outline-variant pb-3">
        {TABS.map((t) => {
          const active = tab === t.id;
          return (
            <button
              key={t.id}
              type="button"
              role="tab"
              aria-selected={active}
              onClick={() => setTab(t.id)}
              className={
                active
                  ? "px-4 py-2 rounded bg-light-primary text-light-on-primary font-label text-label-md"
                  : "px-4 py-2 rounded bg-light-surface-container-lowest border border-light-outline-variant font-label text-label-md text-light-on-surface-variant"
              }
            >
              {t.label}
            </button>
          );
        })}
      </div>

      {tab === "profile" && <ProfileTab />}
      {tab === "business" && <BusinessTab />}
      {tab === "prefs" && <PreferencesTab />}
      {tab === "security" && <SecurityTab />}
      {tab === "support" && <SupportTab />}
    </section>
  );
}

function ProfileTab() {
  const { user, setUser } = useStudio();
  const toast = useToast();
  const [name, setName] = useState(user.name);
  const [email, setEmail] = useState(user.email);
  const [currentPw, setCurrentPw] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const emailChanged = email.trim().toLowerCase() !== user.email.toLowerCase();

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError("");
    const parsed = profileUpdateSchema.safeParse({
      name,
      email,
      currentEmail: user.email,
      currentPassword: currentPw,
    });
    if (!parsed.success) {
      setError(firstZodError(parsed.error));
      return;
    }
    setBusy(true);
    try {
      const body: { name?: string; email?: string; current_password?: string } = { name: parsed.data.name };
      if (parsed.data.email.toLowerCase() !== user.email.toLowerCase()) {
        body.email = parsed.data.email;
        body.current_password = parsed.data.currentPassword;
      }
      const updated = await api.updateMe(body);
      setUser(updated);
      setName(updated.name);
      setEmail(updated.email);
      setCurrentPw("");
      toast("Changes saved to your studio profile.");
    } catch (ex) {
      setError(ex instanceof Error ? ex.message : "Could not save your details.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form
      onSubmit={submit}
      noValidate
      className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 flex flex-col gap-4"
    >
      <h2 className="font-title text-title-md text-light-on-surface">Personal profile</h2>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div>
          <label htmlFor="sp-name" className="block font-label text-label-md mb-1">
            Full name
          </label>
          <input
            id="sp-name"
            type="text"
            maxLength={80}
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="w-full px-3.5 py-2.5 rounded bg-light-surface border border-light-outline-variant font-body text-body-sm"
          />
        </div>
        <div>
          <label htmlFor="sp-email" className="block font-label text-label-md mb-1">
            Email address
          </label>
          <input
            id="sp-email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="w-full px-3.5 py-2.5 rounded bg-light-surface border border-light-outline-variant font-body text-body-sm"
          />
        </div>
      </div>

      {emailChanged && (
        <div>
          <label htmlFor="sp-curpw" className="block font-label text-label-md mb-1">
            Current password (required to change email)
          </label>
          <input
            id="sp-curpw"
            type="password"
            value={currentPw}
            onChange={(e) => setCurrentPw(e.target.value)}
            className="w-full max-w-sm px-3.5 py-2.5 rounded bg-light-surface border border-light-outline-variant font-body text-body-sm"
          />
        </div>
      )}

      <ErrorText>{error}</ErrorText>

      <BusyButton
        type="submit"
        busy={busy}
        busyLabel="Saving..."
        className="px-5 py-2.5 rounded bg-light-primary text-light-on-primary font-label text-label-lg w-fit"
      >
        Save profile
      </BusyButton>
    </form>
  );
}

function BusinessTab() {
  const toast = useToast();
  const [businessName, setBusinessName] = useState("");
  const [businessType, setBusinessType] = useState("Retailer");
  const [country, setCountry] = useState("India");
  const [primaryUseCase, setPrimaryUseCase] = useState("Website catalogue");

  useEffect(() => {
    const p = loadStudioPrefs();
    setBusinessName(p.businessName);
    setBusinessType(p.businessType);
    setCountry(p.country);
    setPrimaryUseCase(p.primaryUseCase);
  }, []);

  function save(e: FormEvent) {
    e.preventDefault();
    saveStudioPrefs({
      businessName: businessName.trim(),
      businessType,
      country,
      primaryUseCase,
    });
    toast("Business details saved.");
  }

  return (
    <form
      onSubmit={save}
      className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 flex flex-col gap-4"
    >
      <h2 className="font-title text-title-md text-light-on-surface">Business details</h2>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div>
          <label className="block font-label text-label-md mb-1">Business name</label>
          <input
            type="text"
            value={businessName}
            onChange={(e) => setBusinessName(e.target.value)}
            placeholder="e.g., Mehta Heritage Jewels"
            className="w-full px-3.5 py-2.5 rounded bg-light-surface border border-light-outline-variant font-body text-body-sm"
          />
        </div>
        <div>
          <label className="block font-label text-label-md mb-1">Business type</label>
          <select
            value={businessType}
            onChange={(e) => setBusinessType(e.target.value)}
            className="w-full px-3.5 py-2.5 rounded bg-light-surface border border-light-outline-variant font-body text-body-sm"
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
          <label className="block font-label text-label-md mb-1">Country</label>
          <input
            type="text"
            value={country}
            onChange={(e) => setCountry(e.target.value)}
            className="w-full px-3.5 py-2.5 rounded bg-light-surface border border-light-outline-variant font-body text-body-sm"
          />
        </div>
        <div>
          <label className="block font-label text-label-md mb-1">Primary use case</label>
          <select
            value={primaryUseCase}
            onChange={(e) => setPrimaryUseCase(e.target.value)}
            className="w-full px-3.5 py-2.5 rounded bg-light-surface border border-light-outline-variant font-body text-body-sm"
          >
            <option>Website catalogue</option>
            <option>Marketplace</option>
            <option>WhatsApp catalogue</option>
            <option>Instagram</option>
            <option>Advertising</option>
          </select>
        </div>
      </div>
      <button type="submit" className="px-5 py-2.5 rounded bg-light-primary text-light-on-primary font-label text-label-lg w-fit">
        Save business details
      </button>
    </form>
  );
}

function PreferencesTab() {
  const toast = useToast();
  const [currency, setCurrency] = useState<"INR" | "USD">("INR");
  const [language, setLanguage] = useState("English");

  useEffect(() => {
    const p = loadStudioPrefs();
    setCurrency(p.currency);
    setLanguage(p.language);
  }, []);

  function save(e: FormEvent) {
    e.preventDefault();
    saveStudioPrefs({ currency, language });
    toast("Preferences saved.");
  }

  return (
    <form
      onSubmit={save}
      className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 flex flex-col gap-4"
    >
      <h2 className="font-title text-title-md text-light-on-surface">Preferences</h2>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div>
          <label className="block font-label text-label-md mb-1">Currency</label>
          <select
            value={currency}
            onChange={(e) => setCurrency(e.target.value as "INR" | "USD")}
            className="w-full px-3.5 py-2.5 rounded bg-light-surface border border-light-outline-variant font-body text-body-sm"
          >
            <option value="INR">INR (₹)</option>
            <option value="USD">USD ($)</option>
          </select>
        </div>
        <div>
          <label className="block font-label text-label-md mb-1">Language</label>
          <select
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
            className="w-full px-3.5 py-2.5 rounded bg-light-surface border border-light-outline-variant font-body text-body-sm"
          >
            <option>English</option>
          </select>
        </div>
      </div>
      <button type="submit" className="px-5 py-2.5 rounded bg-light-primary text-light-on-primary font-label text-label-lg w-fit">
        Save preferences
      </button>
    </form>
  );
}

function SecurityTab() {
  const { user, setUser } = useStudio();
  const { signOut } = useSession();
  const router = useRouter();
  const toast = useToast();

  const [cur, setCur] = useState("");
  const [nextPw, setNextPw] = useState("");
  const [again, setAgain] = useState("");
  const [pwError, setPwError] = useState("");
  const [pwBusy, setPwBusy] = useState(false);

  const [delOpen, setDelOpen] = useState(false);
  const [delPw, setDelPw] = useState("");
  const [delError, setDelError] = useState("");
  const [delBusy, setDelBusy] = useState(false);

  async function submitPassword(e: FormEvent) {
    e.preventDefault();
    setPwError("");
    const parsed = changePasswordSchema.safeParse({
      currentPassword: cur,
      newPassword: nextPw,
      confirmPassword: again,
    });
    if (!parsed.success) {
      setPwError(firstZodError(parsed.error));
      return;
    }
    setPwBusy(true);
    try {
      const res = await api.changePassword({
        current_password: parsed.data.currentPassword,
        new_password: parsed.data.newPassword,
      });
      auth.set(res.token);
      setUser(res.user);
      setCur("");
      setNextPw("");
      setAgain("");
      toast("Password changed. Other devices have been signed out.");
    } catch (ex) {
      setPwError(ex instanceof Error ? ex.message : "Could not change the password.");
    } finally {
      setPwBusy(false);
    }
  }

  async function submitDelete(e: FormEvent) {
    e.preventDefault();
    const parsed = deleteAccountSchema.safeParse({ password: delPw });
    if (!parsed.success) {
      setDelError(firstZodError(parsed.error));
      return;
    }
    setDelBusy(true);
    setDelError("");
    try {
      await api.deleteMe(parsed.data.password);
      signOut();
      toast("Your account has been deleted.");
      router.replace("/");
    } catch (ex) {
      setDelError(ex instanceof Error ? ex.message : "Could not delete the account.");
      setDelBusy(false);
    }
  }

  return (
    <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 flex flex-col gap-6">
      <form onSubmit={submitPassword} noValidate className="flex flex-col gap-4 max-w-md">
        <h2 className="font-title text-title-md text-light-on-surface">Change password</h2>
        <div>
          <label className="block font-label text-label-md mb-1">Current password</label>
          <input
            type="password"
            autoComplete="current-password"
            value={cur}
            onChange={(e) => setCur(e.target.value)}
            className="w-full px-3.5 py-2.5 rounded bg-light-surface border border-light-outline-variant font-body text-body-sm"
          />
        </div>
        <div>
          <label className="block font-label text-label-md mb-1">New password</label>
          <input
            type="password"
            autoComplete="new-password"
            value={nextPw}
            onChange={(e) => setNextPw(e.target.value)}
            placeholder="At least 8 characters"
            className="w-full px-3.5 py-2.5 rounded bg-light-surface border border-light-outline-variant font-body text-body-sm"
          />
        </div>
        <div>
          <label className="block font-label text-label-md mb-1">Confirm new password</label>
          <input
            type="password"
            autoComplete="new-password"
            value={again}
            onChange={(e) => setAgain(e.target.value)}
            className="w-full px-3.5 py-2.5 rounded bg-light-surface border border-light-outline-variant font-body text-body-sm"
          />
        </div>
        <ErrorText>{pwError}</ErrorText>
        <div className="flex flex-wrap gap-3">
          <BusyButton
            type="submit"
            busy={pwBusy}
            busyLabel="Updating..."
            className="px-5 py-2.5 rounded bg-light-primary text-light-on-primary font-label text-label-md"
          >
            Update password
          </BusyButton>
          <button
            type="button"
            onClick={() => {
              signOut();
              router.push("/");
            }}
            className="px-4 py-2.5 rounded border border-light-outline-variant font-label text-label-md text-light-on-surface"
          >
            Sign out
          </button>
        </div>
      </form>

      <div className="pt-5 border-t border-light-outline-variant flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <span className="font-title text-title-sm text-light-error block">Delete account</span>
          <span className="font-body text-body-sm text-light-on-surface-variant">
            Permanently remove your studio, photos, and {user.credits} remaining credits.
          </span>
        </div>
        <button
          type="button"
          onClick={() => {
            setDelError("");
            setDelPw("");
            setDelOpen(true);
          }}
          className="px-4 py-2 rounded bg-light-error text-light-on-error font-label text-label-md w-fit"
        >
          Delete account
        </button>
      </div>

      {delOpen && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 bg-deep-charcoal/70 flex items-center justify-center p-6"
          onClick={(e) => {
            if (e.target === e.currentTarget) setDelOpen(false);
          }}
        >
          <form
            onSubmit={submitDelete}
            className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md max-w-sm w-full p-6 flex flex-col gap-4 shadow-lg"
          >
            <h3 className="font-title text-title-lg text-light-on-surface">Delete your account?</h3>
            <p className="font-body text-body-sm text-light-on-surface-variant">
              All saved jewellery photographs and remaining credits will be permanently removed. Enter your password to
              confirm.
            </p>
            <input
              type="password"
              autoComplete="current-password"
              value={delPw}
              onChange={(e) => setDelPw(e.target.value)}
              placeholder="Current password"
              className="w-full px-3.5 py-2.5 rounded bg-light-surface border border-light-outline-variant font-body text-body-sm"
            />
            <ErrorText>{delError}</ErrorText>
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setDelOpen(false)}
                className="px-4 py-2 rounded border border-light-outline-variant font-label text-label-md"
              >
                Cancel
              </button>
              <BusyButton
                type="submit"
                busy={delBusy}
                busyLabel="Deleting..."
                className="px-4 py-2 rounded bg-light-error text-light-on-error font-label text-label-md"
              >
                Confirm delete
              </BusyButton>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}

function SupportTab() {
  const { config } = useStudio();
  return (
    <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 flex flex-col gap-3">
      <h2 className="font-title text-title-md text-light-on-surface">Support &amp; policies</h2>
      <Link href="/faq" className="font-label text-label-lg text-light-secondary hover:underline">
        Help centre &amp; FAQ
      </Link>
      {config.support_email ? (
        <a
          href={`mailto:${config.support_email}`}
          className="font-label text-label-lg text-light-on-surface hover:underline"
        >
          Contact support ({config.support_email})
        </a>
      ) : (
        <span className="font-body text-body-sm text-light-on-surface-variant">
          Use &ldquo;Report a problem&rdquo; on any photo to contact studio support.
        </span>
      )}
      <Link href="/pricing" className="font-label text-label-lg text-light-on-surface hover:underline">
        Credit &amp; refund policy
      </Link>
    </div>
  );
}
