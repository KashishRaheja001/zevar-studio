"use client";
import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useSite } from "@/lib/site";
import type { AdminPrompt } from "@/lib/types";
import { useToast } from "@/components/Toasts";
import { useGuard } from "./hooks";

export function Prompts() {
  const { config } = useSite();
  const guard = useGuard();
  const toast = useToast();
  const [list, setList] = useState<AdminPrompt[]>([]);
  const [type, setType] = useState("");
  const [style, setStyle] = useState("");
  const [format, setFormat] = useState("");
  const [text, setText] = useState("");
  const [note, setNote] = useState("");
  const [full, setFull] = useState<string | null>(null);

  // pick the first option of each list once the config is known
  useEffect(() => {
    if (!config) return;
    setType((t) => t || config.jewellery_types[0]?.key || "");
    setStyle((s) => s || config.styles[0]?.key || "");
    setFormat((f) => f || config.formats[0]?.key || "");
  }, [config]);

  const load = useCallback(async () => { const l = await guard(api.admin.prompts); if (l) setList(l); }, [guard]);
  useEffect(() => { void load(); }, [load]);

  const current = list.find((p) => p.jewellery_type === type && p.style === style);
  useEffect(() => { setText(current?.scene_text ?? ""); setFull(null); }, [current?.scene_text, type, style]);   // eslint-disable-line react-hooks/exhaustive-deps

  if (!config) return <p className="muted">Loading…</p>;

  return (
    <section aria-labelledby="prompts-h">
      <h1 id="prompts-h">Prompt library</h1>
      <p className="muted">The scene text for each piece and look. The fidelity rules that protect the design are fixed in code and always added.</p>
      <div className="prompt-ed">
        <div className="inline">
          <label className="field"><span>Piece</span><select value={type} onChange={(e) => setType(e.target.value)}>{config.jewellery_types.map((t) => <option key={t.key} value={t.key}>{t.label}</option>)}</select></label>
          <label className="field"><span>Look</span><select value={style} onChange={(e) => setStyle(e.target.value)}>{config.styles.map((s) => <option key={s.key} value={s.key}>{s.label}</option>)}</select></label>
          <label className="field"><span>Size</span><select value={format} onChange={(e) => setFormat(e.target.value)}>{config.formats.map((f) => <option key={f.key} value={f.key}>{f.label}</option>)}</select></label>
        </div>
        <label className="field">
          <span>Scene text <em className="muted">{current ? (current.overridden ? `(custom, version ${current.version})` : "(default)") : ""}</em></span>
          <textarea rows={8} value={text} onChange={(e) => setText(e.target.value)} />
        </label>
        <label className="field"><span>Version note</span><input value={note} onChange={(e) => setNote(e.target.value)} maxLength={300} placeholder="What did you change and why?" /></label>
        <div className="inline">
          <button className="btn" type="button" onClick={async () => {
            const r = await guard(() => api.admin.savePrompt({ jewellery_type: type, style, scene_text: text, note }));
            if (r) { toast(`Saved as version ${r.version}.`); setNote(""); void load(); }
          }}>Save scene</button>
          <button className="btn secondary" type="button" onClick={async () => {
            if (await guard(() => api.admin.resetPrompt(type, style))) { toast("Back to the default scene."); void load(); }
          }}>Reset to default</button>
          <button className="btn ghost" type="button" onClick={async () => {
            const r = await guard(() => api.admin.previewPrompt(type, style, format));
            if (r) setFull(r.prompt);
          }}>Show full prompt</button>
        </div>
        {full !== null && <pre className="fullprompt" tabIndex={0}>{full}</pre>}
      </div>
    </section>
  );
}
