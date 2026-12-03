// Mock question bank. Original practice questions written in the style of each exam (not copied papers).
import type { Difficulty, PublishStatus, QuestionType } from "./catalog";

export type Question = {
  id: string;
  exam: string;
  subject: string;
  chapter: string;
  topic: string;
  difficulty: Difficulty;
  type: QuestionType;
  text: string;
  options?: string[];
  /** MCQ: index. Multi-select: indices. Numeric: number. Descriptive: model answer outline. */
  answer: number | number[] | string;
  explanation: string;
  marks: number;
  negative: number;
  tags: string[];
  status: PublishStatus;
  source: "Original practice" | "AI-generated, reviewed" | "Exam-pattern based";
  attempts: number;
  accuracy: number;
  avgTimeSec: number;
  author: string;
  updatedAt: string;
};

type Seed = Omit<Question, "id" | "status" | "attempts" | "accuracy" | "avgTimeSec" | "author" | "updatedAt" | "marks" | "negative" | "source"> &
  Partial<Pick<Question, "marks" | "negative" | "status" | "source">>;

const seeds: Seed[] = [
  // Physics
  { exam: "JEE Main", subject: "Physics", chapter: "Kinematics", topic: "Projectile motion", difficulty: "Easy", type: "MCQ", text: "A ball is projected at 30° above the horizontal with a speed of 20 m/s. Taking g = 10 m/s², what is the maximum height reached?", options: ["5 m", "10 m", "15 m", "20 m"], answer: 0, explanation: "H = u²sin²θ / 2g = (400 × 0.25) / 20 = 5 m. Only the vertical component (u sinθ = 10 m/s) decides the height.", tags: ["formula", "PYQ pattern"] },
  { exam: "JEE Main", subject: "Physics", chapter: "Kinematics", topic: "Projectile motion", difficulty: "Easy", type: "MCQ", text: "For a fixed launch speed on level ground, a projectile fired at 25° has the same horizontal range as one fired at:", options: ["50°", "55°", "65°", "75°"], answer: 2, explanation: "R = u² sin 2θ / g, and sin 2θ = sin(180° − 2θ). So θ and 90° − θ give equal range: 90° − 25° = 65°.", tags: ["concept"] },
  { exam: "JEE Main", subject: "Physics", chapter: "Kinematics", topic: "Relative velocity", difficulty: "Easy", type: "MCQ", text: "Two trains move in the same direction on parallel tracks at 72 km/h and 54 km/h. What is the speed of the faster train relative to the slower one?", options: ["5 m/s", "10 m/s", "15 m/s", "35 m/s"], answer: 0, explanation: "Relative speed = 72 − 54 = 18 km/h = 18 × 5/18 = 5 m/s.", tags: ["unit conversion"] },
  { exam: "JEE Main", subject: "Physics", chapter: "Laws of Motion", topic: "Friction", difficulty: "Medium", type: "MCQ", text: "A 5 kg block rests on a horizontal floor (μs = 0.4, μk = 0.3). A horizontal force of 15 N is applied. Taking g = 10 m/s², the friction force on the block is:", options: ["0 N", "12 N", "15 N", "20 N"], answer: 2, explanation: "Limiting static friction = μs·mg = 0.4 × 50 = 20 N. Since 15 N < 20 N the block stays at rest, so static friction just balances the applied force: 15 N.", tags: ["common trap"] },
  { exam: "JEE Main", subject: "Physics", chapter: "Rotational Motion", topic: "Moment of inertia", difficulty: "Easy", type: "Numeric", text: "Find the moment of inertia (in kg·m²) of a uniform disc of mass 2 kg and radius 0.5 m about the axis through its centre, perpendicular to its plane.", answer: 0.25, explanation: "I = ½MR² = ½ × 2 × 0.25 = 0.25 kg·m².", tags: ["formula"], negative: 0 },
  { exam: "JEE Main", subject: "Physics", chapter: "Rotational Motion", topic: "Rolling motion", difficulty: "Medium", type: "MCQ", text: "A solid cylinder rolls without slipping. What fraction of its total kinetic energy is rotational?", options: ["1/4", "1/3", "1/2", "2/3"], answer: 1, explanation: "KE_rot = ½·(½MR²)·ω² = ¼Mv², KE_trans = ½Mv². Total = ¾Mv², so rotational fraction = (¼)/(¾) = 1/3.", tags: ["concept", "PYQ pattern"] },
  { exam: "JEE Main", subject: "Physics", chapter: "Electrostatics", topic: "Capacitors", difficulty: "Easy", type: "MCQ", text: "Capacitors of 3 μF and 6 μF are connected in series. The equivalent capacitance is:", options: ["2 μF", "4.5 μF", "9 μF", "18 μF"], answer: 0, explanation: "1/C = 1/3 + 1/6 = 1/2, so C = 2 μF. Series capacitance is always less than the smallest capacitor.", tags: ["formula"] },
  { exam: "JEE Main", subject: "Physics", chapter: "Electrostatics", topic: "Gauss's law", difficulty: "Easy", type: "MCQ", text: "A point charge q is placed anywhere inside a closed surface of arbitrary shape. The total electric flux through the surface is:", options: ["0", "q/ε₀", "q/2ε₀", "It depends on the shape of the surface"], answer: 1, explanation: "Gauss's law: Φ = q_enclosed/ε₀, independent of the surface shape and the charge's position inside it.", tags: ["concept"] },
  { exam: "JEE Main", subject: "Physics", chapter: "Current Electricity", topic: "Kirchhoff's laws", difficulty: "Medium", type: "Multi-select", text: "Select all correct statements about Kirchhoff's laws.", options: ["The junction rule follows from conservation of charge", "The loop rule follows from conservation of energy", "The junction rule follows from conservation of energy", "The loop rule is valid only for circuits without capacitors"], answer: [0, 1], explanation: "KCL (junction) expresses charge conservation; KVL (loop) expresses energy conservation. KVL also holds with capacitors in lumped circuits.", tags: ["theory"], negative: 2 },
  { exam: "JEE Main", subject: "Physics", chapter: "Ray Optics", topic: "Lens formula", difficulty: "Medium", type: "Numeric", text: "An object is placed 30 cm in front of a convex lens of focal length 20 cm. How far from the lens (in cm) is the image formed?", answer: 60, explanation: "1/v − 1/u = 1/f with u = −30 cm, f = +20 cm: 1/v = 1/20 − 1/30 = 1/60, so v = +60 cm (real, inverted, on the other side).", tags: ["sign convention"], negative: 0 },
  { exam: "JEE Main", subject: "Physics", chapter: "Ray Optics", topic: "Total internal reflection", difficulty: "Medium", type: "MCQ", text: "The critical angle for light going from glass (n = 1.5) to air is closest to:", options: ["30.0°", "41.8°", "48.6°", "60.0°"], answer: 1, explanation: "sin C = 1/n = 2/3 ≈ 0.667, so C ≈ 41.8°.", tags: ["formula"] },
  { exam: "NEET UG", subject: "Physics", chapter: "Laws of Motion", topic: "Circular dynamics", difficulty: "Medium", type: "Descriptive", text: "Explain why a cyclist leans inward while taking a turn on a level road. Support your answer with a force diagram description.", answer: "Friction provides centripetal force at the tyre; leaning makes the resultant of normal reaction and friction pass through the centre of mass so there is no net torque; tan θ = v²/rg.", explanation: "Key points: (1) the required centripetal force mv²/r is supplied by friction, (2) without leaning, friction creates a torque about the centre of mass that would topple the cyclist outward, (3) leaning by angle θ with tan θ = v²/rg aligns the resultant contact force with the centre of mass.", tags: ["long answer"], marks: 5, negative: 0 },

  // Chemistry
  { exam: "JEE Main", subject: "Chemistry", chapter: "Mole Concept", topic: "Stoichiometry", difficulty: "Easy", type: "MCQ", text: "How many moles of CO₂ are present in 22 g of carbon dioxide?", options: ["0.25", "0.5", "1", "2"], answer: 1, explanation: "Molar mass of CO₂ = 12 + 32 = 44 g/mol. n = 22/44 = 0.5 mol.", tags: ["basics"] },
  { exam: "JEE Main", subject: "Chemistry", chapter: "Mole Concept", topic: "Limiting reagent", difficulty: "Medium", type: "Numeric", text: "4 g of H₂ reacts with 32 g of O₂ according to 2H₂ + O₂ → 2H₂O. What mass of water (in g) is formed?", answer: 36, explanation: "4 g H₂ = 2 mol, 32 g O₂ = 1 mol — exactly the 2 : 1 ratio, so neither is in excess. 2 mol H₂O × 18 g/mol = 36 g.", tags: ["limiting reagent"], negative: 0 },
  { exam: "JEE Main", subject: "Chemistry", chapter: "Chemical Equilibrium", topic: "Le Chatelier's principle", difficulty: "Medium", type: "Multi-select", text: "For N₂(g) + 3H₂(g) ⇌ 2NH₃(g), ΔH < 0, which changes increase the equilibrium yield of NH₃?", options: ["Increasing total pressure", "Lowering the temperature", "Adding an iron catalyst", "Continuously removing NH₃"], answer: [0, 1, 3], explanation: "Higher pressure favours fewer gas moles (4 → 2). The forward reaction is exothermic, so cooling favours it. Removing product shifts the equilibrium forward. A catalyst only speeds up reaching equilibrium; it does not change the yield.", tags: ["concept", "PYQ pattern"], negative: 2 },
  { exam: "JEE Main", subject: "Chemistry", chapter: "Chemical Equilibrium", topic: "Ionic equilibrium", difficulty: "Easy", type: "Numeric", text: "What is the pH of a 0.001 M HCl solution at 25 °C?", answer: 3, explanation: "HCl is a strong acid, so [H⁺] = 10⁻³ M and pH = −log(10⁻³) = 3.", tags: ["pH"], negative: 0 },
  { exam: "JEE Main", subject: "Chemistry", chapter: "Thermodynamics", topic: "Gibbs free energy", difficulty: "Medium", type: "MCQ", text: "A reaction is spontaneous at all temperatures when:", options: ["ΔH > 0, ΔS > 0", "ΔH < 0, ΔS < 0", "ΔH < 0, ΔS > 0", "ΔH > 0, ΔS < 0"], answer: 2, explanation: "ΔG = ΔH − TΔS. With ΔH negative and ΔS positive, both terms make ΔG negative at every temperature.", tags: ["concept"] },
  { exam: "JEE Main", subject: "Chemistry", chapter: "Chemical Bonding", topic: "Hybridisation", difficulty: "Easy", type: "MCQ", text: "What is the hybridisation of the carbon atom in CO₂?", options: ["sp", "sp²", "sp³", "sp³d"], answer: 0, explanation: "Carbon forms two σ bonds and has no lone pairs (steric number 2), so it is sp hybridised and the molecule is linear.", tags: ["VSEPR"] },
  { exam: "JEE Main", subject: "Chemistry", chapter: "Chemical Bonding", topic: "VSEPR theory", difficulty: "Medium", type: "MCQ", text: "The shape of the SF₄ molecule is:", options: ["Tetrahedral", "Square planar", "See-saw", "Trigonal pyramidal"], answer: 2, explanation: "S has 4 bond pairs + 1 lone pair (sp³d). The lone pair sits in an equatorial position, giving a see-saw shape.", tags: ["shapes"] },
  { exam: "JEE Main", subject: "Chemistry", chapter: "Chemical Bonding", topic: "Molecular orbital theory", difficulty: "Hard", type: "Numeric", text: "Using molecular orbital theory, what is the bond order of O₂?", answer: 2, explanation: "O₂ has 10 bonding and 6 antibonding valence electrons: bond order = (10 − 6)/2 = 2. The two unpaired π* electrons make O₂ paramagnetic.", tags: ["MOT"], negative: 0 },
  { exam: "NEET UG", subject: "Chemistry", chapter: "General Organic Chemistry", topic: "Carbocation stability", difficulty: "Easy", type: "MCQ", text: "Which carbocation is the most stable?", options: ["Methyl", "Ethyl", "Isopropyl", "tert-Butyl"], answer: 3, explanation: "Stability rises with more alkyl groups (hyperconjugation and +I effect): 3° > 2° > 1° > methyl.", tags: ["hyperconjugation"] },

  // Mathematics
  { exam: "JEE Main", subject: "Mathematics", chapter: "Quadratic Equations", topic: "Sum and product of roots", difficulty: "Easy", type: "Numeric", text: "If α and β are the roots of x² − 5x + 6 = 0, find α² + β².", answer: 13, explanation: "α + β = 5, αβ = 6. α² + β² = (α + β)² − 2αβ = 25 − 12 = 13.", tags: ["identity"], negative: 0 },
  { exam: "JEE Main", subject: "Mathematics", chapter: "Quadratic Equations", topic: "Nature of roots", difficulty: "Easy", type: "MCQ", text: "For what values of k does x² + kx + 9 = 0 have equal roots?", options: ["k = ±3", "k = ±6", "k = ±9", "k = 0"], answer: 1, explanation: "Equal roots need D = k² − 36 = 0, so k = ±6.", tags: ["discriminant"] },
  { exam: "JEE Main", subject: "Mathematics", chapter: "Sequences and Series", topic: "Geometric progression", difficulty: "Easy", type: "MCQ", text: "The sum of the infinite series 1 + 1/2 + 1/4 + 1/8 + … is:", options: ["1.5", "2", "3", "Infinite"], answer: 1, explanation: "Infinite GP with a = 1, r = ½: S = a/(1 − r) = 1/(½) = 2.", tags: ["formula"] },
  { exam: "JEE Main", subject: "Mathematics", chapter: "Sequences and Series", topic: "Arithmetic progression", difficulty: "Easy", type: "Numeric", text: "Find the 10th term of the AP 3, 7, 11, 15, …", answer: 39, explanation: "aₙ = a + (n − 1)d = 3 + 9 × 4 = 39.", tags: ["basics"], negative: 0 },
  { exam: "JEE Main", subject: "Mathematics", chapter: "Sequences and Series", topic: "AM-GM inequality", difficulty: "Medium", type: "Descriptive", text: "Prove that for any two positive real numbers a and b, (a + b)/2 ≥ √(ab), and state when equality holds.", answer: "(√a − √b)² ≥ 0 ⇒ a + b − 2√(ab) ≥ 0 ⇒ (a + b)/2 ≥ √(ab); equality iff a = b.", explanation: "Start from the square of a real number being non-negative: (√a − √b)² ≥ 0. Expanding gives a + b ≥ 2√(ab). Equality holds exactly when √a = √b, i.e. a = b.", tags: ["proof", "long answer"], marks: 5, negative: 0 },
  { exam: "JEE Main", subject: "Mathematics", chapter: "Definite Integration", topic: "Properties of definite integrals", difficulty: "Medium", type: "MCQ", text: "Evaluate ∫₀^(π/2) sin²x dx.", options: ["π/2", "π/4", "1/2", "π"], answer: 1, explanation: "Using ∫₀^a f(x)dx = ∫₀^a f(a − x)dx, I = ∫ cos²x dx too. Adding: 2I = ∫₀^(π/2) 1 dx = π/2, so I = π/4.", tags: ["King's property", "PYQ pattern"] },
  { exam: "JEE Main", subject: "Mathematics", chapter: "Definite Integration", topic: "Properties of definite integrals", difficulty: "Easy", type: "Numeric", text: "Evaluate ∫₋₁¹ x³ dx.", answer: 0, explanation: "x³ is an odd function, and the integral of an odd function over a symmetric interval [−a, a] is 0.", tags: ["odd function"], negative: 0 },
  { exam: "JEE Main", subject: "Mathematics", chapter: "Probability", topic: "Conditional probability", difficulty: "Easy", type: "MCQ", text: "Two fair dice are thrown. What is the probability that the sum is 7?", options: ["1/12", "1/9", "1/6", "7/36"], answer: 2, explanation: "Favourable pairs: (1,6), (2,5), (3,4), (4,3), (5,2), (6,1) = 6 of 36 outcomes, so 1/6.", tags: ["counting"] },
  { exam: "JEE Main", subject: "Mathematics", chapter: "Probability", topic: "Conditional probability", difficulty: "Medium", type: "Numeric", text: "If P(A) = 0.5, P(B) = 0.4 and P(A ∩ B) = 0.2, find P(A | B).", answer: 0.5, explanation: "P(A | B) = P(A ∩ B)/P(B) = 0.2/0.4 = 0.5. (A and B are in fact independent here.)", tags: ["formula"], negative: 0 },
  { exam: "JEE Main", subject: "Mathematics", chapter: "Complex Numbers", topic: "Modulus and argument", difficulty: "Easy", type: "Numeric", text: "Find the modulus of the complex number 3 + 4i.", answer: 5, explanation: "|3 + 4i| = √(3² + 4²) = √25 = 5.", tags: ["basics"], negative: 0 },
  { exam: "JEE Main", subject: "Mathematics", chapter: "Complex Numbers", topic: "Cube roots of unity", difficulty: "Medium", type: "MCQ", text: "If ω is a non-real cube root of unity, the value of 1 + ω + ω² is:", options: ["0", "1", "−1", "3"], answer: 0, explanation: "ω satisfies x³ − 1 = 0, i.e. (x − 1)(x² + x + 1) = 0. Since ω ≠ 1, ω² + ω + 1 = 0.", tags: ["identity"] },
  { exam: "JEE Main", subject: "Mathematics", chapter: "Vectors and 3D Geometry", topic: "Dot and cross product", difficulty: "Easy", type: "Numeric", text: "Find a·b for a = i + 2j + 3k and b = 2i − j + k.", answer: 3, explanation: "a·b = (1)(2) + (2)(−1) + (3)(1) = 2 − 2 + 3 = 3.", tags: ["vectors"], negative: 0 },
  { exam: "JEE Main", subject: "Mathematics", chapter: "Vectors and 3D Geometry", topic: "Planes", difficulty: "Hard", type: "MCQ", text: "The distance of the point (1, 2, 3) from the plane 2x − y + 2z = 3 is:", options: ["1", "4/3", "5/3", "2"], answer: 0, explanation: "d = |2(1) − 2 + 2(3) − 3| / √(4 + 1 + 4) = |3| / 3 = 1.", tags: ["formula"] },

  // Biology
  { exam: "NEET UG", subject: "Biology", chapter: "Principles of Inheritance", topic: "Mendelian ratios", difficulty: "Easy", type: "MCQ", text: "In Mendel's dihybrid cross, the phenotypic ratio of the F₂ generation is:", options: ["3 : 1", "1 : 2 : 1", "9 : 3 : 3 : 1", "1 : 1 : 1 : 1"], answer: 2, explanation: "Independent assortment of two gene pairs gives (3 : 1) × (3 : 1) = 9 : 3 : 3 : 1. 1 : 1 : 1 : 1 is the dihybrid test-cross ratio.", tags: ["genetics"] },
  { exam: "NEET UG", subject: "Biology", chapter: "Cell: The Unit of Life", topic: "Cell organelles", difficulty: "Easy", type: "MCQ", text: "Which cell component is the site of protein synthesis?", options: ["Lysosome", "Ribosome", "Golgi apparatus", "Centrosome"], answer: 1, explanation: "Ribosomes translate mRNA into polypeptides. The Golgi modifies and packages proteins after synthesis.", tags: ["NCERT line"] },
  { exam: "NEET UG", subject: "Biology", chapter: "Human Physiology", topic: "Breathing and exchange of gases", difficulty: "Medium", type: "MCQ", text: "Most of the carbon dioxide in blood is transported as:", options: ["Dissolved CO₂ in plasma", "Carbaminohaemoglobin", "Bicarbonate ions", "Carbonic acid"], answer: 2, explanation: "About 70% of CO₂ is carried as HCO₃⁻ (formed by carbonic anhydrase in RBCs), 20–25% as carbaminohaemoglobin and ~7% dissolved.", tags: ["NCERT line"] },

  // Aptitude
  { exam: "Campus Placement Aptitude", subject: "Quantitative Aptitude", chapter: "Arithmetic", topic: "Percentages", difficulty: "Easy", type: "MCQ", text: "The price of a book is increased by 20% and then decreased by 20%. What is the net change?", options: ["No change", "4% decrease", "4% increase", "2% decrease"], answer: 1, explanation: "Net factor = 1.2 × 0.8 = 0.96, i.e. a 4% decrease.", tags: ["successive change"] },
  { exam: "Campus Placement Aptitude", subject: "Quantitative Aptitude", chapter: "Arithmetic", topic: "Time and work", difficulty: "Easy", type: "Numeric", text: "A can finish a job in 10 days and B in 15 days. Working together, in how many days will they finish it?", answer: 6, explanation: "Combined rate = 1/10 + 1/15 = 1/6 of the job per day, so 6 days.", tags: ["rates"], negative: 0 },
  { exam: "Campus Placement Aptitude", subject: "Logical Reasoning", chapter: "Puzzles and Arrangements", topic: "Syllogisms", difficulty: "Medium", type: "MCQ", text: "Statements: All roses are flowers. Some flowers fade quickly. Conclusion: Some roses fade quickly.", options: ["The conclusion definitely follows", "The conclusion does not follow", "The conclusion follows only if all flowers fade", "Data is contradictory"], answer: 1, explanation: "The flowers that fade quickly may lie entirely outside the 'roses' region of the Venn diagram, so the conclusion is not certain.", tags: ["Venn diagram"] },
  { exam: "CAT", subject: "Quantitative Aptitude", chapter: "Arithmetic", topic: "Profit and loss", difficulty: "Medium", type: "Numeric", text: "A trader marks an article 40% above cost price and allows a 25% discount. What is the profit percentage?", answer: 5, explanation: "SP = 1.40 × 0.75 = 1.05 of CP, so the profit is 5%.", tags: ["markup"], negative: 0 },
];

