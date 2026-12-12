"use client";
import { useCallback, useEffect, useRef, useState } from "react";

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
  aspectClass?: string;
}

/**
 * Interactive before/after comparison slider with pointer drag and keyboard support.
 */
export function Compare({
  before,
  after,
  beforeAlt = "Original photograph",
  afterAlt = "Generated studio photograph",
  beforeLabel = "Original",
  afterLabel = "Studio result",
  start = 50,
  aria = "Compare original and studio photograph",
  className = "",
  aspectClass = "aspect-[4/3]",
}: Props) {
  const [pos, setPos] = useState(start);
  const [dragging, setDragging] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const beforeImgRef = useRef<HTMLImageElement>(null);

  const syncWidth = useCallback(() => {
    const c = containerRef.current;
    const img = beforeImgRef.current;
    if (c && img) {
      img.style.width = `${c.offsetWidth}px`;
    }
  }, []);

  useEffect(() => {
    syncWidth();
    window.addEventListener("resize", syncWidth);
    return () => window.removeEventListener("resize", syncWidth);
  }, [syncWidth, before, after]);

  const updateFromClientX = useCallback((clientX: number) => {
    const rect = containerRef.current?.getBoundingClientRect();
    if (!rect || rect.width <= 0) return;
    const pct = ((clientX - rect.left) / rect.width) * 100;
    setPos(Math.max(5, Math.min(95, pct)));
  }, []);

  return (
    <div
      ref={containerRef}
      role="region"
      aria-label={aria}
      className={`compare-slider-container relative w-full ${aspectClass} rounded overflow-hidden bg-light-surface-container-low cursor-ew-resize ${className}`}
      onPointerDown={(e) => {
        setDragging(true);
        e.currentTarget.setPointerCapture(e.pointerId);
        updateFromClientX(e.clientX);
      }}
      onPointerMove={(e) => {
        if (dragging) updateFromClientX(e.clientX);
      }}
      onPointerUp={() => setDragging(false)}
      onPointerCancel={() => setDragging(false)}
    >
      <img
        src={after}
        alt={afterAlt}
        className="absolute inset-0 w-full h-full object-cover pointer-events-none select-none"
        draggable={false}
      />
      <div
        className="absolute inset-0 overflow-hidden pointer-events-none"
        style={{ width: `${pos}%` }}
      >
        <img
          ref={beforeImgRef}
          src={before}
          alt={beforeAlt}
          onLoad={syncWidth}
          className="absolute inset-0 h-full max-w-none object-cover select-none"
          style={{ width: "100%" }}
          draggable={false}
        />
      </div>

      <span className="absolute top-3 left-3 z-10 px-3 py-1 rounded bg-light-surface-container text-light-on-surface border border-light-outline-variant font-label text-label-md pointer-events-none">
        {beforeLabel}
      </span>
      <span className="absolute top-3 right-3 z-10 px-3 py-1 rounded bg-light-surface-container-lowest text-light-on-surface border border-light-outline-variant font-label text-label-md pointer-events-none">
        {afterLabel}
      </span>

      <div
        className="absolute top-0 bottom-0 z-20 w-0.5 bg-light-surface-container-lowest pointer-events-none"
        style={{ left: `${pos}%` }}
      >
        <button
          type="button"
          role="slider"
          aria-label={aria}
          aria-valuemin={5}
          aria-valuemax={95}
          aria-valuenow={Math.round(pos)}
          onKeyDown={(e) => {
            if (e.key === "ArrowLeft") {
              e.preventDefault();
              setPos((p) => Math.max(5, p - 5));
            } else if (e.key === "ArrowRight") {
              e.preventDefault();
              setPos((p) => Math.min(95, p + 5));
            }
          }}
          className="pointer-events-auto absolute top-1/2 -translate-x-1/2 -translate-y-1/2 w-10 h-10 rounded-full bg-light-surface-container-lowest border border-champagne-gold text-light-on-surface shadow-md flex items-center justify-center focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-champagne-gold"
        >
          <span className="material-symbols-outlined text-title-md" aria-hidden="true">drag_indicator</span>
        </button>
      </div>
    </div>
  );
}
