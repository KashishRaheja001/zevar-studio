"use client";
import Link from "next/link";
import { useEffect, useState, type ChangeEvent } from "react";
import { api, downloadJob } from "@/lib/api";
import { plural } from "@/lib/format";
import { useStudio, type Card, type FileEntry } from "@/lib/studio";
import { Compare } from "@/components/Compare";
import { mediaUrl } from "@/lib/api";
import { BusyButton, ErrorText, Spinner } from "@/components/ui";
import { useToast } from "@/components/Toasts";
import { useReport } from "./Report";

const MESSAGES = [
  "Studying your piece: the metal, the stones, the shape.",
  "Setting up the light and the scene.",
  "Finishing the details.",
  "Most photos take under a minute. You can leave this page and come back.",
];

export function CreateView() {
  const { cards } = useStudio();
  return cards.length ? <Results /> : <Form />;
}

/* ------------------------------------------------------------------ the form */

interface TileProps {
  name: string; value: string; title: string; sub?: string; hindi?: string; extra?: React.ReactNode;
  checked: boolean; disabled?: boolean; onSelect: () => void;
}
function Tile({ name, value, title, sub, hindi, extra, checked, disabled, onSelect }: TileProps) {
  return (
    <label className={`pick${disabled ? " off" : ""}`}>
      <input type="radio" name={name} value={value} checked={checked} disabled={disabled} onChange={onSelect} />
      <span className="face">{extra}<span className="name">{title}</span>{sub ? <span className="sub">{sub}</span> : null}{hindi ? <span className="hi" lang="hi">{hindi}</span> : null}</span>
    </label>
  );
}

