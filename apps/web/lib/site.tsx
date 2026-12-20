"use client";
// Loads /api/config once and shares it. Applies the operator's default look (unless the visitor picked their own).
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { api } from "./api";
import { applyTheme, cacheSite, readVisitorPick, saveVisitorPick } from "./theme";
import type { SiteConfig, ThemeKey } from "./types";

interface SiteState {
  config: SiteConfig | null;
  error: string | null;
  /** Fetch the config again (after the admin saves settings or prices). */
  reload: () => Promise<SiteConfig | null>;
  /** Current look and whether the visitor may change it. */
  theme: ThemeKey;
  picker: boolean;
  pickTheme: (id: ThemeKey) => void;
}

const Ctx = createContext<SiteState | null>(null);

export function SiteProvider({ children }: { children: ReactNode }) {
  const [config, setConfig] = useState<SiteConfig | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [visitor, setVisitor] = useState<ThemeKey | null>(null);

  const reload = useCallback(async () => {
    try {
      const c = await api.config();
      cacheSite(c.theme, c.theme_picker);
      setConfig(c);
      setError(null);
      return c;
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not load the site settings.");
      return null;
    }
  }, []);

  useEffect(() => {
    setVisitor(readVisitorPick());
    void reload();
  }, [reload]);

  const picker = config ? config.theme_picker : true;
  const theme: ThemeKey = config ? (picker && visitor ? visitor : config.theme) : (visitor ?? "royal");

  // Once the server's answer is known, make sure the page shows the right look (the inline boot script used a cache).
  useEffect(() => {
    if (config) applyTheme(theme);
  }, [config, theme]);

  const pickTheme = useCallback((id: ThemeKey) => {
    saveVisitorPick(id);
    setVisitor(id);
    applyTheme(id);
  }, []);

  const value = useMemo(() => ({ config, error, reload, theme, picker, pickTheme }), [config, error, reload, theme, picker, pickTheme]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useSite(): SiteState {
  const v = useContext(Ctx);
  if (!v) throw new Error("useSite must be used inside <SiteProvider>");
  return v;
}
