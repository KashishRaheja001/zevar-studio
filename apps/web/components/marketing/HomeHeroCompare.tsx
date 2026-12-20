"use client";
import { useEffect, useState } from "react";
import { api, mediaUrl } from "@/lib/api";
import { HERO_AFTER_IMG, HERO_BEFORE_IMG } from "@/lib/catalog-assets";
import { Compare } from "@/components/Compare";

export function HomeHeroCompare() {
  const [before, setBefore] = useState(HERO_BEFORE_IMG);
  const [after, setAfter] = useState(HERO_AFTER_IMG);
  const [styleLabel, setStyleLabel] = useState("Classic Studio");

  useEffect(() => {
    let live = true;
    api
      .showcase()
      .then((d) => {
        const first = (d.images || []).find((i) => i.display_url && i.input_url);
        if (live && first) {
          setBefore(mediaUrl(first.input_url));
          setAfter(mediaUrl(first.display_url));
          if (first.piece) setStyleLabel(first.piece);
        }
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, []);

  return (
    <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-3">
      <Compare
        before={before}
        after={after}
        beforeAlt="Original jewellery shop photograph"
        afterAlt="Studio photograph created with Zevar Studio"
        beforeLabel="Original"
        afterLabel="Studio result"
        aria="Drag to compare original and studio result"
      />
      <div className="pt-3 px-1 flex items-center justify-between text-light-on-surface-variant">
        <span className="font-body text-body-sm">Drag slider to inspect lighting, background &amp; design fidelity</span>
        <span className="font-mono text-mono-sm text-light-secondary">{styleLabel}</span>
      </div>
    </div>
  );
}
