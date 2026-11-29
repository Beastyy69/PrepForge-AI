# ===== Yeh file kya karti hai =====
# Har company ke test PATTERN ka research (26 Nov 2026 ko public sources se).
# Sirf pattern liya hai: sections, topics, kitne questions, kitna time, format.
# Kisi source ka question text yahan NAHI hai - summary hamare apne shabdon me hai.
# pattern_verified=True sirf tab jab company ka apna (official) page pattern confirm karta hai.

"""Researched company test patterns with source evidence (pattern only, never question text).

Each company entry:
  test_name, pattern_verified, pattern_notes, negative_marks,
  sections: [{name, category, topics, observed: {num_questions, duration_minutes, format}}]
  sources:  [{topic|None, section|None, url, title, confidence, summary}]

confidence: official (company's own page) | multiple_reports (prep guide that aggregates many
candidate reports, or several sources agreeing) | single_report (one candidate's account).
"""

from datetime import date

ACCESSED = date(2026, 11, 26)

Q, LR, VA, PL, CS, DI = (
    "quantitative_aptitude",
    "logical_reasoning",
    "verbal_ability",
    "programming_logic",
    "cs_fundamentals",
    "data_interpretation",
)


def sec(name, category, topics, num_questions=None, duration_minutes=None, fmt=None):
    observed = {k: v for k, v in {"num_questions": num_questions, "duration_minutes": duration_minutes, "format": fmt}.items() if v}
    return {"name": name, "category": category, "topics": topics, "observed": observed}


def src(url, title, confidence, summary, topic=None, section=None, accessed=None):
    return {"url": url, "title": title, "confidence": confidence, "summary": summary, "topic": topic, "section": section,
            "accessed": accessed or ACCESSED, "topics": []}


MCQ4 = "multiple choice, 4 options, one correct"

