"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, ApiError } from "./api";

export type User = { id: number; email: string; full_name: string; role: "candidate" | "admin"; created_at: string };

type AuthState = {
  user: User | null;
  status: "loading" | "authenticated" | "anonymous" | "offline";
  login: (email: string, password: string) => Promise<User>;
  register: (fullName: string, email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  refresh: () => Promise<void>;
};

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [status, setStatus] = useState<AuthState["status"]>("loading");

  const refresh = useCallback(async () => {
    try {
      const me = await api<User>("/auth/me");
      setUser(me);
      setStatus("authenticated");
    } catch (error) {
      setUser(null);
      // Distinguish "not logged in" from "backend down" so the UI can say which.
      setStatus(error instanceof ApiError && error.status === 401 ? "anonymous" : "offline");
    }
  }, []);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- initial session check
    refresh();
  }, [refresh]);

  const login = async (email: string, password: string) => {
    const res = await api<{ user: User }>("/auth/login", { method: "POST", body: { email, password } });
    setUser(res.user);
    setStatus("authenticated");
    return res.user;
  };

  const register = async (full_name: string, email: string, password: string) => {
    const res = await api<{ user: User }>("/auth/register", { method: "POST", body: { full_name, email, password } });
    setUser(res.user);
    setStatus("authenticated");
  };

  const logout = async () => {
    await api("/auth/logout", { method: "POST" }).catch(() => undefined);
    setUser(null);
    setStatus("anonymous");
  };

  return (
    <AuthContext.Provider value={{ user, status, login, register, logout, refresh }}>{children}</AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
