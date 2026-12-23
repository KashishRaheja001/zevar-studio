"use client";
// State shared by every studio page: the signed-in user, the config, and the "create" form with its uploads and results.
// It lives in the studio layout, so uploaded photos and a running job survive moving between Create, My photos and Credits.
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type Dispatch, type SetStateAction, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { api, auth } from "./api";
import { useSession } from "./session";
import { useSite } from "./site";
import { shrinkForUpload } from "./shrink";
import type { Job, SiteConfig, User } from "./types";

export const MAX_FILES = 10;
export const MAX_MB = 15;

export interface FileEntry {
  id: string; file: File; preview: string;
  status: "uploading" | "ready" | "error" | "submitted";
  uploadId?: string; warnings?: string[]; qualityScore?: number; error?: string;
}
export interface Selection { type: string | null; style: string | null; format: string; quality: string; exact: boolean }
export interface Card { job: Job; file?: FileEntry; extraFiles?: FileEntry[] }

interface StudioState {
  config: SiteConfig;
  user: User;
  setCredits: (n: number) => void;
  setUser: (u: User) => void;
  refreshUser: () => Promise<void>;
  redirectToLogin: () => void;
  sel: Selection;
  setSel: Dispatch<SetStateAction<Selection>>;
  notes: string;
  setNotes: (v: string) => void;
  files: FileEntry[];
  addFiles: (list: FileList | File[], onError: (m: string) => void) => void;
  removeFile: (id: string) => void;
  cards: Card[];
  startRun: (cards: Card[]) => void;
  replaceCard: (oldId: string, card: Card) => void;
  clearRun: () => void;
  markSubmitted: (ids: string[]) => void;
}

const Ctx = createContext<StudioState | null>(null);
export const useStudio = (): StudioState => {
  const v = useContext(Ctx);
  if (!v) throw new Error("useStudio must be used inside <StudioProvider>");
  return v;
};

