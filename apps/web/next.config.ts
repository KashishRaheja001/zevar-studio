import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  // Plain <img> everywhere: the images are already optimised .webp files, and the Cloudflare free plan has no image service.
  images: { unoptimized: true },
  poweredByHeader: false,
  // Fewer build workers: on a PC with little free memory the default (one per core) runs out of memory while prerendering.
  experimental: { cpus: 2 },
  async redirects() {
    // The backend e-mails password links to RESET_PATH (default /reset.html, the static site's page).
    // Send those to the new page; the query string (?token=) is carried along.
    return [
      { source: "/reset.html", destination: "/reset-password", permanent: false },
      { source: "/studio.html", destination: "/studio", permanent: false },
      { source: "/admin.html", destination: "/admin", permanent: false },
      { source: "/index.html", destination: "/", permanent: false },
    ];
  },
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
        ],
      },
      // The password-reset page must not leak its token through the Referer header.
      { source: "/reset-password", headers: [{ key: "Referrer-Policy", value: "no-referrer" }] },
    ];
  },
};

export default nextConfig;
