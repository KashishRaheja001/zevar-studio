"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, type ReactNode } from "react";
import { BrandMark, Spinner } from "@/components/ui";
import { useStudioBoot } from "@/lib/studio";

const NAV = [
  { href: "/admin", label: "Overview" },
  { href: "/admin/orders", label: "Orders" },
  { href: "/admin/users", label: "Users" },
  { href: "/admin/photos", label: "Photos" },
  { href: "/admin/prompts", label: "Prompts" },
  { href: "/admin/reports", label: "Reports" },
  { href: "/admin/pricing", label: "Pricing" },
  { href: "/admin/settings", label: "Settings" },
];

/** Admin pages are for administrator accounts only. (The API enforces it too; this only decides what to draw.) */
export function AdminShell({ children }: { children: ReactNode }) {
  const { user, config, error } = useStudioBoot();
  const path = usePathname();
  useEffect(() => { document.title = "Admin — Zevar Studio"; }, []);

  let body: ReactNode;
  if (error) body = <div className="boot" role="alert">{error}</div>;
  else if (!user || !config) body = <div className="boot" role="status"><Spinner /> Loading</div>;
  else if (!user.is_admin) {
    body = <div className="boot" role="alert">This area is for administrators. Set ADMIN_EMAILS to include your email on the server, then sign in again.</div>;
  } else body = children;

  const current = (href: string) => (href === "/admin" ? path === "/admin" : path.startsWith(href));

  return (
    <div className="app-shell admin-shell">
      <a className="skip" href="#admin-main">Skip to content</a>
      <header className="bar">
        <div className="wrap bar-inner">
          <Link className="brand" href="/studio"><span className="mark"><BrandMark /></span><span>Admin</span></Link>
          <nav className="views" aria-label="Admin sections">
            {NAV.map((n) => <Link key={n.href} href={n.href} aria-current={current(n.href) ? "page" : undefined}>{n.label}</Link>)}
          </nav>
          <div className="bar-right"><Link className="btn ghost small" href="/studio">Back to studio</Link></div>
        </div>
      </header>
      <main className="wrap" id="admin-main" tabIndex={-1}>{body}</main>
    </div>
  );
}
