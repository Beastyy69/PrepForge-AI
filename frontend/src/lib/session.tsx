"use client";

/**
 * Session layer for the student workspace (/dashboard) and admin workspace (/admin).
 *
 * Two sources, behind one hook:
 *  - "live": the real FastAPI session from `useAuth()` (candidate -> student, admin -> admin).
 *  - "demo": an isolated mock session kept in localStorage so the product can be demoed without the backend.
 *
 * To drop the mock later, delete DEMO_ACCOUNTS + the localStorage branch; every page only uses `useSession()`.
 */
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { ApiError } from "./api";
import { useAuth } from "./auth";

export type Role = "student" | "admin";
export type AdminRole = "super_admin" | "content_manager" | "support_agent" | "finance_manager";

export const ADMIN_ROLE_LABELS: Record<AdminRole, string> = {
  super_admin: "Super admin",
  content_manager: "Content manager",
  support_agent: "Support agent",
  finance_manager: "Finance manager",
};

export type SessionUser = {
  id: string;
  name: string;
  email: string;
  role: Role;
  adminRole?: AdminRole;
  plan: "Free" | "Pro" | "Institution";
  targetExam: string;
  source: "demo" | "live";
};

type Status = "loading" | "authenticated" | "anonymous";

type SessionState = {
  user: SessionUser | null;
  status: Status;
  signIn: (email: string, password: string) => Promise<SessionUser>;
  signUp: (name: string, email: string, password: string, exam: string) => Promise<SessionUser>;
  signInDemo: (role: Role) => SessionUser;
  signOut: () => Promise<void>;
  setAdminRole: (role: AdminRole) => void;
  updateProfile: (patch: Partial<Pick<SessionUser, "name" | "email" | "targetExam">>) => void;
};

const STORAGE_KEY = "pf-demo-session";

/** Demo credentials (mock layer only). Shown on the login page. */
export const DEMO_PASSWORD = "demo1234";
export const DEMO_ACCOUNTS: Record<Role, SessionUser> = {
  student: {
    id: "stu_1042",
    name: "Aarav Sharma",
    email: "student@prepforge.ai",
    role: "student",
    plan: "Pro",
    targetExam: "JEE Main 2027",
    source: "demo",
  },
  admin: {
    id: "adm_0007",
    name: "Meera Iyer",
    email: "admin@prepforge.ai",
    role: "admin",
    adminRole: "super_admin",
    plan: "Institution",
    targetExam: "JEE Main 2027",
    source: "demo",
  },
};

const SessionContext = createContext<SessionState | null>(null);

function readDemo(): SessionUser | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? (JSON.parse(raw) as SessionUser) : null;
  } catch {
    return null;
  }
}

function writeDemo(user: SessionUser | null) {
  try {
    if (user) localStorage.setItem(STORAGE_KEY, JSON.stringify(user));
    else localStorage.removeItem(STORAGE_KEY);
  } catch {
    /* storage unavailable: session lasts for this page view only */
  }
}

