"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, type ReactNode } from "react";
import { BrandMark, Spinner } from "@/components/ui";
import { StudioProvider, useStudio, useStudioBoot } from "@/lib/studio";
import { useSession } from "@/lib/session";
import { ReportProvider } from "./Report";

const NAV = [
  { href: "/studio", label: "Create" },
  { href: "/studio/photos", label: "My photos" },
  { href: "/studio/credits", label: "Credits" },
  { href: "/studio/account", label: "Account" },
];

export function StudioShell({ children }: { children: ReactNode }) {
  const { user, config, error } = useStudioBoot();
  if (error) return <div className="app-shell"><main className="wrap"><div className="boot" role="alert">{error}</div></main></div>;
  if (!user || !config) {
    return <div className="app-shell"><main className="wrap"><div className="boot" role="status"><Spinner /> Loading your studio</div></main></div>;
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

  const current = (href: string) => (href === "/studio" ? path === "/studio" : path.startsWith(href));

  useEffect(() => { document.title = `Studio — ${config.brand}`; }, [config.brand]);

  return (
    <div className="app-shell">
      <a className="skip" href="#studio-main">Skip to content</a>
      <header className="bar">
        <div className="wrap bar-inner">
          <Link className="brand" href="/" aria-label="Home"><span className="mark"><BrandMark /></span><span>{config.brand}</span></Link>
          <nav className="views" aria-label="Studio sections">
            {NAV.map((n) => <Link key={n.href} href={n.href} aria-current={current(n.href) ? "page" : undefined}>{n.label}</Link>)}
          </nav>
          <div className="bar-right">
            <Link className="pill pill-link" href="/studio/credits" aria-label={`Credit balance: ${user.credits}`}><b id="credit-count">{user.credits}</b> credits</Link>
            {user.is_admin && <Link className="btn ghost small" href="/admin">Admin</Link>}
            <button className="btn ghost small" type="button" onClick={() => { signOut(); router.push("/"); }}>Sign out</button>
          </div>
        </div>
      </header>
      <main className="wrap" id="studio-main" tabIndex={-1}>
        {config.maintenance?.on && (
          <p className="maintenance" role="status">{config.maintenance.message || "New photos are paused for a short while. You can still download your photos."}</p>
        )}
        {children}
      </main>
    </div>
  );
}
