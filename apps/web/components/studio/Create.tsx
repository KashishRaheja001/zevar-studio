"use client";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useMemo, useRef, useState, type ChangeEvent } from "react";
import { api, downloadJob, mediaUrl } from "@/lib/api";
import { createJobSchema, firstZodError } from "@/lib/schemas";
import { aspectClassForFormat, CATEGORY_ASSETS, FORMAT_META, HERO_BEFORE_IMG, STYLE_ASSETS } from "@/lib/catalog-assets";
import { plural, timeAgo } from "@/lib/format";
import { MAX_FILES, MAX_MB, useStudio, type Card, type FileEntry } from "@/lib/studio";
import type { Job } from "@/lib/types";
import { Compare } from "@/components/Compare";
import { BusyButton, ErrorText, Spinner } from "@/components/ui";
import { useToast } from "@/components/Toasts";
import { useReport } from "./Report";

type Step = 1 | 2 | 3 | 4 | 5;

/** The looks made by the one-click set. */
const SET_LOOKS = ["white", "macro", "flatlay", "closeup"];

export const EXACT_FALLBACK_NOTE =
  "We could not make an AI version that matches your piece closely enough, so this is your exact piece on a clean background. It cost 1 credit.";

const STEP_LABELS: Record<Step, string> = {
  1: "Upload photograph",
  2: "Jewellery category",
  3: "Studio look",
  4: "Output settings",
  5: "Final review",
};

export function CreateView() {
  return (
    <Suspense>
      <CreateInner />
    </Suspense>
  );
}

function CreateInner() {
  const { cards } = useStudio();
  if (cards.length > 0) {
    const anyWorking = cards.some((c) => c.job.status === "queued" || c.job.status === "processing");
    return anyWorking ? <GeneratingView /> : <ResultView />;
  }
  return <Wizard />;
}

