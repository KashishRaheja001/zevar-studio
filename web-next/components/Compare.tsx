"use client";
import { useState, type CSSProperties } from "react";

interface Props {
  before: string;
  after: string;
  beforeAlt?: string;
  afterAlt?: string;
  beforeLabel?: string;
  afterLabel?: string;
  start?: number;
  aria?: string;
  className?: string;
}

/** Before/after slider. The range input is real (and visually hidden), so it works with a keyboard and a screen reader. */
export function Compare({ before, after, beforeAlt = "", afterAlt = "", beforeLabel = "Your photo", afterLabel = "Finished", start = 50, aria = "Compare before and after", className = "" }: Props) {
  const [pos, setPos] = useState(start);
  return (
    <div className={`compare ${className}`} style={{ "--pos": `${pos}%` } as CSSProperties}>
      <div className="layer before"><img src={before} alt={beforeAlt} loading="lazy" decoding="async" draggable={false} /></div>
      <div className="layer after"><img src={after} alt={afterAlt} loading="lazy" decoding="async" draggable={false} /></div>
      <div className="bar" />
      <span className="tag l">{beforeLabel}</span>
      <span className="tag r">{afterLabel}</span>
      <input type="range" min={0} max={100} step={0.5} value={pos} aria-label={aria} onChange={(e) => setPos(Number(e.target.value))} />
      <div className="grip">
        <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d="M9 6l-6 6 6 6M15 6l6 6-6 6" fill="none" stroke="#4a0e25" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" /></svg>
      </div>
    </div>
  );
}