PATTERNS = {
    # ------------------------------------------------------------------ TCS
    "tcs": {
        "test_name": "TCS NQT",
        "pattern_verified": True,
        "pattern_notes": (
            "TCS iON's own NQT page lists the cognitive sections (Numerical, Verbal, Reasoning: about 20-25 "
            "questions and 25 minutes each). The Advanced part (advanced quant/reasoning + coding) is described by "
            "TCS and prep sites; here coding is practised as code-output MCQs. No negative marking reported."
        ),
        "negative_marks": 0.0,
        "sections": [
            sec("Numerical Ability", Q, [
                "Number system", "LCM and HCF", "Percentages", "Profit and loss", "Simple interest", "Compound interest",
                "Time and work", "Time, speed and distance", "Ratio and proportion", "Averages", "Ages",
                "Mixtures and alligations", "Elementary statistics", "Data interpretation",
            ], 20, 25, MCQ4 + "; some answers typed as a number"),
            sec("Verbal Ability", VA, ["Sentence completion", "Error spotting", "Reading comprehension", "Sentence correction"], 25, 25, MCQ4),
            sec("Reasoning Ability", LR, ["Number series", "Coding-decoding", "Blood relations", "Seating arrangement", "Syllogism", "Direction sense"], 20, 25, MCQ4),
            sec("Advanced Quantitative and Reasoning", Q, ["Probability", "Permutations and combinations", "Number system", "Mensuration"], 15, 25, MCQ4),
            sec("Programming Logic", PL, ["Pseudocode output", "Code output"], 10, 15, "find the output of a short program, 4 options"),
        ],
        "sources": [
            src("https://www.tcsion.com/hub/national-qualifier-test/cognitive-ability/", "TCS iON NQT - Cognitive", "official",
                "Official TCS iON page: cognitive test has Numerical Ability (number system, arithmetic, elementary statistics, "
                "data interpretation; about 20 questions in 25 min), Verbal Ability (grammar and reading comprehension; about 25 "
                "questions in 25 min) and Reasoning Ability (word/number patterns, problem solving, propositional and visual "
                "reasoning; about 20 questions in 25 min). About 65 questions overall."),
            src("https://www.tcs.com/careers/india/tcs-all-india-nqt-hiring", "TCS All India NQT Hiring", "official",
                "Official TCS hiring page: one integrated test of about 190 minutes - Foundation (numerical, verbal, reasoning, "
                "25 min each) and Advanced (advanced quantitative and reasoning about 25 min, plus coding about 90 min)."),
            src("https://prepinsta.com/tcs-nqt/syllabus/", "TCS NQT Detailed Syllabus and Exam Pattern (PrepInsta)", "multiple_reports",
                "Prep guide built from candidate reports: arithmetic-heavy numerical section (percentages, ratios, time-work, "
                "speed, interest, averages), reasoning with series, coding-decoding and arrangements; no negative marking.",
                section="Numerical Ability"),
            src("https://www.faceprep.in/article/tcs-exam-pattern/", "TCS NQT Exam Pattern: Sections, Duration and Marking (FACE Prep)", "multiple_reports",
                "Reports about 83 questions in about 190 minutes across Foundation and Advanced parts, no negative marking; "
                "numerical questions are short word problems with 4 options."),
        ],
    },
    # ------------------------------------------------------------------ Infosys
    "infosys": {
        "test_name": "Infosys online assessment",
        "pattern_verified": False,
        "pattern_notes": (
            "Commonly reported: about 54 questions in about 100 minutes - reasoning, mathematical ability, verbal ability, "
            "pseudocode and puzzles. Infosys's own pages only say selection evaluates mathematical and logical aptitude "
            "and coding, so the section split is from candidate reports."
        ),
        "negative_marks": 0.0,
        "sections": [
            sec("Reasoning Ability", LR, ["Syllogism", "Coding-decoding", "Blood relations", "Data sufficiency", "Direction sense", "Seating arrangement"], 15, 25, MCQ4),
            sec("Mathematical Ability", Q, [
                "Number series", "Time, speed and distance", "Time and work", "Permutations and combinations", "Probability",
                "Profit and loss", "Ratio and proportion", "Averages", "Data interpretation",
            ], 10, 35, MCQ4 + "; harder multi-step problems"),
            sec("Verbal Ability", VA, ["Reading comprehension", "Sentence correction", "Error spotting", "Sentence completion"], 20, 20, MCQ4),
            sec("Pseudocode", PL, ["Pseudocode output"], 5, 10, "find the output of pseudocode with loops/recursion/operators"),
        ],
        "sources": [
            src("https://www.placementpreparation.io/infosys/syllabus-and-test-pattern/", "Infosys Latest Syllabus and Test Pattern (PlacementPreparation.io)", "multiple_reports",
                "Lists reasoning (about 15 questions, 25 min), mathematical ability (about 10 questions, 35 min), verbal (about "
                "20 questions, 20 min), pseudocode (about 5 questions, 10 min) and a few puzzles; about 100 minutes overall."),
            src("https://unstop.com/blog/infosys-exam-pattern/amp", "Infosys Exam Pattern (Unstop)", "multiple_reports",
                "Mathematical ability topics reported: number series, speed-distance, time and work, permutations, probability, "
                "profit and loss, ratios, averages, data interpretation.", section="Mathematical Ability"),
            src("https://www.designgurus.io/answers/detail/what-is-the-infosys-online-test-pattern", "What Is the Infosys Online Test Pattern? (Design Gurus)", "multiple_reports",
                "Pseudocode questions reportedly test loops, conditionals, operators, arrays and recursion; reasoning covers "
                "syllogisms, coding-decoding, blood relations, data sufficiency and arrangements.", topic="Pseudocode output", section="Pseudocode"),
        ],
    },
    # ------------------------------------------------------------------ Accenture
    "accenture": {
        "test_name": "Accenture cognitive and technical assessment",
        "pattern_verified": False,
        "pattern_notes": (
            "Reported as about 90 questions in about 90 minutes shared between a cognitive part (verbal, reasoning, "
            "numerical) and a technical part (networking/security/cloud, office tools, pseudocode). Counts vary by year."
        ),
        "negative_marks": 0.0,
        "sections": [
            sec("Verbal Ability", VA, ["Sentence correction", "Synonyms and antonyms", "Reading comprehension", "Sentence completion"], 17, 17, MCQ4),
            sec("Reasoning Ability", LR, ["Coding-decoding", "Number series", "Direction sense", "Blood relations"], 18, 18, MCQ4),
            sec("Numerical Ability", Q, ["Percentages", "Profit and loss", "Ratio and proportion", "Averages", "Time and work", "Simple interest"], 15, 15, MCQ4),
            sec("Technical", CS, ["Computer networks", "Cloud fundamentals", "Network security", "MS Office basics"], 30, 30, MCQ4),
            sec("Pseudocode", PL, ["Pseudocode output"], 10, 10, "find the output of pseudocode, 4 options"),
        ],
        "sources": [
            src("https://www.placementpreparation.io/accenture/syllabus-and-test-pattern/", "Accenture Latest Syllabus and Test Pattern (PlacementPreparation.io)", "multiple_reports",
                "Cognitive part split into verbal, reasoning and numerical; technical part covers networking, security, cloud, "
                "office tools and pseudocode; about 90 minutes total, no negative marking reported."),
            src("https://www.hackingthecaseinterview.com/pages/accenture-cognitive-assessment", "Accenture Cognitive Assessment: The Complete Guide (Hacking the Case Interview)", "multiple_reports",
                "Describes about 17 verbal, 18 reasoning and 15 numerical questions on a shared timer and notes a move toward "
                "shorter, gamified cognitive formats in some drives.", section="Numerical Ability"),
            src("https://www.designgurus.io/answers/detail/what-is-the-accenture-assessment-test-pattern", "What Is the Accenture Assessment Test Pattern? (Design Gurus)", "multiple_reports",
                "Summarises the cognitive + technical structure (about 90 questions / 90 minutes) and the technical topics.",
                section="Technical"),
        ],
    },
    # ------------------------------------------------------------------ Cognizant
    "cognizant": {
        "test_name": "Cognizant GenC assessment",
        "pattern_verified": False,
        "pattern_notes": (
            "Reports disagree by hiring cycle: aptitude round of quantitative, logical and verbal questions (from 25 "
            "questions/35 min up to 80 questions/100 min), a communication round and technical/coding rounds. No negative "
            "marking reported."
        ),
        "negative_marks": 0.0,
        "sections": [
            sec("Quantitative Aptitude", Q, ["Percentages", "Time and work", "Averages", "Simple interest", "Compound interest", "Profit and loss", "Number system", "Time, speed and distance"], 25, 35, MCQ4),
            sec("Logical Reasoning", LR, ["Number series", "Blood relations", "Coding-decoding", "Seating arrangement", "Direction sense"], 35, 40, MCQ4),
            sec("Verbal Ability", VA, ["Error spotting", "Reading comprehension", "Sentence completion"], 20, 25, MCQ4),
            sec("Technical", CS, ["OOP concepts", "DBMS", "SQL queries"], 15, 20, MCQ4),
        ],
        "sources": [
            src("https://www.placementpreparation.io/cognizant-genc/syllabus-and-test-pattern/", "Cognizant GenC Latest Syllabus and Test Pattern (PlacementPreparation.io)", "multiple_reports",
                "Aptitude round with quantitative, logical and verbal parts plus communication and technical rounds; topics "
                "include percentages, time-work, interest, series, blood relations and coding-decoding."),
            src("https://unstop.com/blog/cognizant-genc-exam-pattern/amp", "Cognizant GenC Exam Pattern (Unstop)", "multiple_reports",
                "Reports a communication round (reading, repeat, jumbled sentences, Q&A, storytelling) and an aptitude round; "
                "no negative marking.", section="Verbal Ability"),
            src("https://www.faceprep.in/article/cognizant-aptitude-questions-for-cognizant-aptitude-test-2019/", "Cognizant Aptitude Questions: GenC Test Pattern and Prep Guide (FACE Prep)", "multiple_reports",
                "Quantitative section is arithmetic word problems (percentages, interest, time-work, averages) with 4 options.",
                section="Quantitative Aptitude"),
        ],
    },
    # ------------------------------------------------------------------ Wipro
    "wipro": {
        "test_name": "Wipro Elite NTH / NLTH",
        "pattern_verified": False,
        "pattern_notes": (
            "Most reports: about 128 minutes - aptitude (quantitative, logical, verbal; about 48 min), a written essay "
            "(about 20 min) and 2 coding problems (about 60 min). Some drives use a shorter aptitude + essay format."
        ),
        "negative_marks": 0.0,
        "sections": [
            sec("Quantitative Aptitude", Q, ["Profit and loss", "Probability", "Ratio and proportion", "Time, speed and distance", "Time and work", "Number system", "Permutations and combinations", "Simple interest"], 16, 16, MCQ4),
            sec("Logical Reasoning", LR, ["Syllogism", "Seating arrangement", "Clocks", "Calendars", "Coding-decoding", "Direction sense", "Blood relations"], 14, 14, MCQ4),
            sec("Verbal Ability", VA, ["Error spotting", "Sentence completion", "Reading comprehension", "Synonyms and antonyms"], 22, 18, MCQ4),
            sec("Programming", PL, ["Code output", "Data structures basics"], 10, 15, "concept practice for the 2-problem coding section"),
        ],
        "sources": [
            src("https://cpt.hitbullseye.com/wipro-elite-nlth-exam-pattern-and-syllabus.php", "Wipro Elite NTH: Exam Pattern and Selection Process (Hitbullseye)", "multiple_reports",
                "Three parts: aptitude (quant, logical, verbal), written communication essay and online programming with two "
                "problems; about 128 minutes."),
            src("https://faceprep.in/article/wipro-nlth-2026-registration-dates-and-test-pattern/", "Wipro NLTH 2026 Registration Dates and Test Pattern (FACE Prep)", "multiple_reports",
                "Coding section is standard for engineering graduates; a shorter aptitude + essay variant exists in some drives.",
                section="Programming"),
            src("https://www.designgurus.io/answers/detail/what-is-the-wipro-elite-nth-test-pattern", "What Is the Wipro Elite NTH Test Pattern? (Design Gurus)", "multiple_reports",
                "Aptitude section checks quantitative ability, logical reasoning and verbal ability before the essay and coding.",
                section="Logical Reasoning"),
        ],
    },
    # ------------------------------------------------------------------ Capgemini
    "capgemini": {
        "test_name": "Capgemini online assessment",
        "pattern_verified": False,
        "pattern_notes": (
            "Reported sections: pseudocode (about 25-30 MCQs in 25-30 min), English communication (about 15-30 MCQs), "
            "game-based aptitude (4 games, not MCQ) and a behavioural test. No negative marking reported. Game-based "
            "aptitude cannot be reproduced as MCQs, so it is practised with reasoning questions here."
        ),
        "negative_marks": 0.0,
        "sections": [
            sec("Pseudocode", PL, ["Pseudocode output", "Code output"], 25, 25, "find the output of pseudocode, 4 options"),
            sec("English Communication", VA, ["Synonyms and antonyms", "Reading comprehension", "Sentence correction"], 15, 15, MCQ4),
            sec("Quantitative", Q, ["Percentages", "Averages", "Boats and streams", "Ratio and proportion", "Time and work", "Profit and loss", "Number system"], 15, 20, MCQ4),
            sec("Logical (game-based practice)", LR, ["Number series", "Coding-decoding", "Direction sense"], 10, 12, "reasoning MCQs as practice for game-based tasks"),
        ],
        "sources": [
            src("https://www.hackingthecaseinterview.com/pages/capgemini-online-assessment", "Capgemini Online Assessment: The Complete Guide (Hacking the Case Interview)", "multiple_reports",
                "Lists pseudocode, quantitative aptitude, English, game-based aptitude and behavioural sections; game-based tasks "
                "replace the old MCQ reasoning section."),
            src("https://faceprep.in/article/capgemini-pseudo-code-mcqs-capgemini-pseudo-code-test/", "Capgemini Pseudo Code MCQs (FACE Prep)", "multiple_reports",
                "Pseudocode section: output-prediction MCQs on loops, conditions, recursion and bitwise operators.",
                topic="Pseudocode output", section="Pseudocode"),
            src("https://www.designgurus.io/answers/detail/what-is-the-capgemini-assessment-test-pattern", "What Is the Capgemini Assessment Test Pattern? (Design Gurus)", "multiple_reports",
                "English section reportedly has synonyms/antonyms and short passage comprehension; no negative marking.",
                section="English Communication"),
        ],
    },
    # ------------------------------------------------------------------ Deloitte
    "deloitte": {
        "test_name": "Deloitte NLA online assessment",
        "pattern_verified": False,
        "pattern_notes": (
            "Reported: about 65 MCQs + 2 coding questions in about 90 minutes - English (about 13), aptitude (about 22, "
            "quant + reasoning), technical MCQs (about 30) and coding. Adaptive, no negative marking reported."
        ),
        "negative_marks": 0.0,
        "sections": [
            sec("English", VA, ["Reading comprehension", "Sentence correction", "Error spotting"], 13, 15, MCQ4),
            sec("Quantitative Aptitude", Q, ["Percentages", "Profit and loss", "Time and work", "Pipes and cisterns", "Ratio and proportion", "Averages"], 11, 15, MCQ4),
            sec("Logical Reasoning", LR, ["Seating arrangement", "Direction sense", "Clocks", "Data sufficiency", "Number series"], 11, 15, MCQ4),
            sec("Technical MCQ", CS, ["OOP concepts", "DBMS", "Computer networks", "Operating systems", "Data structures basics"], 30, 30, MCQ4),
            sec("Code Output", PL, ["Code output"], 5, 10, "find the output of a short program"),
        ],
        "sources": [
            src("https://www.placementpreparation.io/deloitte/syllabus-and-test-pattern/", "Deloitte Latest Syllabus and Test Pattern (PlacementPreparation.io)", "multiple_reports",
                "About 67 questions in 90 minutes: English about 13, aptitude about 22, technical MCQs about 30, coding 2."),
            src("https://www.guvi.in/blog/deloitte-nla-guide/", "Deloitte NLA Guide (GUVI)", "multiple_reports",
                "Describes the same sections, an adaptive test and no negative marking.", section="Technical MCQ"),
            src("https://talentbattle.in/deloitte/syllabus-pattern", "Deloitte Consulting NLA (Engineering Track) Pattern (Talent Battle)", "multiple_reports",
                "Engineering track about 90 minutes; some versions combine quant and reasoning into one section.",
                section="Quantitative Aptitude"),
        ],
    },
    # ------------------------------------------------------------------ HCLTech
    "hcltech": {
        "test_name": "HCLTech online assessment",
        "pattern_verified": False,
        "pattern_notes": (
            "Most 2026 guides: 60 questions in 60 minutes, 15 each in quantitative, logical, verbal and technical; "
            "section-wise cut-offs reported; no negative marking. Older drives were longer."
        ),
        "negative_marks": 0.0,
        "sections": [
            sec("Quantitative Aptitude", Q, ["Time and work", "Percentages", "Ratio and proportion", "Probability", "Averages", "Logarithms", "Permutations and combinations"], 15, 15, MCQ4),
            sec("Logical Reasoning", LR, ["Number series", "Coding-decoding", "Blood relations", "Direction sense", "Syllogism", "Data sufficiency"], 15, 15, MCQ4),
            sec("Verbal Ability", VA, ["Error spotting", "Synonyms and antonyms", "Reading comprehension"], 15, 15, MCQ4),
            sec("Technical", CS, ["C programming output", "Data structures basics", "OOP concepts", "Operating systems", "DBMS"], 15, 15, MCQ4),
        ],
        "sources": [
            src("https://faceprep.in/article/hcl-recruitment-test-2026-pattern-and-cutoff/", "HCL Recruitment Test 2026 Pattern and Cutoff (FACE Prep)", "multiple_reports",
                "Four sections of 15 questions (quant, logical, verbal, technical), 60 minutes, reported per-section cut-off, "
                "no negative marking."),
            src("https://www.placementpreparation.io/hcl/recruitment-process/", "HCL Recruitment Process (PlacementPreparation.io)", "multiple_reports",
                "Technical part reported as programming fundamentals in C/C++/Java/Python, OS, DBMS and data structures, "
                "sometimes with 2 coding questions.", section="Technical"),
            src("https://www.designgurus.io/answers/detail/what-is-the-hcltech-assessment-test-pattern", "What Is the HCLTech Assessment Test Pattern? (Design Gurus)", "multiple_reports",
                "Quant focus on arithmetic (percentages, ratios, time-work) with permutations, logarithms and geometry less "
                "frequent.", section="Quantitative Aptitude"),
        ],
    },
    # ------------------------------------------------------------------ NVIDIA
    "nvidia": {
        "test_name": "NVIDIA technical assessment",
        "pattern_verified": False,
        "pattern_notes": (
            "No official description found. Candidate reports describe a HackerRank/CodeSignal test with C/C++ coding, "
            "output-prediction and pointer questions, bit manipulation, and OS / computer-architecture MCQs. No verified "
            "question count or time limit."
        ),
        "negative_marks": 0.0,
        "sections": [
            sec("Programming", PL, ["C programming output", "Bit manipulation", "Pointers and memory"], 10, 20, "C output / bitwise questions"),
            sec("Computer Systems", CS, ["Computer architecture", "Operating systems", "Digital logic"], 10, 15, MCQ4),
            sec("Problem Solving", Q, ["Probability", "Number system", "Permutations and combinations"], 5, 10, MCQ4),
        ],
        "sources": [
            src("https://www.lodely.com/companies/nvidia/online-assessment", "NVIDIA Online Assessment (Lodely)", "multiple_reports",
                "Expect a CodeSignal or HackerRank link; practise bit masks, shifts, popcount and C fundamentals."),
            src("https://leetcode.com/discuss/post/4032849/nvidia-interview-or-off-campus-or-2023/", "Nvidia Interview | Off Campus | 2023 (LeetCode Discuss)", "single_report",
                "One candidate: C++ output questions plus OS and computer-architecture MCQs.", section="Computer Systems"),
            src("https://www.glassdoor.ca/Interview/A-bit-manipulation-question-and-had-to-fix-code-QTN_4123715.htm", "NVIDIA interview question: bit manipulation (Glassdoor)", "single_report",
                "One candidate reports a bit-manipulation task and fixing C code.", topic="Bit manipulation", section="Programming"),
        ],
    },
    # ------------------------------------------------------------------ Godrej
    "godrej": {
        "test_name": "Godrej aptitude assessment",
        "pattern_verified": False,
        "pattern_notes": (
            "Older, unofficial reports: a fast aptitude test of about 40 questions in 15 minutes (quant, logical, verbal) "
            "with negative marking (about 1/4 mark per wrong answer), sometimes followed by a technical test."
        ),
        "negative_marks": 0.25,
        "sections": [
            sec("Quantitative", Q, ["Percentages", "Profit and loss", "Ratio and proportion", "Averages", "Time and work", "Data interpretation"], 15, 6, MCQ4 + "; very short time per question"),
            sec("Logical Reasoning", LR, ["Syllogism", "Seating arrangement", "Direction sense", "Number series"], 13, 5, MCQ4),
            sec("Verbal", VA, ["Reading comprehension", "Error spotting"], 12, 4, MCQ4),
        ],
        "sources": [
            src("https://cpt.hitbullseye.com/Godrej-Test-Pattern.php", "Test Pattern and Selection Procedure of Godrej (Hitbullseye)", "multiple_reports",
                "Aptitude of about 40 questions in 15 minutes mixing quant, logical and verbal; 1/4 negative marking; short "
                "reading-comprehension passages."),
            src("https://www.glassdoor.com/Interview/Godrej-Group-Interview-E157650-RVW1659523.htm", "Godrej Group interview review (Glassdoor)", "single_report",
                "One campus candidate: 40 questions in 15 minutes with negative marking, then a technical aptitude test.",
                section="Quantitative"),
        ],
    },
    # ------------------------------------------------------------------ Amazon
    "amazon": {
        "test_name": "Amazon SDE online assessment",
        "pattern_verified": True,
        "pattern_notes": (
            "Amazon's own OA page: coding assessment (about 70 min), Workstyles assessment (about 15 min), a Work "
            "Simulation for full-time roles (about 60 min) and a short survey. Coding problems are practised here as "
            "data-structure / complexity / code-output MCQs; the Workstyles and simulation parts are not MCQ practice."
        ),
        "negative_marks": 0.0,
        "sections": [
            sec("Coding concepts", PL, ["Code output", "Algorithm complexity"], 8, 20, "concept practice for the coding assessment"),
            sec("Data structures and algorithms", CS, ["Data structures basics", "Graph algorithms", "Dynamic programming"], 8, 20, MCQ4),
        ],
        "sources": [
            src("https://amazon.jobs/content/en/how-we-hire/university/sde-oa", "Online assessment prep for SDE roles (amazon.jobs)", "official",
                "Official: OA has a coding assessment (about 70 min), Workstyles (about 15 min), Work Simulation for "
                "full-time roles (about 60 min) and a feedback survey; internships take about 90 minutes."),
            src("https://igotanoffer.com/en/advice/amazon-online-assessment", "Amazon Online Assessment (IGotAnOffer)", "multiple_reports",
                "Coding problems are mostly easy-medium data structures and algorithms questions.",
                section="Data structures and algorithms"),
            src("https://leetcode.com/discuss/post/8564893/amazon-oa-experience-9-october-2026-by-r-9907/", "Amazon OA Experience - 9 October 2026 (LeetCode Discuss)", "single_report",
                "One recent candidate describes a coding challenge followed by work simulation and work-style survey.",
                section="Coding concepts"),
        ],
    },
    # ------------------------------------------------------------------ Microsoft
    "microsoft": {
        "test_name": "Microsoft online assessment",
        "pattern_verified": False,
        "pattern_notes": (
            "Candidate reports: a Codility (sometimes HackerRank) test with about 2 coding problems in about 100-110 "
            "minutes; some roles add CS-fundamentals MCQs. Practised here as concept and code-output MCQs."
        ),
        "negative_marks": 0.0,
        "sections": [
            sec("Coding concepts", PL, ["Code output", "Algorithm complexity"], 8, 20, "concept practice for the coding problems"),
            sec("CS fundamentals", CS, ["Data structures basics", "Operating systems", "DBMS"], 8, 15, MCQ4),
        ],
        "sources": [
            src("https://psychometric-success.com/aptitude-tests/test-types/microsoft-oa-codility-test", "Microsoft OA Codility Test Guide (Psychometric Success)", "multiple_reports",
                "Microsoft's coding OA runs on Codility and focuses on algorithms and data structures."),
            src("https://www.1point3acres.com/interview/thread/1042975", "Microsoft New Graduate Online Assessment Experience (1Point3Acres)", "single_report",
                "One new-grad candidate: 2 questions in 100 minutes.", section="Coding concepts"),
            src("https://www.designgurus.io/answers/detail/what-is-microsoft-online-assessment", "What Is the Microsoft Online Assessment? (Design Gurus)", "multiple_reports",
                "Some OAs include CS-fundamentals and aptitude MCQs alongside coding.", section="CS fundamentals"),
        ],
    },
    # ------------------------------------------------------------------ Google
    "google": {
        "test_name": "Google online assessment",
        "pattern_verified": False,
        "pattern_notes": (
            "Candidate reports: 2 coding problems in about 90 minutes (easy-medium to medium-hard; arrays, strings, "
            "hashing, greedy, DP, graphs). Google does not publish the format. Practised here as concept MCQs."
        ),
        "negative_marks": 0.0,
        "sections": [
            sec("Coding concepts", PL, ["Code output", "Algorithm complexity"], 8, 20, "concept practice for the coding problems"),
            sec("Data structures and algorithms", CS, ["Data structures basics", "Graph algorithms", "Dynamic programming"], 8, 20, MCQ4),
        ],
        "sources": [
            src("https://igotanoffer.com/blogs/tech/google-online-assessment", "Google Online Assessment (IGotAnOffer)", "multiple_reports",
                "Remote test of about 2 LeetCode-style questions in about 90 minutes before the technical screen."),
            src("https://www.educative.io/blog/google-online-assessment", "Google online assessment: what to expect (Educative)", "multiple_reports",
                "Topics reported: arrays, strings, hashing, greedy, recursion, dynamic programming and graphs.",
                section="Data structures and algorithms"),
            src("https://www.1point3acres.com/interview/thread/1094703", "Google Early Career Online Assessment with Two Coding Problems (1Point3Acres)", "single_report",
                "One candidate: two coding problems, one easier and one much harder.", section="Coding concepts"),
        ],
    },
}

