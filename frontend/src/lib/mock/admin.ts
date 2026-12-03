// Mock data for the admin workspace. Deterministic (no Math.random) so static builds and hydration match.
import type { AdminRole, Permission } from "@/lib/session";

const FIRST = ["Aarav", "Diya", "Vihaan", "Ananya", "Kabir", "Isha", "Arjun", "Meera", "Reyansh", "Saanvi", "Rohan", "Kavya", "Aditya", "Nisha", "Pranav", "Tanvi", "Siddharth", "Riya", "Harsh", "Pooja", "Yash", "Sneha", "Karthik", "Fatima", "Dev", "Aisha", "Nikhil", "Zoya", "Varun", "Lakshmi"];
const LAST = ["Sharma", "Patel", "Iyer", "Reddy", "Khan", "Gupta", "Nair", "Singh", "Das", "Joshi", "Mehta", "Kulkarni", "Banerjee", "Menon", "Chopra", "Verma", "Pillai", "Rao", "Saxena", "Bhat"];
const CITIES = ["Pune", "Kota", "Hyderabad", "Delhi", "Bengaluru", "Chennai", "Jaipur", "Lucknow", "Kolkata", "Indore", "Patna", "Kochi"];
const EXAMS = ["JEE Main", "NEET UG", "CAT", "GATE CS", "UPSC CSE", "Placement"];

export type UserStatus = "Active" | "Invited" | "Suspended" | "Inactive";
export type Plan = "Free" | "Pro Monthly" | "Pro Annual" | "Institution";
export type SubStatus = "Active" | "Trialing" | "Past due" | "Cancelled" | "None";

export type AdminUser = {
  id: string;
  name: string;
  email: string;
  role: "Student" | "Educator" | "Admin";
  status: UserStatus;
  plan: Plan;
  subscription: SubStatus;
  exam: string;
  city: string;
  joined: string;
  lastActive: string;
  testsTaken: number;
  avgScore: number;
  phone: string;
};

function day(offset: number) {
  const d = new Date(Date.UTC(2026, 11, 4));
  d.setUTCDate(d.getUTCDate() + offset);
  return d.toISOString().slice(0, 10);
}

export const ADMIN_USERS: AdminUser[] = Array.from({ length: 96 }, (_, i) => {
  const first = FIRST[(i * 7) % FIRST.length];
  const last = LAST[(i * 11) % LAST.length];
  const plan: Plan = (["Free", "Pro Monthly", "Free", "Pro Annual", "Free", "Institution", "Pro Monthly", "Free"] as Plan[])[i % 8];
  const status: UserStatus = i % 23 === 5 ? "Suspended" : i % 17 === 3 ? "Invited" : i % 13 === 7 ? "Inactive" : "Active";
  const subscription: SubStatus = plan === "Free" ? "None" : i % 19 === 4 ? "Past due" : i % 11 === 6 ? "Cancelled" : i % 9 === 1 ? "Trialing" : "Active";
  return {
    id: `USR-${String(20481 + i * 13)}`,
    name: `${first} ${last}`,
    email: `${first.toLowerCase()}.${last.toLowerCase()}${i % 4 === 0 ? "" : i}@${["gmail.com", "outlook.com", "yahoo.in", "iitk.ac.in"][i % 4]}`,
    role: i % 31 === 0 ? "Admin" : i % 9 === 0 ? "Educator" : "Student",
    status,
    plan,
    subscription,
    exam: EXAMS[i % EXAMS.length],
    city: CITIES[(i * 5) % CITIES.length],
    joined: day(-((i * 4) % 340) - 1),
    lastActive: day(-((i * 3) % 21)),
    testsTaken: (i * 7) % 48,
    avgScore: 42 + ((i * 13) % 49),
    phone: `+91 9${String(800000000 + i * 1234567).slice(0, 9)}`,
  };
});

export const KPI = {
  totalUsers: 58214,
  activeUsers: 21480,
  paidUsers: 9126,
  mrr: 4820000,
  mockTests: 184230,
  questionAttempts: 6120450,
  completionRate: 72.4,
};

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