export function SessionProvider({ children }: { children: React.ReactNode }) {
  const auth = useAuth();
  const [demo, setDemo] = useState<SessionUser | null>(null);
  const [hydrated, setHydrated] = useState(false);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- read the stored demo session after hydration
    setDemo(readDemo());
    setHydrated(true);
  }, []);

  const live: SessionUser | null = useMemo(() => {
    if (auth.status !== "authenticated" || !auth.user) return null;
    const isAdmin = auth.user.role === "admin";
    return {
      id: String(auth.user.id),
      name: auth.user.full_name,
      email: auth.user.email,
      role: isAdmin ? "admin" : "student",
      adminRole: isAdmin ? "super_admin" : undefined,
      plan: "Free",
      targetExam: "Campus Placement 2027",
      source: "live",
    };
  }, [auth.status, auth.user]);

  const user = demo ?? live;
  // Demo sessions resolve instantly; otherwise wait for the backend session check (offline counts as signed out).
  const status: Status = !hydrated ? "loading" : user ? "authenticated" : auth.status === "loading" ? "loading" : "anonymous";

  const persist = useCallback((u: SessionUser | null) => {
    writeDemo(u);
    setDemo(u);
  }, []);

  const signInDemo = useCallback(
    (role: Role) => {
      const u = { ...DEMO_ACCOUNTS[role] };
      persist(u);
      return u;
    },
    [persist],
  );

  const signIn = useCallback(
    async (email: string, password: string) => {
      const e = email.trim().toLowerCase();
      const match = (Object.keys(DEMO_ACCOUNTS) as Role[]).find((r) => DEMO_ACCOUNTS[r].email === e);
      if (match) {
        if (password !== DEMO_PASSWORD) throw new Error("Incorrect password for the demo account. Use the password shown below the form.");
        return signInDemo(match);
      }
      const real = await auth.login(e, password);
      return {
        id: String(real.id),
        name: real.full_name,
        email: real.email,
        role: real.role === "admin" ? "admin" : "student",
        plan: "Free",
        targetExam: "Campus Placement 2027",
        source: "live",
      } satisfies SessionUser;
    },
    [auth, signInDemo],
  );

  const signUp = useCallback(
    async (name: string, email: string, password: string, exam: string) => {
      try {
        const real = await auth.register(name, email.trim().toLowerCase(), password);
        return { id: String(real.id), name: real.full_name, email: real.email, role: "student", plan: "Free", targetExam: exam, source: "live" } satisfies SessionUser;
      } catch (err) {
        // Backend unreachable: create a local demo profile so the onboarding flow still works.
        if (err instanceof ApiError && (err.status === 0 || err.status >= 500)) {
          const u: SessionUser = { ...DEMO_ACCOUNTS.student, id: `stu_${Date.now()}`, name, email, targetExam: exam, plan: "Free" };
          persist(u);
          return u;
        }
        throw err;
      }
    },
    [auth, persist],
  );

  const signOut = useCallback(async () => {
    persist(null);
    if (auth.status === "authenticated") await auth.logout();
  }, [auth, persist]);

  const setAdminRole = useCallback(
    (adminRole: AdminRole) => {
      if (demo) persist({ ...demo, adminRole });
    },
    [demo, persist],
  );

  const updateProfile = useCallback(
    (patch: Partial<Pick<SessionUser, "name" | "email" | "targetExam">>) => {
      if (demo) persist({ ...demo, ...patch });
    },
    [demo, persist],
  );

  const value = useMemo<SessionState>(
    () => ({ user, status, signIn, signUp, signInDemo, signOut, setAdminRole, updateProfile }),
    [user, status, signIn, signUp, signInDemo, signOut, setAdminRole, updateProfile],
  );

  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
}

export function useSession() {
  const ctx = useContext(SessionContext);
  if (!ctx) throw new Error("useSession must be used inside SessionProvider");
  return ctx;
}

/** Admin permissions per admin role (drives navigation and disabled actions). */
export type Permission =
  | "users.manage"
  | "content.edit"
  | "content.publish"
  | "tests.manage"
  | "ai.configure"
  | "billing.view"
  | "billing.refund"
  | "support.handle"
  | "announcements.send"
  | "roles.manage"
  | "audit.view"
  | "settings.manage"
  | "reports.view";

export const ROLE_PERMISSIONS: Record<AdminRole, Permission[]> = {
  super_admin: [
    "users.manage",
    "content.edit",
    "content.publish",
    "tests.manage",
    "ai.configure",
    "billing.view",
    "billing.refund",
    "support.handle",
    "announcements.send",
    "roles.manage",
    "audit.view",
    "settings.manage",
    "reports.view",
  ],
  content_manager: ["content.edit", "content.publish", "tests.manage", "ai.configure", "reports.view", "announcements.send"],
  support_agent: ["users.manage", "support.handle", "billing.view", "reports.view"],
  finance_manager: ["billing.view", "billing.refund", "reports.view", "audit.view"],
};

export function can(user: SessionUser | null, permission: Permission) {
  if (!user || user.role !== "admin") return false;
  return ROLE_PERMISSIONS[user.adminRole ?? "super_admin"].includes(permission);
}
