import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import { Providers } from "@/components/Providers";
import "@/styles/globals.css";
import "@/styles/admin.css";
import "@/styles/next.css";

export const metadata: Metadata = {
  title: { default: "Zevar Studio — AI Jewellery Product Photography", template: "%s — Zevar Studio" },
  description: "Turn everyday jewellery photos into professional studio-quality catalogue images. Stones, metal, motifs, and proportions stay intact.",
  icons: { icon: "/favicon.svg" },
  manifest: "/manifest.webmanifest",
};

export const viewport: Viewport = { width: "device-width", initialScale: 1, viewportFit: "cover", themeColor: "#F8F6F1" };

const FONTS = "https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=Inter:wght@400;500;600&family=DM+Mono:wght@400;500&display=swap";
const ICONS = "https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=block";

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="" />
        <link href={FONTS} rel="stylesheet" />
        <link href={ICONS} rel="stylesheet" />
      </head>
      <body className="bg-light-surface text-light-on-surface font-body antialiased min-h-screen flex flex-col">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
