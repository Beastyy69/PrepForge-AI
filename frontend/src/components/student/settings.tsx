"use client";

import { Check, KeyRound, Laptop, LogOut, Monitor, Moon, ShieldCheck, Smartphone, Sun } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import { useState } from "react";
import { Avatar, Badge, Button, Card, ConfirmDialog, Dialog, Field, Input, PageHeader, SectionTitle, Select, Switch, Tabs, Textarea, useToast } from "@/components/ui";
import { useStudentStore } from "@/lib/mock/student-store";
import { useSession } from "@/lib/session";
import { type ThemePreference, useTheme } from "@/lib/theme";
import { cn } from "@/lib/utils";

type Tab = "profile" | "preferences" | "notifications" | "security";
const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

export function SettingsPage() {
  const params = useSearchParams();
  const initial = (params.get("tab") as Tab) ?? "profile";
  const [tab, setTab] = useState<Tab>(["profile", "preferences", "notifications", "security"].includes(initial) ? initial : "profile");
  return (
    <>
      <PageHeader eyebrow="Profile & settings" title="Your account" description="Manage your profile, study preferences, notifications and security." />
      <Tabs
        label="Settings sections"
        value={tab}
        onChange={setTab}
        className="mb-6"
        items={[
          { value: "profile", label: "Profile" },
          { value: "preferences", label: "Preferences" },
          { value: "notifications", label: "Notifications" },
          { value: "security", label: "Security" },
        ]}
      />
      {tab === "profile" && <Profile />}
      {tab === "preferences" && <Preferences />}
      {tab === "notifications" && <NotificationPrefs />}
      {tab === "security" && <Security />}
    </>
  );
}

function Profile() {
  const { user, updateProfile } = useSession();
  const toast = useToast();
  const [name, setName] = useState(user?.name ?? "");
  const [email, setEmail] = useState(user?.email ?? "");
  const [exam, setExam] = useState(user?.targetExam ?? "JEE Main 2027");
  const [phone, setPhone] = useState("+91 98220 41873");
  const [bio, setBio] = useState("Class 12 · Self-study with weekend coaching. Targeting NIT Trichy CSE.");
  const [busy, setBusy] = useState(false);
  const dirty = name !== user?.name || email !== user?.email || exam !== user?.targetExam;

  function save(e: React.FormEvent) {
    e.preventDefault();
    if (name.trim().length < 2 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      toast({ tone: "danger", title: "Check your name and email", description: "Both are required to save your profile." });
      return;
    }
    setBusy(true);
    window.setTimeout(() => {
      updateProfile({ name: name.trim(), email, targetExam: exam });
      setBusy(false);
      toast({ title: "Profile saved" });
    }, 600);
  }

  return (
    <div className="grid gap-4 xl:grid-cols-[1fr_320px]">
      <Card>
        <SectionTitle title="Personal details" description="Shown on your reports and to your institute (if linked)." />
        <form onSubmit={save} className="space-y-5">
          <div className="flex items-center gap-4">
            <Avatar name={name || "Student"} className="h-16 w-16 text-lg" />
            <div className="flex gap-2">
              <Button type="button" variant="secondary" size="sm" onClick={() => toast({ tone: "info", title: "Photo upload", description: "Image uploads connect to storage in production." })}>
                Upload photo
              </Button>
              <Button type="button" variant="ghost" size="sm">
                Remove
              </Button>
            </div>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Full name" htmlFor="p-name">
              <Input id="p-name" value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" />
            </Field>
            <Field label="Email" htmlFor="p-email">
              <Input id="p-email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" />
            </Field>
            <Field label="Phone" htmlFor="p-phone">
              <Input id="p-phone" type="tel" value={phone} onChange={(e) => setPhone(e.target.value)} autoComplete="tel" />
            </Field>
            <Field label="Target exam" htmlFor="p-exam">
              <Select id="p-exam" value={exam} onChange={(e) => setExam(e.target.value)}>
                {["JEE Main 2027", "NEET UG 2027", "CAT 2027", "GATE CS 2027", "UPSC CSE Prelims 2027", "Campus Placement 2027"].map((x) => (
                  <option key={x}>{x}</option>
                ))}
              </Select>
            </Field>
          </div>
          <Field label="About you" htmlFor="p-bio" hint="Helps the AI tutor tailor examples. Max 200 characters.">
            <Textarea id="p-bio" value={bio} maxLength={200} onChange={(e) => setBio(e.target.value)} className="min-h-20" />
          </Field>
          <div className="flex justify-end gap-2 border-t border-border pt-4">
            <Button type="submit" loading={busy} disabled={!dirty && !busy}>
              Save changes
            </Button>
          </div>
        </form>
      </Card>
      <div className="space-y-4">
        <Card>
          <p className="text-sm font-semibold">Plan</p>
          <div className="mt-3 flex items-center justify-between">
            <div>
              <p className="text-lg font-semibold">PrepForge {user?.plan}</p>
              <p className="text-xs text-muted">Renews 12 Jan 2027 · ₹499/month billed yearly</p>
            </div>
            <Badge tone="accent">Active</Badge>
          </div>
          <Button variant="secondary" className="mt-4 w-full" onClick={() => toast({ tone: "info", title: "Billing portal", description: "Opens the payment provider's portal in production." })}>
            Manage subscription
          </Button>
        </Card>
        <Card>
          <p className="text-sm font-semibold">Account source</p>
          <p className="mt-1 text-xs text-muted">
            {user?.source === "demo" ? "Demo account — changes are saved only in this browser." : "Connected to the PrepForge backend."}
          </p>
        </Card>
      </div>
    </div>
  );
}

