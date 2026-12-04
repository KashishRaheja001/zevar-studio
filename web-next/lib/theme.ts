import type { ThemeKey } from "./types";

export interface ThemeInfo { name: string; desc: string; color: string; sw: [string, string, string]; fonts: string }

// Same four looks as the static site. Colours live in styles/themes.css as CSS variables; this is only metadata.
export const THEMES: Record<ThemeKey, ThemeInfo> = {
  royal: { name: "Royal", desc: "Wine, antique gold, ivory. Classic jewellery house.", color: "#4a0e25", sw: ["#4a0e25", "#c6a04c", "#faf5ea"], fonts: "" },
  pearl: { name: "Pearl", desc: "Modern and light. Cool white with sapphire ink.", color: "#ffffff", sw: ["#ffffff", "#22407a", "#8fa6d8"], fonts: "family=Instrument+Serif&family=Manrope:wght@400;500;600;700" },
  blush: { name: "Blush", desc: "Soft and warm. Rose gold on cream.", color: "#fffdfc", sw: ["#fdf6f3", "#a1304f", "#c98b7b"], fonts: "family=Fraunces:opsz,wght@9..144,400;9..144,500;9..144,600&family=DM+Sans:wght@400;500;700" },
  emerald: { name: "Emerald", desc: "Fresh and confident. Mint white, emerald, champagne.", color: "#ffffff", sw: ["#f4f8f5", "#0e5a45", "#b8913a"], fonts: "family=Bricolage+Grotesque:wght@500;600;700&family=Figtree:wght@400;500;600;700" },
};

export const THEME_KEYS = Object.keys(THEMES) as ThemeKey[];
export const isTheme = (v: unknown): v is ThemeKey => typeof v === "string" && v in THEMES;

export const VISITOR_KEY = "zevar-theme";   // the look a visitor picked with the picker
export const SITE_KEY = "zevar-site";       // last known {theme, picker} from /api/config, so the next visit paints right away

/** Apply a look to <html>. Safe to call any number of times. */
export function applyTheme(id: ThemeKey): void {
  const t = THEMES[id] ?? THEMES.royal;
  const root = document.documentElement;
  if (id === "royal") root.removeAttribute("data-theme"); else root.setAttribute("data-theme", id);
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", t.color);
  if (t.fonts && !document.querySelector(`link[data-theme-font="${id}"]`)) {
    const l = document.createElement("link");
    l.rel = "stylesheet";
    l.setAttribute("data-theme-font", id);
    l.href = `https://fonts.googleapis.com/css2?${t.fonts}&display=swap`;
    document.head.appendChild(l);
  }
}

export function readVisitorPick(): ThemeKey | null {
  try { const v = localStorage.getItem(VISITOR_KEY); return isTheme(v) ? v : null; } catch { return null; }
}
export function saveVisitorPick(id: ThemeKey): void {
  try { localStorage.setItem(VISITOR_KEY, id); } catch { /* storage blocked */ }
}
export function cacheSite(theme: ThemeKey, picker: boolean): void {
  try { localStorage.setItem(SITE_KEY, JSON.stringify({ theme, picker })); } catch { /* storage blocked */ }
}

/**
 * Inline script for <head>. It runs before the first paint, so the look is right on the first frame.
 * Order of choice: ?theme= in the address (if visitors may switch) > the visitor's own pick > the operator's default
 * from the last /api/config response (cached) > NEXT_PUBLIC_DEFAULT_THEME > royal.
 */
export function themeBootScript(fallback: string): string {
  const data = JSON.stringify(Object.fromEntries(THEME_KEYS.map((k) => [k, { c: THEMES[k].color, f: THEMES[k].fonts }])));
  return `(function(){try{var T=${data},d=${JSON.stringify(isTheme(fallback) ? fallback : "royal")},locked=false;
try{var s=JSON.parse(localStorage.getItem(${JSON.stringify(SITE_KEY)})||"null");if(s&&T[s.theme])d=s.theme;if(s&&s.picker===false)locked=true}catch(e){}
if(!locked){try{var q=new URLSearchParams(location.search).get("theme"),v=localStorage.getItem(${JSON.stringify(VISITOR_KEY)});
if(q&&T[q]){d=q;localStorage.setItem(${JSON.stringify(VISITOR_KEY)},q)}else if(v&&T[v])d=v}catch(e){}}
var r=document.documentElement;if(d!=="royal")r.setAttribute("data-theme",d);
var m=document.querySelector('meta[name="theme-color"]');if(m)m.setAttribute("content",T[d].c);
if(T[d].f){var l=document.createElement("link");l.rel="stylesheet";l.setAttribute("data-theme-font",d);l.href="https://fonts.googleapis.com/css2?"+T[d].f+"&display=swap";document.head.appendChild(l)}
}catch(e){}})();`;
}
