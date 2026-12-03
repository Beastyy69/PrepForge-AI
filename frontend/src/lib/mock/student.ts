// Mock data for the student workspace (demo student: Aarav, preparing for JEE Main 2027).
// Dates are fixed around TODAY so the demo looks the same on every build.

export const TODAY_ISO = "2026-12-04";
export const TODAY = new Date(`${TODAY_ISO}T09:00:00`);

export function isoDay(offset: number) {
  const d = new Date(`${TODAY_ISO}T00:00:00`);
  d.setDate(d.getDate() + offset);
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

export function fmtDay(iso: string, opts: Intl.DateTimeFormatOptions = { weekday: "short", day: "numeric", month: "short" }) {
  return new Date(`${iso}T00:00:00`).toLocaleDateString("en-IN", opts);
}

export const STUDENT_PROFILE = {
  targetExam: "JEE Main 2027",
  examDate: "2027-01-22",
  dailyGoalMin: 240,
  todayMin: 158,
  streak: 23,
  longestStreak: 31,
  questionsToday: 46,
  questionsGoal: 60,
  predictedPercentile: 96.4,
  institute: "Self-study · Pune",
};

export type TaskKind = "Learn" | "Practice" | "Revise" | "Mock test";
export type StudyTask = {
  id: string;
  title: string;
  subject: "Physics" | "Chemistry" | "Mathematics";
  chapter: string;
  kind: TaskKind;
  date: string;
  start: string;
  durationMin: number;
  done: boolean;
  priority: "High" | "Medium" | "Low";
  ai: boolean;
};

export const STUDY_TASKS: StudyTask[] = [
  { id: "t1", title: "Rotational Motion: rolling without slipping", subject: "Physics", chapter: "Rotational Motion", kind: "Learn", date: isoDay(0), start: "07:00", durationMin: 60, done: true, priority: "High", ai: true },
  { id: "t2", title: "30 mixed MCQs: Chemical Equilibrium", subject: "Chemistry", chapter: "Chemical Equilibrium", kind: "Practice", date: isoDay(0), start: "09:30", durationMin: 45, done: true, priority: "High", ai: true },
  { id: "t3", title: "Definite Integration — properties drill", subject: "Mathematics", chapter: "Definite Integration", kind: "Practice", date: isoDay(0), start: "16:00", durationMin: 50, done: false, priority: "High", ai: true },
  { id: "t4", title: "Flashcards: VSEPR shapes", subject: "Chemistry", chapter: "Chemical Bonding", kind: "Revise", date: isoDay(0), start: "18:30", durationMin: 20, done: false, priority: "Medium", ai: false },
  { id: "t5", title: "Error log review: Electrostatics mock", subject: "Physics", chapter: "Electrostatics", kind: "Revise", date: isoDay(0), start: "21:00", durationMin: 30, done: false, priority: "Low", ai: true },
  { id: "t6", title: "Probability: Bayes' theorem concepts", subject: "Mathematics", chapter: "Probability", kind: "Learn", date: isoDay(1), start: "07:00", durationMin: 60, done: false, priority: "High", ai: true },
  { id: "t7", title: "Organic: carbocation stability set", subject: "Chemistry", chapter: "General Organic Chemistry", kind: "Practice", date: isoDay(1), start: "10:00", durationMin: 40, done: false, priority: "Medium", ai: true },
  { id: "t8", title: "JEE Main Full Mock 08", subject: "Physics", chapter: "Full syllabus", kind: "Mock test", date: isoDay(2), start: "09:00", durationMin: 180, done: false, priority: "High", ai: false },
  { id: "t9", title: "Mock 08 analysis + error log", subject: "Mathematics", chapter: "Full syllabus", kind: "Revise", date: isoDay(2), start: "15:00", durationMin: 60, done: false, priority: "High", ai: true },
  { id: "t10", title: "Current Electricity: Kirchhoff networks", subject: "Physics", chapter: "Current Electricity", kind: "Practice", date: isoDay(3), start: "07:00", durationMin: 50, done: false, priority: "Medium", ai: true },
  { id: "t11", title: "Thermodynamics: Gibbs energy problems", subject: "Chemistry", chapter: "Thermodynamics", kind: "Practice", date: isoDay(3), start: "17:00", durationMin: 45, done: false, priority: "Medium", ai: true },
  { id: "t12", title: "Vectors & 3D: planes and lines", subject: "Mathematics", chapter: "Vectors and 3D Geometry", kind: "Learn", date: isoDay(4), start: "07:00", durationMin: 60, done: false, priority: "Medium", ai: true },
  { id: "t13", title: "Ray Optics formula sheet revision", subject: "Physics", chapter: "Ray Optics", kind: "Revise", date: isoDay(-1), start: "19:00", durationMin: 25, done: true, priority: "Low", ai: false },
  { id: "t14", title: "Complex numbers: locus problems", subject: "Mathematics", chapter: "Complex Numbers", kind: "Practice", date: isoDay(-1), start: "16:00", durationMin: 45, done: false, priority: "Medium", ai: true },
  { id: "t15", title: "Mole concept: limiting reagent", subject: "Chemistry", chapter: "Mole Concept", kind: "Practice", date: isoDay(-2), start: "10:00", durationMin: 40, done: true, priority: "Medium", ai: true },
  { id: "t16", title: "Laws of Motion: pulley constraints", subject: "Physics", chapter: "Laws of Motion", kind: "Learn", date: isoDay(5), start: "08:00", durationMin: 60, done: false, priority: "Medium", ai: true },
];

export type MockAttempt = {
  id: string;
  name: string;
  date: string;
  score: number;
  total: number;
  percentile: number;
  accuracy: number;
  timeMin: number;
  physics: number;
  chemistry: number;
  maths: number;
};

export const MOCK_HISTORY: MockAttempt[] = [
  { id: "m1", name: "JEE Main Full Mock 01", date: isoDay(-63), score: 148, total: 300, percentile: 88.1, accuracy: 61, timeMin: 176, physics: 44, chemistry: 58, maths: 46 },
  { id: "m2", name: "JEE Main Full Mock 02", date: isoDay(-54), score: 161, total: 300, percentile: 90.4, accuracy: 64, timeMin: 179, physics: 52, chemistry: 61, maths: 48 },
  { id: "m3", name: "JEE Main Full Mock 03", date: isoDay(-45), score: 157, total: 300, percentile: 89.7, accuracy: 62, timeMin: 180, physics: 49, chemistry: 64, maths: 44 },
  { id: "m4", name: "JEE Main Full Mock 04", date: isoDay(-36), score: 172, total: 300, percentile: 92.3, accuracy: 67, timeMin: 172, physics: 56, chemistry: 66, maths: 50 },
  { id: "m5", name: "JEE Main Full Mock 05", date: isoDay(-27), score: 184, total: 300, percentile: 93.8, accuracy: 70, timeMin: 175, physics: 60, chemistry: 70, maths: 54 },
  { id: "m6", name: "JEE Main Full Mock 06", date: isoDay(-18), score: 179, total: 300, percentile: 93.1, accuracy: 68, timeMin: 180, physics: 58, chemistry: 72, maths: 49 },
  { id: "m7", name: "JEE Main Full Mock 07", date: isoDay(-9), score: 196, total: 300, percentile: 95.2, accuracy: 73, timeMin: 170, physics: 66, chemistry: 74, maths: 56 },
  { id: "m8", name: "Electrostatics Chapter Test", date: isoDay(-3), score: 52, total: 80, percentile: 84.0, accuracy: 69, timeMin: 38, physics: 52, chemistry: 0, maths: 0 },
];

export type MockTestCard = {
  id: string;
  name: string;
  exam: string;
  kind: "Full mock" | "Subject test" | "Chapter test" | "PYQ pattern";
  questions: number;
  durationMin: number;
  marks: number;
  difficulty: "Easy" | "Medium" | "Hard" | "Mixed";
  attempts: number;
  status: "Available" | "Scheduled" | "Completed" | "Locked";
  scheduled?: string;
  bestScore?: number;
};

export const MOCK_TESTS: MockTestCard[] = [
  { id: "jee-mini-mock", name: "JEE Main Mini Mock — PCM Sprint", exam: "JEE Main", kind: "Full mock", questions: 30, durationMin: 45, marks: 120, difficulty: "Mixed", attempts: 12480, status: "Available" },
  { id: "jee-full-08", name: "JEE Main Full Mock 08", exam: "JEE Main", kind: "Full mock", questions: 75, durationMin: 180, marks: 300, difficulty: "Mixed", attempts: 8310, status: "Scheduled", scheduled: isoDay(2) },
  { id: "phy-rot", name: "Rotational Motion Chapter Test", exam: "JEE Main", kind: "Chapter test", questions: 20, durationMin: 40, marks: 80, difficulty: "Hard", attempts: 5120, status: "Available" },
  { id: "che-eq", name: "Equilibrium & Thermodynamics", exam: "JEE Main", kind: "Subject test", questions: 25, durationMin: 50, marks: 100, difficulty: "Medium", attempts: 6240, status: "Available" },
  { id: "mat-calc", name: "Calculus PYQ-pattern Set", exam: "JEE Main", kind: "PYQ pattern", questions: 25, durationMin: 60, marks: 100, difficulty: "Hard", attempts: 7450, status: "Available" },
  { id: "jee-full-07", name: "JEE Main Full Mock 07", exam: "JEE Main", kind: "Full mock", questions: 75, durationMin: 180, marks: 300, difficulty: "Mixed", attempts: 9870, status: "Completed", bestScore: 196 },
  { id: "ele-ch", name: "Electrostatics Chapter Test", exam: "JEE Main", kind: "Chapter test", questions: 20, durationMin: 40, marks: 80, difficulty: "Medium", attempts: 4410, status: "Completed", bestScore: 52 },
  { id: "jee-adv-lite", name: "JEE Advanced Readiness Test", exam: "JEE Advanced", kind: "Full mock", questions: 54, durationMin: 180, marks: 180, difficulty: "Hard", attempts: 2210, status: "Locked" },
];

export type Mastery = { chapter: string; subject: "Physics" | "Chemistry" | "Mathematics"; mastery: number; accuracy: number; attempted: number; trend: number; lastPracticed: string; avgTimeSec: number };

export const MASTERY: Mastery[] = [
  { chapter: "Kinematics", subject: "Physics", mastery: 86, accuracy: 84, attempted: 214, trend: 4, lastPracticed: isoDay(-6), avgTimeSec: 72 },
  { chapter: "Laws of Motion", subject: "Physics", mastery: 71, accuracy: 69, attempted: 176, trend: 6, lastPracticed: isoDay(-4), avgTimeSec: 95 },
  { chapter: "Rotational Motion", subject: "Physics", mastery: 48, accuracy: 46, attempted: 132, trend: 9, lastPracticed: isoDay(0), avgTimeSec: 148 },
  { chapter: "Electrostatics", subject: "Physics", mastery: 58, accuracy: 61, attempted: 158, trend: -3, lastPracticed: isoDay(-3), avgTimeSec: 121 },
  { chapter: "Current Electricity", subject: "Physics", mastery: 52, accuracy: 55, attempted: 98, trend: 2, lastPracticed: isoDay(-11), avgTimeSec: 134 },
  { chapter: "Ray Optics", subject: "Physics", mastery: 77, accuracy: 79, attempted: 120, trend: 3, lastPracticed: isoDay(-1), avgTimeSec: 88 },
  { chapter: "Mole Concept", subject: "Chemistry", mastery: 90, accuracy: 89, attempted: 240, trend: 2, lastPracticed: isoDay(-2), avgTimeSec: 58 },
  { chapter: "Chemical Equilibrium", subject: "Chemistry", mastery: 74, accuracy: 72, attempted: 188, trend: 8, lastPracticed: isoDay(0), avgTimeSec: 84 },
  { chapter: "Thermodynamics", subject: "Chemistry", mastery: 56, accuracy: 54, attempted: 104, trend: -2, lastPracticed: isoDay(-9), avgTimeSec: 112 },
  { chapter: "General Organic Chemistry", subject: "Chemistry", mastery: 63, accuracy: 66, attempted: 142, trend: 5, lastPracticed: isoDay(-5), avgTimeSec: 76 },
  { chapter: "Chemical Bonding", subject: "Chemistry", mastery: 81, accuracy: 80, attempted: 166, trend: 1, lastPracticed: isoDay(-2), avgTimeSec: 64 },
  { chapter: "Quadratic Equations", subject: "Mathematics", mastery: 79, accuracy: 77, attempted: 150, trend: 3, lastPracticed: isoDay(-7), avgTimeSec: 96 },
  { chapter: "Sequences and Series", subject: "Mathematics", mastery: 68, accuracy: 70, attempted: 126, trend: 4, lastPracticed: isoDay(-8), avgTimeSec: 102 },
  { chapter: "Definite Integration", subject: "Mathematics", mastery: 42, accuracy: 44, attempted: 110, trend: 6, lastPracticed: isoDay(-1), avgTimeSec: 171 },
  { chapter: "Probability", subject: "Mathematics", mastery: 46, accuracy: 49, attempted: 92, trend: -4, lastPracticed: isoDay(-12), avgTimeSec: 139 },
  { chapter: "Vectors and 3D Geometry", subject: "Mathematics", mastery: 60, accuracy: 62, attempted: 118, trend: 2, lastPracticed: isoDay(-10), avgTimeSec: 126 },
  { chapter: "Complex Numbers", subject: "Mathematics", mastery: 55, accuracy: 57, attempted: 101, trend: 1, lastPracticed: isoDay(-1), avgTimeSec: 118 },
];

export const WEAK_TOPICS = MASTERY.filter((m) => m.mastery < 60).sort((a, b) => a.mastery - b.mastery);

export const WEAK_TOPIC_DETAIL: Record<string, { mistakes: string[]; subtopics: { name: string; accuracy: number }[]; examWeight: string }> = {
  "Definite Integration": {
    examWeight: "2–3 questions per JEE Main paper",
    mistakes: ["Forgetting to change limits after substitution", "Missing King's property on symmetric integrals", "Sign errors with odd/even functions"],
    subtopics: [{ name: "Properties of definite integrals", accuracy: 38 }, { name: "Area under curves", accuracy: 47 }, { name: "Leibniz rule", accuracy: 41 }],
  },
  "Probability": {
    examWeight: "1–2 questions per paper",
    mistakes: ["Treating dependent events as independent", "Confusing P(A|B) with P(B|A)", "Double counting in sample spaces"],
    subtopics: [{ name: "Conditional probability", accuracy: 52 }, { name: "Bayes' theorem", accuracy: 39 }, { name: "Binomial distribution", accuracy: 55 }],
  },
  "Rotational Motion": {
    examWeight: "2 questions per paper",
    mistakes: ["Using the wrong axis for moment of inertia", "Ignoring friction direction in rolling", "Mixing up linear and angular quantities"],
    subtopics: [{ name: "Moment of inertia", accuracy: 51 }, { name: "Torque", accuracy: 47 }, { name: "Rolling motion", accuracy: 40 }],
  },
  "Current Electricity": {
    examWeight: "2 questions per paper",
    mistakes: ["Inconsistent loop direction in KVL", "Wrong sign for EMF when traversing a cell", "Assuming capacitor current is non-zero in steady state"],
    subtopics: [{ name: "Kirchhoff's laws", accuracy: 53 }, { name: "Wheatstone bridge", accuracy: 64 }, { name: "RC circuits", accuracy: 45 }],
  },
  "Complex Numbers": {
    examWeight: "1–2 questions per paper",
    mistakes: ["Principal argument quadrant errors", "Not converting loci to Cartesian form"],
    subtopics: [{ name: "Modulus and argument", accuracy: 66 }, { name: "Cube roots of unity", accuracy: 58 }, { name: "Locus problems", accuracy: 44 }],
  },
  "Thermodynamics": {
    examWeight: "1–2 questions per paper",
    mistakes: ["Sign convention for work (IUPAC)", "Using ΔH instead of ΔU for constant-volume processes"],
    subtopics: [{ name: "Enthalpy", accuracy: 60 }, { name: "Entropy", accuracy: 49 }, { name: "Gibbs free energy", accuracy: 53 }],
  },
  "Electrostatics": {
    examWeight: "2–3 questions per paper",
    mistakes: ["Field vs potential superposition (vector vs scalar)", "Dielectric slab partially filling a capacitor"],
    subtopics: [{ name: "Coulomb's law", accuracy: 72 }, { name: "Gauss's law", accuracy: 58 }, { name: "Capacitors", accuracy: 54 }],
  },
};

export const SCORE_TREND = MOCK_HISTORY.filter((m) => m.total === 300).map((m, i) => ({
  name: `Mock ${String(i + 1).padStart(2, "0")}`,
  date: m.date,
  score: m.score,
  percentile: m.percentile,
  average: [132, 136, 134, 139, 141, 140, 144][i],
  physics: m.physics,
  chemistry: m.chemistry,
  maths: m.maths,
}));

export const ACCURACY_BY_SUBJECT = [
  { subject: "Physics", accuracy: 66, attempted: 898, avgTimeSec: 109 },
  { subject: "Chemistry", accuracy: 74, attempted: 1040, avgTimeSec: 79 },
  { subject: "Mathematics", accuracy: 59, attempted: 797, avgTimeSec: 128 },
];

export const TIME_SPENT = Array.from({ length: 14 }, (_, i) => {
  const day = isoDay(i - 13);
  const seed = (i * 37) % 11;
  return {
    day,
    label: fmtDay(day, { day: "numeric", month: "short" }),
    Physics: 55 + ((seed * 7) % 40),
    Chemistry: 40 + ((seed * 11) % 35),
    Mathematics: 60 + ((seed * 5) % 45),
  };
});

export const DIFFICULTY_ACCURACY = [
  { level: "Easy", accuracy: 88, attempted: 1120 },
  { level: "Medium", accuracy: 67, attempted: 1210 },
  { level: "Hard", accuracy: 41, attempted: 405 },
];

export type Notice = { id: string; title: string; body: string; time: string; kind: "plan" | "test" | "ai" | "streak" | "system"; read: boolean; href?: string };

export const NOTIFICATIONS: Notice[] = [
  { id: "n1", title: "Full Mock 08 is on Sunday at 9:00 AM", body: "Keep 3 hours free. You can attempt it any time until 11:59 PM.", time: "12 min ago", kind: "test", read: false, href: "/dashboard/mock-tests" },
  { id: "n2", title: "AI updated your study plan", body: "Definite Integration moved up: your last two practice sets were below 45% accuracy.", time: "1 h ago", kind: "ai", read: false, href: "/dashboard/study-plan" },
  { id: "n3", title: "23-day streak 🔥", body: "You've studied every day for 23 days. 8 more to beat your record.", time: "3 h ago", kind: "streak", read: false },
  { id: "n4", title: "5 flashcards due for revision", body: "VSEPR shapes and hybridisation are due today.", time: "Yesterday", kind: "plan", read: true, href: "/dashboard/revision" },
  { id: "n5", title: "Electrostatics Chapter Test result is ready", body: "You scored 52/80 (84.0 percentile). Review the 6 questions you got wrong.", time: "3 days ago", kind: "test", read: true, href: "/dashboard/analytics" },
  { id: "n6", title: "New: Calculus PYQ-pattern set", body: "25 questions modelled on recent JEE Main calculus patterns.", time: "4 days ago", kind: "system", read: true, href: "/dashboard/mock-tests" },
  { id: "n7", title: "Weekly report: +12 marks", body: "Your average mock score improved by 12 marks this week. Mathematics is still the bottleneck.", time: "5 days ago", kind: "ai", read: true, href: "/dashboard/analytics" },
];

export const ACTIVITY = [
  { id: "a1", time: "08:02", title: "Completed Rotational Motion lesson", detail: "60 min · 3 concept checks passed", kind: "learn" },
  { id: "a2", time: "10:18", title: "Practised Chemical Equilibrium", detail: "30 questions · 77% accuracy", kind: "practice" },
  { id: "a3", time: "11:05", title: "Asked the AI tutor", detail: "Why doesn't a catalyst change the equilibrium constant?", kind: "ai" },
  { id: "a4", time: "Yesterday", title: "Revised Ray Optics formula sheet", detail: "24 flashcards · 92% recalled", kind: "revise" },
  { id: "a5", time: "Yesterday", title: "Bookmarked 3 questions", detail: "Complex numbers · locus", kind: "bookmark" },
] as const;

export const CONTINUE_LEARNING = [
  { id: "c1", title: "Definite Integration", subtitle: "Properties drill · 14 of 25 done", progress: 56, subject: "Mathematics", href: "/dashboard/practice?topic=Definite%20Integration" },
  { id: "c2", title: "Chemical Equilibrium", subtitle: "Ionic equilibrium set · 18 of 30 done", progress: 60, subject: "Chemistry", href: "/dashboard/practice?topic=Chemical%20Equilibrium" },
  { id: "c3", title: "Rotational Motion", subtitle: "Rolling motion lesson · 3 of 5 parts", progress: 60, subject: "Physics", href: "/dashboard/practice?topic=Rotational%20Motion" },
];

export type RevisionItem = { id: string; topic: string; subject: string; lastRevised: string; due: string; intervalDays: number; confidence: number; cards: number };

export const REVISION_ITEMS: RevisionItem[] = [
  { id: "r1", topic: "VSEPR shapes", subject: "Chemistry", lastRevised: isoDay(-3), due: isoDay(0), intervalDays: 3, confidence: 62, cards: 18 },
  { id: "r2", topic: "Hybridisation", subject: "Chemistry", lastRevised: isoDay(-6), due: isoDay(0), intervalDays: 6, confidence: 74, cards: 12 },
  { id: "r3", topic: "Moment of inertia formulas", subject: "Physics", lastRevised: isoDay(-1), due: isoDay(0), intervalDays: 1, confidence: 41, cards: 15 },
  { id: "r4", topic: "Integration properties", subject: "Mathematics", lastRevised: isoDay(-2), due: isoDay(1), intervalDays: 3, confidence: 45, cards: 20 },
  { id: "r5", topic: "Lens and mirror formula", subject: "Physics", lastRevised: isoDay(-1), due: isoDay(6), intervalDays: 7, confidence: 88, cards: 10 },
  { id: "r6", topic: "Le Chatelier's principle", subject: "Chemistry", lastRevised: isoDay(-4), due: isoDay(2), intervalDays: 6, confidence: 79, cards: 9 },
  { id: "r7", topic: "Conditional probability", subject: "Mathematics", lastRevised: isoDay(-12), due: isoDay(-2), intervalDays: 10, confidence: 50, cards: 14 },
  { id: "r8", topic: "Kirchhoff's laws", subject: "Physics", lastRevised: isoDay(-8), due: isoDay(-1), intervalDays: 7, confidence: 55, cards: 11 },
  { id: "r9", topic: "AP & GP formulas", subject: "Mathematics", lastRevised: isoDay(-14), due: isoDay(14), intervalDays: 28, confidence: 92, cards: 16 },
];

export const FLASHCARDS: Record<string, { front: string; back: string }[]> = {
  r1: [
    { front: "Shape of SF₄", back: "See-saw (4 bond pairs + 1 lone pair, sp³d)" },
    { front: "Shape of XeF₄", back: "Square planar (4 bond pairs + 2 lone pairs, sp³d²)" },
    { front: "Shape of ClF₃", back: "T-shaped (3 bond pairs + 2 lone pairs)" },
    { front: "Bond angle in NH₃", back: "≈ 107° (lone pair–bond pair repulsion compresses 109.5°)" },
  ],
  r3: [
    { front: "Solid sphere about a diameter", back: "I = (2/5)MR²" },
    { front: "Ring about its central axis", back: "I = MR²" },
    { front: "Rod about its centre (perpendicular)", back: "I = ML²/12" },
    { front: "Parallel axis theorem", back: "I = I_cm + Md²" },
  ],
};

export const DEFAULT_BOOKMARKS = ["Q-01082", "Q-01124", "Q-01159", "Q-01180", "Q-01208"];