function Preferences() {
  const store = useStudentStore();
  const { theme, setTheme } = useTheme();
  const toast = useToast();
  const p = store.prefs;
  const themes: { value: ThemePreference; label: string; icon: typeof Sun }[] = [
    { value: "light", label: "Light", icon: Sun },
    { value: "dark", label: "Dark", icon: Moon },
    { value: "system", label: "System", icon: Monitor },
  ];
  return (
    <div className="grid gap-4 xl:grid-cols-2">
      <Card>
        <SectionTitle title="Appearance" description="Choose how PrepForge looks on this device." />
        <div className="grid grid-cols-3 gap-3" role="radiogroup" aria-label="Theme">
          {themes.map((t) => (
            <button
              key={t.value}
              type="button"
              role="radio"
              aria-checked={theme === t.value}
              onClick={() => setTheme(t.value)}
              className={cn("relative rounded-xl border p-3 text-left transition-colors", theme === t.value ? "border-primary ring-2 ring-primary/20" : "border-border hover:border-border-strong")}
            >
              <div className={cn("mb-3 h-14 rounded-lg border border-border", t.value === "light" ? "bg-[#f6f7fb]" : t.value === "dark" ? "bg-[#0a0b10]" : "bg-gradient-to-r from-[#f6f7fb] from-50% to-[#0a0b10] to-50%")}>
                <div className={cn("ml-2 mt-2 h-2 w-10 rounded-full", t.value === "dark" ? "bg-[#5675f7]" : "bg-[#3559f5]")} />
              </div>
              <span className="flex items-center gap-1.5 text-sm font-medium">
                <t.icon className="h-4 w-4" /> {t.label}
              </span>
              {theme === t.value && <Check className="absolute right-2.5 top-2.5 h-4 w-4 text-primary" />}
            </button>
          ))}
        </div>
      </Card>
      <Card>
        <SectionTitle title="Study preferences" description="Used by the AI to build your daily plan." />
        <div className="space-y-5">
          <Field label={`Daily study goal: ${Math.floor(p.dailyGoalMin / 60)}h ${p.dailyGoalMin % 60 ? `${p.dailyGoalMin % 60}m` : ""}`} htmlFor="goal">
            <input id="goal" type="range" min={60} max={600} step={30} value={p.dailyGoalMin} onChange={(e) => store.setPrefs({ dailyGoalMin: Number(e.target.value) })} className="w-full accent-[var(--primary)]" />
          </Field>
          <div>
            <p className="mb-2 text-sm font-medium">Study days</p>
            <div className="flex flex-wrap gap-1.5">
              {DAYS.map((d) => {
                const on = p.studyDays.includes(d);
                return (
                  <button
                    key={d}
                    type="button"
                    aria-pressed={on}
                    onClick={() => store.setPrefs({ studyDays: on ? p.studyDays.filter((x) => x !== d) : [...p.studyDays, d] })}
                    className={cn("h-9 w-12 rounded-lg border text-sm font-medium", on ? "border-primary bg-primary text-white" : "border-border text-muted hover:bg-surface-muted")}
                  >
                    {d}
                  </button>
                );
              })}
            </div>
          </div>
          <div className="grid gap-4 sm:grid-cols-3">
            <Field label="Daily reminder" htmlFor="reminder">
              <Input id="reminder" type="time" value={p.reminderTime} onChange={(e) => store.setPrefs({ reminderTime: e.target.value })} />
            </Field>
            <Field label="Practice difficulty" htmlFor="diff">
              <Select id="diff" value={p.difficulty} onChange={(e) => store.setPrefs({ difficulty: e.target.value as typeof p.difficulty })}>
                {["Adaptive", "Easy", "Medium", "Hard"].map((d) => (
                  <option key={d}>{d}</option>
                ))}
              </Select>
            </Field>
            <Field label="Explanation language" htmlFor="lang">
              <Select id="lang" value={p.language} onChange={(e) => store.setPrefs({ language: e.target.value as typeof p.language })}>
                <option>English</option>
                <option>Hindi + English</option>
              </Select>
            </Field>
          </div>
          <p className="text-xs text-muted">Changes save automatically.</p>
          <Button variant="ghost" size="sm" onClick={() => { store.reset(); toast({ title: "Demo data reset", description: "Tasks, bookmarks and preferences restored to defaults." }); }}>
            Reset demo data
          </Button>
        </div>
      </Card>
    </div>
  );
}

