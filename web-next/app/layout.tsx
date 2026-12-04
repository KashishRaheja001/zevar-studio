import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import { Providers } from "@/components/Providers";
import { themeBootScript } from "@/lib/theme";
import "@/styles/site.css";
import "@/styles/landing.css";
import "@/styles/studio.css";
import "@/styles/admin.css";
import "@/styles/themes.css";
import "@/styles/next.css";

export const metadata: Metadata = {
  title: { default: "Zevar Studio — Catalogue photos of your jewellery from one phone photo", template: "%s — Zevar Studio" },
  description: "Upload a phone photo of any piece of jewellery and get studio, flat-lay, macro and bridal photographs back in about a minute. Stones, metal and design stay exactly as they are.",
  icons: { icon: "/favicon.svg" },
  manifest: "/manifest.webmanifest",
};

export const viewport: Viewport = { width: "device-width", initialScale: 1, viewportFit: "cover", themeColor: "#4a0e25" };

const FONTS = "https://fonts.googleapis.com/css2?family=Jost:wght@300;400;500;600&family=Marcellus&family=Noto+Serif+Devanagari:wght@500&display=swap";

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    // suppressHydrationWarning: the inline script below sets data-theme before React hydrates.
    <html lang="en" suppressHydrationWarning>
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="" />
        <link href={FONTS} rel="stylesheet" />
        <script dangerouslySetInnerHTML={{ __html: themeBootScript(process.env.NEXT_PUBLIC_DEFAULT_THEME || "royal") }} />
      </head>
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
