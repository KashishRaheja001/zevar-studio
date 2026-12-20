"use client";
import Link from "next/link";
import { useState } from "react";
import { FALLBACK_STYLES, STYLE_ASSETS } from "@/lib/catalog-assets";
import { useSession } from "@/lib/session";
import { useSite } from "@/lib/site";

export function StylesCards({ detailed = false }: { detailed?: boolean }) {
  const { config } = useSite();
  const { hasToken } = useSession();
  const [preview, setPreview] = useState<{ label: string; desc: string; image: string; alt: string } | null>(null);

  const styles = (config?.styles?.length ? config.styles : FALLBACK_STYLES).filter((s) => STYLE_ASSETS[s.key]);

  return (
    <>
      <div className={detailed ? "grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 items-stretch" : "grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 items-stretch"}>
        {styles.map((s) => {
          const meta = STYLE_ASSETS[s.key];
          const available = s.available !== false;
          const tryHref = hasToken ? `/studio/create?style=${encodeURIComponent(s.key)}` : "/create-account";

          if (!detailed) {
            if (!available) {
              return (
                <div key={s.key} className="bg-light-surface-container-low border border-light-outline-variant rounded-md overflow-hidden flex flex-col">
                  <div className="aspect-[4/3] bg-light-surface-container overflow-hidden border-b border-light-outline-variant flex flex-col items-center justify-center gap-2 text-light-on-surface-variant">
                    <span className="material-symbols-outlined text-headline-md" aria-hidden="true">{meta.icon}</span>
                    <span className="font-label text-label-md">Preview in preparation</span>
                  </div>
                  <div className="p-4 flex-1 flex flex-col justify-between gap-3">
                    <div>
                      <div className="flex flex-col items-start gap-1.5 mb-2">
                        <span className="px-2 py-0.5 rounded bg-light-surface-container-lowest text-light-on-surface-variant border border-light-outline-variant font-label text-label-md">
                          Coming soon
                        </span>
                        <h3 className="font-title text-title-md text-light-on-surface">{meta.label}</h3>
                      </div>
                      <p className="font-body text-body-sm text-light-on-surface-variant">{s.desc || meta.desc}</p>
                    </div>
                  </div>
                </div>
              );
            }

            return (
              <Link
                key={s.key}
                href="/styles"
                className="group bg-light-surface-container-lowest border border-light-outline-variant hover:border-champagne-gold rounded-md overflow-hidden flex flex-col transition-colors duration-state-change"
              >
                <div className="aspect-[4/3] bg-light-surface-container-low overflow-hidden border-b border-light-outline-variant">
                  <img src={meta.image} alt={meta.alt} loading="lazy" className={`w-full h-full ${meta.imgClass ?? "object-cover"}`} />
                </div>
                <div className="p-4 flex-1 flex flex-col justify-between gap-3">
                  <div>
                    <div className="flex flex-col items-start gap-1.5 mb-2">
                      <span className="px-2 py-0.5 rounded bg-light-success-container text-light-on-success-container font-label text-label-md">
                        Available
                      </span>
                      <h3 className="font-title text-title-md text-light-on-surface group-hover:text-light-secondary transition-colors">
                        {meta.label}
                      </h3>
                    </div>
                    <p className="font-body text-body-sm text-light-on-surface-variant">{s.desc || meta.desc}</p>
                  </div>
                </div>
              </Link>
            );
          }

          return (
            <article
              key={s.key}
              className={`border rounded-md overflow-hidden flex flex-col transition-colors duration-state-change ${
                available
                  ? "bg-light-surface-container-lowest border-light-outline-variant hover:border-champagne-gold"
                  : "bg-light-surface-container-low border-light-outline-variant"
              }`}
            >
              <div className="aspect-[4/3] bg-light-surface-container-low border-b border-light-outline-variant overflow-hidden">
                <img src={meta.image} alt={meta.alt} loading="lazy" className={`w-full h-full ${meta.imgClass ?? "object-cover"}`} />
              </div>
              <div className="p-6 flex-1 flex flex-col justify-between gap-5">
                <div className="flex flex-col gap-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <span
                      className={
                        available
                          ? "px-2.5 py-0.5 rounded bg-light-success-container text-light-on-success-container font-label text-label-md"
                          : "px-2.5 py-0.5 rounded bg-light-surface-container-lowest text-light-on-surface-variant border border-light-outline-variant font-label text-label-md"
                      }
                    >
                      {available ? "Available" : "Coming soon"}
                    </span>
                  </div>
                  <h2 className="font-headline text-headline-md text-light-on-surface">{meta.label}</h2>
                  <p className="font-body text-body-sm text-light-on-surface-variant">{s.desc || meta.desc}</p>
                  <div className="flex flex-wrap gap-1.5 pt-1">
                    {meta.tags.map((tag) => (
                      <span
                        key={tag}
                        className="px-2.5 py-1 rounded bg-light-surface-container text-light-on-surface-variant font-label text-label-md"
                      >
                        {tag}
                      </span>
                    ))}
                  </div>
                </div>
                <div className="pt-4 border-t border-light-outline-variant flex items-center gap-3">
                  <button
                    type="button"
                    onClick={() =>
                      setPreview({ label: meta.label, desc: s.desc || meta.desc, image: meta.image, alt: meta.alt })
                    }
                    className="flex-1 py-2.5 px-3 rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface hover:bg-light-surface-container font-label text-label-lg transition-colors"
                  >
                    View example
                  </button>
                  {available ? (
                    <Link
                      href={tryHref}
                      className="flex-1 text-center py-2.5 px-3 rounded bg-light-primary text-light-on-primary hover:bg-deep-charcoal/90 font-label text-label-lg transition-colors"
                    >
                      Try this style
                    </Link>
                  ) : (
                    <span className="flex-1 text-center py-2.5 px-3 rounded bg-light-surface-container text-light-on-surface-variant font-label text-label-lg">
                      Coming soon
                    </span>
                  )}
                </div>
              </div>
            </article>
          );
        })}
      </div>

      {preview && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="style-preview-title"
          className="fixed inset-0 z-50 bg-deep-charcoal/70 flex items-center justify-center p-gutter-lg"
          onClick={(e) => {
            if (e.target === e.currentTarget) setPreview(null);
          }}
        >
          <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md max-w-xl w-full overflow-hidden shadow-lg">
            <div className="flex items-center justify-between px-6 py-4 border-b border-light-outline-variant">
              <div>
                <h3 id="style-preview-title" className="font-title text-title-lg text-light-on-surface">
                  {preview.label}
                </h3>
                <p className="font-body text-body-sm text-light-on-surface-variant">{preview.desc}</p>
              </div>
              <button
                type="button"
                aria-label="Close preview"
                onClick={() => setPreview(null)}
                className="w-9 h-9 rounded border border-light-outline-variant flex items-center justify-center text-light-on-surface hover:bg-light-surface-container"
              >
                <span className="material-symbols-outlined text-title-md" aria-hidden="true">close</span>
              </button>
            </div>
            <div className="p-6 bg-light-surface">
              <img
                src={preview.image}
                alt={preview.alt}
                className="w-full max-h-96 object-contain rounded bg-light-surface-container-lowest border border-light-outline-variant"
              />
            </div>
          </div>
        </div>
      )}
    </>
  );
}
