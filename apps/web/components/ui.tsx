"use client";
import type { ButtonHTMLAttributes, ReactNode } from "react";

export function Spinner({ className = "" }: { className?: string }) {
  return (
    <span
      className={`inline-block w-4 h-4 rounded-full border-2 border-champagne-gold/40 border-t-champagne-gold animate-spin shrink-0 ${className}`}
      aria-hidden="true"
    />
  );
}

/** Architectural square + diamond studio emblem from the Stitch design system. */
export function BrandMark({ size = 28 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 28 28" fill="none" aria-hidden="true" className="shrink-0">
      <rect x="1.5" y="1.5" width="25" height="25" rx="4" stroke="#242321" strokeWidth="1.5" />
      <path d="M14 5.5L21.5 14L14 22.5L6.5 14L14 5.5Z" stroke="#A88A54" strokeWidth="1.5" />
      <path d="M14 9.5L17.5 14L14 18.5L10.5 14L14 9.5Z" fill="#242321" />
    </svg>
  );
}

interface BusyProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  busy?: boolean;
  busyLabel?: string;
  children: ReactNode;
}

/** A button that shows a spinner and a short label while its action runs. */
export function BusyButton({ busy, busyLabel = "Working...", children, disabled, className = "", ...rest }: BusyProps) {
  return (
    <button
      {...rest}
      className={className}
      disabled={disabled || busy}
      aria-busy={busy || undefined}
    >
      {busy ? (
        <span className="inline-flex items-center justify-center gap-2">
          <Spinner />
          <span>{busyLabel}</span>
        </span>
      ) : (
        children
      )}
    </button>
  );
}

export function ErrorText({ children }: { children?: ReactNode }) {
  if (!children) return null;
  return (
    <p className="p-3 rounded border border-light-error/30 bg-light-error-container text-light-on-error-container font-body text-body-sm" role="alert">
      {children}
    </p>
  );
}