export function StudioProvider({ config, user: initialUser, children }: { config: SiteConfig; user: User; children: ReactNode }) {
  const router = useRouter();
  const { signOut, setUser: setSessionUser } = useSession();
  const [user, setUserState] = useState<User>(initialUser);
  const [sel, setSel] = useState<Selection>({ type: null, style: null, format: "catalogue", quality: "standard", exact: false });
  const [notes, setNotes] = useState("");
  const [files, setFiles] = useState<FileEntry[]>([]);
  const [cards, setCards] = useState<Card[]>([]);

  const setUser = useCallback((u: User) => { setUserState(u); setSessionUser(u); }, [setSessionUser]);
  const setCredits = useCallback((n: number) => setUserState((u) => ({ ...u, credits: n })), []);
  const refreshUser = useCallback(async () => {
    try { setUser(await api.me()); } catch { /* keep the old balance */ }
  }, [setUser]);
  const redirectToLogin = useCallback(() => { signOut(); router.replace("/sign-in"); }, [signOut, router]);

  /* ------------------------------------------------------------------ uploads (three at a time) */
  const started = useRef(new Set<string>());
  const filesRef = useRef(files);
  filesRef.current = files;

  useEffect(() => {
    const inFlight = files.filter((f) => f.status === "uploading" && started.current.has(f.id)).length;
    let slots = 3 - inFlight;
    for (const f of files) {
      if (slots <= 0) break;
      if (f.status !== "uploading" || started.current.has(f.id)) continue;
      started.current.add(f.id);
      slots -= 1;
      shrinkForUpload(f.file).then((file) => api.upload(file))
        .then((res) => patchFile(f.id, {
          status: "ready", uploadId: res.upload_id, warnings: res.warnings || [], qualityScore: res.quality_score,
        }))
        .catch((err: unknown) => {
          if (err && (err as { status?: number }).status === 401) { redirectToLogin(); return; }
          patchFile(f.id, { status: "error", error: err instanceof Error ? err.message : "Upload failed" });
        });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [files]);

  function patchFile(id: string, patch: Partial<FileEntry>) {
    setFiles((cur) => cur.map((f) => (f.id === id ? { ...f, ...patch } : f)));
    started.current.delete(id);
  }

  const addFiles = useCallback((list: FileList | File[], onError: (m: string) => void) => {
    const incoming = [...list];
    const room = MAX_FILES - filesRef.current.filter((f) => f.status !== "submitted").length;
    if (incoming.length > room) onError(`You can add up to ${MAX_FILES} photos at a time.`);
    const added: FileEntry[] = [];
    for (const file of incoming.slice(0, Math.max(0, room))) {
      const isImage = /^image\//.test(file.type) || /\.(heic|heif)$/i.test(file.name);
      if (!isImage) { onError(`${file.name} is not an image.`); continue; }
      if (file.size > MAX_MB * 1024 * 1024) { onError(`${file.name} is larger than ${MAX_MB} MB.`); continue; }
      added.push({ id: crypto.randomUUID(), file, preview: URL.createObjectURL(file), status: "uploading" });
    }
    if (added.length) setFiles((cur) => [...cur, ...added]);
  }, []);

  const removeFile = useCallback((id: string) => {
    setFiles((cur) => {
      const f = cur.find((x) => x.id === id);
      if (f) URL.revokeObjectURL(f.preview);
      return cur.filter((x) => x.id !== id);
    });
  }, []);

  const markSubmitted = useCallback((ids: string[]) => {
    setFiles((cur) => cur.map((f) => (ids.includes(f.id) ? { ...f, status: "submitted" } : f)));
  }, []);

  /* ------------------------------------------------------------------ results + polling */
  const startRun = useCallback((c: Card[]) => setCards(c), []);
  const clearRun = useCallback(() => {
    setCards([]);
    setFiles((cur) => { cur.filter((f) => f.status === "submitted").forEach((f) => URL.revokeObjectURL(f.preview)); return cur.filter((f) => f.status !== "submitted"); });
  }, []);
  const replaceCard = useCallback((oldId: string, card: Card) => {
    setCards((cur) => cur.map((c) => (c.job.id === oldId ? card : c)));
  }, []);

  const activeIds = cards.filter((c) => c.job.status === "queued" || c.job.status === "processing").map((c) => c.job.id).join(",");
  useEffect(() => {
    if (!activeIds) return;
    let stop = false;
    let delay = 3000;
    let timer: ReturnType<typeof setTimeout>;
    const tick = async () => {
      try {
        const res = await api.jobStatus(activeIds.split(","));
        const byId = new Map(res.jobs.map((j) => [j.id, j]));
        setCards((cur) => cur.map((c) => (byId.has(c.job.id) ? { ...c, job: { ...c.job, ...byId.get(c.job.id)! } } : c)));
        delay = 3000;
      } catch (ex) {
        if ((ex as { status?: number }).status === 401) { redirectToLogin(); return; }
        delay = Math.min(delay * 2, 20000);
      }
      if (!stop) timer = setTimeout(tick, delay);
    };
    timer = setTimeout(tick, delay);
    return () => { stop = true; clearTimeout(timer); };
  }, [activeIds, redirectToLogin]);

  // When the last running job ends, pick up any refunded credit.
  const wasActive = useRef(false);
  useEffect(() => {
    if (activeIds) wasActive.current = true;
    else if (wasActive.current) { wasActive.current = false; void refreshUser(); }
  }, [activeIds, refreshUser]);

  const value = useMemo<StudioState>(() => ({
    config, user, setCredits, setUser, refreshUser, redirectToLogin, sel, setSel, notes, setNotes, files, addFiles, removeFile,
    cards, startRun, replaceCard, clearRun, markSubmitted,
  }), [config, user, setCredits, setUser, refreshUser, redirectToLogin, sel, notes, files, addFiles, removeFile, cards, startRun, replaceCard, clearRun, markSubmitted]);

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

/** Wraps the studio pages: waits for the stored token, loads the user, sends visitors without a session to the sign-in dialog. */
export function useStudioBoot(): { user: User | null; config: SiteConfig | null; error: string | null } {
  const { config, error: cfgError } = useSite();
  const { ready, hasToken, user, setUser, signOut } = useSession();
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!ready) return;
    if (!hasToken || !auth.token) { router.replace("/sign-in"); return; }
    if (user) return;
    let live = true;
    api.me().then((u) => { if (live) setUser(u); }).catch((ex: unknown) => {
      if (!live) return;
      if ((ex as { status?: number }).status === 401) { signOut(); router.replace("/sign-in"); return; }
      setError(ex instanceof Error ? ex.message : "Could not load your account.");
    });
    return () => { live = false; };
  }, [ready, hasToken, user, setUser, signOut, router]);

  return { user: hasToken ? user : null, config, error: error || (cfgError && !config ? cfgError : null) };
}