const AUTHORS = ["Dr. Kavita Rao", "Rohan Mehta", "PrepForge AI", "Sneha Kulkarni", "Imran Qureshi"];
const STATUSES: PublishStatus[] = ["Published", "Published", "Published", "In review", "Published", "Draft", "Published", "Archived"];

export const QUESTIONS: Question[] = seeds.map((s, i) => ({
  marks: s.type === "Descriptive" ? 5 : 4,
  negative: s.type === "MCQ" ? 1 : 0,
  source: i % 5 === 2 ? "AI-generated, reviewed" : i % 3 === 0 ? "Exam-pattern based" : "Original practice",
  status: STATUSES[i % STATUSES.length],
  ...s,
  id: `Q-${String(1040 + i * 7).padStart(5, "0")}`,
  attempts: 900 + ((i * 7919) % 8400),
  accuracy: 38 + ((i * 37) % 52),
  avgTimeSec: 45 + ((i * 53) % 150),
  author: AUTHORS[i % AUTHORS.length],
  updatedAt: new Date(Date.UTC(2026, 10, 30 - (i % 28), 9 + (i % 9), (i * 13) % 60)).toISOString(),
}));

export function isCorrect(q: Question, response: number | number[] | string | undefined): boolean | null {
  if (response === undefined || response === "" || (Array.isArray(response) && !response.length)) return null;
  if (q.type === "Descriptive") return null;
  if (q.type === "MCQ") return response === q.answer;
  if (q.type === "Multi-select") {
    const a = [...(q.answer as number[])].sort().join(",");
    const r = [...(response as number[])].sort().join(",");
    return a === r;
  }
  return Math.abs(Number(response) - Number(q.answer)) < 0.011;
}

export function answerLabel(q: Question): string {
  if (q.type === "MCQ") return q.options?.[q.answer as number] ?? "";
  if (q.type === "Multi-select") return (q.answer as number[]).map((i) => q.options?.[i]).join("; ");
  return String(q.answer);
}