function Wizard() {
  const {
    config,
    user,
    sel,
    setSel,
    notes,
    setNotes,
    files,
    addFiles,
    removeFile,
    startRun,
    markSubmitted,
    refreshUser,
    redirectToLogin,
  } = useStudio();
  const params = useSearchParams();
  const toast = useToast();
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [step, setStep] = useState<Step>(1);
  const [over, setOver] = useState(false);
  const [sampleLoading, setSampleLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [metalType, setMetalType] = useState("");
  const [metalColor, setMetalColor] = useState("");
  const [stoneType, setStoneType] = useState("");
  const [multiAngle, setMultiAngle] = useState(false);

  // Pre-select style if navigated from /styles?style=...
  useEffect(() => {
    const styleParam = params.get("style");
    if (styleParam && config.styles.some((s) => s.key === styleParam && s.available !== false)) {
      setSel((s) => (s.style === styleParam ? s : { ...s, style: styleParam }));
    }
  }, [params, config.styles, setSel]);

  // Default format and first available type/style if user jumps forward
  useEffect(() => {
    if (!sel.type && config.jewellery_types.length > 0) {
      setSel((s) => ({ ...s, type: config.jewellery_types[0].key }));
    }
    if (!sel.style) {
      const avail = config.styles.find((st) => st.available !== false);
      if (avail) setSel((s) => ({ ...s, style: avail.key }));
    }
  }, [config, sel.type, sel.style, setSel]);

  const pending = files.filter((f) => f.status !== "submitted");
  const readyFiles = files.filter((f) => f.status === "ready");
  const uploadingNow = files.some((f) => f.status === "uploading");
  const firstPreview = pending[0];

  const tier = config.quality[sel.quality] ?? { label: "Standard", credits: 1, blurb: "" };
  const fmt = config.formats.find((f) => f.key === sel.format) ?? config.formats[0];
  const isMulti = multiAngle && readyFiles.length >= 2;
  const tooManyForMulti = isMulti && readyFiles.length > 3;
  const jobCount = isMulti ? (tooManyForMulti ? 0 : 1) : readyFiles.length;
  const photoCount = Math.max(jobCount, pending.length > 0 ? (isMulti ? 1 : pending.length) : 1);
  const need = jobCount * tier.credits;
  const low = need > user.credits;
  const maintenance = !!config.maintenance?.on;
  const exactLooks = config.exact_piece_styles ?? [];
  const aiServices = config.ai_services ?? [];
  const exact = sel.exact && !!sel.style && exactLooks.includes(sel.style);
  const setLooks = SET_LOOKS.filter((key) => config.styles.some((s) => s.key === key && s.available !== false));
  const setCost = setLooks.length * (config.quality.standard?.credits ?? 1);

  const typeLabel = config.jewellery_types.find((t) => t.key === sel.type)?.label ?? sel.type ?? "Necklace";
  const styleObj = config.styles.find((s) => s.key === sel.style);
  const styleLabel = (sel.style ? STYLE_ASSETS[sel.style]?.label : null) ?? styleObj?.label ?? sel.style ?? "Studio";
  const fmtMeta = fmt ? FORMAT_META[fmt.key] : undefined;

  function onFileInput(e: ChangeEvent<HTMLInputElement>) {
    setError("");
    if (e.target.files?.length) addFiles(e.target.files, (m) => setError(m));
    e.target.value = "";
  }

  async function useSamplePhoto() {
    setError("");
    setSampleLoading(true);
    try {
      const res = await fetch(HERO_BEFORE_IMG);
      const blob = await res.blob();
      const file = new File([blob], "sample_shop_necklace.webp", { type: blob.type || "image/webp" });
      addFiles([file], (m) => setError(m));
    } catch {
      setError("Could not load sample photo.");
    } finally {
      setSampleLoading(false);
    }
  }

  function composedNotes(): string | null {
    const parts = [
      metalType.trim() ? `Metal: ${metalType.trim()}` : "",
      metalColor.trim() ? `Colour: ${metalColor.trim()}` : "",
      stoneType.trim() ? `Stones: ${stoneType.trim()}` : "",
      notes.trim(),
    ].filter(Boolean);
    return parts.length ? parts.join(" · ") : null;
  }

  /** One job per photo (or one for a multi-angle group), for each look asked for. */
  async function generate(looks: string[], quality: string, exactPiece: boolean) {
    setError("");
    if (!readyFiles.length || !sel.type || !looks.length) return;
    if (tooManyForMulti) {
      setError("Multi-angle mode combines 2–3 photos of the same piece. Remove extras or turn it off for batch mode.");
      return;
    }
    if (jobCount * looks.length * (config.quality[quality]?.credits ?? 1) > user.credits) {
      setError("You do not have enough credits for this generation.");
      return;
    }
    const noteText = composedNotes();
    const photos = isMulti ? [{ file: readyFiles[0], extras: readyFiles.slice(1) }] : readyFiles.map((file) => ({ file, extras: [] as FileEntry[] }));
    setBusy(true);
    const started: Card[] = [];
    let problem = "";

    for (const { file, extras, look } of photos.flatMap((p) => looks.map((look) => ({ ...p, look })))) {
      const parsed = createJobSchema.safeParse({
        upload_id: file.uploadId ?? "",
        extra_upload_ids: extras.map((f) => f.uploadId ?? ""),
        jewellery_type: sel.type,
        style: look,
        output_format: sel.format,
        quality,
        exact_piece: exactPiece,
        notes: noteText,
      });
      if (!parsed.success) {
        problem = firstZodError(parsed.error);
        break;
      }
      try {
        const job = await api.createJob(parsed.data);
        started.push({ job, file, extraFiles: extras });
      } catch (ex) {
        problem = ex instanceof Error ? ex.message : "Could not start the photo.";
        if ((ex as { status?: number }).status === 401) {
          redirectToLogin();
          return;
        }
        break;
      }
    }
    setBusy(false);
    setError(problem);
    if (started.length > 0) {
      markSubmitted(started.flatMap((c) => [c.file, ...(c.extraFiles ?? [])]).flatMap((f) => (f ? [f.id] : [])));
      startRun(started);
      void refreshUser();
      // The results replace this form, so a problem part-way through has to be shown here too.
      if (problem) toast(problem, "error");
      else toast(started.length > 1 ? `Creating ${started.length} photos now.` : isMulti ? "Creating your multi-angle photo now." : "Creating your photo now.");
    }
  }

  return (
    <div className="max-w-5xl w-full mx-auto flex flex-col gap-6">
      {/* Step Progress Bar */}
      <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md px-5 py-3.5 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <span className="font-mono text-mono-sm text-light-secondary">Step {step} of 5</span>
          <span className="font-title text-title-md text-light-on-surface">{STEP_LABELS[step]}</span>
        </div>
        <div className="flex items-center gap-3">
          {firstPreview && step > 1 && (
            <div className="flex items-center gap-2">
              <img
                src={firstPreview.preview}
                alt="Uploaded reference"
                className="w-8 h-8 rounded object-cover border border-light-outline-variant"
              />
              <span className="hidden sm:inline font-label text-label-md text-light-on-surface-variant">
                {step >= 3 ? typeLabel : "Reference photo"}
              </span>
            </div>
          )}
          <div className="hidden sm:flex items-center gap-1.5">
            {([1, 2, 3, 4, 5] as Step[]).map((n) => (
              <button
                key={n}
                type="button"
                disabled={n > 1 && readyFiles.length === 0}
                onClick={() => setStep(n)}
                aria-label={`Step ${n}: ${STEP_LABELS[n]}`}
                className={`h-2 rounded-full transition-all ${
                  n === step
                    ? "w-7 bg-champagne-gold"
                    : n < step
                    ? "w-4 bg-light-primary"
                    : "w-4 bg-light-surface-container-high"
                } disabled:opacity-40`}
              />
            ))}
          </div>
        </div>
      </div>

      <ErrorText>{error}</ErrorText>

      {/* STEP 1: UPLOAD PHOTO */}
      {step === 1 && (
        <section className="flex flex-col gap-6">
          <div>
            <h1 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface mb-1">
              Let&apos;s create your jewellery photo.
            </h1>
            <p className="font-body text-body-md text-light-on-surface-variant">
              Start by uploading one or more photographs of the pieces you want to transform.
            </p>
          </div>

          <div
            onDragOver={(e) => {
              e.preventDefault();
              setOver(true);
            }}
            onDragLeave={() => setOver(false)}
            onDrop={(e) => {
              e.preventDefault();
              setOver(false);
              setError("");
              if (e.dataTransfer.files?.length) addFiles(e.dataTransfer.files, (m) => setError(m));
            }}
            className={`bg-light-surface-container-lowest border-2 border-dashed rounded-md p-10 text-center flex flex-col items-center justify-center gap-4 transition-colors ${
              over ? "border-light-primary bg-light-surface-container-low" : "border-champagne-gold"
            }`}
          >
            <div className="w-14 h-14 rounded-full bg-light-surface-container flex items-center justify-center text-light-secondary">
              <span className="material-symbols-outlined text-headline-md" aria-hidden="true">cloud_upload</span>
            </div>
            <div className="flex flex-col gap-1">
              <span className="font-title text-title-md text-light-on-surface">
                Drag your jewellery photo here
              </span>
              <span className="font-body text-body-sm text-light-on-surface-variant">
                Or browse files from your device · JPG, PNG, WEBP up to {MAX_MB} MB (max {MAX_FILES} photos)
              </span>
            </div>
            <div className="flex flex-wrap items-center justify-center gap-3 pt-2">
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                className="px-5 py-2.5 rounded bg-light-primary text-light-on-primary hover:bg-deep-charcoal/90 font-label text-label-lg"
              >
                Browse files
              </button>
              <button
                type="button"
                disabled={sampleLoading}
                onClick={useSamplePhoto}
                className="px-5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest hover:bg-light-surface-container font-label text-label-lg text-light-on-surface disabled:opacity-60"
              >
                {sampleLoading ? "Loading sample..." : "Use sample shop photo"}
              </button>
            </div>
            <input
              ref={fileInputRef}
              type="file"
              accept="image/*,.heic,.heif"
              multiple
              onChange={onFileInput}
              className="hidden"
            />
          </div>

          {aiServices.length > 0 && (
            <p className="font-body text-body-sm text-light-on-surface-variant">
              Photos are sent to {aiServices.join(" or ")} to make your picture
              {exactLooks.length > 0 ? ", unless you choose Exact piece." : "."}
            </p>
          )}

          {pending.length > 0 && (
            <div className="grid grid-cols-1 gap-4">
              {pending.map((f) => (
                <div
                  key={f.id}
                  className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-5 flex flex-col md:flex-row items-center gap-5"
                >
                  <img
                    src={f.preview}
                    alt={f.file.name}
                    className="w-full md:w-56 aspect-[4/3] object-cover rounded border border-light-outline-variant"
                  />
                  <div className="flex-1 flex flex-col gap-2 w-full">
                    <span
                      className={`px-2.5 py-0.5 rounded font-label text-label-md w-fit ${
                        f.status === "ready"
                          ? "bg-light-success-container text-light-on-success-container"
                          : f.status === "error"
                          ? "bg-light-error-container text-light-on-error-container"
                          : "bg-light-secondary-container text-light-on-secondary-container"
                      }`}
                    >
                      {f.status === "ready" ? "Uploaded" : f.status === "error" ? "Upload failed" : "Uploading..."}
                    </span>
                    <h2 className="font-title text-title-md text-light-on-surface break-all">{f.file.name}</h2>
                    {f.status === "ready" && typeof f.qualityScore === "number" && (
                      <p className="font-body text-body-sm text-light-on-surface-variant">
                        Capture readiness: <span className="font-label text-light-on-surface">{f.qualityScore}/100</span>
                        {f.qualityScore >= 65 ? " · good detail reference" : " · adding a sharper angle will improve fidelity"}
                      </p>
                    )}
                    {f.error && <p className="font-body text-body-sm text-light-error">{f.error}</p>}
                    {f.warnings && f.warnings.length > 0 && (
                      <p className="font-body text-body-sm text-light-warning">{f.warnings.join(" ")}</p>
                    )}
                    <div className="flex flex-wrap items-center gap-3 pt-2">
                      <button
                        type="button"
                        onClick={() => fileInputRef.current?.click()}
                        className="px-4 py-2 rounded border border-light-outline-variant bg-light-surface-container-lowest font-label text-label-md text-light-on-surface hover:bg-light-surface-container"
                      >
                        Add another
                      </button>
                      <button
                        type="button"
                        onClick={() => removeFile(f.id)}
                        className="px-4 py-2 rounded border border-light-outline-variant text-light-error hover:bg-light-error-container font-label text-label-md"
                      >
                        Remove image
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}

          {readyFiles.length >= 2 && (
            <label className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-4 flex items-start gap-3 cursor-pointer">
              <input
                type="checkbox"
                checked={multiAngle}
                onChange={(e) => setMultiAngle(e.target.checked)}
                className="mt-1 accent-champagne-gold"
              />
              <span className="flex flex-col gap-0.5">
                <span className="font-title text-title-sm text-light-on-surface">
                  Combine as multiple angles of 1 piece
                </span>
                <span className="font-body text-body-sm text-light-on-surface-variant">
                  {tooManyForMulti
                    ? `Multi-angle mode combines 2–3 photos (you have ${readyFiles.length}). Remove extras or uncheck for batch mode.`
                    : `Uses all ${readyFiles.length} angles together for better 3D accuracy (charged as 1 shoot).`}
                </span>
              </span>
            </label>
          )}

          <div className="bg-light-surface-container-low border border-light-outline-variant rounded-md p-4 flex items-center gap-3">
            <span className="material-symbols-outlined text-title-lg text-light-secondary shrink-0" aria-hidden="true">
              tips_and_updates
            </span>
            <p className="font-body text-body-sm text-light-on-surface-variant">
              For the best results, keep the complete jewellery piece visible and in focus.
            </p>
          </div>

          <div className="pt-4 border-t border-light-outline-variant flex items-center justify-end gap-3">
            <button
              type="button"
              disabled={readyFiles.length === 0 || uploadingNow || tooManyForMulti}
              onClick={() => setStep(2)}
              className="px-6 py-3 rounded bg-light-primary text-light-on-primary hover:bg-deep-charcoal/90 disabled:opacity-45 disabled:cursor-not-allowed font-label text-label-lg"
            >
              {uploadingNow ? "Uploading..." : "Continue"}
            </button>
          </div>
        </section>
      )}

      {/* STEP 2: SELECT CATEGORY */}
      {step === 2 && (
        <section className="flex flex-col gap-6">
          <div>
            <h1 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface mb-1">
              What are we photographing?
            </h1>
            <p className="font-body text-body-md text-light-on-surface-variant">
              Select the category that best describes your jewellery.
            </p>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
            {config.jewellery_types.map((t) => {
              const asset = CATEGORY_ASSETS[t.key];
              const selected = sel.type === t.key;
              return (
                <button
                  key={t.key}
                  type="button"
                  onClick={() => setSel((s) => ({ ...s, type: t.key }))}
                  className={`p-3 rounded-md bg-light-surface-container-lowest text-left flex flex-col gap-2 transition-colors ${
                    selected
                      ? "border-2 border-champagne-gold"
                      : "border border-light-outline-variant hover:border-champagne-gold"
                  }`}
                >
                  {asset ? (
                    <img
                      src={asset.image}
                      alt={t.label}
                      className="w-full aspect-square object-cover rounded bg-light-surface-container-low"
                    />
                  ) : (
                    <div className="w-full aspect-square rounded bg-light-surface-container-low flex items-center justify-center text-light-on-surface-variant">
                      <span className="material-symbols-outlined text-headline-md" aria-hidden="true">category</span>
                    </div>
                  )}
                  <div>
                    <span className="font-title text-title-sm text-light-on-surface block">{t.label}</span>
                    <span className="font-body text-body-sm text-light-on-surface-variant line-clamp-1">{t.sub}</span>
                  </div>
                </button>
              );
            })}
          </div>

          <details className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-5">
            <summary className="flex items-center justify-between cursor-pointer list-none font-title text-title-sm text-light-on-surface">
              <span>Optional jewellery details (metal, stones, notes)</span>
              <span className="material-symbols-outlined text-title-lg text-light-on-surface-variant" aria-hidden="true">
                expand_more
              </span>
            </summary>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-5">
              <div>
                <label htmlFor="cat-metal" className="block font-label text-label-md text-light-on-surface mb-1">
                  Metal type
                </label>
                <input
                  id="cat-metal"
                  type="text"
                  value={metalType}
                  onChange={(e) => setMetalType(e.target.value)}
                  placeholder="e.g., 22k Gold"
                  className="w-full px-3 py-2 rounded bg-light-surface border border-light-outline-variant font-body text-body-sm"
                />
              </div>
              <div>
                <label htmlFor="cat-color" className="block font-label text-label-md text-light-on-surface mb-1">
                  Metal colour
                </label>
                <input
                  id="cat-color"
                  type="text"
                  value={metalColor}
                  onChange={(e) => setMetalColor(e.target.value)}
                  placeholder="e.g., Yellow gold"
                  className="w-full px-3 py-2 rounded bg-light-surface border border-light-outline-variant font-body text-body-sm"
                />
              </div>
              <div>
                <label htmlFor="cat-stone" className="block font-label text-label-md text-light-on-surface mb-1">
                  Stone type
                </label>
                <input
                  id="cat-stone"
                  type="text"
                  value={stoneType}
                  onChange={(e) => setStoneType(e.target.value)}
                  placeholder="e.g., Polki, Emerald"
                  className="w-full px-3 py-2 rounded bg-light-surface border border-light-outline-variant font-body text-body-sm"
                />
              </div>
              <div className="sm:col-span-3">
                <label htmlFor="cat-notes" className="block font-label text-label-md text-light-on-surface mb-1">
                  Additional instructions
                </label>
                <textarea
                  id="cat-notes"
                  rows={2}
                  maxLength={200}
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="Optional notes about clasp or framing (e.g., keep matte finish)"
                  className="w-full px-3 py-2 rounded bg-light-surface border border-light-outline-variant font-body text-body-sm"
                />
              </div>
            </div>
          </details>

          <div className="pt-4 border-t border-light-outline-variant flex items-center justify-between gap-4">
            <button
              type="button"
              onClick={() => setStep(1)}
              className="px-5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-label text-label-lg text-light-on-surface"
            >
              Back
            </button>
            <button
              type="button"
              disabled={!sel.type}
              onClick={() => setStep(3)}
              className="px-6 py-2.5 rounded bg-light-primary text-light-on-primary hover:bg-deep-charcoal/90 disabled:opacity-45 font-label text-label-lg"
            >
              Continue
            </button>
          </div>
        </section>
      )}

      {/* STEP 3: SELECT STYLE */}
      {step === 3 && (
        <section className="flex flex-col gap-6">
          <div>
            <h1 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface mb-1">
              Choose your studio look.
            </h1>
            <p className="font-body text-body-md text-light-on-surface-variant">
              Select how you want your jewellery to be presented.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
            {config.styles.map((st) => {
              const meta = STYLE_ASSETS[st.key];
              const available = st.available !== false;
              const selected = sel.style === st.key;
              return (
                <button
                  key={st.key}
                  type="button"
                  disabled={!available}
                  onClick={() => available && setSel((s) => ({ ...s, style: st.key, exact: s.exact && exactLooks.includes(st.key) }))}
                  className={`text-left rounded-md overflow-hidden flex flex-col transition-colors ${
                    !available
                      ? "bg-light-surface-container-low border border-light-outline-variant opacity-75 cursor-not-allowed"
                      : selected
                      ? "bg-light-surface-container-lowest border-2 border-champagne-gold"
                      : "bg-light-surface-container-lowest border border-light-outline-variant hover:border-champagne-gold"
                  }`}
                >
                  {meta ? (
                    <img
                      src={meta.image}
                      alt={meta.label}
                      className={`w-full aspect-[4/3] border-b border-light-outline-variant ${meta.imgClass ?? "object-cover"}`}
                    />
                  ) : (
                    <div className="w-full aspect-[4/3] bg-light-surface-container-low border-b border-light-outline-variant flex items-center justify-center">
                      <span className="material-symbols-outlined text-headline-md text-light-on-surface-variant">style</span>
                    </div>
                  )}
                  <div className="p-4 flex flex-col gap-1.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-title text-title-md text-light-on-surface">
                        {meta?.label ?? st.label}
                      </span>
                      <span
                        className={`px-2 py-0.5 rounded font-label text-label-md ${
                          !available
                            ? "bg-light-surface-container-lowest border border-light-outline-variant text-light-on-surface-variant"
                            : selected
                            ? "bg-light-secondary-container text-light-on-secondary-container"
                            : "bg-light-success-container text-light-on-success-container"
                        }`}
                      >
                        {!available ? "Coming soon" : selected ? "Selected" : "Available"}
                      </span>
                    </div>
                    <span className="font-body text-body-sm text-light-on-surface-variant">{st.desc}</span>
                  </div>
                </button>
              );
            })}
          </div>

          {sel.style && exactLooks.includes(sel.style) && (
            <label className="flex items-start gap-3 p-4 rounded-md border border-light-outline-variant bg-light-surface-container-lowest cursor-pointer">
              <input
                type="checkbox"
                checked={exact}
                onChange={(e) => { const on = e.target.checked; setSel((s) => ({ ...s, exact: on })); }}
                className="mt-1"
              />
              <span className="flex flex-col gap-0.5">
                <span className="font-title text-title-sm text-light-on-surface">Exact piece</span>
                <span className="font-body text-body-sm text-light-on-surface-variant">
                  Keeps your own photo&apos;s pixels on a clean background. Nothing is redrawn.
                </span>
              </span>
            </label>
          )}

          <div className="pt-4 border-t border-light-outline-variant flex items-center justify-between gap-4">
            <button
              type="button"
              onClick={() => setStep(2)}
              className="px-5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-label text-label-lg text-light-on-surface"
            >
              Back
            </button>
            <button
              type="button"
              disabled={!sel.style}
              onClick={() => setStep(4)}
              className="px-6 py-2.5 rounded bg-light-primary text-light-on-primary hover:bg-deep-charcoal/90 disabled:opacity-45 font-label text-label-lg"
            >
              Continue
            </button>
          </div>
        </section>
      )}

      {/* STEP 4: OUTPUT SETTINGS */}
      {step === 4 && (
        <section className="flex flex-col gap-8">
          <div>
            <h1 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface mb-1">
              How will you use this photo?
            </h1>
            <p className="font-body text-body-md text-light-on-surface-variant">
              Choose the image format and quality for your final result.
            </p>
          </div>

          <div className="flex flex-col gap-3">
            <h2 className="font-title text-title-md text-light-on-surface">Output format</h2>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
              {config.formats.map((f) => {
                const selected = sel.format === f.key;
                const meta = FORMAT_META[f.key];
                return (
                  <button
                    key={f.key}
                    type="button"
                    onClick={() => setSel((s) => ({ ...s, format: f.key }))}
                    className={`p-4 rounded-md bg-light-surface-container-lowest flex flex-col items-center justify-center gap-3 transition-colors ${
                      selected
                        ? "border-2 border-champagne-gold"
                        : "border border-light-outline-variant hover:border-champagne-gold"
                    }`}
                  >
                    <div
                      className={`${meta?.boxClass || "w-10 h-12"} rounded-sm bg-light-surface ${
                        selected ? "border-2 border-champagne-gold" : "border border-light-outline-variant"
                      }`}
                    />
                    <div className="text-center">
                      <span className="font-title text-title-sm text-light-on-surface block">
                        {meta?.title ?? f.label}
                      </span>
                      <span className={`font-mono text-mono-sm ${selected ? "text-light-secondary" : "text-light-on-surface-variant"}`}>
                        {f.ratio}
                      </span>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>

          <div className="flex flex-col gap-3">
            <h2 className="font-title text-title-md text-light-on-surface">Quality</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {Object.entries(config.quality).map(([key, q]) => {
                const selected = sel.quality === key;
                return (
                  <button
                    key={key}
                    type="button"
                    onClick={() => setSel((s) => ({ ...s, quality: key }))}
                    className={`text-left p-5 rounded-md bg-light-surface-container-lowest flex flex-col gap-1 transition-colors ${
                      selected
                        ? "border-2 border-champagne-gold"
                        : "border border-light-outline-variant hover:border-champagne-gold"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-title text-title-md text-light-on-surface">{q.label}</span>
                      <span className={`font-mono text-mono-sm ${selected ? "text-light-secondary" : "text-light-on-surface-variant"}`}>
                        {plural(q.credits, "credit", "credits")}
                      </span>
                    </div>
                    <p className="font-body text-body-sm text-light-on-surface-variant">{q.blurb}</p>
                  </button>
                );
              })}
            </div>
          </div>

          <div className="bg-light-surface-container-low border border-light-outline-variant rounded-md p-5 flex flex-col gap-2.5">
            <div className="flex items-center justify-between font-body text-body-sm">
              <span className="text-light-on-surface-variant">Available credit balance</span>
              <span className="font-mono text-mono-sm text-light-on-surface tabular-nums">
                {plural(user.credits, "credit", "credits")}
              </span>
            </div>
            <div className="flex items-center justify-between font-body text-body-sm">
              <span className="text-light-on-surface-variant">Selected quality ({photoCount} {photoCount === 1 ? "photo" : "photos"})</span>
              <span className="font-label text-label-md text-light-on-surface">{tier.label}</span>
            </div>
            <div className="flex items-center justify-between font-body text-body-sm">
              <span className="text-light-on-surface-variant">Credits required</span>
              <span className="font-mono text-mono-sm text-light-secondary tabular-nums">
                {plural(need, "credit", "credits")}
              </span>
            </div>
            <div className="pt-2 border-t border-light-outline-variant flex items-center justify-between font-title text-title-sm">
              <span className="text-light-on-surface">Remaining balance after generation</span>
              <span className={`font-mono text-mono-sm tabular-nums ${low ? "text-light-error" : "text-light-on-surface"}`}>
                {user.credits - need >= 0 ? plural(user.credits - need, "credit", "credits") : "Insufficient credits"}
              </span>
            </div>
          </div>

          <div className="pt-4 border-t border-light-outline-variant flex items-center justify-between gap-4">
            <button
              type="button"
              onClick={() => setStep(3)}
              className="px-5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-label text-label-lg text-light-on-surface"
            >
              Back
            </button>
            <button
              type="button"
              onClick={() => setStep(5)}
              className="px-6 py-2.5 rounded bg-light-primary text-light-on-primary hover:bg-deep-charcoal/90 font-label text-label-lg"
            >
              Continue
            </button>
          </div>
        </section>
      )}

      {/* STEP 5: REVIEW & GENERATE */}
      {step === 5 && (
        <section className="flex flex-col gap-8">
          <div>
            <h1 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface mb-1">
              Everything ready for your photoshoot?
            </h1>
            <p className="font-body text-body-md text-light-on-surface-variant">
              Review your selections below before starting generation.
            </p>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
            <div className="lg:col-span-6 bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-4 flex flex-col gap-3">
              {readyFiles.length === 1 ? (
                <img
                  src={readyFiles[0].preview}
                  alt={readyFiles[0].file.name}
                  className="w-full aspect-[4/3] object-cover rounded"
                />
              ) : (
                <div className="grid grid-cols-2 gap-3">
                  {readyFiles.map((f) => (
                    <img
                      key={f.id}
                      src={f.preview}
                      alt={f.file.name}
                      className="w-full aspect-[4/3] object-cover rounded border border-light-outline-variant"
                    />
                  ))}
                </div>
              )}
              <p className="font-body text-body-sm text-light-on-surface-variant">
                Your original {readyFiles.length === 1 ? "photograph" : "photographs"} will remain available in your studio.
              </p>
            </div>

            <div className="lg:col-span-6 bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 flex flex-col gap-4">
              <h2 className="font-title text-title-lg text-light-on-surface pb-2 border-b border-light-outline-variant">
                Photoshoot summary
              </h2>

              <div className="flex items-center justify-between py-2 border-b border-light-outline-variant">
                <div>
                  <span className="font-label text-label-md text-light-on-surface-variant block">Jewellery category</span>
                  <span className="font-title text-title-sm text-light-on-surface">{typeLabel}</span>
                </div>
                <button type="button" onClick={() => setStep(2)} className="font-label text-label-md text-light-secondary hover:underline">
                  Edit
                </button>
              </div>

              <div className="flex items-center justify-between py-2 border-b border-light-outline-variant">
                <div>
                  <span className="font-label text-label-md text-light-on-surface-variant block">Photography style</span>
                  <span className="font-title text-title-sm text-light-on-surface">{styleLabel}{exact ? " · Exact piece" : ""}</span>
                </div>
                <button type="button" onClick={() => setStep(3)} className="font-label text-label-md text-light-secondary hover:underline">
                  Edit
                </button>
              </div>

              <div className="flex items-center justify-between py-2 border-b border-light-outline-variant">
                <div>
                  <span className="font-label text-label-md text-light-on-surface-variant block">Output format</span>
                  <span className="font-title text-title-sm text-light-on-surface">
                    {fmtMeta?.title ?? fmt?.label} ({fmt?.ratio})
                  </span>
                </div>
                <button type="button" onClick={() => setStep(4)} className="font-label text-label-md text-light-secondary hover:underline">
                  Edit
                </button>
              </div>

              <div className="flex items-center justify-between py-2 border-b border-light-outline-variant">
                <div>
                  <span className="font-label text-label-md text-light-on-surface-variant block">Quality &amp; credit cost</span>
                  <span className="font-title text-title-sm text-light-on-surface">
                    {tier.label} · {plural(need, "credit", "credits")}
                  </span>
                </div>
                <button type="button" onClick={() => setStep(4)} className="font-label text-label-md text-light-secondary hover:underline">
                  Edit
                </button>
              </div>

              <div className="flex items-center justify-between py-2">
                <span className="font-body text-body-sm text-light-on-surface-variant">Available balance</span>
                <span className="font-mono text-mono-sm text-light-on-surface tabular-nums">
                  {plural(user.credits, "credit", "credits")}
                </span>
              </div>

              {low && (
                <div className="p-3.5 rounded border border-light-warning bg-light-warning-container text-light-on-warning-container text-body-sm flex items-center justify-between gap-3">
                  <span>Insufficient credits for this generation.</span>
                  <Link href="/studio/credits/buy" className="font-label text-label-md underline shrink-0">
                    Buy credits
                  </Link>
                </div>
              )}

              <div className="pt-3 flex flex-col gap-3">
                <BusyButton
                  type="button"
                  busy={busy}
                  busyLabel="Starting generation..."
                  disabled={low || maintenance || readyFiles.length === 0}
                  onClick={() => generate(sel.style ? [sel.style] : [], sel.quality, exact)}
                  className="w-full text-center py-3.5 px-6 rounded bg-light-primary text-light-on-primary hover:bg-deep-charcoal/90 disabled:opacity-45 disabled:cursor-not-allowed font-label text-label-lg"
                >
                  Generate studio photo
                </BusyButton>
                {/* The set is made by AI, so it is not offered to someone who chose Exact piece. */}
                {!exact && jobCount === 1 && setLooks.length > 1 && (
                  <button
                    type="button"
                    disabled={busy || maintenance || setCost > user.credits}
                    onClick={() => generate(setLooks, "standard", false)}
                    className="w-full text-center py-3 px-6 rounded border border-champagne-gold bg-light-surface-container-lowest hover:bg-light-surface-container disabled:opacity-45 disabled:cursor-not-allowed font-label text-label-lg text-light-on-surface"
                  >
                    Make all {setLooks.length} looks ({plural(setCost, "credit", "credits")})
                  </button>
                )}
                <button
                  type="button"
                  onClick={() => setStep(4)}
                  className="w-full text-center py-2.5 px-6 rounded border border-light-outline-variant bg-light-surface-container-lowest font-label text-label-lg text-light-on-surface hover:bg-light-surface-container"
                >
                  Go back and edit
                </button>
              </div>
            </div>
          </div>
        </section>
      )}
    </div>
  );
}

function GeneratingView() {
  const { cards } = useStudio();
  const lead = cards[0];
  const anyQueued = cards.every((c) => c.job.status === "queued");

  return (
    <div className="flex-1 flex items-center justify-center py-6">
      <div className="w-full max-w-xl bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-8 lg:p-10 flex flex-col items-center text-center gap-6">
        <div className="w-56 aspect-[4/3] rounded overflow-hidden border border-light-outline-variant bg-light-surface-container-low">
          <img
            src={lead.file?.preview || mediaUrl(lead.job.input_url)}
            alt="Original jewellery photograph being processed"
            className="w-full h-full object-cover"
          />
        </div>

        <div className="flex items-center gap-3">
          <span className="w-5 h-5 rounded-full border-2 border-champagne-gold border-t-transparent animate-spin" aria-hidden="true" />
          <span className="px-3 py-1 rounded bg-light-secondary-container text-light-on-secondary-container font-label text-label-md">
            {anyQueued ? "Waiting" : "Processing"}
          </span>
        </div>

        <div>
          <h1 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface mb-1">
            Your jewellery is getting its studio moment.
          </h1>
          <p className="font-body text-body-md text-light-on-surface-variant">
            {cards.length > 1
              ? `Preparing ${cards.length} studio photographs. Most photos finish in about a minute.`
              : "We're preparing your photograph. Most photos take under a minute."}
          </p>
        </div>

        <ul className="w-full text-left flex flex-col gap-2.5 bg-light-surface p-4 rounded border border-light-outline-variant">
          <li className="flex items-center gap-2.5 font-label text-label-md text-light-on-surface">
            <span className="material-symbols-outlined text-title-md text-light-success" aria-hidden="true">check_circle</span>
            Preparing your photograph
          </li>
          <li className="flex items-center gap-2.5 font-label text-label-md text-light-on-surface">
            <span className="material-symbols-outlined text-title-md text-light-secondary" aria-hidden="true">hourglass_top</span>
            Processing jewellery details
          </li>
          <li className="flex items-center gap-2.5 font-label text-label-md text-light-on-surface-variant">
            <span className="material-symbols-outlined text-title-md" aria-hidden="true">radio_button_unchecked</span>
            Creating the studio presentation
          </li>
          <li className="flex items-center gap-2.5 font-label text-label-md text-light-on-surface-variant">
            <span className="material-symbols-outlined text-title-md" aria-hidden="true">radio_button_unchecked</span>
            Finalizing your image
          </li>
        </ul>

        <Link
          href="/studio"
          className="px-5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-label text-label-lg text-light-on-surface hover:bg-light-surface-container"
        >
          Return to dashboard
        </Link>
      </div>
    </div>
  );
}

function ResultView() {
  const { config, cards, clearRun, replaceCard, refreshUser } = useStudio();
  const report = useReport();
  const toast = useToast();
  const [activeIdx, setActiveIdx] = useState(0);
  const [fullscreen, setFullscreen] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [retrying, setRetrying] = useState(false);

  const card = cards[activeIdx] ?? cards[0];
  const job = card.job;
  const typeLabel = config.jewellery_types.find((t) => t.key === job.jewellery_type)?.label ?? job.jewellery_type;
  const styleLabel = STYLE_ASSETS[job.style]?.label ?? config.styles.find((s) => s.key === job.style)?.label ?? job.style;
  const fmt = config.formats.find((f) => f.key === job.output_format);
  const tierLabel = config.quality[job.quality]?.label ?? job.quality;

  async function onDownload() {
    setDownloading(true);
    try {
      await downloadJob(job.id, "original", fileName(job));
    } catch (ex) {
      toast(ex instanceof Error ? ex.message : "Download failed.", "error");
    } finally {
      setDownloading(false);
    }
  }

  async function onRegenerate() {
    if (!card.file?.uploadId) {
      clearRun();
      return;
    }
    setRetrying(true);
    try {
      const next = await api.createJob({
        upload_id: card.file.uploadId,
        extra_upload_ids: (card.extraFiles ?? []).map((f) => f.uploadId ?? "").filter(Boolean),
        jewellery_type: job.jewellery_type,
        style: job.style,
        output_format: job.output_format,
        quality: job.quality,
        exact_piece: job.exact_piece,
        notes: null,
      });
      replaceCard(job.id, { job: next, file: card.file, extraFiles: card.extraFiles });
      void refreshUser();
    } catch (ex) {
      toast(ex instanceof Error ? ex.message : "Could not regenerate.", "error");
    } finally {
      setRetrying(false);
    }
  }

  const completed = job.status === "completed" && !!job.output_full_url;
  const oneSource = cards.every((c) => c.job.input_url === cards[0].job.input_url);

  return (
    <div className="max-w-6xl w-full mx-auto flex flex-col gap-8">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex flex-col gap-1">
          <span
            className={`px-2.5 py-0.5 rounded font-label text-label-md w-fit ${
              completed
                ? "bg-light-success-container text-light-on-success-container"
                : "bg-light-error-container text-light-on-error-container"
            }`}
          >
            {completed ? "Completed" : "Could not complete"}
          </span>
          <h1 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface">
            {completed ? "Your studio photo is ready." : "Something went wrong with this photo."}
          </h1>
        </div>

        {completed && (
          <div className="flex flex-wrap items-center gap-3">
            <BusyButton
              type="button"
              busy={downloading}
              busyLabel="Preparing..."
              onClick={onDownload}
              className="inline-flex items-center gap-2 px-6 py-3 rounded bg-light-primary text-light-on-primary hover:bg-deep-charcoal/90 font-label text-label-lg"
            >
              <span className="material-symbols-outlined text-title-md" aria-hidden="true">download</span>
              Download image
            </BusyButton>
            <button
              type="button"
              onClick={() => setFullscreen(true)}
              className="inline-flex items-center gap-2 px-4 py-3 rounded border border-light-outline-variant bg-light-surface-container-lowest hover:bg-light-surface-container font-label text-label-lg text-light-on-surface"
            >
              <span className="material-symbols-outlined text-title-md" aria-hidden="true">fullscreen</span>
              View full screen
            </button>
          </div>
        )}
      </div>

      {cards.length > 1 && (
        <div className="flex flex-wrap gap-2">
          {cards.map((c, idx) => (
            <button
              key={c.job.id}
              type="button"
              onClick={() => setActiveIdx(idx)}
              className={`px-3.5 py-1.5 rounded font-label text-label-md border ${
                idx === activeIdx
                  ? "bg-light-primary text-light-on-primary border-light-primary"
                  : "bg-light-surface-container-lowest text-light-on-surface border-light-outline-variant"
              }`}
            >
              {oneSource ? STYLE_ASSETS[c.job.style]?.label ?? c.job.style : `Photo ${idx + 1}`}
            </button>
          ))}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        <div className="lg:col-span-8 bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-3">
          {completed ? (
            <Compare
              before={card.file?.preview || mediaUrl(job.input_url)}
              after={mediaUrl(job.output_full_url)}
              beforeAlt="Original photograph"
              afterAlt="Generated studio photograph"
              beforeLabel="Original photograph"
              afterLabel="Generated photograph"
              aspectClass={aspectClassForFormat(job.output_format)}
            />
          ) : (
            <div className="p-8 text-center flex flex-col items-center gap-3">
              <span className="material-symbols-outlined text-display-md text-light-error" aria-hidden="true">error_outline</span>
              <p className="font-body text-body-md text-light-on-surface">
                {job.error_message || "Generation could not be completed."}
              </p>
              {job.refunded && (
                <p className="font-body text-body-sm text-light-on-surface-variant">
                  Your credit has been refunded automatically.
                </p>
              )}
            </div>
          )}
        </div>

        <div className="lg:col-span-4 flex flex-col gap-5">
          {completed && job.exact_fallback && (
            <p className="p-3.5 rounded border border-light-warning bg-light-warning-container text-light-on-warning-container text-body-sm">
              {EXACT_FALLBACK_NOTE}
            </p>
          )}
          <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 flex flex-col gap-3.5">
            <h2 className="font-title text-title-md text-light-on-surface pb-2 border-b border-light-outline-variant">
              Photoshoot details
            </h2>
            <div className="flex justify-between text-body-sm">
              <span className="text-light-on-surface-variant">Jewellery category</span>
              <span className="font-label text-light-on-surface">{typeLabel}</span>
            </div>
            <div className="flex justify-between text-body-sm">
              <span className="text-light-on-surface-variant">Photography style</span>
              <span className="font-label text-light-on-surface">{styleLabel}</span>
            </div>
            <div className="flex justify-between text-body-sm">
              <span className="text-light-on-surface-variant">Output format</span>
              <span className="font-mono text-mono-sm text-light-on-surface">{fmt?.ratio ?? job.output_format}</span>
            </div>
            <div className="flex justify-between text-body-sm">
              <span className="text-light-on-surface-variant">Quality</span>
              <span className="font-label text-light-on-surface">{tierLabel}</span>
            </div>
            <div className="flex justify-between text-body-sm">
              <span className="text-light-on-surface-variant">Credits consumed</span>
              <span className="font-mono text-mono-sm text-light-on-surface tabular-nums">
                {plural(job.credits_used, "credit", "credits")}
              </span>
            </div>
            <div className="flex justify-between text-body-sm">
              <span className="text-light-on-surface-variant">Created</span>
              <span className="font-body text-light-on-surface">{timeAgo(job.created_at)}</span>
            </div>
          </div>

          <div className="flex flex-col gap-2.5">
            <button
              type="button"
              onClick={clearRun}
              className="w-full text-center py-2.5 px-4 rounded border border-light-outline-variant bg-light-surface-container-lowest hover:bg-light-surface-container font-label text-label-lg text-light-on-surface"
            >
              Create another
            </button>
            <BusyButton
              type="button"
              busy={retrying}
              busyLabel="Starting..."
              onClick={onRegenerate}
              className="w-full text-center py-2.5 px-4 rounded border border-light-outline-variant bg-light-surface-container-lowest hover:bg-light-surface-container font-label text-label-lg text-light-on-surface"
            >
              Regenerate
            </BusyButton>
            {completed && (
              <button
                type="button"
                onClick={() => report(job.id)}
                className="w-full text-center py-2.5 px-4 rounded text-light-error hover:bg-light-error-container font-label text-label-md"
              >
                Report a problem
              </button>
            )}
          </div>
        </div>
      </div>

      {fullscreen && completed && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 bg-deep-charcoal/90 flex items-center justify-center p-6"
          onClick={(e) => {
            if (e.target === e.currentTarget) setFullscreen(false);
          }}
        >
          <button
            type="button"
            aria-label="Close fullscreen"
            onClick={() => setFullscreen(false)}
            className="absolute top-6 right-6 w-10 h-10 rounded-full bg-light-surface-container-lowest text-light-on-surface flex items-center justify-center"
          >
            <span className="material-symbols-outlined" aria-hidden="true">close</span>
          </button>
          <img
            src={mediaUrl(job.output_full_url)}
            alt="Full screen studio photograph"
            className="max-h-full max-w-full rounded object-contain"
          />
        </div>
      )}
    </div>
  );
}

export function fileName(job: Job): string {
  return `zevar-${job.jewellery_type}-${job.style}-${job.id.slice(0, 8)}`;
}

export function DownloadButton({ jobId, name, className = "" }: { jobId: string; name: string; className?: string }) {
  const toast = useToast();
  const [busy, setBusy] = useState(false);

  async function run() {
    setBusy(true);
    try {
      await downloadJob(jobId, "original", name);
    } catch (ex) {
      toast(ex instanceof Error ? ex.message : "Download failed.", "error");
    } finally {
      setBusy(false);
    }
  }

  return (
    <BusyButton
      type="button"
      busy={busy}
      busyLabel="Preparing..."
      onClick={run}
      className={className || "px-4 py-2 rounded bg-light-primary text-light-on-primary font-label text-label-md"}
    >
      Download
    </BusyButton>
  );
}
