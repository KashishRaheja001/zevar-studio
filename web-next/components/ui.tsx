"use client";
import type { ButtonHTMLAttributes, ReactNode } from "react";

export function Spinner() {
  return <span className="spinner" aria-hidden="true" />;
}

/** A small jharokha arch used as the logo mark. */
export function BrandMark() {
  return (
    <svg viewBox="0 0 24 28" width="22" height="26" aria-hidden="true">
      <path d="M2 27V12C2 6 6.5 1.5 12 1.5S22 6 22 12v15z" fill="none" stroke="currentColor" strokeWidth="2" />
      <circle cx="12" cy="14" r="3.2" fill="#c6a04c" />
    </svg>
  );
}

interface BusyProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  busy?: boolean;
  busyLabel?: string;
  children: ReactNode;
}

/** A button that shows a spinner and a short label while its action runs. */
export function BusyButton({ busy, busyLabel = "Working", children, disabled, ...rest }: BusyProps) {
  return (
    <button {...rest} disabled={disabled || busy} aria-busy={busy || undefined}>
      {busy ? <><Spinner />{busyLabel}</> : children}
    </button>
  );
}

export function ErrorText({ children }: { children?: ReactNode }) {
  return <p className="error-text" role="alert">{children}</p>;
}