function NotificationPrefs() {
  const store = useStudentStore();
  const n = store.prefs.notify;
  const set = (k: keyof typeof n) => (v: boolean) => store.setPrefs({ notify: { ...n, [k]: v } });
  return (
    <div className="grid gap-4 xl:grid-cols-2">
      <Card>
        <SectionTitle title="Channels" />
        <div className="space-y-5">
          <Switch label="Email" description="Results, weekly report and account notices" checked={n.email} onChange={set("email")} />
          <Switch label="Push notifications" description="Reminders on this device and the mobile app" checked={n.push} onChange={set("push")} />
        </div>
      </Card>
      <Card>
        <SectionTitle title="What to notify me about" />
        <div className="space-y-5">
          <Switch label="Mock test reminders" description="30 minutes before a scheduled test" checked={n.mockReminders} onChange={set("mockReminders")} />
          <Switch label="Revision due" description="When flashcards are due today" checked={n.revisionDue} onChange={set("revisionDue")} />
          <Switch label="Streak protection" description="An evening nudge if you haven't studied yet" checked={n.streak} onChange={set("streak")} />
          <Switch label="Weekly progress report" description="Every Sunday at 8 PM" checked={n.weeklyReport} onChange={set("weeklyReport")} />
          <Switch label="Product news" description="New features and exam updates (max 2/month)" checked={n.productNews} onChange={set("productNews")} />
        </div>
      </Card>
    </div>
  );
}

