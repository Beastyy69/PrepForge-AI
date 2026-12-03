"use client";

/**
 * Client-side mock store for the student workspace. Holds the state that several pages share
 * (tasks, bookmarks, notifications, revision items, preferences) and saves it to localStorage.
 * Swap each action for an API call when the backend gains these resources.
 */
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import { DEFAULT_BOOKMARKS, NOTIFICATIONS, type Notice, REVISION_ITEMS, type RevisionItem, STUDY_TASKS, type StudyTask, isoDay } from "./student";

export type Preferences = {
  dailyGoalMin: number;
  studyDays: string[];
  reminderTime: string;
  difficulty: "Adaptive" | "Easy" | "Medium" | "Hard";
  language: "English" | "Hindi + English";
  notify: Record<"email" | "push" | "weeklyReport" | "mockReminders" | "revisionDue" | "streak" | "productNews", boolean>;
  twoFactor: boolean;
};

type State = {
  tasks: StudyTask[];
  bookmarks: { id: string; note: string; savedAt: string }[];
  notifications: Notice[];
  revision: RevisionItem[];
  prefs: Preferences;
};

const DEFAULT_STATE: State = {
  tasks: STUDY_TASKS,
  bookmarks: DEFAULT_BOOKMARKS.map((id, i) => ({
    id,
    note: ["Trap: static friction ≠ μN unless at the limit", "Revisit King's property", "", "Remember: Bayes denominator", "Odd function shortcut"][i] ?? "",
    savedAt: isoDay(-i * 2 - 1),
  })),
  notifications: NOTIFICATIONS,
  revision: REVISION_ITEMS,
  prefs: {
    dailyGoalMin: 240,
    studyDays: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"],
    reminderTime: "06:45",
    difficulty: "Adaptive",
    language: "English",
    notify: { email: true, push: true, weeklyReport: true, mockReminders: true, revisionDue: true, streak: true, productNews: false },
    twoFactor: false,
  },
};

const KEY = "pf-student-state-v1";

type Store = State & {
  toggleTask: (id: string) => void;
  addTask: (t: Omit<StudyTask, "id">) => void;
  updateTask: (id: string, patch: Partial<StudyTask>) => void;
  removeTask: (id: string) => void;
  replaceTasks: (tasks: StudyTask[]) => void;
  toggleBookmark: (id: string) => boolean;
  setBookmarkNote: (id: string, note: string) => void;
  markNotification: (id: string, read?: boolean) => void;
  markAllNotifications: () => void;
  removeNotification: (id: string) => void;
  reviewRevision: (id: string, confidence: number) => void;
  setPrefs: (patch: Partial<Preferences>) => void;
  reset: () => void;
};

const StoreContext = createContext<Store | null>(null);

export function StudentStoreProvider({ children }: { children: React.ReactNode }) {
  const [state, setState] = useState<State>(DEFAULT_STATE);
  const loaded = useRef(false);

  useEffect(() => {
    try {
      const raw = localStorage.getItem(KEY);
      // eslint-disable-next-line react-hooks/set-state-in-effect -- hydrate the saved demo state once
      if (raw) setState({ ...DEFAULT_STATE, ...(JSON.parse(raw) as Partial<State>) });
    } catch {
      /* corrupted or blocked storage: keep defaults */
    }
    loaded.current = true;
  }, []);

  useEffect(() => {
    if (!loaded.current) return;
    try {
      localStorage.setItem(KEY, JSON.stringify(state));
    } catch {
      /* ignore */
    }
  }, [state]);

  const toggleTask = useCallback((id: string) => setState((s) => ({ ...s, tasks: s.tasks.map((t) => (t.id === id ? { ...t, done: !t.done } : t)) })), []);
  const addTask = useCallback((t: Omit<StudyTask, "id">) => setState((s) => ({ ...s, tasks: [...s.tasks, { ...t, id: `t${Date.now()}` }] })), []);
  const updateTask = useCallback((id: string, patch: Partial<StudyTask>) => setState((s) => ({ ...s, tasks: s.tasks.map((t) => (t.id === id ? { ...t, ...patch } : t)) })), []);
  const removeTask = useCallback((id: string) => setState((s) => ({ ...s, tasks: s.tasks.filter((t) => t.id !== id) })), []);
  const replaceTasks = useCallback((tasks: StudyTask[]) => setState((s) => ({ ...s, tasks })), []);

  const stateRef = useRef(state);
  useEffect(() => {
    stateRef.current = state;
  }, [state]);

  const toggleBookmark = useCallback((id: string) => {
    const exists = stateRef.current.bookmarks.some((b) => b.id === id);
    setState((s) => ({
      ...s,
      bookmarks: exists ? s.bookmarks.filter((b) => b.id !== id) : [{ id, note: "", savedAt: isoDay(0) }, ...s.bookmarks],
    }));
    return !exists;
  }, []);
  const setBookmarkNote = useCallback((id: string, note: string) => setState((s) => ({ ...s, bookmarks: s.bookmarks.map((b) => (b.id === id ? { ...b, note } : b)) })), []);

  const markNotification = useCallback(
    (id: string, read = true) => setState((s) => ({ ...s, notifications: s.notifications.map((n) => (n.id === id ? { ...n, read } : n)) })),
    [],
  );
  const markAllNotifications = useCallback(() => setState((s) => ({ ...s, notifications: s.notifications.map((n) => ({ ...n, read: true })) })), []);
  const removeNotification = useCallback((id: string) => setState((s) => ({ ...s, notifications: s.notifications.filter((n) => n.id !== id) })), []);

  const reviewRevision = useCallback(
    (id: string, confidence: number) =>
      setState((s) => ({
        ...s,
        revision: s.revision.map((r) => {
          if (r.id !== id) return r;
          // Simple spaced-repetition rule: good recall stretches the interval, poor recall shrinks it.
          const interval = confidence >= 80 ? Math.round(r.intervalDays * 2.2) + 1 : confidence >= 60 ? Math.round(r.intervalDays * 1.6) + 1 : 1;
          return { ...r, confidence: Math.round((r.confidence + confidence) / 2), intervalDays: interval, lastRevised: isoDay(0), due: isoDay(interval) };
        }),
      })),
    [],
  );

  const setPrefs = useCallback((patch: Partial<Preferences>) => setState((s) => ({ ...s, prefs: { ...s.prefs, ...patch } })), []);
  const reset = useCallback(() => setState(DEFAULT_STATE), []);

  const value = useMemo<Store>(
    () => ({
      ...state,
      toggleTask,
      addTask,
      updateTask,
      removeTask,
      replaceTasks,
      toggleBookmark,
      setBookmarkNote,
      markNotification,
      markAllNotifications,
      removeNotification,
      reviewRevision,
      setPrefs,
      reset,
    }),
    [state, toggleTask, addTask, updateTask, removeTask, replaceTasks, toggleBookmark, setBookmarkNote, markNotification, markAllNotifications, removeNotification, reviewRevision, setPrefs, reset],
  );

  return <StoreContext.Provider value={value}>{children}</StoreContext.Provider>;
}

export function useStudentStore() {
  const ctx = useContext(StoreContext);
  if (!ctx) throw new Error("useStudentStore must be used inside StudentStoreProvider");
  return ctx;
}
