// Mock catalogue: exams, subjects, chapters. Replace with API data when the exam catalogue moves to the backend.

export type Difficulty = "Easy" | "Medium" | "Hard";
export type QuestionType = "MCQ" | "Multi-select" | "Numeric" | "Descriptive";
export type PublishStatus = "Draft" | "In review" | "Published" | "Archived";

export type Exam = {
  id: string;
  name: string;
  short: string;
  category: "Engineering" | "Medical" | "Management" | "Civil Services" | "Postgraduate" | "Placement";
  subjects: string[];
  durationMin: number;
  totalMarks: number;
  students: number;
  status: PublishStatus;
  nextExamDate: string;
};

export const EXAMS: Exam[] = [
  { id: "jee-main", name: "JEE Main", short: "JEE", category: "Engineering", subjects: ["Physics", "Chemistry", "Mathematics"], durationMin: 180, totalMarks: 300, students: 18420, status: "Published", nextExamDate: "2027-01-22" },
  { id: "neet-ug", name: "NEET UG", short: "NEET", category: "Medical", subjects: ["Physics", "Chemistry", "Biology"], durationMin: 200, totalMarks: 720, students: 15210, status: "Published", nextExamDate: "2027-05-02" },
  { id: "cat", name: "CAT", short: "CAT", category: "Management", subjects: ["Quantitative Aptitude", "VARC", "DILR"], durationMin: 120, totalMarks: 198, students: 6840, status: "Published", nextExamDate: "2027-11-28" },
  { id: "gate-cse", name: "GATE Computer Science", short: "GATE CS", category: "Postgraduate", subjects: ["Algorithms", "Operating Systems", "DBMS", "Engineering Mathematics"], durationMin: 180, totalMarks: 100, students: 4975, status: "Published", nextExamDate: "2027-02-06" },
  { id: "upsc-pre", name: "UPSC CSE Prelims", short: "UPSC", category: "Civil Services", subjects: ["Polity", "History", "Geography", "Economy"], durationMin: 120, totalMarks: 200, students: 3920, status: "Published", nextExamDate: "2027-05-23" },
  { id: "placement", name: "Campus Placement Aptitude", short: "Placement", category: "Placement", subjects: ["Quantitative Aptitude", "Logical Reasoning", "Verbal Ability"], durationMin: 60, totalMarks: 60, students: 9310, status: "Published", nextExamDate: "2027-07-15" },
  { id: "bitsat", name: "BITSAT", short: "BITSAT", category: "Engineering", subjects: ["Physics", "Chemistry", "Mathematics", "English & LR"], durationMin: 180, totalMarks: 390, students: 0, status: "Draft", nextExamDate: "2027-05-20" },
];

export type Chapter = { id: string; subject: string; name: string; topics: string[] };

export const CHAPTERS: Chapter[] = [
  { id: "phy-kin", subject: "Physics", name: "Kinematics", topics: ["Projectile motion", "Relative velocity", "Motion graphs"] },
  { id: "phy-lom", subject: "Physics", name: "Laws of Motion", topics: ["Friction", "Pulleys and constraints", "Circular dynamics"] },
  { id: "phy-rot", subject: "Physics", name: "Rotational Motion", topics: ["Moment of inertia", "Torque", "Rolling motion"] },
  { id: "phy-ele", subject: "Physics", name: "Electrostatics", topics: ["Coulomb's law", "Gauss's law", "Capacitors"] },
  { id: "phy-cur", subject: "Physics", name: "Current Electricity", topics: ["Kirchhoff's laws", "Wheatstone bridge", "RC circuits"] },
  { id: "phy-opt", subject: "Physics", name: "Ray Optics", topics: ["Lens formula", "Total internal reflection", "Prisms"] },
  { id: "che-mol", subject: "Chemistry", name: "Mole Concept", topics: ["Stoichiometry", "Limiting reagent", "Concentration terms"] },
  { id: "che-eq", subject: "Chemistry", name: "Chemical Equilibrium", topics: ["Kc and Kp", "Le Chatelier's principle", "Ionic equilibrium"] },
  { id: "che-thermo", subject: "Chemistry", name: "Thermodynamics", topics: ["Enthalpy", "Entropy", "Gibbs free energy"] },
  { id: "che-goc", subject: "Chemistry", name: "General Organic Chemistry", topics: ["Inductive effect", "Resonance", "Carbocation stability"] },
  { id: "che-cb", subject: "Chemistry", name: "Chemical Bonding", topics: ["VSEPR theory", "Hybridisation", "Molecular orbital theory"] },
  { id: "mat-qe", subject: "Mathematics", name: "Quadratic Equations", topics: ["Nature of roots", "Sum and product of roots", "Location of roots"] },
  { id: "mat-seq", subject: "Mathematics", name: "Sequences and Series", topics: ["Arithmetic progression", "Geometric progression", "AM-GM inequality"] },
  { id: "mat-calc", subject: "Mathematics", name: "Definite Integration", topics: ["Properties of definite integrals", "Area under curves", "Leibniz rule"] },
  { id: "mat-prob", subject: "Mathematics", name: "Probability", topics: ["Conditional probability", "Bayes' theorem", "Binomial distribution"] },
  { id: "mat-vec", subject: "Mathematics", name: "Vectors and 3D Geometry", topics: ["Dot and cross product", "Lines in space", "Planes"] },
  { id: "mat-cn", subject: "Mathematics", name: "Complex Numbers", topics: ["Modulus and argument", "Cube roots of unity", "Locus problems"] },
  { id: "bio-gen", subject: "Biology", name: "Principles of Inheritance", topics: ["Mendelian ratios", "Linkage", "Sex determination"] },
  { id: "bio-cell", subject: "Biology", name: "Cell: The Unit of Life", topics: ["Cell organelles", "Cell membrane", "Prokaryotic cells"] },
  { id: "bio-phys", subject: "Biology", name: "Human Physiology", topics: ["Breathing and exchange of gases", "Neural control", "Excretion"] },
  { id: "qa-arith", subject: "Quantitative Aptitude", name: "Arithmetic", topics: ["Percentages", "Time and work", "Profit and loss"] },
  { id: "lr-puzzles", subject: "Logical Reasoning", name: "Puzzles and Arrangements", topics: ["Seating arrangement", "Blood relations", "Syllogisms"] },
];

export const SUBJECTS = Array.from(new Set(CHAPTERS.map((c) => c.subject)));
export const DIFFICULTIES: Difficulty[] = ["Easy", "Medium", "Hard"];
export const QUESTION_TYPES: QuestionType[] = ["MCQ", "Multi-select", "Numeric", "Descriptive"];