export const GROWTH_SERIES = MONTHS.map((m, i) => ({
  month: `${m} 26`,
  signups: 2400 + i * 310 + ((i * 577) % 900),
  active: 9800 + i * 1050 + ((i * 331) % 1200),
  paid: 4100 + i * 430 + ((i * 97) % 300),
}));

export const REVENUE_SERIES = MONTHS.map((m, i) => ({
  month: `${m} 26`,
  subscriptions: 2.1 + i * 0.21 + ((i * 7) % 5) * 0.04,
  institutions: 0.55 + i * 0.05 + ((i * 3) % 4) * 0.03,
  refunds: -(0.04 + ((i * 5) % 4) * 0.012),
}));

export const DAILY_ACTIVITY = Array.from({ length: 30 }, (_, i) => ({
  date: day(i - 29),
  tests: 4800 + ((i * 733) % 2100) + (i % 7 === 6 ? 1800 : 0),
  attempts: 168000 + ((i * 9133) % 54000),
}));

export type PaymentStatus = "Succeeded" | "Pending" | "Failed" | "Refunded" | "Partially refunded";
export type Payment = { id: string; invoice: string; user: string; email: string; plan: Plan; amount: number; status: PaymentStatus; method: string; date: string; coupon?: string };

const METHODS = ["UPI · GPay", "Card · Visa ••4242", "UPI · PhonePe", "Net banking · HDFC", "Card · Mastercard ••1881", "UPI · Paytm"];
const PRICES: Record<Plan, number> = { Free: 0, "Pro Monthly": 799, "Pro Annual": 5999, Institution: 149000 };

export const PAYMENTS: Payment[] = ADMIN_USERS.filter((u) => u.plan !== "Free")
  .concat(ADMIN_USERS.filter((u) => u.plan !== "Free").slice(0, 18))
  .map((u, i) => {
    const status: PaymentStatus = i % 17 === 3 ? "Refunded" : i % 13 === 5 ? "Failed" : i % 11 === 8 ? "Pending" : i % 29 === 9 ? "Partially refunded" : "Succeeded";
    const coupon = i % 6 === 2 ? "JEE2027" : i % 10 === 4 ? "DIWALI40" : undefined;
    const base = PRICES[u.plan];
    return {
      id: `pay_${(918273 + i * 4211).toString(36)}`,
      invoice: `INV-2026-${String(4120 + i)}`,
      user: u.name,
      email: u.email,
      plan: u.plan,
      amount: coupon === "DIWALI40" ? Math.round(base * 0.6) : coupon ? Math.round(base * 0.8) : base,
      status,
      method: METHODS[i % METHODS.length],
      date: day(-((i * 2) % 45)),
      coupon,
    };
  })
  .sort((a, b) => (a.date < b.date ? 1 : -1));

export type Coupon = { id: string; code: string; description: string; type: "Percent" | "Flat"; value: number; redemptions: number; limit: number | null; expires: string; active: boolean; plans: Plan[] };

export const COUPONS: Coupon[] = [
  { id: "c1", code: "JEE2027", description: "JEE 2027 batch launch offer", type: "Percent", value: 20, redemptions: 1842, limit: 5000, expires: "2027-01-15", active: true, plans: ["Pro Monthly", "Pro Annual"] },
  { id: "c2", code: "DIWALI40", description: "Festive sale", type: "Percent", value: 40, redemptions: 3120, limit: 3120, expires: "2026-11-05", active: false, plans: ["Pro Annual"] },
  { id: "c3", code: "NEETSTART", description: "NEET first-month offer", type: "Flat", value: 300, redemptions: 611, limit: 2000, expires: "2027-03-31", active: true, plans: ["Pro Monthly"] },
  { id: "c4", code: "CAMPUS25", description: "Campus ambassador referral", type: "Percent", value: 25, redemptions: 289, limit: null, expires: "2027-06-30", active: true, plans: ["Pro Monthly", "Pro Annual"] },
  { id: "c5", code: "KOTA-INST", description: "Partner institute onboarding", type: "Flat", value: 25000, redemptions: 7, limit: 20, expires: "2027-02-28", active: true, plans: ["Institution"] },
];

