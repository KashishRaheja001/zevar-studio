"use client";
import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";

type Kind = "info" | "error";
interface ToastItem { id: number; message: string; kind: Kind }
type Push = (message: string, kind?: Kind) => void;

const Ctx = createContext<Push>(() => {});
let nextId = 1;

export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<ToastItem[]>([]);
  const push = useCallback<Push>((message, kind = "info") => {
    const id = nextId++;
    setItems((cur) => [...cur, { id, message, kind }]);
    setTimeout(() => setItems((cur) => cur.filter((t) => t.id !== id)), kind === "error" ? 7000 : 4000);
  }, []);
  const value = useMemo(() => push, [push]);
  return (
    <Ctx.Provider value={value}>
      {children}
      <div className="toasts" role="status" aria-live="polite">
        {items.map((t) => <div key={t.id} className={`toast${t.kind === "error" ? " error" : ""}`}>{t.message}</div>)}
      </div>
    </Ctx.Provider>
  );
}

export const useToast = (): Push => useContext(Ctx);
