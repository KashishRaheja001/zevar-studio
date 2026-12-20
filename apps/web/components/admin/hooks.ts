"use client";
import { useCallback } from "react";
import { useToast } from "@/components/Toasts";

/** Run an API call; on failure show the server's message as a toast and return undefined. */
export function useGuard() {
  const toast = useToast();
  return useCallback(async <T,>(fn: () => Promise<T>): Promise<T | undefined> => {
    try { return await fn(); } catch (e) { toast(e instanceof Error ? e.message : "Something went wrong.", "error"); return undefined; }
  }, [toast]);
}