export type TicketStatus = "Open" | "Pending" | "Resolved" | "Closed";
export type Priority = "Urgent" | "High" | "Normal" | "Low";
export type Ticket = {
  id: string;
  subject: string;
  requester: string;
  email: string;
  category: "Billing" | "Technical" | "Content error" | "Account" | "Feature request";
  priority: Priority;
  status: TicketStatus;
  assignee: string | null;
  updated: string;
  created: string;
  messages: { from: "user" | "agent" | "note"; author: string; body: string; time: string }[];
};

export const AGENTS = ["Neha Kapoor", "Rahul Bose", "Farhan Ali", "Divya Menon"];

export const TICKETS: Ticket[] = [
  {
    id: "TCK-3051", subject: "Charged twice for Pro Annual", requester: "Kavya Reddy", email: "kavya.reddy@gmail.com", category: "Billing", priority: "Urgent", status: "Open", assignee: "Neha Kapoor", updated: "8 min ago", created: day(0),
    messages: [
      { from: "user", author: "Kavya Reddy", body: "Hi, I upgraded to Pro Annual this morning and my UPI app shows two debits of ₹5,999. Please refund one of them.", time: "09:12" },
      { from: "note", author: "Neha Kapoor", body: "Gateway shows the second debit as a duplicate mandate (pay_7h2k9). Eligible for full refund.", time: "09:20" },
    ],
  },
  {
    id: "TCK-3049", subject: "Wrong answer key in Mock 07, Q42 (Chemistry)", requester: "Arjun Nair", email: "arjun.nair@outlook.com", category: "Content error", priority: "High", status: "Pending", assignee: "Farhan Ali", updated: "1 h ago", created: day(-1),
    messages: [
      { from: "user", author: "Arjun Nair", body: "Q42 asks for the shape of XeF₄ and the key says tetrahedral. It should be square planar.", time: "Yesterday 18:40" },
      { from: "agent", author: "Farhan Ali", body: "Thanks Arjun — you're right. I've sent it to the content team and we'll re-score the mock once it's fixed.", time: "Yesterday 19:05" },
    ],
  },
  {
    id: "TCK-3047", subject: "Mock test froze at question 61", requester: "Ishaan Gupta", email: "ishaan.g@yahoo.in", category: "Technical", priority: "High", status: "Open", assignee: null, updated: "2 h ago", created: day(-1),
    messages: [{ from: "user", author: "Ishaan Gupta", body: "The timer kept running but the palette stopped responding on Q61. I'm on Chrome on Android. Did my answers save?", time: "Yesterday 21:10" }],
  },
  {
    id: "TCK-3044", subject: "Can't change my target exam to NEET", requester: "Saanvi Joshi", email: "saanvi.joshi@gmail.com", category: "Account", priority: "Normal", status: "Pending", assignee: "Rahul Bose", updated: "5 h ago", created: day(-2),
    messages: [{ from: "user", author: "Saanvi Joshi", body: "Settings shows JEE Main and the dropdown is greyed out.", time: "2 days ago" }],
  },
  {
    id: "TCK-3040", subject: "Request: Hindi medium questions for UPSC", requester: "Harsh Verma", email: "harsh.verma@gmail.com", category: "Feature request", priority: "Low", status: "Open", assignee: null, updated: "1 day ago", created: day(-3),
    messages: [{ from: "user", author: "Harsh Verma", body: "Would love bilingual (Hindi/English) questions for Prelims practice.", time: "3 days ago" }],
  },
  {
    id: "TCK-3036", subject: "Invoice needs GST number", requester: "Lakshmi Pillai", email: "accounts@vidyapeeth.edu.in", category: "Billing", priority: "Normal", status: "Resolved", assignee: "Neha Kapoor", updated: "2 days ago", created: day(-5),
    messages: [
      { from: "user", author: "Lakshmi Pillai", body: "Please reissue invoice INV-2026-4133 with our GSTIN 27AAACV1234F1Z5.", time: "5 days ago" },
      { from: "agent", author: "Neha Kapoor", body: "Done — the corrected invoice is attached and also emailed to accounts@.", time: "2 days ago" },
    ],
  },
  {
    id: "TCK-3031", subject: "AI tutor explanation was incomplete", requester: "Rohan Das", email: "rohan.das@iitk.ac.in", category: "Content error", priority: "Normal", status: "Closed", assignee: "Divya Menon", updated: "6 days ago", created: day(-8),
    messages: [{ from: "user", author: "Rohan Das", body: "The explanation for a Leibniz rule question stopped midway.", time: "8 days ago" }],
  },
];

