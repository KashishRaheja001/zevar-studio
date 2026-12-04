"use client";
import { useEffect, useRef, useState } from "react";
import { useSite } from "@/lib/site";
import { THEMES, THEME_KEYS } from "@/lib/theme";

/** The "Look" button (landing page). The operator can hide it in Admin > Settings. */
export function ThemePicker() {
  const { theme, picker, pickTheme, config } = useSite();
  const [open, setOpen] = useState(false);
  const root = useRef<HTMLDivElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const list = useRef<HTMLUListElement>(null);

  useEffect(() => {
    if (!open) return;
    list.current?.querySelector<HTMLElement>('[aria-checked="true"]')?.focus();
    const onDoc = (e: MouseEvent) => { if (root.current && !root.current.contains(e.target as Node)) setOpen(false); };
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") { setOpen(false); trigger.current?.focus(); } };
    document.addEventListener("click", onDoc);
    document.addEventListener("keydown", onKey);
    return () => { document.removeEventListener("click", onDoc); document.removeEventListener("keydown", onKey); };
  }, [open]);

  // Hidden until the config is known, and whenever the operator has locked the look.
  if (!config || !picker) return null;
  const cur = THEMES[theme];

  return (
    <div className="theme-picker" ref={root}>
      <ul role="radiogroup" aria-label="Website look" hidden={!open} ref={list}>
        {THEME_KEYS.map((id) => {
          const t = THEMES[id];
          return (
            <li key={id}>
              <button type="button" role="radio" aria-checked={id === theme} onClick={() => { pickTheme(id); setOpen(false); }}>
                <span className="sw" aria-hidden="true">{t.sw.map((c) => <i key={c} style={{ background: c }} />)}</span>
                <b>{t.name}</b><span className="d">{t.desc}</span>
              </button>
            </li>
          );
        })}
      </ul>
      <button ref={trigger} type="button" aria-haspopup="true" aria-expanded={open} onClick={() => setOpen((o) => !o)}>
        <span className="dot" aria-hidden="true" style={{ ["--sw" as string]: cur.sw[1] }} /><span className="t">Look: </span><b>{cur.name}</b>
      </button>
    </div>
  );
}