# ---------------------------------------------------------------- documented topics (29 Nov 2026)
# Har source page dobara padh ke dekha ki woh KAUNSE topics naam se list karta hai. Sirf wahi topics yahan hain
# (company ke topic map ke naam me). Jo page nahi khula (HTTP 403 / domain nahi mila) uski list khaali hai.
# Authentic auto-generation sirf un topics pe chalta hai jinhe koi official / multiple_reports source list kare.
TOPICS_ACCESSED = date(2026, 11, 29)

DOCUMENTED_TOPICS = {
    # TCS
    "https://www.tcsion.com/hub/national-qualifier-test/cognitive-ability/": [
        "Number system", "Elementary statistics", "Data interpretation", "Reading comprehension"],
    "https://prepinsta.com/tcs-nqt/syllabus/": [
        "Number system", "LCM and HCF", "Ages", "Mixtures and alligations", "Averages", "Percentages",
        "Permutations and combinations", "Probability", "Profit and loss", "Ratio and proportion",
        "Time, speed and distance", "Time and work", "Data interpretation", "Elementary statistics", "Number series",
        "Seating arrangement", "Blood relations", "Direction sense", "Syllogism", "Sentence completion"],
    "https://www.faceprep.in/article/tcs-exam-pattern/": [
        "Percentages", "Profit and loss", "Time and work", "Time, speed and distance", "Ratio and proportion",
        "Permutations and combinations", "Probability", "Data interpretation", "Number system", "Sentence completion",
        "Error spotting", "Reading comprehension", "Number series", "Seating arrangement", "Blood relations",
        "Direction sense", "Syllogism"],
    # Infosys
    "https://www.placementpreparation.io/infosys/syllabus-and-test-pattern/": [
        "Syllogism", "Coding-decoding", "Blood relations", "Data sufficiency", "Direction sense", "Seating arrangement",
        "Number series", "Time, speed and distance", "Time and work", "Permutations and combinations", "Probability",
        "Profit and loss", "Ratio and proportion", "Averages", "Data interpretation", "Sentence completion",
        "Error spotting", "Reading comprehension", "Pseudocode output"],
    "https://unstop.com/blog/infosys-exam-pattern/amp": [
        "Time, speed and distance", "Probability", "Permutations and combinations", "Time and work", "Blood relations",
        "Direction sense", "Syllogism", "Data sufficiency", "Reading comprehension", "Sentence correction"],
    # Accenture
    "https://www.placementpreparation.io/accenture/syllabus-and-test-pattern/": [
        "Synonyms and antonyms", "Sentence correction", "Reading comprehension", "Sentence completion", "Number series",
        "Coding-decoding", "MS Office basics", "Pseudocode output", "Computer networks", "Network security",
        "Cloud fundamentals"],
    "https://www.designgurus.io/answers/detail/what-is-the-accenture-assessment-test-pattern": [
        "Reading comprehension", "Sentence correction", "Synonyms and antonyms", "Blood relations", "Number series",
        "Pseudocode output", "Computer networks", "MS Office basics", "Cloud fundamentals"],
    # Cognizant
    "https://www.placementpreparation.io/cognizant-genc/syllabus-and-test-pattern/": [
        "Number system", "Percentages", "Time and work", "Time, speed and distance", "Profit and loss", "Averages",
        "Number series", "Seating arrangement", "Blood relations", "Direction sense", "Error spotting",
        "Reading comprehension", "OOP concepts", "SQL queries"],
    "https://unstop.com/blog/cognizant-genc-exam-pattern/amp": [
        "Percentages", "Profit and loss", "Time and work", "Number series", "Reading comprehension"],
    "https://www.faceprep.in/article/cognizant-aptitude-questions-for-cognizant-aptitude-test-2019/": [
        "Number system", "Number series", "Time, speed and distance", "Time and work", "Profit and loss",
        "Coding-decoding", "Seating arrangement", "Blood relations", "Reading comprehension"],
    # Wipro
    "https://faceprep.in/article/wipro-nlth-2026-registration-dates-and-test-pattern/": [
        "Profit and loss", "Ratio and proportion", "Simple interest", "Time, speed and distance", "Time and work",
        "Number system", "Permutations and combinations", "Probability", "Coding-decoding", "Blood relations",
        "Direction sense", "Syllogism", "Seating arrangement", "Reading comprehension", "Synonyms and antonyms",
        "Sentence completion", "Error spotting", "Code output", "Data structures basics"],
    "https://www.designgurus.io/answers/detail/what-is-the-wipro-elite-nth-test-pattern": [
        "Ratio and proportion", "Time and work", "Time, speed and distance", "Profit and loss",
        "Permutations and combinations", "Coding-decoding", "Blood relations", "Direction sense",
        "Synonyms and antonyms", "Error spotting", "Reading comprehension"],
    # Capgemini
    "https://faceprep.in/article/capgemini-pseudo-code-mcqs-capgemini-pseudo-code-test/": ["Pseudocode output"],
    # Deloitte
    "https://www.placementpreparation.io/deloitte/syllabus-and-test-pattern/": [
        "Averages", "Ratio and proportion", "Profit and loss", "Time and work", "Data sufficiency", "Error spotting",
        "Reading comprehension", "DBMS", "Computer networks", "Operating systems"],
    "https://www.guvi.in/blog/deloitte-nla-guide/": [
        "Percentages", "Profit and loss", "Ratio and proportion", "Averages", "Time and work", "Number series",
        "Direction sense", "Seating arrangement", "Reading comprehension", "Sentence correction", "OOP concepts", "DBMS",
        "Operating systems", "Computer networks", "Data structures basics"],
    "https://talentbattle.in/deloitte/syllabus-pattern": [
        "Averages", "Percentages", "Time and work", "Data sufficiency", "Number series", "Error spotting",
        "Sentence correction", "Reading comprehension", "OOP concepts", "DBMS", "Operating systems",
        "Data structures basics", "Computer networks"],
    # HCLTech
    "https://faceprep.in/article/hcl-recruitment-test-2026-pattern-and-cutoff/": [
        "Time and work", "Probability", "Permutations and combinations", "Number series", "Coding-decoding",
        "Direction sense", "Syllogism", "Data sufficiency", "Reading comprehension", "Synonyms and antonyms",
        "Data structures basics", "OOP concepts", "Operating systems", "DBMS", "C programming output"],
    "https://www.placementpreparation.io/hcl/recruitment-process/": ["Percentages"],
    "https://www.designgurus.io/answers/detail/what-is-the-hcltech-assessment-test-pattern": [
        "Percentages", "Ratio and proportion", "Averages", "Time and work", "Probability", "Number series",
        "Blood relations", "Syllogism", "Synonyms and antonyms", "Reading comprehension", "OOP concepts", "DBMS",
        "Operating systems"],
    # NVIDIA
    "https://www.lodely.com/companies/nvidia/online-assessment": ["Bit manipulation", "Pointers and memory"],
    # Godrej
    "https://cpt.hitbullseye.com/Godrej-Test-Pattern.php": [
        "Time and work", "Percentages", "Profit and loss", "Data interpretation", "Seating arrangement",
        "Reading comprehension"],
    # Microsoft
    "https://psychometric-success.com/aptitude-tests/test-types/microsoft-oa-codility-test": [
        "Data structures basics", "Operating systems", "DBMS"],
    "https://www.designgurus.io/answers/detail/what-is-microsoft-online-assessment": [
        "Data structures basics", "Algorithm complexity"],
    # Google
    "https://www.educative.io/blog/google-online-assessment": [
        "Dynamic programming", "Graph algorithms", "Data structures basics"],
    # Amazon (new official source below)
    "https://atoz.amazon/en-us/jobs/hiring-process/interview-prep/software-development-topics": ["Data structures basics"],
    # Capgemini (new source below)
    "https://www.placementpreparation.io/capgemini/syllabus-and-test-pattern/": [
        "Pseudocode output", "Synonyms and antonyms", "Reading comprehension"],
}