export type Announcement = { id: string; title: string; body: string; audience: string; channels: ("In-app" | "Email" | "Push")[]; status: "Sent" | "Scheduled" | "Draft"; date: string; reach: number; openRate?: number };

export const ANNOUNCEMENTS: Announcement[] = [
  { id: "an1", title: "JEE Main Full Mock 08 goes live on Sunday", body: "All-India mock at 9:00 AM IST with live percentile.", audience: "JEE Main · All plans", channels: ["In-app", "Email", "Push"], status: "Scheduled", date: day(2), reach: 18420 },
  { id: "an2", title: "New: AI-generated revision plans", body: "Your revision planner now adapts to your forgetting curve.", audience: "All students", channels: ["In-app", "Email"], status: "Sent", date: day(-4), reach: 52140, openRate: 46.2 },
  { id: "an3", title: "Scheduled maintenance on 14 Dec, 2–3 AM IST", body: "Mock tests will be unavailable for up to one hour.", audience: "Everyone", channels: ["In-app", "Email"], status: "Draft", date: day(10), reach: 58214 },
  { id: "an4", title: "NEET biology NCERT-line drills added", body: "1,200 new questions mapped line-by-line to NCERT.", audience: "NEET UG · Pro", channels: ["In-app", "Push"], status: "Sent", date: day(-11), reach: 7320, openRate: 58.9 },
];

export type ContentItem = { id: string; title: string; type: "Video lesson" | "Notes PDF" | "Formula sheet" | "Question set" | "Article"; exam: string; subject: string; author: string; status: "Draft" | "In review" | "Published" | "Archived"; updated: string; views: number; flagged?: string };

export const CONTENT: ContentItem[] = [
  { id: "ct1", title: "Rotational Motion — Rolling without slipping", type: "Video lesson", exam: "JEE Main", subject: "Physics", author: "Dr. Kavita Rao", status: "Published", updated: day(-6), views: 18240 },
  { id: "ct2", title: "Organic Reaction Mechanisms Cheat Sheet", type: "Formula sheet", exam: "NEET UG", subject: "Chemistry", author: "Sneha Kulkarni", status: "In review", updated: day(-1), views: 0 },
  { id: "ct3", title: "Definite Integration: 40 PYQ-pattern problems", type: "Question set", exam: "JEE Main", subject: "Mathematics", author: "PrepForge AI", status: "In review", updated: day(0), views: 0, flagged: "AI-generated — needs answer-key verification" },
  { id: "ct4", title: "Indian Polity: Fundamental Rights notes", type: "Notes PDF", exam: "UPSC CSE", subject: "Polity", author: "Imran Qureshi", status: "Published", updated: day(-14), views: 6120 },
  { id: "ct5", title: "DILR: Arrangement sets walkthrough", type: "Video lesson", exam: "CAT", subject: "DILR", author: "Rohan Mehta", status: "Draft", updated: day(-2), views: 0 },
  { id: "ct6", title: "Human Physiology: Excretion summary", type: "Notes PDF", exam: "NEET UG", subject: "Biology", author: "Dr. Kavita Rao", status: "Published", updated: day(-20), views: 9410 },
  { id: "ct7", title: "Operating Systems: Deadlocks in 15 minutes", type: "Article", exam: "GATE CS", subject: "Operating Systems", author: "Rohan Mehta", status: "Archived", updated: day(-90), views: 3380 },
  { id: "ct8", title: "Electrostatics question set — capacitors", type: "Question set", exam: "JEE Main", subject: "Physics", author: "PrepForge AI", status: "In review", updated: day(-1), views: 0, flagged: "2 reports: ambiguous option C" },
  { id: "ct9", title: "Percentages and successive change", type: "Article", exam: "Placement", subject: "Quantitative Aptitude", author: "Sneha Kulkarni", status: "Published", updated: day(-9), views: 4210 },
];

