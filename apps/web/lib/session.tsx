"use client";
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { auth } from "./api";
import type { User } from "./types";

interface SessionState {
  /** false until the browser has been asked for the stored token (pages are prerendered without one). */
  ready: boolean;
  hasToken: boolean;
  user: User | null;
  setUser: (u: User | null) => void;
  signIn: (token: string, user: User) => void;
  signOut: () => void;
}

const Ctx = createContext<SessionState | null>(null);

export function SessionProvider({ children }: { children: ReactNode }) {
  const [ready, setReady] = useState(false);
  const [hasToken, setHasToken] = useState(false);
  const [user, setUser] = useState<User | null>(null);

  useEffect(() => { setHasToken(!!auth.token); setReady(true); }, []);

  const signIn = useCallback((token: string, u: User) => { auth.set(token); setHasToken(true); setUser(u); }, []);
  const signOut = useCallback(() => { auth.clear(); setHasToken(false); setUser(null); }, []);

  const value = useMemo(() => ({ ready, hasToken, user, setUser, signIn, signOut }), [ready, hasToken, user, signIn, signOut]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useSession(): SessionState {
  const v = useContext(Ctx);
  if (!v) throw new Error("useSession must be used inside <SessionProvider>");
  return v;
}
