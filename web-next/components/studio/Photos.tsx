"use client";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { api, mediaUrl } from "@/lib/api";
import { timeAgo } from "@/lib/format";
import { useStudio } from "@/lib/studio";
import type { Job } from "@/lib/types";
import { Compare } from "@/components/Compare";
import { CloseButton, Modal } from "@/components/Modal";
import { BusyButton, ErrorText } from "@/components/ui";
import { useToast } from "@/components/Toasts";
import { DownloadButton, fileName } from "./Create";
import { useReport } from "./Report";

export function PhotosView() {
  const { config } = useStudio();
  const toast = useToast();
  const [jobs, setJobs] = useState<Job[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [open, setOpen] = useState<Job | null>(null);

  const load = useCallback(async (offset: number) => {
    setLoading(true);
    try {
      const res = await api.jobs(24, offset);
      setJobs((cur) => (offset ? [...cur, ...res.jobs] : res.jobs));
      setTotal(res.total);
    } catch (ex) { toast(ex instanceof Error ? ex.message : "Could not load your photos.", "error"); }
    setLoading(false);
  }, [toast]);

  useEffect(() => { void load(0); }, [load]);

  const lab = (list: { key: string; label: string }[], key: string) => list.find((x) => x.key === key)?.label ?? key;

  return (
    <section aria-labelledby="photos-h">
      <div className="view-head"><h1 id="photos-h">My photos</h1><p className="muted">Everything you have created. Select a photo to compare and download.</p></div>
      <div className="gallery">
        {jobs.map((j) => {
          const bad = j.status === "failed";
          const text = j.status === "completed" ? timeAgo(j.created_at) : bad ? "Failed" : "Working";
          return (
            <button key={j.id} className="thumb" type="button" onClick={() => setOpen(j)}
              aria-label={`${lab(config.jewellery_types, j.jewellery_type)}, ${lab(config.styles, j.style)}, ${text}`}>
              <img src={mediaUrl(j.output_thumb_url || j.input_url)} alt="" loading="lazy" decoding="async" />
              <span className={`badge${bad ? " bad" : ""}`}>{text}</span>
            </button>
          );
        })}
      </div>
      {!loading && jobs.length === 0 && <p className="empty">No photos yet. <Link href="/studio">Create your first photoshoot</Link>.</p>}
      {jobs.length < total && (
        <div className="more"><BusyButton className="btn secondary" type="button" busy={loading} busyLabel="Loading" onClick={() => load(jobs.length)}>Show more</BusyButton></div>
      )}
      <Viewer job={open} onClose={() => setOpen(null)}
        onDeleted={(id) => { setJobs((cur) => cur.filter((j) => j.id !== id)); setTotal((t) => Math.max(0, t - 1)); setOpen(null); }} />
    </section>
  );
}

function Viewer({ job, onClose, onDeleted }: { job: Job | null; onClose: () => void; onDeleted: (id: string) => void }) {
  const { config } = useStudio();
  const report = useReport();
  const toast = useToast();
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => { setConfirming(false); setError(""); }, [job?.id]);

  const fmt = config.formats.find((f) => f.key === job?.output_format) ?? { w: 3, h: 4 };
  const title = job
    ? `${config.jewellery_types.find((t) => t.key === job.jewellery_type)?.label ?? job.jewellery_type} · ${config.styles.find((s) => s.key === job.style)?.label ?? job.style}`
    : "";

  async function remove() {
    if (!job) return;
    setBusy(true);
    setError("");
    try { await api.deleteJob(job.id); toast("Photo deleted."); onDeleted(job.id); }
    catch (ex) { setError(ex instanceof Error ? ex.message : "Could not delete the photo."); }
    setBusy(false);
  }

  return (
    <Modal open={job !== null} onClose={onClose} labelledBy="viewer-title" className="viewer">
      {job && (
        <div className="dialog-body">
          <div className="dialog-head"><h2 id="viewer-title">{title}</h2><CloseButton onClick={onClose} /></div>
          <div>
            {job.status === "completed" && job.output_full_url ? (
              <>
                <div className="frame" style={{ aspectRatio: `${fmt.w}/${fmt.h}` }}>
                  <Compare before={mediaUrl(job.input_url)} after={mediaUrl(job.output_full_url)} beforeAlt="Your original photo" afterAlt={`Finished ${title} photo`} start={30} />
                </div>
                <div className="actions">
                  <DownloadButton jobId={job.id} name={fileName(job)} />
                  <button className="btn ghost small" type="button" onClick={() => report(job.id)}>Report a problem</button>
                  {!confirming && <button className="btn ghost small danger-text" type="button" onClick={() => setConfirming(true)}>Delete photo</button>}
                </div>
                <p className="muted" style={{ marginTop: ".7rem", fontSize: "var(--t-s)" }}>Created {timeAgo(job.created_at)}</p>
              </>
            ) : (
              <>
                <p>{job.status === "failed" ? (job.error_message || "This photo could not be created.") : "This photo is still being created. Check back in a minute."}</p>
                {job.status === "failed" && job.refunded ? <p className="muted">Your credit was returned.</p> : null}
                {job.status === "failed" && !confirming && (
                  <div className="actions"><button className="btn ghost small danger-text" type="button" onClick={() => setConfirming(true)}>Delete photo</button></div>
                )}
              </>
            )}
            {confirming && (
              <div role="group" aria-label="Confirm delete" style={{ marginTop: "1rem", display: "grid", gap: ".7rem" }}>
                <p><b>Delete this photo for good?</b> It is removed from your account and cannot be brought back. Credits already used are not returned.</p>
                <div className="actions">
                  <BusyButton className="btn danger small" type="button" busy={busy} busyLabel="Deleting" onClick={remove}>Yes, delete it</BusyButton>
                  <button className="btn ghost small" type="button" onClick={() => setConfirming(false)}>Keep it</button>
                </div>
                <ErrorText>{error}</ErrorText>
              </div>
            )}
          </div>
        </div>
      )}
    </Modal>
  );
}