export type MockTestAdmin = { id: string; name: string; exam: string; sections: string[]; questions: number; durationMin: number; marks: number; negative: string; status: "Draft" | "Scheduled" | "Live" | "Closed"; window: string; attempts: number; avgScore: number };

export const ADMIN_MOCK_TESTS: MockTestAdmin[] = [
  { id: "mt1", name: "JEE Main Full Mock 08", exam: "JEE Main", sections: ["Physics", "Chemistry", "Mathematics"], questions: 75, durationMin: 180, marks: 300, negative: "−1 (MCQ)", status: "Scheduled", window: "6 Dec, 09:00 – 23:59", attempts: 0, avgScore: 0 },
  { id: "mt2", name: "JEE Main Full Mock 07", exam: "JEE Main", sections: ["Physics", "Chemistry", "Mathematics"], questions: 75, durationMin: 180, marks: 300, negative: "−1 (MCQ)", status: "Closed", window: "22 Nov – 29 Nov", attempts: 9870, avgScore: 144 },
  { id: "mt3", name: "NEET UG Grand Test 04", exam: "NEET UG", sections: ["Physics", "Chemistry", "Botany", "Zoology"], questions: 180, durationMin: 200, marks: 720, negative: "−1", status: "Live", window: "1 Dec – 7 Dec", attempts: 4312, avgScore: 438 },
  { id: "mt4", name: "CAT Sectional: DILR 06", exam: "CAT", sections: ["DILR"], questions: 22, durationMin: 40, marks: 66, negative: "−1 (MCQ only)", status: "Live", window: "Always open", attempts: 2210, avgScore: 21 },
  { id: "mt5", name: "GATE CS Mock 03", exam: "GATE CS", sections: ["General Aptitude", "Core CS"], questions: 65, durationMin: 180, marks: 100, negative: "−1/3, −2/3", status: "Draft", window: "Not scheduled", attempts: 0, avgScore: 0 },
  { id: "mt6", name: "UPSC Prelims GS Paper I — Test 05", exam: "UPSC CSE", sections: ["General Studies"], questions: 100, durationMin: 120, marks: 200, negative: "−0.66", status: "Live", window: "28 Nov – 12 Dec", attempts: 1640, avgScore: 92 },
];

export const AUDIT_ACTIONS = ["user.suspended", "user.role_changed", "question.published", "question.updated", "refund.issued", "coupon.created", "settings.updated", "ai.limit_changed", "announcement.sent", "test.scheduled", "login.success", "export.generated"] as const;

export type AuditLog = { id: string; actor: string; actorRole: string; action: (typeof AUDIT_ACTIONS)[number]; target: string; ip: string; timestamp: string; severity: "info" | "warning" | "critical" };

const ACTORS: [string, string][] = [["Meera Iyer", "Super admin"], ["Sneha Kulkarni", "Content manager"], ["Neha Kapoor", "Support agent"], ["Vikram Shah", "Finance manager"], ["System", "Automation"]];
const TARGETS: Record<(typeof AUDIT_ACTIONS)[number], string[]> = {
  "user.suspended": ["USR-20520 (Ishaan Gupta)", "USR-20793 (Dev Menon)"],
  "user.role_changed": ["USR-20481 → Educator", "USR-20884 → Admin"],
  "question.published": ["Q-01082", "Q-01124", "Q-01201"],
  "question.updated": ["Q-01159 (answer key)", "Q-01061 (explanation)"],
  "refund.issued": ["INV-2026-4127 · ₹5,999", "INV-2026-4161 · ₹799"],
  "coupon.created": ["JEE2027", "CAMPUS25"],
  "settings.updated": ["Email template: Welcome", "Platform rule: max devices = 2"],
  "ai.limit_changed": ["Free plan: 20 → 25 AI messages/day", "Pro plan model: tutor-large"],
  "announcement.sent": ["New: AI-generated revision plans"],
  "test.scheduled": ["JEE Main Full Mock 08"],
  "login.success": ["Admin console", "Admin console (new device)"],
  "export.generated": ["Revenue report Nov 2026 (CSV)", "Users export (filtered, 1,204 rows)"],
};

