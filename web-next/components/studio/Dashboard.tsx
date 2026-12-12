"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api, downloadJob, mediaUrl } from "@/lib/api";
import { timeAgo } from "@/lib/format";
import { useStudio } from "@/lib/studio";
import type { Job } from "@/lib/types";
import { Spinner } from "@/components/ui";
import { useToast } from "@/components/Toasts";

function greetingByHour(): string {
  const h = new Date().getHours();
  if (h < 12) return "Good morning";
  if (h < 17) return "Good afternoon";
  return "Good evening";
}

export function DashboardView() {
  const { config, user } = useStudio();
  const toast = useToast();
  const [jobs, setJobs] = useState<Job[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [downloadingId, setDownloadingId] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    api
      .jobs(6, 0)
      .then((res) => {
        if (!live) return;
        setJobs(res.jobs || []);
        setTotal(res.total || 0);
      })
      .catch(() => {})
      .finally(() => {
        if (live) setLoading(false);
      });
    return () => {
      live = false;
    };
  }, []);

  const firstName = (user.name || "").trim().split(/\s+/)[0] || "there";
  const labelOf = (list: { key: string; label: string }[], key: string) =>
    list.find((item) => item.key === key)?.label ?? key;

  async function onDownload(j: Job) {
    setDownloadingId(j.id);
    try {
      await downloadJob(j.id, "original", `zevar-${j.jewellery_type}-${j.style}-${j.id.slice(0, 8)}`);
    } catch (ex) {
      toast(ex instanceof Error ? ex.message : "Download failed.", "error");
    } finally {
      setDownloadingId(null);
    }
  }

  return (
    <>
      {/* Welcome */}
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface">
            {greetingByHour()}, {firstName}.
          </h1>
          <p className="font-body text-body-md text-light-on-surface-variant">
            Ready to create something beautiful?
          </p>
        </div>
      </div>

      {/* Primary Action Card */}
      <section className="bg-light-surface-container-lowest border border-champagne-gold rounded-md p-6 lg:p-8 flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
        <div className="flex flex-col gap-2 max-w-xl">
          <span className="font-label text-label-md uppercase tracking-widest text-light-secondary">
            STUDIO WORKSPACE
          </span>
          <h2 className="font-headline text-headline-md text-light-on-surface">
            Create a new jewellery photo
          </h2>
          <p className="font-body text-body-md text-light-on-surface-variant">
            Upload a jewellery photograph and transform its presentation.
          </p>
        </div>
        <Link
          href="/studio/create"
          className="inline-flex items-center gap-2 px-6 py-3.5 rounded bg-light-primary text-light-on-primary hover:bg-deep-charcoal/90 font-label text-label-lg shrink-0 transition-colors"
        >
          <span className="material-symbols-outlined text-title-md" aria-hidden="true">add_photo_alternate</span>
          Start creating
        </Link>
      </section>

      {/* Studio Summary */}
      <section aria-label="Studio summary" className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-5 flex flex-col gap-1">
          <span className="font-label text-label-md text-light-on-surface-variant">Available credits</span>
          <span className="font-headline text-headline-md text-light-on-surface tabular-nums">{user.credits}</span>
        </div>
        <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-5 flex flex-col gap-1">
          <span className="font-label text-label-md text-light-on-surface-variant">Generated photographs</span>
          <span className="font-headline text-headline-md text-light-on-surface tabular-nums">{total}</span>
        </div>
        <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-5 flex flex-col gap-1">
          <span className="font-label text-label-md text-light-on-surface-variant">Recent activity</span>
          <span className="font-body text-body-md text-light-on-surface">
            {jobs[0] ? timeAgo(jobs[0].created_at) : "No photos yet"}
          </span>
        </div>
      </section>

      {/* Recent Creations */}
      {loading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {[1, 2, 3].map((n) => (
            <div key={n} className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-4 flex flex-col gap-3 animate-pulse">
              <div className="w-full aspect-[4/3] bg-light-surface-container rounded" />
              <div className="h-4 w-1/2 bg-light-surface-container rounded" />
              <div className="h-3 w-1/3 bg-light-surface-container rounded" />
            </div>
          ))}
        </div>
      ) : jobs.length > 0 ? (
        <section className="flex flex-col gap-4">
          <div className="flex items-center justify-between">
            <h2 className="font-title text-title-lg text-light-on-surface">Recent creations</h2>
            <Link href="/studio/photos" className="font-label text-label-lg text-light-secondary hover:underline">
              View all
            </Link>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
            {jobs.map((j) => {
              const typeLabel = labelOf(config.jewellery_types, j.jewellery_type);
              const styleLabel = labelOf(config.styles, j.style);
              const isReady = j.status === "completed";
              const isFailed = j.status === "failed";
              return (
                <article
                  key={j.id}
                  className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md overflow-hidden flex flex-col"
                >
                  <Link href={`/studio/photos/${j.id}`} className="block aspect-[4/3] bg-light-surface-container-low overflow-hidden">
                    <img
                      src={mediaUrl(j.output_thumb_url || j.input_url)}
                      alt={`${typeLabel} in ${styleLabel}`}
                      className="w-full h-full object-cover"
                    />
                  </Link>
                  <div className="p-4 flex flex-col gap-3 flex-1 justify-between">
                    <div>
                      <div className="flex items-center justify-between gap-2 mb-1">
                        <span className="font-title text-title-sm text-light-on-surface truncate">
                          {typeLabel} · {styleLabel}
                        </span>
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
                        {timeAgo(j.created_at)}
                      </span>
                    </div>

                    <div className="flex items-center gap-2 pt-2 border-t border-light-outline-variant">
                      <Link
                        href={`/studio/photos/${j.id}`}
                        className="flex-1 text-center py-2 rounded border border-light-outline-variant font-label text-label-md text-light-on-surface hover:bg-light-surface-container"
                      >
                        View
                      </Link>
                      {isReady && (
                        <button
                          type="button"
                          disabled={downloadingId === j.id}
                          onClick={() => onDownload(j)}
                          className="flex-1 py-2 rounded bg-light-primary text-light-on-primary font-label text-label-md disabled:opacity-60 inline-flex items-center justify-center gap-1.5"
                        >
                          {downloadingId === j.id ? <Spinner /> : null}
                          <span>Download</span>
                        </button>
                      )}
                    </div>
                  </div>
                </article>
              );
            })}
          </div>
        </section>
      ) : (
        <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-10 text-center flex flex-col items-center gap-3">
          <div className="w-12 h-12 rounded-full bg-light-surface-container flex items-center justify-center text-light-secondary">
            <span className="material-symbols-outlined text-headline-md" aria-hidden="true">photo_library</span>
          </div>
          <h3 className="font-title text-title-md text-light-on-surface">No generated photos yet</h3>
          <p className="font-body text-body-sm text-light-on-surface-variant max-w-md">
            Start your first jewellery photoshoot to see your finished images here.
          </p>
          <Link
            href="/studio/create"
            className="mt-2 px-5 py-2.5 rounded bg-light-primary text-light-on-primary font-label text-label-lg"
          >
            Create your first photo
          </Link>
        </section>
      )}
    </>
  );
}
