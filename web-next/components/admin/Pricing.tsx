"use client";
import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { inr } from "@/lib/format";
import { useSite } from "@/lib/site";
import { useToast } from "@/components/Toasts";
import { useGuard } from "./hooks";

// Inputs are text while editing; they are turned into numbers on save.
interface Row { key?: string; name: string; credits: string; amount_inr: string; list_price_inr: string; badge: string; intro: boolean; active: boolean }

const blank = (): Row => ({ name: "", credits: "10", amount_inr: "999", list_price_inr: "", badge: "", intro: false, active: true });

/** Credit packs. Put the original price in "Original" to show it struck through with a "Save %" tag. */
export function Pricing() {
  const guard = useGuard();
  const toast = useToast();
  const { reload } = useSite();
  const [rows, setRows] = useState<Row[] | null>(null);

  const load = useCallback(async () => {
    const v = await guard(api.admin.site);
    if (v) setRows(v.packs.map((p) => ({ key: p.key, name: p.name, credits: String(p.credits), amount_inr: String(p.amount_inr), list_price_inr: p.list_price_inr ? String(p.list_price_inr) : "", badge: p.badge ?? "", intro: p.intro, active: p.active })));
  }, [guard]);
  useEffect(() => { void load(); }, [load]);

  const set = (i: number, patch: Partial<Row>) => setRows((cur) => cur && cur.map((r, n) => (n === i ? { ...r, ...patch } : r)));
  const move = (i: number, d: -1 | 1) => setRows((cur) => {
    if (!cur) return cur;
    const next = [...cur];
    [next[i], next[i + d]] = [next[i + d], next[i]];
    return next;
  });

  async function save() {
    if (!rows) return;
    const payload = rows.map((r) => ({
      ...(r.key ? { key: r.key } : {}),
      name: r.name, credits: Number(r.credits), amount_inr: Number(r.amount_inr),
      list_price_inr: r.list_price_inr === "" ? null : Number(r.list_price_inr),
      badge: r.badge || null, intro: r.intro, active: r.active,
    }));
    const r = await guard(() => api.admin.savePacks(payload));
    if (r) { toast("Prices saved. The website is updated."); void load(); void reload(); }
  }

  if (!rows) return <p className="muted">Loading…</p>;

  return (
    <section aria-labelledby="pricing-h">
      <h1 id="pricing-h">Pricing</h1>
      <p className="muted">Credit packs customers can buy. Put the original price in &quot;Original ₹&quot; to show it struck through with a &quot;Save %&quot; tag (a discount). Changes go live on the website as soon as you save.</p>
      <div className="scroll" style={{ marginTop: "1rem" }}>
        <table className="grid">
          <thead><tr><th>Name</th><th>Credits</th><th>Price ₹</th><th>Original ₹</th><th>Badge</th><th>First buy only</th><th>On sale</th><th>Per credit</th><th><span className="sr-only">Actions</span></th></tr></thead>
          <tbody>
            {rows.map((r, i) => {
              const price = Number(r.amount_inr), credits = Number(r.credits), listed = Number(r.list_price_inr);
              const per = price > 0 && credits > 0 ? inr(price / credits) : "–";
              const off = listed > price && price > 0 ? ` · ${Math.round((1 - price / listed) * 100)}% off` : "";
              return (
                <tr key={r.key ?? `new-${i}`}>
                  <td><div className="field"><input value={r.name} maxLength={40} aria-label="Pack name" onChange={(e) => set(i, { name: e.target.value })} /></div></td>
                  <td><div className="field"><input type="number" min={1} style={{ width: "5.5rem" }} value={r.credits} aria-label="Credits" onChange={(e) => set(i, { credits: e.target.value })} /></div></td>
                  <td><div className="field"><input type="number" min={1} style={{ width: "6.5rem" }} value={r.amount_inr} aria-label="Selling price" onChange={(e) => set(i, { amount_inr: e.target.value })} /></div></td>
                  <td><div className="field"><input type="number" min={1} style={{ width: "6.5rem" }} placeholder="none" value={r.list_price_inr} aria-label="Original price" onChange={(e) => set(i, { list_price_inr: e.target.value })} /></div></td>
                  <td><div className="field"><input value={r.badge} maxLength={40} placeholder="e.g. Most chosen" aria-label="Badge" onChange={(e) => set(i, { badge: e.target.value })} /></div></td>
                  <td><input type="checkbox" checked={r.intro} aria-label="First purchase only" onChange={(e) => set(i, { intro: e.target.checked })} /></td>
                  <td><input type="checkbox" checked={r.active} aria-label="On sale" onChange={(e) => set(i, { active: e.target.checked })} /></td>
                  <td className="muted">{per}{off}</td>
                  <td>
                    <div className="acts">
                      <button className="btn ghost small" type="button" aria-label="Move up" disabled={i === 0} onClick={() => move(i, -1)}>↑</button>
                      <button className="btn ghost small" type="button" aria-label="Move down" disabled={i === rows.length - 1} onClick={() => move(i, 1)}>↓</button>
                      <button className="btn ghost small" type="button" aria-label="Remove pack" onClick={() => setRows((cur) => cur && cur.filter((_, n) => n !== i))}>Remove</button>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <div className="inline" style={{ marginTop: "1rem" }}>
        <button className="btn secondary" type="button" onClick={() => setRows((cur) => [...(cur ?? []), blank()])}>Add a pack</button>
        <button className="btn" type="button" onClick={save}>Save prices</button>
        <button className="btn ghost" type="button" onClick={async () => {
          if (!confirm("Replace your packs with the four default ones?")) return;
          if (await guard(api.admin.resetPacks)) { toast("Default packs restored."); void load(); void reload(); }
        }}>Back to the default packs</button>
      </div>
    </section>
  );
}