export const AUDIT_LOGS: AuditLog[] = Array.from({ length: 64 }, (_, i) => {
  const action = AUDIT_ACTIONS[(i * 5) % AUDIT_ACTIONS.length];
  const [actor, actorRole] = action === "test.scheduled" || action === "export.generated" ? ACTORS[(i % 2) * 4] : ACTORS[i % 4];
  const targets = TARGETS[action];
  const ts = new Date(Date.UTC(2026, 11, 4, 9, 30) - i * 1000 * 60 * (37 + (i % 5) * 11));
  return {
    id: `log_${String(880120 - i * 17)}`,
    actor,
    actorRole,
    action,
    target: targets[i % targets.length],
    ip: `103.${(i * 7) % 255}.${(i * 13) % 255}.${(i * 29) % 255}`,
    timestamp: ts.toISOString(),
    severity: action === "user.suspended" || action === "refund.issued" ? "warning" : action === "user.role_changed" || action === "ai.limit_changed" ? "critical" : "info",
  };
});

export const PERMISSION_GROUPS: { group: string; items: { key: Permission; label: string; description: string }[] }[] = [
  { group: "People", items: [{ key: "users.manage", label: "Manage users", description: "Invite, suspend, change plans and roles" }, { key: "roles.manage", label: "Manage roles", description: "Edit this permissions matrix" }] },
  { group: "Content", items: [{ key: "content.edit", label: "Create & edit content", description: "Questions, lessons, resources" }, { key: "content.publish", label: "Publish content", description: "Move items from review to published" }, { key: "tests.manage", label: "Manage mock tests", description: "Create, schedule and close tests" }, { key: "ai.configure", label: "Configure AI", description: "Models, prompts, usage limits" }] },
  { group: "Revenue", items: [{ key: "billing.view", label: "View billing", description: "Payments, invoices, subscriptions" }, { key: "billing.refund", label: "Issue refunds", description: "Full and partial refunds, coupons" }] },
  { group: "Operations", items: [{ key: "support.handle", label: "Handle support", description: "Reply to and resolve tickets" }, { key: "announcements.send", label: "Send announcements", description: "In-app, email and push" }, { key: "reports.view", label: "View reports", description: "Analytics dashboards and exports" }, { key: "audit.view", label: "View audit logs", description: "Security and activity history" }, { key: "settings.manage", label: "Platform settings", description: "Branding, integrations, rules" }] },
];

export const ROLE_MEMBERS: Record<AdminRole, number> = { super_admin: 2, content_manager: 6, support_agent: 9, finance_manager: 2 };

export const RECENT_ACTIVITY = [
  { id: "s1", text: "AI generator produced 40 Definite Integration questions", meta: "Awaiting review · Content", time: "6 min ago", tone: "primary" },
  { id: "s2", text: "Refund issued for INV-2026-4127 (₹5,999)", meta: "Neha Kapoor · Billing", time: "22 min ago", tone: "warning" },
  { id: "s3", text: "NEET UG Grand Test 04 crossed 4,000 attempts", meta: "Mock tests", time: "1 h ago", tone: "success" },
  { id: "s4", text: "Coupon JEE2027 reached 1,800 redemptions", meta: "Growth", time: "2 h ago", tone: "success" },
  { id: "s5", text: "Elevated AI latency (p95 4.2s) — auto-scaled", meta: "System", time: "3 h ago", tone: "danger" },
] as const;