function Form() {
  const { config, user, sel, setSel, notes, setNotes, files, addFiles, removeFile, startRun, markSubmitted, refreshUser, redirectToLogin } = useStudio();
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [over, setOver] = useState(false);

  const pending = files.filter((f) => f.status !== "submitted");
  const ready = files.filter((f) => f.status === "ready");
  const uploadingNow = files.some((f) => f.status === "uploading");
  const tier = config.quality[sel.quality];
  const fmt = config.formats.find((f) => f.key === sel.format)!;
  const need = ready.length * tier.credits;
  const low = need > user.credits;
  const lab = (list: { key: string; label: string }[], key: string | null) => list.find((x) => x.key === key)?.label ?? key;
  const maintenance = !!config.maintenance?.on;
  const ok = !!sel.type && !!sel.style && ready.length > 0 && !uploadingNow && !low && !maintenance;

  let hint: React.ReactNode = "";
  if (!sel.type) hint = "Choose the piece to continue.";
  else if (!sel.style) hint = "Choose a look to continue.";
  else if (uploadingNow) hint = "Photos are still uploading.";
  else if (!ready.length) hint = "Add at least one photo.";
  else if (low) hint = <><Link href="/studio/credits">Add credits</Link> to create these photos.</>;
  else if (maintenance) hint = "New photos are paused for a short while.";

  const rows: [string, string | null][] = [
    ["Piece", sel.type ? lab(config.jewellery_types, sel.type) as string : null],
    ["Look", sel.style ? lab(config.styles, sel.style) as string : null],
    ["Size", `${fmt.label} (${fmt.ratio})`],
    ["Quality", tier.label],
    ["Photos", ready.length ? String(ready.length) : null],
  ];

  async function make() {
    setError("");
    if (!ready.length || !sel.type || !sel.style) return;
    setBusy(true);
    const started: Card[] = [];
    const done: string[] = [];
    for (const f of ready) {
      try {
        const job = await api.createJob({
          upload_id: f.uploadId!, jewellery_type: sel.type, style: sel.style, output_format: sel.format, quality: sel.quality,
          notes: notes.trim() || null,
        });
        done.push(f.id);
        started.push({ job, file: f });
      } catch (ex) {
        setError(ex instanceof Error ? ex.message : "Could not start the photo.");
        if ((ex as { status?: number }).status === 401) { redirectToLogin(); return; }
        break;
      }
    }
    setBusy(false);
    markSubmitted(done);
    await refreshUser();
    if (started.length) startRun(started);
  }

  const onPick = (e: ChangeEvent<HTMLInputElement>) => { if (e.target.files) addFiles(e.target.files, (m) => toast(m, "error")); e.target.value = ""; };

  return (
    <section aria-labelledby="create-h">
      <div className="view-head">
        <h1 id="create-h">New photoshoot</h1>
        <p className="muted">Choose the piece and the look, then add your photos.</p>
      </div>
      <div className="create">
        <form className="steps-col" noValidate onSubmit={(e) => e.preventDefault()}>
          <fieldset className="step">
            <legend><span className="n">1</span>Which piece is it?</legend>
            <div className="tiles types">
              {config.jewellery_types.map((t) => (
                <Tile key={t.key} name="type" value={t.key} title={t.label} sub={t.sub} hindi={t.hindi} checked={sel.type === t.key} onSelect={() => setSel((s) => ({ ...s, type: t.key }))} />
              ))}
            </div>
          </fieldset>
          <fieldset className="step">
            <legend><span className="n">2</span>Choose a look</legend>
            <div className="look-grid">
              {config.styles.map((s) => (
                <Tile key={s.key} name="style" value={s.key} title={s.label} disabled={s.available === false} sub={s.available === false ? "Coming soon" : s.desc}
                  checked={sel.style === s.key} onSelect={() => setSel((c) => ({ ...c, style: s.key }))} />
              ))}
            </div>
          </fieldset>
          <fieldset className="step">
            <legend><span className="n">3</span>Size and quality</legend>
            <div className="formats">
              {config.formats.map((f) => {
                const k = 26 / Math.max(f.w, f.h);
                return (
                  <Tile key={f.key} name="format" value={f.key} title={f.label} sub={f.ratio} checked={sel.format === f.key} onSelect={() => setSel((s) => ({ ...s, format: f.key }))}
                    extra={<span className="ratio-box" style={{ width: Math.round(f.w * k), height: Math.round(f.h * k) }} />} />
                );
              })}
            </div>
            <div className="quality">
              {Object.entries(config.quality).map(([key, q]) => (
                <Tile key={key} name="quality" value={key} title={`${q.label} · ${plural(q.credits, "credit", "credits")}`} sub={q.blurb} checked={sel.quality === key} onSelect={() => setSel((s) => ({ ...s, quality: key }))} />
              ))}
            </div>
          </fieldset>
          <fieldset className="step">
            <legend><span className="n">4</span>Add your photos</legend>
            <label className={`drop${over ? " over" : ""}`}
              onDragEnter={() => setOver(true)} onDragOver={() => setOver(true)} onDragLeave={() => setOver(false)} onDrop={() => setOver(false)}>
              <input type="file" accept="image/jpeg,image/png,image/webp,image/heic,image/heif,.heic,.heif" multiple onChange={onPick} />
              <svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M12 16V4M7 9l5-5 5 5M4 20h16" /></svg>
              <strong>Drop photos here or choose files</strong>
              <span className="muted">JPG, PNG, WEBP or HEIC. One piece per photo, up to 10 at a time.</span>
            </label>
            <ul className="uploads" aria-live="polite">
              {pending.map((f) => <UploadTile key={f.id} f={f} onRemove={() => removeFile(f.id)} />)}
            </ul>
            <label className="field note">
              <span>Anything we should keep in mind? (optional)</span>
              <textarea maxLength={300} value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="For example: soft smile, warm light, show the full length of the chain" />
            </label>
          </fieldset>
        </form>

        <aside className="summary" aria-labelledby="sum-h">
          <h2 id="sum-h">Your shoot</h2>
          <dl>
            {rows.map(([k, v]) => <div key={k}><dt>{k}</dt><dd className={v ? "" : "todo"}>{v || "Not chosen yet"}</dd></div>)}
          </dl>
          <div className="cost">
            <span className="total">{need ? plural(need, "credit", "credits") : "0 credits"}</span>
            <span className={low ? "low" : "muted"}>{low ? `You have ${user.credits}. Add ${need - user.credits} more to continue.` : `You have ${user.credits} credits.`}</span>
          </div>
          <ErrorText>{error}</ErrorText>
          <BusyButton className="btn" type="button" disabled={!ok} busy={busy} busyLabel="Starting" onClick={make}>{ready.length > 1 ? `Create ${ready.length} photos` : "Create photo"}</BusyButton>
          <p className="muted fine" role="status">{hint}</p>
        </aside>
      </div>
    </section>
  );
}

function UploadTile({ f, onRemove }: { f: FileEntry; onRemove: () => void }) {
  const [broken, setBroken] = useState(false);
  return (
    <li className={`up ${f.status}`}>
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={f.preview} alt="" style={broken ? { visibility: "hidden" } : undefined} onError={() => setBroken(true)} />
      {f.warnings && f.warnings.length ? <span className="warn" title={f.warnings[0]}>Blurry?</span> : null}
      <button className="rm" type="button" aria-label={`Remove ${f.file.name}`} onClick={onRemove}><span aria-hidden="true" style={{ fontSize: "1.1rem", lineHeight: 1 }}>×</span></button>
      <span className="state">
        {f.status === "uploading" ? <><Spinner />Uploading</> : f.status === "error" ? (f.error || "Upload failed") : "Ready"}
      </span>
    </li>
  );
}

