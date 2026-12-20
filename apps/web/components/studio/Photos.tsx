"use client";
import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import { api, mediaUrl } from "@/lib/api";
import { STYLE_ASSETS } from "@/lib/catalog-assets";
import { timeAgo } from "@/lib/format";
import { useStudio } from "@/lib/studio";
import type { Job } from "@/lib/types";
import { useToast } from "@/components/Toasts";
import { DownloadButton, fileName } from "./Create";

export function PhotosView() {
  const { config } = useStudio();
  const toast = useToast();
  const [jobs, setJobs] = useState<Job[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [catFilter, setCatFilter] = useState("all");
  const [styleFilter, setStyleFilter] = useState("all");
  const [sortOrder, setSortOrder] = useState<"newest" | "oldest">("newest");

  const load = useCallback(
    async (offset: number) => {
      setLoading(true);
      try {
        const res = await api.jobs(24, offset);
        setJobs((cur) => (offset ? [...cur, ...res.jobs] : res.jobs));
        setTotal(res.total);
      } catch (ex) {
        toast(ex instanceof Error ? ex.message : "Could not load your photos.", "error");
      } finally {
        setLoading(false);
      }
    },
    [toast]
  );

  useEffect(() => {
    void load(0);
  }, [load]);

  const typeLabel = useCallback(
    (key: string) => config.jewellery_types.find((x) => x.key === key)?.label ?? key,
    [config.jewellery_types]
  );
  const styleLabel = useCallback(
    (key: string) => STYLE_ASSETS[key]?.label ?? config.styles.find((x) => x.key === key)?.label ?? key,
    [config.styles]
  );

  const visible = useMemo(() => {
    const q = search.trim().toLowerCase();
    const list = jobs.filter((j) => {
      if (catFilter !== "all" && j.jewellery_type !== catFilter) return false;
      if (styleFilter !== "all" && j.style !== styleFilter) return false;
      if (q) {
        const t = typeLabel(j.jewellery_type).toLowerCase();
        const s = styleLabel(j.style).toLowerCase();
        if (!t.includes(q) && !s.includes(q)) return false;
      }
      return true;
    });
    if (sortOrder === "oldest") {
      return [...list].sort((a, b) => a.created_at.localeCompare(b.created_at));
    }
    return list;
  }, [jobs, catFilter, styleFilter, search, sortOrder, typeLabel, styleLabel]);

  return (
    <section aria-labelledby="photos-h" className="flex flex-col gap-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 id="photos-h" className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface mb-1">
            My photos
          </h1>
          <p className="font-body text-body-md text-light-on-surface-variant">
            All your jewellery photography, in one place.
          </p>
        </div>
        <Link
          href="/studio/create"
          className="px-4 py-2.5 rounded bg-light-primary text-light-on-primary font-label text-label-md w-fit"
        >
          Create photo
        </Link>
      </div>

      {/* Toolbar */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <input
          type="search"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search photos..."
          aria-label="Search images"
          className="px-3.5 py-2.5 rounded bg-light-surface-container-lowest border border-light-outline-variant font-body text-body-sm"
        />
        <select
          aria-label="Filter by category"
          value={catFilter}
          onChange={(e) => setCatFilter(e.target.value)}
          className="px-3.5 py-2.5 rounded bg-light-surface-container-lowest border border-light-outline-variant font-body text-body-sm"
        >
          <option value="all">All categories</option>
          {config.jewellery_types.map((t) => (
            <option key={t.key} value={t.key}>
              {t.label}
            </option>
          ))}
        </select>
        <select
          aria-label="Filter by style"
          value={styleFilter}
          onChange={(e) => setStyleFilter(e.target.value)}
          className="px-3.5 py-2.5 rounded bg-light-surface-container-lowest border border-light-outline-variant font-body text-body-sm"
        >
          <option value="all">All styles</option>
          {config.styles.map((s) => (
            <option key={s.key} value={s.key}>
              {STYLE_ASSETS[s.key]?.label ?? s.label}
            </option>
          ))}
        </select>
        <select
          aria-label="Sort order"
          value={sortOrder}
          onChange={(e) => setSortOrder(e.target.value as "newest" | "oldest")}
          className="px-3.5 py-2.5 rounded bg-light-surface-container-lowest border border-light-outline-variant font-body text-body-sm"
        >
          <option value="newest">Newest first</option>
          <option value="oldest">Oldest first</option>
        </select>
      </div>

      {/* Loading Skeleton */}
      {loading && jobs.length === 0 ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {[1, 2, 3].map((n) => (
            <div key={n} className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-4 flex flex-col gap-3 animate-pulse">
              <div className="w-full aspect-[4/3] bg-light-surface-container rounded" />
              <div className="h-4 w-1/2 bg-light-surface-container rounded" />
              <div className="h-3 w-1/3 bg-light-surface-container rounded" />
            </div>
          ))}
        </div>
      ) : visible.length === 0 ? (
        <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-12 text-center flex flex-col items-center gap-3">
          <span className="material-symbols-outlined text-display-md text-light-secondary" aria-hidden="true">
            photo_library
          </span>
          <h2 className="font-headline text-headline-md text-light-on-surface">
            {jobs.length === 0 ? "Your collection starts here." : "No matching photographs"}
          </h2>
          <p className="font-body text-body-md text-light-on-surface-variant">
            {jobs.length === 0
              ? "Create your first studio photo and it will appear here."
              : "Try clearing your search or filters."}
          </p>
          {jobs.length === 0 ? (
            <Link
              href="/studio/create"
              className="mt-2 px-6 py-2.5 rounded bg-light-primary text-light-on-primary font-label text-label-lg"
            >
              Create photo
            </Link>
          ) : (
            <button
              type="button"
              onClick={() => {
                setSearch("");
                setCatFilter("all");
                setStyleFilter("all");
              }}
              className="mt-2 px-6 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-label text-label-lg text-light-on-surface"
            >
              Reset filters
            </button>
          )}
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {visible.map((j) => {
            const isReady = j.status === "completed";
            const isFailed = j.status === "failed";
            const tLabel = typeLabel(j.jewellery_type);
            const sLabel = styleLabel(j.style);
            return (
              <article
                key={j.id}
                className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md overflow-hidden flex flex-col"
              >
                {isReady ? (
                  <Link href={`/studio/photos/${j.id}`} className="block aspect-[4/3] bg-light-surface-container-low overflow-hidden">
                    <img
                      src={mediaUrl(j.output_thumb_url || j.input_url)}
                      alt={`${tLabel} in ${sLabel}`}
                      loading="lazy"
                      className="w-full h-full object-cover"
                    />
                  </Link>
                ) : isFailed ? (
                  <Link
                    href={`/studio/photos/${j.id}`}
                    className="aspect-[4/3] bg-light-error-container/30 flex flex-col items-center justify-center gap-2 text-light-error"
                  >
                    <span className="material-symbols-outlined text-headline-md" aria-hidden="true">error_outline</span>
                    <span className="font-label text-label-md">Generation failed</span>
                  </Link>
                ) : (
                  <Link
                    href={`/studio/photos/${j.id}`}
                    className="aspect-[4/3] bg-light-surface-container-low flex flex-col items-center justify-center gap-2"
                  >
                    <span className="w-6 h-6 rounded-full border-2 border-champagne-gold border-t-transparent animate-spin" />
                    <span className="font-label text-label-md text-light-on-surface-variant">Processing...</span>
                  </Link>
                )}

                <div className="p-4 flex flex-col gap-2 flex-1 justify-between">
                  <div>
                    <div className="flex items-center justify-between gap-2 mb-1">
                      <span className="font-title text-title-sm text-light-on-surface truncate">{tLabel}</span>
                      <span
                        className={`px-2 py-0.5 rounded font-label text-label-md shrink-0 ${
                          isReady
                            ? "bg-light-success-container text-light-on-success-container"
                            : isFailed
                            ? "bg-light-error-container text-light-on-error-container"
                            : "bg-light-secondary-container text-light-on-secondary-container"
                        }`}
                      >
                        {isReady ? "Ready" : isFailed ? "Failed" : "Processing"}
                      </span>
                    </div>
                    <span className="font-body text-body-sm text-light-on-surface-variant">
                      {sLabel} · {timeAgo(j.created_at)}
                    </span>
                  </div>

                  <div className="pt-2 border-t border-light-outline-variant flex items-center gap-2">
                    <Link
                      href={`/studio/photos/${j.id}`}
                      className="flex-1 text-center py-1.5 rounded border border-light-outline-variant font-label text-label-md text-light-on-surface hover:bg-light-surface-container"
                    >
                      View
                    </Link>
                    {isReady && (
                      <DownloadButton
                        jobId={j.id}
                        name={fileName(j)}
                        className="flex-1 py-1.5 rounded bg-light-primary text-light-on-primary font-label text-label-md"
                      />
                    )}
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      )}

      {jobs.length < total && (
        <div className="flex justify-center pt-2">
          <button
            type="button"
            disabled={loading}
            onClick={() => void load(jobs.length)}
            className="px-6 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest hover:bg-light-surface-container font-label text-label-lg text-light-on-surface disabled:opacity-50"
          >
            {loading ? "Loading..." : "Show more"}
          </button>
        </div>
      )}
    </section>
  );
}
