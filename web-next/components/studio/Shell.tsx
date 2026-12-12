"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { BrandMark, Spinner } from "@/components/ui";
import { plural } from "@/lib/format";
import { useSession } from "@/lib/session";
import { StudioProvider, useStudio, useStudioBoot } from "@/lib/studio";
import { ReportProvider } from "./Report";

const SIDEBAR_NAV = [
  { href: "/studio", label: "Overview", icon: "home", exact: true },
  { href: "/studio/create", label: "Create photo", icon: "add_photo_alternate" },
  { href: "/studio/photos", label: "My photos", icon: "photo_library" },
  { href: "/studio/credits", label: "Credits", icon: "toll" },
  { href: "/studio/account", label: "Settings", icon: "settings" },
  { href: "/faq", label: "Help", icon: "help" },
];

function pageTitleForPath(path: string): string {
  if (path === "/studio") return "Overview";
  if (path.startsWith("/studio/create")) return "Create photo";
  if (path.startsWith("/studio/photos/")) return "Photo detail";
  if (path.startsWith("/studio/photos")) return "My photos";
  if (path.startsWith("/studio/credits/buy")) return "Buy credits";
  if (path.startsWith("/studio/credits")) return "Credits";
  if (path.startsWith("/studio/account")) return "Account settings";
  return "Studio";
}

function initialsOf(name: string, email: string): string {
  const parts = (name || "").trim().split(/\s+/).filter(Boolean);
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
  if (parts.length === 1 && parts[0].length >= 2) return parts[0].slice(0, 2).toUpperCase();
  return (email || "ZS").slice(0, 2).toUpperCase();
}

export function StudioShell({ children }: { children: ReactNode }) {
  const { user, config, error } = useStudioBoot();
  if (error) {
    return (
      <div className="min-h-screen bg-light-surface flex items-center justify-center p-6">
        <div className="max-w-md w-full bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 text-center font-body text-body-md text-light-error" role="alert">
          {error}
        </div>
      </div>
    );
  }
  if (!user || !config) {
    return (
      <div className="min-h-screen bg-light-surface flex items-center justify-center p-6">
        <div className="flex items-center gap-3 font-body text-body-md text-light-on-surface-variant" role="status">
          <Spinner />
          <span>Loading your studio...</span>
        </div>
      </div>
    );
  }
  return (
    <StudioProvider config={config} user={user}>
      <ReportProvider>
        <Frame>{children}</Frame>
      </ReportProvider>
    </StudioProvider>
  );
}