EXTRA_SOURCES = {
    "amazon": [
        src("https://atoz.amazon/en-us/jobs/hiring-process/interview-prep/software-development-topics",
            "Software development interview topics (Amazon)", "official",
            "Official Amazon page listing the technical areas for software development hiring: programming language, "
            "data structures, algorithms, coding, object-oriented design, databases, distributed computing, operating "
            "systems, internet topics and general machine learning.", accessed=TOPICS_ACCESSED),
    ],
    "capgemini": [
        src("https://www.placementpreparation.io/capgemini/syllabus-and-test-pattern/",
            "Capgemini Latest Syllabus and Test Pattern (PlacementPreparation.io)", "multiple_reports",
            "Round 1: about 40 technical and pseudocode MCQs in 40 minutes (programming fundamentals, OOP, DBMS, OS, "
            "networks, pseudocode tracing) and an English test of about 30 questions in 30 minutes (grammar, synonyms "
            "and antonyms, reading comprehension, sentence arrangement), then game-based and behavioural tests.",
            accessed=TOPICS_ACCESSED),
    ],
}

for _slug, _pattern in PATTERNS.items():
    _pattern["sources"] += EXTRA_SOURCES.get(_slug, [])
    for _s in _pattern["sources"]:
        _s["topics"] = list(DOCUMENTED_TOPICS.get(_s["url"], []))
        if _s["topic"] and _s["topic"] not in _s["topics"]:
            _s["topics"].insert(0, _s["topic"])  # a topic-specific source documents its own topic


def documented_topics(slug: str, strong_only: bool = True) -> set[str]:
    """Topics of this company named by its (official / multiple_reports) sources."""
    return {t for s in PATTERNS[slug]["sources"] if not strong_only or s["confidence"] in ("official", "multiple_reports")
            for t in s["topics"]}


NEW_COMPANIES = {
    "amazon": {"name": "Amazon", "official_careers_url": "https://amazon.jobs",
               "description": "Amazon - technology company; SDE hiring starts with an online assessment."},
    "microsoft": {"name": "Microsoft", "official_careers_url": "https://careers.microsoft.com",
                  "description": "Microsoft - software company; graduate hiring commonly begins with a coding assessment."},
    "google": {"name": "Google", "official_careers_url": "https://www.google.com/about/careers/applications/",
               "description": "Google - technology company; early-career roles may begin with an online coding assessment."},
}