function Security() {
  const store = useStudentStore();
  const { signOut } = useSession();
  const router = useRouter();
  const toast = useToast();
  const [pwOpen, setPwOpen] = useState(false);
  const [pw, setPw] = useState({ current: "", next: "", confirm: "" });
  const [err, setErr] = useState<string | null>(null);
  const [revoke, setRevoke] = useState<string | null>(null);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [sessions, setSessions] = useState([
    { id: "s1", device: "Chrome on Windows", place: "Pune, IN", time: "Active now", current: true, icon: Laptop },
    { id: "s2", device: "PrepForge app · Android", place: "Pune, IN", time: "2 hours ago", current: false, icon: Smartphone },
    { id: "s3", device: "Safari on iPad", place: "Mumbai, IN", time: "6 days ago", current: false, icon: Monitor },
  ]);

  function changePassword() {
    if (pw.next.length < 8 || !/\d/.test(pw.next) || !/[A-Za-z]/.test(pw.next)) return setErr("New password needs 8+ characters with letters and numbers.");
    if (pw.next !== pw.confirm) return setErr("The new passwords don't match.");
    if (!pw.current) return setErr("Enter your current password.");
    setErr(null);
    setPwOpen(false);
    setPw({ current: "", next: "", confirm: "" });
    toast({ title: "Password updated", description: "Other devices will need to sign in again." });
  }

  return (
    <div className="grid gap-4 xl:grid-cols-2">
      <Card>
        <SectionTitle title="Sign-in" />
        <div className="flex items-center justify-between gap-4 border-b border-border pb-5">
          <div>
            <p className="text-sm font-medium">Password</p>
            <p className="text-xs text-muted">Last changed 3 months ago</p>
          </div>
          <Button variant="secondary" size="sm" onClick={() => setPwOpen(true)}>
            <KeyRound className="h-3.5 w-3.5" /> Change
          </Button>
        </div>
        <div className="pt-5">
          <Switch
            label="Two-factor authentication"
            description="Require a code from an authenticator app when signing in on a new device."
            checked={store.prefs.twoFactor}
            onChange={(v) => {
              store.setPrefs({ twoFactor: v });
              toast({ title: v ? "Two-factor enabled" : "Two-factor disabled", tone: v ? "success" : "warning" });
            }}
          />
        </div>
      </Card>
      <Card>
        <SectionTitle title="Active sessions" description="Sign out of devices you don't recognise." />
        <ul className="divide-y divide-border">
          {sessions.map((s) => (
            <li key={s.id} className="flex items-center gap-3 py-3">
              <span className="grid h-9 w-9 place-items-center rounded-lg bg-surface-muted text-muted">
                <s.icon className="h-4 w-4" />
              </span>
              <div className="min-w-0 flex-1">
                <p className="text-sm font-medium">{s.device}</p>
                <p className="text-xs text-muted">
                  {s.place} · {s.time}
                </p>
              </div>
              {s.current ? (
                <Badge tone="success">This device</Badge>
              ) : (
                <Button size="sm" variant="ghost" onClick={() => setRevoke(s.id)}>
                  Sign out
                </Button>
              )}
            </li>
          ))}
        </ul>
      </Card>
      <Card className="border-danger/30 xl:col-span-2">
        <SectionTitle title="Danger zone" />
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <p className="text-sm text-muted">Sign out everywhere, or permanently delete your account and all practice history.</p>
          <div className="flex gap-2">
            <Button
              variant="secondary"
              onClick={async () => {
                await signOut();
                router.push("/login");
              }}
            >
              <LogOut className="h-4 w-4" /> Sign out
            </Button>
            <Button variant="danger" onClick={() => setDeleteOpen(true)}>
              Delete account
            </Button>
          </div>
        </div>
      </Card>

      <Dialog
        open={pwOpen}
        onClose={() => setPwOpen(false)}
        title="Change password"
        size="sm"
        footer={
          <>
            <Button variant="secondary" onClick={() => setPwOpen(false)}>
              Cancel
            </Button>
            <Button onClick={changePassword}>Update password</Button>
          </>
        }
      >
        <div className="space-y-4">
          <Field label="Current password" htmlFor="pw-cur">
            <Input id="pw-cur" type="password" autoComplete="current-password" value={pw.current} onChange={(e) => setPw({ ...pw, current: e.target.value })} />
          </Field>
          <Field label="New password" htmlFor="pw-new">
            <Input id="pw-new" type="password" autoComplete="new-password" value={pw.next} onChange={(e) => setPw({ ...pw, next: e.target.value })} />
          </Field>
          <Field label="Confirm new password" htmlFor="pw-conf">
            <Input id="pw-conf" type="password" autoComplete="new-password" value={pw.confirm} onChange={(e) => setPw({ ...pw, confirm: e.target.value })} />
          </Field>
          {err && <p className="text-sm text-danger">{err}</p>}
        </div>
      </Dialog>
      <ConfirmDialog
        open={!!revoke}
        onClose={() => setRevoke(null)}
        title="Sign out this device?"
        description={sessions.find((s) => s.id === revoke)?.device}
        confirmLabel="Sign out device"
        onConfirm={() => {
          setSessions((all) => all.filter((s) => s.id !== revoke));
          toast({ title: "Device signed out" });
        }}
      />
      <ConfirmDialog
        open={deleteOpen}
        onClose={() => setDeleteOpen(false)}
        tone="danger"
        title="Delete your account?"
        description="This permanently removes your plan, mock history, bookmarks and notes. This cannot be undone."
        confirmLabel="Delete permanently"
        onConfirm={() => toast({ tone: "info", title: "Demo account", description: "Deletion is disabled for the demo. In production this queues a 14-day deletion." })}
      >
        <p className="flex items-center gap-2 rounded-lg bg-danger-soft p-3 text-sm text-danger">
          <ShieldCheck className="h-4 w-4" /> You&apos;ll receive a confirmation email first.
        </p>
      </ConfirmDialog>
    </div>
  );
}