function Frame({ children }: { children: ReactNode }) {
  const { config, user } = useStudio();
  const { signOut } = useSession();
  const path = usePathname();
  const router = useRouter();
  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  const isCurrent = (href: string, exact?: boolean) => (exact ? path === href : path.startsWith(href));
  const title = pageTitleForPath(path);
  const brandName = (config.brand || "Zevar Studio").toUpperCase();
  const initials = initialsOf(user.name, user.email);

  useEffect(() => {
    document.title = `${title} — ${config.brand}`;
  }, [title, config.brand]);

  useEffect(() => {
    if (!menuOpen) return;
    const onDocClick = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) setMenuOpen(false);
    };
    document.addEventListener("mousedown", onDocClick);
    return () => document.removeEventListener("mousedown", onDocClick);
  }, [menuOpen]);

  return (
    <div className="bg-light-surface text-light-on-surface font-body antialiased min-h-screen flex">
      <a className="skip" href="#studio-main">
        Skip to content
      </a>

      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:w-64 shrink-0 flex-col border-r border-light-outline-variant bg-light-surface-container-lowest min-h-screen sticky top-0 h-screen">
        <Link href="/" className="h-16 px-6 border-b border-light-outline-variant flex items-center gap-3 shrink-0">
          <BrandMark size={24} />
          <span className="font-label text-title-sm tracking-widest uppercase font-semibold text-light-on-surface">
            {brandName}
          </span>
        </Link>

        <nav aria-label="Studio navigation" className="flex-1 p-4 flex flex-col gap-1 overflow-y-auto">
          {SIDEBAR_NAV.map((item) => {
            const active = isCurrent(item.href, item.exact);
            return (
              <Link
                key={item.href}
                href={item.href}
                aria-current={active ? "page" : undefined}
                className={
                  active
                    ? "flex items-center gap-3 px-3.5 py-2.5 rounded bg-light-surface-container text-light-on-surface font-label text-label-lg font-semibold"
                    : "flex items-center gap-3 px-3.5 py-2.5 rounded text-light-on-surface-variant hover:bg-light-surface-container-low hover:text-light-on-surface font-label text-label-lg transition-colors"
                }
              >
                <span
                  className={`material-symbols-outlined text-title-lg ${active ? "text-light-secondary" : ""}`}
                  aria-hidden="true"
                >
                  {item.icon}
                </span>
                <span>{item.label}</span>
              </Link>
            );
          })}

          {user.is_admin && (
            <Link
              href="/admin"
              className="mt-2 pt-3 border-t border-light-outline-variant flex items-center gap-3 px-3.5 py-2.5 rounded text-light-on-surface-variant hover:bg-light-surface-container-low hover:text-light-on-surface font-label text-label-lg transition-colors"
            >
              <span className="material-symbols-outlined text-title-lg" aria-hidden="true">admin_panel_settings</span>
              <span>Admin</span>
            </Link>
          )}
        </nav>
      </aside>

      {/* Main Workspace */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 border-b border-light-outline-variant bg-light-surface-container-lowest px-6 flex items-center justify-between gap-4 sticky top-0 z-30">
          <div className="flex items-center gap-3">
            <Link href="/" className="lg:hidden flex items-center gap-2">
              <BrandMark size={22} />
            </Link>
            <span className="font-title text-title-md text-light-on-surface">{title}</span>
          </div>

          <div className="flex items-center gap-3">
            <Link
              href="/studio/credits"
              aria-label={`Credit balance: ${user.credits}`}
              className="px-3 py-1.5 rounded bg-light-secondary-container text-light-on-secondary-container border border-champagne-gold/30 font-mono text-mono-sm tabular-nums"
            >
              <span id="credit-count">{plural(user.credits, "credit", "credits")}</span>
            </Link>

            <div className="relative" ref={menuRef}>
              <button
                type="button"
                aria-expanded={menuOpen}
                aria-label="Account menu"
                onClick={() => setMenuOpen((o) => !o)}
                className="flex items-center gap-2 p-1 pr-2 rounded border border-light-outline-variant bg-light-surface hover:bg-light-surface-container"
              >
                <span className="w-7 h-7 rounded-full bg-light-primary text-light-on-primary font-label text-label-md flex items-center justify-center">
                  {initials}
                </span>
                <span className="material-symbols-outlined text-title-md text-light-on-surface-variant" aria-hidden="true">
                  expand_more
                </span>
              </button>

              {menuOpen && (
                <div className="absolute right-0 mt-2 w-52 bg-light-surface-container-lowest border border-light-outline-variant rounded-md shadow-md py-1 z-50">
                  <div className="px-4 py-2 border-b border-light-outline-variant">
                    <p className="font-title text-title-sm text-light-on-surface truncate">{user.name || "Studio User"}</p>
                    <p className="font-body text-body-sm text-light-on-surface-variant truncate">{user.email}</p>
                  </div>
                  <Link
                    href="/studio/account"
                    onClick={() => setMenuOpen(false)}
                    className="block px-4 py-2 font-body text-body-sm text-light-on-surface hover:bg-light-surface-container"
                  >
                    Account settings
                  </Link>
                  <Link
                    href="/studio/credits"
                    onClick={() => setMenuOpen(false)}
                    className="block px-4 py-2 font-body text-body-sm text-light-on-surface hover:bg-light-surface-container"
                  >
                    Billing &amp; credits
                  </Link>
                  {user.is_admin && (
                    <Link
                      href="/admin"
                      onClick={() => setMenuOpen(false)}
                      className="block px-4 py-2 font-body text-body-sm text-light-on-surface hover:bg-light-surface-container"
                    >
                      Admin console
                    </Link>
                  )}
                  <button
                    type="button"
                    onClick={() => {
                      setMenuOpen(false);
                      signOut();
                      router.push("/");
                    }}
                    className="w-full text-left px-4 py-2 font-body text-body-sm text-light-error hover:bg-light-surface-container"
                  >
                    Sign out
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        <main id="studio-main" tabIndex={-1} className="flex-1 p-6 lg:p-10 pb-24 lg:pb-10 max-w-6xl w-full mx-auto flex flex-col gap-8">
          {config.maintenance?.on && (
            <div className="p-4 rounded-md border border-light-warning bg-light-warning-container text-light-on-warning-container font-body text-body-sm" role="status">
              {config.maintenance.message || "New photos are paused for a short while. You can still download your photos."}
            </div>
          )}
          {children}
        </main>
      </div>

      {/* Mobile Bottom Navigation */}
      <nav
        aria-label="Mobile navigation"
        className="lg:hidden fixed bottom-0 inset-x-0 z-40 bg-light-surface-container-lowest border-t border-light-outline-variant grid grid-cols-5 h-16 items-center px-1"
      >
        <Link
          href="/studio"
          className={`flex flex-col items-center justify-center gap-0.5 ${
            isCurrent("/studio", true) ? "text-light-on-surface font-semibold" : "text-light-on-surface-variant"
          }`}
        >
          <span className="material-symbols-outlined text-title-lg" aria-hidden="true">home</span>
          <span className="font-label text-label-md">Home</span>
        </Link>
        <Link
          href="/studio/photos"
          className={`flex flex-col items-center justify-center gap-0.5 ${
            isCurrent("/studio/photos") ? "text-light-on-surface font-semibold" : "text-light-on-surface-variant"
          }`}
        >
          <span className="material-symbols-outlined text-title-lg" aria-hidden="true">photo_library</span>
          <span className="font-label text-label-md">Photos</span>
        </Link>
        <Link
          href="/studio/create"
          className="flex flex-col items-center justify-center gap-0.5 py-1.5 mx-1 rounded bg-light-primary text-light-on-primary"
        >
          <span className="material-symbols-outlined text-title-lg" aria-hidden="true">add_photo_alternate</span>
          <span className="font-label text-label-md">Create</span>
        </Link>
        <Link
          href="/studio/credits"
          className={`flex flex-col items-center justify-center gap-0.5 ${
            isCurrent("/studio/credits") ? "text-light-on-surface font-semibold" : "text-light-on-surface-variant"
          }`}
        >
          <span className="material-symbols-outlined text-title-lg" aria-hidden="true">toll</span>
          <span className="font-label text-label-md">Credits</span>
        </Link>
        <Link
          href="/studio/account"
          className={`flex flex-col items-center justify-center gap-0.5 ${
            isCurrent("/studio/account") ? "text-light-on-surface font-semibold" : "text-light-on-surface-variant"
          }`}
        >
          <span className="material-symbols-outlined text-title-lg" aria-hidden="true">person</span>
          <span className="font-label text-label-md">Profile</span>
        </Link>
      </nav>
    </div>
  );
}
