"use client";
import type { ReactNode } from "react";
import { SessionProvider } from "@/lib/session";
import { SiteProvider } from "@/lib/site";
import { AuthDialogProvider } from "./AuthDialog";
import { ToastProvider } from "./Toasts";

export function Providers({ children }: { children: ReactNode }) {
  return (
    <SiteProvider>
      <SessionProvider>
        <ToastProvider>
          <AuthDialogProvider>{children}</AuthDialogProvider>
        </ToastProvider>
      </SessionProvider>
    </SiteProvider>
  );
}