/* ------------------------------------------------------------------ results */

function Results() {
  const { cards, clearRun } = useStudio();
  const done = cards.filter((c) => c.job.status === "completed").length;
  const failed = cards.filter((c) => c.job.status === "failed").length;
  const total = cards.length;
  const working = total - done - failed;
  return (
    <section aria-labelledby="res-h">
      <div className="view-head row">
        <div>
          <h1 id="res-h">{working ? "Creating your photos" : "Your photos are ready"}</h1>
          <p className="muted" aria-live="polite">{`${done} of ${total} ready${failed ? `, ${failed} failed` : ""}${working ? "" : ". Find them any time in My photos."}`}</p>
        </div>
        <button className="btn secondary" type="button" onClick={clearRun}>Make another</button>
      </div>
      <div className="results">
        {cards.map((c) => <ResultCard key={c.job.id} card={c} />)}
      </div>
    </section>
  );
}

export function DownloadButton({ jobId, name }: { jobId: string; name?: string }) {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  return (
    <BusyButton className="btn small" type="button" busy={busy} busyLabel="Preparing"
      onClick={async () => {
        setBusy(true);
        try { await downloadJob(jobId, "original", name); } catch (ex) { toast(ex instanceof Error ? ex.message : "The download failed.", "error"); }
        setBusy(false);
      }}>Download</BusyButton>
  );
}

function ResultCard({ card }: { card: Card }) {
  const { config, replaceCard, refreshUser } = useStudio();
  const report = useReport();
  const toast = useToast();
  const { job } = card;
  const [retrying, setRetrying] = useState(false);
  const [msg, setMsg] = useState(0);
  const fmt = config.formats.find((f) => f.key === job.output_format) ?? config.formats[0];
  const title = `${config.jewellery_types.find((t) => t.key === job.jewellery_type)?.label ?? job.jewellery_type} · ${config.styles.find((s) => s.key === job.style)?.label ?? job.style}`;
  const working = job.status === "queued" || job.status === "processing";

  useEffect(() => {
    if (!working) return;
    const t = setInterval(() => setMsg((m) => (m + 1) % MESSAGES.length), 6000);
    return () => clearInterval(t);
  }, [working]);

  async function retry() {
    if (!card.file?.uploadId) return;
    setRetrying(true);
    try {
      const fresh = await api.createJob({ upload_id: card.file.uploadId, jewellery_type: job.jewellery_type, style: job.style, output_format: job.output_format, quality: job.quality, notes: null });
      replaceCard(job.id, { job: fresh, file: card.file });
      void refreshUser();
    } catch (ex) {
      toast(ex instanceof Error ? ex.message : "Could not start the photo.", "error");
      setRetrying(false);
    }
  }

  return (
    <article className="card">
      <div className="frame" style={{ aspectRatio: `${fmt.w}/${fmt.h}` }}>
        {job.status === "completed" && job.output_full_url ? (
          <Compare before={mediaUrl(job.input_url)} after={mediaUrl(job.output_full_url)} beforeAlt="Your original photo" afterAlt={`Finished ${title} photo`} start={30} />
        ) : job.status === "failed" ? (
          <div className="failed">
            <strong>This photo could not be created</strong>
            <span>{job.error_message || "Something went wrong."}</span>
            {job.refunded ? <span className="muted">Your credit has been returned.</span> : null}
          </div>
        ) : (
          <div className="working">
            <div className="bg" style={{ backgroundImage: `url("${mediaUrl(job.input_url)}")` }} />
            <div className="sheen" />
            <div className="msg"><Spinner /><strong>{job.status === "queued" ? "In the queue" : "Creating"}</strong><span>{MESSAGES[msg]}</span></div>
          </div>
        )}
      </div>
      <div className="meta">
        <span>{title}</span>
        <span>{job.status === "completed" ? (job.duration_s ? `${Math.round(job.duration_s)} s` : "") : working ? "Usually under a minute" : ""}</span>
      </div>
      <div className="actions">
        {job.status === "completed" && <><DownloadButton jobId={job.id} name={fileName(job)} /><button className="btn ghost small" type="button" onClick={() => report(job.id)}>Report a problem</button></>}
        {job.status === "failed" && card.file?.uploadId && <BusyButton className="btn secondary small" type="button" busy={retrying} busyLabel="Starting" onClick={retry}>Try again</BusyButton>}
      </div>
    </article>
  );
}

/** "zevar-ring-white" style base name for a downloaded photo. */
export function fileName(job: { jewellery_type: string; style: string; id: string }): string {
  return `zevar-${job.jewellery_type}-${job.style}-${job.id.slice(0, 6)}`.replace(/[^a-z0-9-]/gi, "-");
}
