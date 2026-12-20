"use client";
import { useEffect, useState } from "react";
import { api, mediaUrl } from "@/lib/api";
import type { ShowcaseItem } from "@/lib/types";
import { Compare } from "@/components/Compare";

/** Photos an admin has featured. Hidden while there are none. */
export function Showcase() {
  const [items, setItems] = useState<ShowcaseItem[]>([]);
  useEffect(() => {
    let live = true;
    api.showcase().then((d) => { if (live) setItems((d.images || []).filter((i) => i.display_url).slice(0, 6)); }).catch(() => {});
    return () => { live = false; };
  }, []);
  if (!items.length) return null;
  return (
    <section className="wrap work" id="work" aria-labelledby="work-h">
      <h2 id="work-h">Recent photoshoots</h2>
      <p className="muted">Drag each line to compare the original photo with the finished shot.</p>
      <div className="work-grid">
        {items.map((i) => (
          <Compare key={i.display_url} before={mediaUrl(i.input_url)} after={mediaUrl(i.display_url)} beforeAlt="Original photo" afterAlt="Finished photo"
            beforeLabel="Original" afterLabel="Finished" aria="Compare the original with the finished photo" />
        ))}
      </div>
    </section>
  );
}
