"use client";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, downloadJob, mediaUrl } from "@/lib/api";
import { aspectClassForFormat, STYLE_ASSETS } from "@/lib/catalog-assets";
import { plural, timeAgo } from "@/lib/format";
import { useStudio } from "@/lib/studio";
import type { Job } from "@/lib/types";
import { Compare } from "@/components/Compare";
import { BusyButton, ErrorText, Spinner } from "@/components/ui";
import { useToast } from "@/components/Toasts";
import { EXACT_FALLBACK_NOTE, fileName } from "./Create";
import { useReport } from "./Report";

export function PhotoDetailView() {
  const { id } = useParams<{ id: string }>();
  const { config } = useStudio();
  const report = useReport();
  const toast = useToast();
  const router = useRouter();

  const [job, setJob] = useState<Job | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [delOpen, setDelOpen] = useState(false);
  const [delBusy, setDelBusy] = useState(false);
  const [delError, setDelError] = useState("");
  const [dlBusy, setDlBusy] = useState(false);

  useEffect(() => {
    if (!id) return;
    let live = true;
    setLoading(true);
    api
      .job(id)
      .then((j) => {
        if (live) setJob(j);
      })
      .catch((ex) => {
        if (live) setError(ex instanceof Error ? ex.message : "Could not load photo.");
      })
      .finally(() => {
        if (live) setLoading(false);
      });
    return () => {
      live = false;
    };
  }, [id]);

  if (loading) {
    return (
      <div className="py-16 flex items-center justify-center gap-3 text-light-on-surface-variant">
        <Spinner />
        <span>Loading photograph details...</span>
      </div>
    );
  }

  if (error || !job) {
    return (
      <div className="max-w-lg mx-auto py-12 flex flex-col items-center text-center gap-4">
        <ErrorText>{error || "Photograph not found."}</ErrorText>
        <Link href="/studio/photos" className="px-5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-label text-label-lg">
          Back to My photos
        </Link>
      </div>
    );
  }

  const typeLabel = config.jewellery_types.find((t) => t.key === job.jewellery_type)?.label ?? job.jewellery_type;
  const styleLabel = STYLE_ASSETS[job.style]?.label ?? config.styles.find((s) => s.key === job.style)?.label ?? job.style;
  const fmt = config.formats.find((f) => f.key === job.output_format);
  const tierLabel = config.quality[job.quality]?.label ?? job.quality;
  const completed = job.status === "completed" && !!job.output_full_url;

  async function onDownload() {
    if (!job) return;
    setDlBusy(true);
    try {
      await downloadJob(job.id, "original", fileName(job));
    } catch (ex) {
      toast(ex instanceof Error ? ex.message : "Download failed.", "error");
    } finally {
      setDlBusy(false);
    }
  }

  async function confirmDelete() {
    if (!job) return;
    setDelBusy(true);
    setDelError("");
    try {
      await api.deleteJob(job.id);
      toast("Photo deleted.");
      router.replace("/studio/photos");
    } catch (ex) {
      setDelError(ex instanceof Error ? ex.message : "Could not delete the photo.");
      setDelBusy(false);
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between gap-4">
        <Link
          href="/studio/photos"
          className="inline-flex items-center gap-2 font-label text-label-lg text-light-on-surface hover:text-light-secondary"
        >
          <span className="material-symbols-outlined text-title-md" aria-hidden="true">arrow_back</span>
          Back to My photos
        </Link>
        {completed && (
          <BusyButton
            type="button"
            busy={dlBusy}
            busyLabel="Preparing..."
            onClick={onDownload}
            className="px-4 py-2 rounded bg-light-primary text-light-on-primary font-label text-label-md"
          >
            Download
          </BusyButton>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        <div className="lg:col-span-8 flex flex-col gap-4">
          <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-3">
            {completed ? (
              <Compare
                before={mediaUrl(job.input_url)}
                after={mediaUrl(job.output_full_url)}
                beforeAlt="Original shop photo"
                afterAlt={`${typeLabel} ${styleLabel} studio result`}
                beforeLabel="Original"
                afterLabel="Studio result"
                aspectClass={aspectClassForFormat(job.output_format)}
              />
            ) : (
              <div className="p-10 text-center flex flex-col items-center gap-3">
                <span className="material-symbols-outlined text-display-md text-light-on-surface-variant" aria-hidden="true">
                  {job.status === "failed" ? "error_outline" : "hourglass_top"}
                </span>
                <p className="font-body text-body-md text-light-on-surface">
                  {job.status === "failed"
                    ? job.error_message || "This photo could not be created."
                    : "This photo is still being created. Check back in a moment."}
                </p>
                {job.status === "failed" && job.refunded && (
                  <p className="font-body text-body-sm text-light-on-surface-variant">Your credit was returned.</p>
                )}
              </div>
            )}
          </div>

          <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-4 flex items-center gap-4">
            <img
              src={mediaUrl(job.input_url)}
              alt="Original shop photo"
              className="w-24 aspect-[4/3] object-cover rounded border border-light-outline-variant"
            />
            <div>
              <span className="font-title text-title-sm text-light-on-surface block">Original source photograph</span>
              <span className="font-body text-body-sm text-light-on-surface-variant">
                Retained in your studio for comparison.
              </span>
            </div>
          </div>
        </div>

        <div className="lg:col-span-4 flex flex-col gap-5">
          {completed && job.exact_fallback && (
            <p className="p-3.5 rounded border border-light-warning bg-light-warning-container text-light-on-warning-container text-body-sm">
              {EXACT_FALLBACK_NOTE}
            </p>
          )}
          <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 flex flex-col gap-3">
            <h1 className="font-headline text-headline-md text-light-on-surface">
              {typeLabel} · {styleLabel}
            </h1>
            <div className="flex justify-between text-body-sm pt-2 border-t border-light-outline-variant">
              <span className="text-light-on-surface-variant">Category</span>
              <span className="font-label">{typeLabel}</span>
            </div>
            <div className="flex justify-between text-body-sm">
              <span className="text-light-on-surface-variant">Style</span>
              <span className="font-label">{styleLabel}</span>
            </div>
            <div className="flex justify-between text-body-sm">
              <span className="text-light-on-surface-variant">Quality</span>
              <span className="font-label">{tierLabel}</span>
            </div>
            <div className="flex justify-between text-body-sm">
              <span className="text-light-on-surface-variant">Aspect ratio</span>
              <span className="font-mono text-mono-sm">{fmt?.ratio ?? job.output_format}</span>
            </div>
            <div className="flex justify-between text-body-sm">
              <span className="text-light-on-surface-variant">Credits used</span>
              <span className="font-mono text-mono-sm tabular-nums">
                {plural(job.credits_used, "credit", "credits")}
              </span>
            </div>
            <div className="flex justify-between text-body-sm">
              <span className="text-light-on-surface-variant">Generated</span>
              <span>{timeAgo(job.created_at)}</span>
            </div>
          </div>

          <div className="flex flex-col gap-2.5">
            {completed && (
              <BusyButton
                type="button"
                busy={dlBusy}
                busyLabel="Preparing..."
                onClick={onDownload}
                className="w-full py-2.5 px-4 rounded bg-light-primary text-light-on-primary font-label text-label-lg"
              >
                Download image
              </BusyButton>
            )}
            <Link
              href="/studio/create"
              className="w-full text-center py-2.5 px-4 rounded border border-light-outline-variant bg-light-surface-container-lowest font-label text-label-lg text-light-on-surface hover:bg-light-surface-container"
            >
              Create another
            </Link>
            {completed && (
              <button
                type="button"
                onClick={() => report(job.id)}
                className="w-full text-center py-2.5 px-4 rounded border border-light-outline-variant bg-light-surface-container-lowest font-label text-label-lg text-light-on-surface hover:bg-light-surface-container"
              >
                Report a problem
              </button>
            )}
            <button
              type="button"
              onClick={() => setDelOpen(true)}
              className="w-full py-2.5 px-4 rounded text-light-error hover:bg-light-error-container font-label text-label-md"
            >
              Delete photo
            </button>
          </div>
        </div>
      </div>

      {delOpen && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="del-title"
          className="fixed inset-0 z-50 bg-deep-charcoal/70 flex items-center justify-center p-6"
          onClick={(e) => {
            if (e.target === e.currentTarget) setDelOpen(false);
          }}
        >
          <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md max-w-sm w-full p-6 flex flex-col gap-4 shadow-lg">
            <h2 id="del-title" className="font-title text-title-lg text-light-on-surface">
              Delete this photograph?
            </h2>
            <p className="font-body text-body-sm text-light-on-surface-variant">
              This action cannot be undone. Make sure you have downloaded any copies you need. Credits already used are
              not returned.
            </p>
            <ErrorText>{delError}</ErrorText>
            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setDelOpen(false)}
                className="px-4 py-2 rounded border border-light-outline-variant font-label text-label-md"
              >
                Cancel
              </button>
              <BusyButton
                type="button"
                busy={delBusy}
                busyLabel="Deleting..."
                onClick={confirmDelete}
                className="px-4 py-2 rounded bg-light-error text-light-on-error font-label text-label-md"
              >
                Delete
              </BusyButton>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
