# ===== Yeh file kya karti hai =====
# Sample data: original practice questions (khud likhe hue, kisi paper se copy nahi).
# Company tag ka matlab: us company ki taiyari ke liye useful - 'us company ne pucha' nahi.

"""Seed data: ORIGINAL practice questions written for PrepForge AI.

None of these are past recruitment questions, leaked papers or copyrighted
material. Company tags mean "useful for practising for this company's
publicly described test areas", not "asked by this company".
"""

# 3 companies ki info. Pattern sirf practice pattern hai.
COMPANIES = [
    {
        "slug": "tcs",
        "name": "TCS",
        "description": "Tata Consultancy Services - large IT services company that recruits freshers at scale.",
        "official_careers_url": "https://www.tcs.com/careers",
        "pattern_notes": (
            "Practice pattern only: numerical ability, verbal ability, reasoning and programming "
            "sections. Check the official TCS careers portal for the current test structure."
        ),
    },
    {
        "slug": "infosys",
        "name": "Infosys",
        "description": "Infosys - IT services and consulting company with campus and off-campus hiring.",
        "official_careers_url": "https://www.infosys.com/careers",
        "pattern_notes": (
            "Practice pattern only: logical reasoning, quantitative aptitude, verbal ability and "
            "pseudocode/programming logic. Verify the current format on the official careers site."
        ),
    },
    {
        "slug": "accenture",
        "name": "Accenture",
        "description": "Accenture - professional services company hiring freshers for technology roles.",
        "official_careers_url": "https://www.accenture.com/in-en/careers",
        "pattern_notes": (
            "Practice pattern only: cognitive ability (verbal, reasoning) and technical assessment "
            "(CS fundamentals, programming). Verify on the official careers site."
        ),
    },
]


# MCQ question banane ka shortcut.
def mcq(text, topic, category, difficulty, options, correct, explanation, company=None, tags=()):
    return {
        "question_text": text,
        "topic": topic,
        "category": category,
        "difficulty": difficulty,
        "question_type": "mcq",
        "options": options,
        "correct_option_index": correct,
        "explanation": explanation,
        "company": company,
        "tags": list(tags),
    }


# Numeric answer wala question banane ka shortcut.
def num(text, topic, category, difficulty, answer, explanation, tolerance=0.01, company=None, tags=()):
    return {
        "question_text": text,
        "topic": topic,
        "category": category,
        "difficulty": difficulty,
        "question_type": "numeric",
        "numeric_answer": answer,
        "numeric_tolerance": tolerance,
        "explanation": explanation,
        "company": company,
        "tags": list(tags),
    }


# Interview (likh ke/bol ke) wala question - explanation me key points.
def subj(text, topic, category, difficulty, key_points, company=None, tags=()):
    return {
        "question_text": text,
        "topic": topic,
        "category": category,
        "difficulty": difficulty,
        "question_type": "subjective",
        "explanation": key_points,
        "company": company,
        "tags": list(tags),
    }


NA, QA, LR, VA, DI, PL, CS, UX = (
    "numerical_ability",
    "quantitative_aptitude",
    "logical_reasoning",
    "verbal_ability",
    "data_interpretation",
    "programming_logic",
    "cs_fundamentals",
    "ui_ux_design",
)

SALES = "Units sold by a company: 2021 = 400, 2022 = 500, 2023 = 450, 2024 = 600."
CLASS = "In a class of 40 students, 16 like cricket, 12 like football and 8 like both."

# Saare questions, category wise.
QUESTIONS = [
    # ---------------- Numerical ability ----------------
    mcq("What is 15% of 240?", "Percentages", NA, "easy", ["32", "36", "38", "40"], 1,
        "15% of 240 = 0.15 x 240 = 36.", company="tcs"),
    mcq("What is 3/4 + 5/8?", "Fractions", NA, "easy", ["11/8", "8/12", "15/32", "1/2"], 0,
        "3/4 = 6/8, so 6/8 + 5/8 = 11/8.", company="tcs"),
    mcq("What is the LCM of 12 and 18?", "LCM and HCF", NA, "easy", ["36", "72", "6", "54"], 0,
        "12 = 2^2 x 3, 18 = 2 x 3^2. LCM = 2^2 x 3^2 = 36."),
    mcq("What is the HCF of 84 and 126?", "LCM and HCF", NA, "medium", ["21", "42", "14", "63"], 1,
        "84 = 2^2 x 3 x 7, 126 = 2 x 3^2 x 7. HCF = 2 x 3 x 7 = 42.", company="tcs"),
    mcq("What is the square root of 1764?", "Squares and roots", NA, "easy", ["38", "42", "44", "48"], 1,
        "42 x 42 = 1764."),
    num("Compute 125 x 16.", "Multiplication", NA, "easy", 2000,
        "125 x 16 = 125 x 8 x 2 = 1000 x 2 = 2000.", company="tcs"),
    num("If 7x = 91, what is x?", "Linear equations", NA, "easy", 13, "x = 91 / 7 = 13."),
    mcq("What is the sum of the first 20 natural numbers?", "Series", NA, "easy", ["190", "200", "210", "220"], 2,
        "Sum = n(n+1)/2 = 20 x 21 / 2 = 210.", company="tcs"),

    # ---------------- Quantitative aptitude ----------------
    mcq("An article bought for Rs 800 is sold for Rs 920. What is the profit percentage?", "Profit and loss", QA,
        "easy", ["12%", "15%", "18%", "20%"], 1, "Profit = 120. Profit % = 120/800 x 100 = 15%.", company="infosys"),
    mcq("A 150 m long train passes a pole in 10 seconds. What is its speed in km/h?", "Time, speed and distance",
        QA, "medium", ["45", "50", "54", "60"], 2,
        "Speed = 150/10 = 15 m/s = 15 x 18/5 = 54 km/h.", company="infosys"),
    mcq("A can finish a job in 12 days and B in 18 days. Working together, how long will they take?",
        "Time and work", QA, "medium", ["7.2 days", "7.5 days", "6 days", "8 days"], 0,
        "Combined rate = 1/12 + 1/18 = 5/36 per day, so time = 36/5 = 7.2 days."),
    num("What is the simple interest on Rs 5000 at 8% per annum for 3 years (in Rs)?", "Simple interest", QA,
        "easy", 1200, "SI = P x R x T / 100 = 5000 x 8 x 3 / 100 = 1200.", company="infosys"),
    mcq("The ages of A and B are in the ratio 3:5 and their sum is 48. What is B's age?", "Ratio and proportion",
        QA, "easy", ["18", "24", "30", "32"], 2, "Total parts = 8, one part = 6, B = 5 x 6 = 30."),
    mcq("What is the compound interest on Rs 10,000 at 10% per annum for 2 years, compounded annually?",
        "Compound interest", QA, "medium", ["Rs 2000", "Rs 2100", "Rs 2200", "Rs 2050"], 1,
        "Amount = 10000 x 1.1^2 = 12100, so CI = 2100.", company="infosys"),
    mcq("The average of 5 numbers is 24. If the number 40 is removed, what is the average of the rest?",
        "Averages", QA, "easy", ["18", "20", "22", "21"], 1, "Sum = 120. New sum = 80, average = 80/4 = 20."),
    mcq("The price of a commodity rises by 25%. By what percent must consumption fall to keep spending the same?",
        "Percentages", QA, "medium", ["20%", "25%", "15%", "22.5%"], 0,
        "Reduction = 25/(100+25) x 100 = 20%."),
    num("Pipe A fills a tank in 6 hours and pipe B empties it in 9 hours. With both open, how many hours to fill it?",
        "Pipes and cisterns", QA, "medium", 18, "Net rate = 1/6 - 1/9 = 1/18 per hour, so 18 hours."),
    mcq("Two fair dice are rolled. What is the probability that the sum is 7?", "Probability", QA, "medium",
        ["1/6", "1/12", "5/36", "7/36"], 0, "Favourable pairs: (1,6),(2,5),(3,4),(4,3),(5,2),(6,1) = 6 of 36 = 1/6."),

    # ---------------- Logical reasoning ----------------
    mcq("Find the next term: 2, 6, 12, 20, 30, ?", "Number series", LR, "easy", ["40", "42", "44", "36"], 1,
        "Terms are n(n+1): 1x2, 2x3, 3x4, 4x5, 5x6, next 6x7 = 42.", company="infosys"),
    num("Find the next term: 3, 9, 27, 81, ?", "Number series", LR, "easy", 243, "Each term is multiplied by 3."),
    mcq("If CODE is written as DPEF, how is BOOK written?", "Coding-decoding", LR, "easy",
        ["CPPL", "CQQL", "BPPL", "CPPM"], 0, "Each letter is shifted forward by one: B->C, O->P, O->P, K->L.",
        company="infosys"),
    mcq("A is B's brother. C is A's mother. D is C's father. How is D related to B?", "Blood relations", LR,
        "medium", ["Grandfather", "Uncle", "Father", "Brother"], 0,
        "C is the mother of A and B; D is C's father, so D is B's grandfather."),
    mcq("Statements: All roses are flowers. Some flowers are red. Conclusions: I. Some roses are red. "
        "II. Some flowers are roses. Which follow?", "Syllogism", LR, "medium",
        ["Only I follows", "Only II follows", "Both follow", "Neither follows"], 1,
        "II follows by conversion of 'All roses are flowers'. I does not necessarily follow.", company="infosys"),
    mcq("Which is the odd one out: 27, 64, 100, 125?", "Classification", LR, "easy", ["27", "64", "100", "125"], 2,
        "27, 64 and 125 are perfect cubes; 100 is not."),
    mcq("You face north, turn right, turn right again, then turn left. Which direction do you face?",
        "Direction sense", LR, "easy", ["North", "South", "East", "West"], 2,
        "North -> right = East -> right = South -> left = East."),
    num("Ravi is 7th from the left and 12th from the right in a row. How many people are in the row?",
        "Ranking", LR, "easy", 18, "Total = 7 + 12 - 1 = 18.", company="infosys"),
    mcq("What is the angle between the hour and minute hands of a clock at 3:30?", "Clocks", LR, "medium",
        ["75 degrees", "90 degrees", "60 degrees", "105 degrees"], 0,
        "Hour hand = 3x30 + 30x0.5 = 105 deg, minute hand = 180 deg. Difference = 75 deg."),

    # ---------------- Verbal ability ----------------
    mcq("Choose the synonym of 'Abundant'.", "Synonyms", VA, "easy", ["Scarce", "Plentiful", "Rare", "Limited"], 1,
        "Abundant means existing in large quantities: plentiful.", company="accenture"),
    mcq("Choose the antonym of 'Transparent'.", "Antonyms", VA, "easy", ["Clear", "Opaque", "Visible", "Bright"], 1,
        "Opaque means not allowing light through - the opposite of transparent."),
    mcq("Fill in the blank: 'Neither of the candidates ___ prepared.'", "Subject-verb agreement", VA, "medium",
        ["are", "is", "were", "have"], 1, "'Neither of' takes a singular verb: 'is'.", company="accenture"),
    mcq("Fill in the blank: 'She has been working here ___ 2019.'", "Prepositions", VA, "easy",
        ["for", "since", "from", "by"], 1, "Use 'since' with a point in time."),
    mcq("Which sentence is grammatically correct?", "Error spotting", VA, "easy",
        ["He doesn't know the answer.", "He don't knows the answer.", "He not know the answer.",
         "He didn't knew the answer."], 0, "Third person singular uses 'doesn't' + base verb.", company="accenture"),
    mcq("One word for 'a person who speaks two languages fluently':", "One-word substitution", VA, "easy",
        ["Bilingual", "Polyglot", "Linguist", "Translator"], 0,
        "Bilingual = two languages. Polyglot = many languages."),
    mcq("What does the idiom 'break the ice' mean?", "Idioms", VA, "easy",
        ["To start a conversation in a social setting", "To destroy something", "To feel cold",
         "To end a friendship"], 0, "It means to ease initial awkwardness and start talking.", company="accenture"),
    mcq("Choose the antonym of 'Diligent'.", "Antonyms", VA, "easy", ["Lazy", "Careful", "Hardworking", "Smart"], 0,
        "Diligent means hardworking; the opposite is lazy."),

    # ---------------- Data interpretation ----------------
    mcq(f"{SALES} What is the percentage increase in units sold from 2021 to 2022?", "Growth rates", DI, "easy",
        ["20%", "25%", "30%", "15%"], 1, "(500 - 400)/400 x 100 = 25%."),
    num(f"{SALES} What is the average number of units sold per year?", "Averages", DI, "easy", 487.5,
        "(400 + 500 + 450 + 600)/4 = 1950/4 = 487.5."),
    mcq(f"{SALES} In which year did sales fall compared with the previous year?", "Trend reading", DI, "easy",
        ["2022", "2023", "2024", "None"], 1, "Sales fell from 500 (2022) to 450 (2023)."),
    mcq(f"{SALES} 2024 sales are approximately what percentage of the four-year total?", "Percentages", DI,
        "medium", ["About 26%", "About 31%", "About 35%", "About 40%"], 1, "600/1950 x 100 = 30.8%, about 31%."),
    num(f"{CLASS} How many students like neither sport?", "Sets and Venn diagrams", DI, "medium", 20,
        "Like at least one = 16 + 12 - 8 = 20, so neither = 40 - 20 = 20."),
    mcq(f"{CLASS} How many students like only football?", "Sets and Venn diagrams", DI, "easy",
        ["4", "8", "12", "6"], 0, "Only football = 12 - 8 = 4."),

    # ---------------- Programming logic ----------------
    mcq("What is printed?\nx = 5\nx += 3\nx *= 2\nprint(x)", "Python basics", PL, "easy", ["13", "16", "10", "11"], 1,
        "x becomes 8, then 16.", company="tcs"),
    mcq("What is printed?\nfor i in range(1, 10, 3):\n    print(i, end=' ')", "Loops", PL, "easy",
        ["1 4 7", "1 3 6 9", "1 4 7 10", "0 3 6 9"], 0, "range(1, 10, 3) gives 1, 4, 7 (10 is excluded)."),
    num("Pseudocode: a = 10, b = 3. Output a % b + a // b (// is integer division).", "Operators", PL, "easy", 4,
        "10 % 3 = 1 and 10 // 3 = 3, so 1 + 3 = 4.", company="infosys"),
    mcq("What is the worst-case time complexity of binary search on a sorted array?", "Complexity", PL, "easy",
        ["O(n)", "O(log n)", "O(n log n)", "O(1)"], 1, "Each step halves the search space."),
    num("f(n) = n if n <= 1, else f(n-1) + f(n-2). What is f(6)?", "Recursion", PL, "medium", 8,
        "Sequence: f(0)=0, 1, 1, 2, 3, 5, f(6)=8.", company="tcs"),
    mcq("In C, what is the value of a after: int a = 7 / 2;", "C basics", PL, "easy", ["3", "3.5", "4", "0"], 0,
        "Integer division truncates toward zero: 3."),
    mcq("In Python, what is len([1, [2, 3], 4])?", "Python basics", PL, "easy", ["2", "3", "4", "5"], 1,
        "The nested list counts as one element: 3 elements."),
    mcq("Which data structure works on the LIFO principle?", "Data structures", PL, "easy",
        ["Queue", "Stack", "Array", "Linked list"], 1, "Stack: Last In, First Out.", company="infosys"),

    # ---------------- CS fundamentals ----------------
    mcq("Which normal form removes partial dependencies on a composite key?", "DBMS", CS, "medium",
        ["1NF", "2NF", "3NF", "BCNF"], 1, "2NF requires no non-key attribute to depend on part of a composite key.",
        company="accenture"),
    mcq("Which statement about a primary key is true?", "DBMS", CS, "easy",
        ["It uniquely identifies each row and cannot be NULL", "It can contain duplicate values",
         "A table can have many primary keys", "It must be a text column"], 0,
        "A primary key is unique and NOT NULL; a table has at most one."),
    mcq("Which OSI layer is responsible for routing packets between networks?", "Computer networks", CS, "easy",
        ["Transport", "Network", "Data Link", "Session"], 1, "The Network layer (layer 3) handles routing.",
        company="accenture"),
    mcq("Which of these is NOT one of the necessary conditions for deadlock?", "Operating systems", CS, "medium",
        ["Mutual exclusion", "Hold and wait", "Preemption", "Circular wait"], 2,
        "The condition is NO preemption. Allowing preemption can prevent deadlock."),
    mcq("Which SQL command is a DDL command that removes all rows while keeping the table structure?", "SQL", CS,
        "medium", ["DELETE", "DROP", "TRUNCATE", "REMOVE"], 2,
        "TRUNCATE is DDL and removes all rows; DROP removes the table; DELETE is DML.", company="accenture"),
    mcq("What is the default port for HTTPS?", "Computer networks", CS, "easy", ["80", "443", "21", "22"], 1,
        "HTTPS uses 443; HTTP uses 80."),
    mcq("Which OOP feature lets a class have several methods with the same name but different parameters?", "OOP",
        CS, "easy", ["Overriding", "Overloading", "Encapsulation", "Abstraction"], 1,
        "That is method overloading (compile-time polymorphism).", company="accenture"),
    mcq("What does virtual memory mainly allow?", "Operating systems", CS, "medium",
        ["Programs to use more memory than the physical RAM", "Faster CPU clock speeds",
         "Unlimited disk storage", "Running without an operating system"], 0,
        "Virtual memory maps a large address space onto RAM plus disk."),
    mcq("Which CPU scheduling algorithm can cause starvation of long processes?", "Operating systems", CS, "medium",
        ["Round Robin", "First Come First Served", "Shortest Job First", "None of these"], 2,
        "SJF keeps favouring short jobs, so long jobs may wait indefinitely."),

    # ---------------- Interview questions (subjective) ----------------
    subj("Explain the difference between a process and a thread.", "Operating systems", "technical", "medium",
         "Key points: process = independent program with own address space; threads share the process's memory; "
         "context switching cost; communication (IPC vs shared memory); example such as browser tabs."),
    subj("What happens when you type a URL into a browser and press Enter?", "Computer networks", "technical",
         "medium", "Key points: DNS lookup, TCP connection, TLS handshake for HTTPS, HTTP request/response, "
         "rendering HTML/CSS/JS, caching."),
    subj("Explain the four pillars of object-oriented programming with an example.", "OOP", "technical", "easy",
         "Key points: encapsulation, abstraction, inheritance, polymorphism, each with a concrete example."),
    subj("What is the difference between INNER JOIN, LEFT JOIN, RIGHT JOIN and FULL OUTER JOIN?", "DBMS",
         "technical", "medium", "Key points: which rows each join keeps, NULLs for unmatched rows, a small example."),
    subj("How does a hash map work internally, and what happens on a collision?", "Data structures", "technical",
         "hard", "Key points: hash function, buckets, collision handling (chaining/open addressing), load factor "
         "and resizing, average O(1) vs worst case."),
    subj("What is the difference between an array and a linked list? When would you choose each?",
         "Data structures", "technical", "easy",
         "Key points: contiguous memory vs nodes, O(1) indexing vs O(n), insertion/deletion costs, cache locality."),
    subj("Explain what a REST API is and describe the common HTTP methods.", "Web development", "technical", "easy",
         "Key points: resources and URLs, statelessness, GET/POST/PUT/PATCH/DELETE, status codes, idempotency."),
    subj("What is database indexing and what are its trade-offs?", "DBMS", "technical", "medium",
         "Key points: faster reads via B-tree, slower writes, extra storage, choosing columns, composite indexes."),
    subj("Explain the difference between stack and heap memory.", "Programming", "technical", "medium",
         "Key points: automatic vs dynamic allocation, lifetime, size limits, speed, memory leaks."),
    subj("How do you use Git branches when working in a team?", "Tools", "technical", "easy",
         "Key points: feature branches, pull requests, code review, merge vs rebase, resolving conflicts."),
    subj("Tell me about yourself.", "Introduction", "hr", "easy",
         "Key points: short education summary, 1-2 relevant projects/skills, what you are looking for. "
         "Keep it to about 1-2 minutes."),
    subj("Why do you want to join our company?", "Motivation", "hr", "easy",
         "Key points: specific research about the company, link to your skills and goals, avoid generic answers."),
    subj("Where do you see yourself in five years?", "Career goals", "hr", "easy",
         "Key points: realistic growth, skills you want to build, alignment with the role."),
    subj("What are your strengths and weaknesses?", "Self-awareness", "hr", "easy",
         "Key points: strengths with evidence; a genuine weakness and what you are doing to improve it."),
    subj("Are you comfortable relocating or working in shifts if required?", "Flexibility", "hr", "easy",
         "Key points: honest answer, any constraints stated politely, willingness to discuss."),
    subj("Describe a time you worked in a team and faced a disagreement. How did you handle it?", "Teamwork",
         "behavioural", "medium", "Key points: use STAR (Situation, Task, Action, Result); show listening, "
         "compromise and outcome."),
    subj("Tell me about a time you failed and what you learned from it.", "Learning from failure", "behavioural",
         "medium", "Key points: STAR structure, ownership, concrete lesson, what you do differently now."),
    subj("Describe a situation where you had to learn something new quickly.", "Learning agility", "behavioural",
         "medium", "Key points: STAR; resources used; how you checked your understanding; result."),
    subj("Tell me about a time you had to meet a tight deadline.", "Time management", "behavioural", "medium",
         "Key points: STAR; prioritisation; communication; result and reflection."),
    subj("How would you handle a team member who repeatedly misses deadlines?", "People management", "managerial",
         "medium", "Key points: private conversation, understand causes, set clear expectations, support, "
         "follow-up, escalate fairly if needed."),
    subj("How do you prioritise tasks when everything seems urgent?", "Prioritisation", "managerial", "medium",
         "Key points: impact vs urgency, clarify with stakeholders, communicate trade-offs, timeboxing."),
    subj("A client asks for a significant change late in a project. How would you respond?",
         "Stakeholder management", "managerial", "hard",
         "Key points: understand the need, assess impact on scope/time/cost, discuss options, document the "
         "agreed change."),
    # ---------------- UI/UX design (UI/UX designer role) ----------------
    mcq("According to Fitts's law, the time needed to click or tap a target mainly depends on:", "Usability principles",
        UX, "easy", ["The target's colour and label", "The distance to the target and the target's size",
                     "The number of items on the page", "The user's familiarity with the brand"], 1,
        "Fitts's law: movement time grows with distance and shrinks as the target gets bigger, so important "
        "actions should be large and close to where the pointer or thumb already is."),
    mcq("Hick's law says that the time to make a decision increases with:", "Usability principles", UX, "easy",
        ["The number and complexity of choices", "Screen resolution", "The size of buttons", "Page load time"], 0,
        "More (and more complex) options mean longer decision time; group, prioritise or progressively reveal choices."),
    mcq("Jakob's law suggests that designers should:", "Usability principles", UX, "medium",
        ["Always invent new interaction patterns", "Follow conventions users already know from other products",
         "Show every feature on the first screen", "Use as few colours as possible"], 1,
        "Users spend most of their time on other sites and apps, so they expect yours to work the same way."),
    mcq("A spinner shown while a file uploads mainly applies which of Nielsen's usability heuristics?",
        "Usability principles", UX, "easy",
        ["Aesthetic and minimalist design", "Visibility of system status", "Recognition rather than recall",
         "Help and documentation"], 1,
        "Visibility of system status: keep users informed about what is going on through timely feedback."),
    mcq("Under WCAG 2.x level AA, what is the minimum contrast ratio for normal-size body text?", "Accessibility",
        UX, "medium", ["3:1", "4.5:1", "7:1", "2:1"], 1,
        "WCAG AA needs at least 4.5:1 for normal text and 3:1 for large text; 7:1 is the AAA level."),
    mcq("A form shows invalid fields only by turning their border red. What is the main accessibility problem?",
        "Accessibility", UX, "medium",
        ["Red borders load slowly", "Colour alone is used to convey information",
         "The form has too many fields", "Red is not allowed in forms"], 1,
        "WCAG 'Use of Color': colour must not be the only signal. Add an icon and a text error message as well."),
    mcq("Apple's Human Interface Guidelines recommend a minimum tappable area of about:", "Accessibility", UX, "easy",
        ["24 x 24 pt", "32 x 32 pt", "44 x 44 pt", "64 x 64 pt"], 2,
        "Apple recommends at least 44 x 44 pt hit targets (Material Design suggests 48 x 48 dp)."),
    mcq("Which Gestalt principle explains why items placed close together are seen as one group?",
        "Visual design", UX, "easy", ["Similarity", "Closure", "Proximity", "Continuity"], 2,
        "Proximity: elements near each other are perceived as related, so spacing alone can group content."),
    mcq("Using spacing values such as 8, 16, 24 and 32 px across a product is an example of:", "Visual design", UX,
        "easy", ["An 8-point spacing system", "A colour palette", "A typographic scale", "A breakpoint"], 0,
        "An 8-point grid keeps spacing and sizes in multiples of 8 for consistent rhythm across screens."),
    mcq("In Atomic Design, a search form built from a label, a text input and a button is best described as:",
        "Design systems", UX, "medium", ["An atom", "A molecule", "An organism", "A template"], 1,
        "Atoms are single elements (label, input, button); a small group working together as a unit is a molecule."),
    mcq("What is the main purpose of a design system?", "Design systems", UX, "easy",
        ["To replace user research", "To provide reusable components, patterns and guidelines for consistent products",
         "To store final marketing assets", "To track bugs in the product"], 1,
        "A design system is a shared source of components, tokens and usage rules that keeps products consistent."),
    mcq("The four phases of the Double Diamond design process are:", "Design process", UX, "medium",
        ["Plan, Build, Test, Ship", "Discover, Define, Develop, Deliver", "Empathise, Ideate, Code, Launch",
         "Research, Sketch, Mock, Handoff"], 1,
        "Discover and Define explore and narrow the problem; Develop and Deliver explore and narrow the solution."),
    mcq("Why are low-fidelity wireframes usually made early in a project?", "Design process", UX, "easy",
        ["They are the final hand-off to developers", "They test structure and flow quickly and are cheap to change",
         "They show exact colours and fonts", "They replace usability testing"], 1,
        "Low-fidelity wireframes focus on layout and flow, so ideas can be compared and changed before visual polish."),
    mcq("'Design for the smallest screen first, then enhance for larger screens' describes:", "Design process", UX,
        "easy", ["Graceful degradation", "Mobile-first design", "Skeuomorphism", "Pixel-perfect design"], 1,
        "Mobile-first starts with the core content on small screens and progressively adds layout for larger ones."),
    mcq("Which research method is best for deciding how content should be grouped in a site's navigation?",
        "Information architecture", UX, "medium", ["Card sorting", "Eye tracking", "A/B testing", "Heatmaps"], 0,
        "In card sorting participants group topics in a way that makes sense to them, which informs the IA."),
    mcq("Tree testing is used to check:", "Information architecture", UX, "medium",
        ["Visual appeal of the home page", "Whether users can find items in a navigation structure without any UI",
         "Page load performance", "Brand recall"], 1,
        "Tree testing gives users a text-only hierarchy and tasks, measuring the findability of the IA itself."),
    mcq("A persona in UX design is:", "User research", UX, "easy",
        ["A real customer's personal profile", "A fictional, research-based archetype of a key user group",
         "A marketing slogan", "The product owner's opinion of the user"], 1,
        "Personas summarise goals, needs and behaviours found in research so the team designs for real patterns."),
    mcq("The four quadrants of a classic empathy map are:", "User research", UX, "medium",
        ["Says, Thinks, Does, Feels", "Who, What, When, Where", "Goals, Tasks, Tools, Pains",
         "Plan, Do, Check, Act"], 0,
        "An empathy map captures what the user says, thinks, does and feels to build shared understanding."),
    mcq("Jakob Nielsen's research suggests that a small qualitative usability test with about 5 users typically:",
        "User research", UX, "medium",
        ["Finds no useful problems", "Uncovers most of the usability problems in that round",
         "Is statistically significant for conversion", "Replaces analytics"], 1,
        "Five users find most problems in one round; run several small rounds and iterate rather than one big test."),
    mcq("The System Usability Scale (SUS) is:", "User research", UX, "hard",
        ["A 10-item questionnaire giving a usability score from 0 to 100", "An accessibility checker",
         "A page speed metric", "A 5-point colour contrast scale"], 0,
        "SUS has 10 alternating positive/negative statements; responses convert to a 0-100 score (about 68 is average)."),
    mcq("Two versions of a sign-up page are shown to randomly split live traffic to compare conversion. This is:",
        "User research", UX, "easy", ["Card sorting", "A/B testing", "A cognitive walkthrough", "A diary study"], 1,
        "A/B testing compares variants with real users at scale, measuring which performs better on a metric."),
    mcq("A visual cue that shows how an element can be used (for example, a raised button that looks pressable) is "
        "called:", "Interaction design", UX, "easy",
        ["A signifier (affordance cue)", "A breakpoint", "A wireframe", "A persona"], 0,
        "Affordances are the possible actions; signifiers are the cues that communicate them to the user."),
    mcq("A 'Cancel subscription' link hidden in tiny grey text while 'Keep my plan' is a large button is an example of:",
        "Interaction design", UX, "medium",
        ["Progressive disclosure", "A dark pattern", "Responsive design", "Microcopy"], 1,
        "Dark patterns trick or pressure users into choices against their interest; ethical design avoids them."),
    mcq("Showing only basic settings first and revealing advanced ones on demand is called:", "Interaction design",
        UX, "easy", ["Progressive disclosure", "Skeuomorphism", "Information scent", "Gamification"], 0,
        "Progressive disclosure reduces complexity by deferring rarely used options until the user needs them."),
    subj("Walk me through your design process for a recent project.", "Portfolio and case study", UX, "easy",
         "Key points: the problem and users; research done; how insights shaped ideas; iterations (low to high "
         "fidelity); testing and what changed; measurable outcome; what you would do differently."),
    subj("A stakeholder wants a feature that your user research says users do not need. How do you handle it?",
         "Stakeholder management", UX, "medium",
         "Key points: understand the stakeholder's goal; share evidence (quotes, data); propose a small test or "
         "alternative; agree on success metrics; document the decision."),
    subj("How would you redesign a checkout flow that has a high drop-off rate?", "Design process", UX, "hard",
         "Key points: find where users drop (funnel analytics, recordings); talk to users; hypotheses (forced "
         "sign-up, hidden costs, long forms); reduce steps, guest checkout, clear totals; A/B test; track conversion."),
    subj("How do you make sure your designs are accessible?", "Accessibility", UX, "medium",
         "Key points: WCAG contrast, not colour alone, focus states and keyboard order, labels and alt text, "
         "touch target sizes, readable type, testing with screen readers and real users with disabilities."),
    subj("How do you measure whether a design change was successful?", "User research", UX, "medium",
         "Key points: define goals up front; task success, time on task, error rate, SUS; business metrics "
         "(conversion, retention); qualitative feedback; compare against a baseline."),
    subj("How do you hand off designs to developers and keep the build close to the design?", "Design systems", UX,
         "medium", "Key points: shared components and tokens, annotated specs and states (empty, error, loading), "
         "early involvement of developers, design QA, a living design system."),
    subj("Tell me about a design decision you changed because of user research.", "User research", UX, "medium",
         "Key points: STAR; what you believed before; the research method (interviews, usability test, analytics); "
         "what you found; what you changed; the measurable result."),
    subj("How would you run a usability test for a new mobile onboarding flow?", "User research", UX, "medium",
         "Key points: goal and tasks; recruit about 5 representative users; prototype; think-aloud; observe "
         "without leading; note task success and problems; fix and test again in small rounds."),
    subj("How do you prioritise which usability problems to fix first?", "Design process", UX, "medium",
         "Key points: severity (frequency, impact, persistence); business goals; effort; quick wins vs big fixes; "
         "agree with product and engineering; re-test after fixing."),
    subj("Explain the difference between UX design and UI design.", "Design process", UX, "easy",
         "Key points: UX covers the whole experience (research, flows, information architecture, usability); UI "
         "covers the visual and interactive layer (layout, type, colour, components); both overlap and need each "
         "other; give an example."),
    subj("How do you design for both mobile and desktop?", "Interaction design", UX, "medium",
         "Key points: mobile-first content priority; responsive layouts and breakpoints; touch targets vs mouse; "
         "navigation patterns per device; test on real devices."),
    subj("A developer says your design is too hard to build in the time available. What do you do?",
         "Stakeholder management", UX, "medium",
         "Key points: understand the constraint; separate must-haves from nice-to-haves; propose a simpler "
         "version that keeps the user goal; agree a follow-up plan; keep the relationship collaborative."),
    subj("How do you create and use personas without them becoming stereotypes?", "User research", UX, "hard",
         "Key points: base them on real research data; focus on goals, needs and behaviours rather than "
         "demographics; keep them few; revisit with new data; use them to make decisions, not as decoration."),
    subj("Pick an app you use every day. What is one UX problem in it and how would you fix it?",
         "Portfolio and case study", UX, "easy",
         "Key points: describe the user and the task; the specific problem and why it hurts; evidence or "
         "heuristic it breaks; a concrete fix; how you would test that the fix works."),
]

# Practice test templates (sections + time + marking).
TEMPLATES = [
    {
        "name": "TCS-style Aptitude Practice",
        "company": "tcs",
        "description": "Practice set covering numerical ability, verbal ability, reasoning and programming logic.",
        "sections": [
            {"name": "Numerical Ability", "category": NA, "num_questions": 8, "duration_seconds": 900},
            {"name": "Verbal Ability", "category": VA, "num_questions": 6, "duration_seconds": 600},
            {"name": "Reasoning Ability", "category": LR, "num_questions": 6, "duration_seconds": 600},
            {"name": "Programming Logic", "category": PL, "num_questions": 5, "duration_seconds": 600},
        ],
        "marks_correct": 1.0,
        "negative_marks": 0.0,
    },
    {
        "name": "Infosys-style Aptitude Practice",
        "company": "infosys",
        "description": "Practice set covering logical reasoning, quantitative aptitude, verbal ability and pseudocode.",
        "sections": [
            {"name": "Logical Reasoning", "category": LR, "num_questions": 8, "duration_seconds": 900},
            {"name": "Quantitative Aptitude", "category": QA, "num_questions": 8, "duration_seconds": 900},
            {"name": "Verbal Ability", "category": VA, "num_questions": 6, "duration_seconds": 600},
            {"name": "Pseudocode", "category": PL, "num_questions": 5, "duration_seconds": 600},
        ],
        "marks_correct": 1.0,
        "negative_marks": 0.0,
    },
    {
        "name": "Accenture-style Cognitive & Technical Practice",
        "company": "accenture",
        "description": "Practice set covering verbal ability, reasoning and CS fundamentals.",
        "sections": [
            {"name": "Verbal Ability", "category": VA, "num_questions": 6, "duration_seconds": 600},
            {"name": "Reasoning", "category": LR, "num_questions": 6, "duration_seconds": 600},
            {"name": "CS Fundamentals", "category": CS, "num_questions": 8, "duration_seconds": 900},
        ],
        "marks_correct": 1.0,
        "negative_marks": 0.0,
    },
    {
        "name": "UI/UX Designer Practice",
        "company": None,
        "description": "Usability principles, accessibility, user research, visual and interaction design.",
        "sections": [
            {"name": "UI/UX Design", "category": UX, "num_questions": 15, "duration_seconds": 900},
        ],
        "marks_correct": 1.0,
        "negative_marks": 0.0,
    },
    {
        "name": "Quick Mixed Aptitude (negative marking)",
        "company": None,
        "description": "Short timed drill with -0.25 for each wrong answer.",
        "sections": [
            {"name": "Quantitative", "category": QA, "num_questions": 5, "duration_seconds": 420},
            {"name": "Data Interpretation", "category": DI, "num_questions": 4, "duration_seconds": 360},
        ],
        "marks_correct": 1.0,
        "negative_marks": 0.25,
    },
]

_PY = (
    "import sys\n\n\n"
    "def main():\n"
    "    data = sys.stdin.read().split()  # all tokens (use sys.stdin.read().split('\\n') for whole lines)\n"
    "    # Example: n = int(data[0]); a = list(map(int, data[1:1 + n]))\n"
    "    # TODO: write your solution and print the answer\n\n\n"
    "main()\n"
)
_C = (
    "#include <stdio.h>\n#include <stdlib.h>\n#include <string.h>\n\n"
    "int main(void) {\n"
    "    /* Example: int n; scanf(\"%d\", &n); */\n"
    "    /* TODO: write your solution and print the answer */\n"
    "    return 0;\n}\n"
)
_CPP = (
    "#include <bits/stdc++.h>\nusing namespace std;\n\n"
    "int main() {\n"
    "    ios::sync_with_stdio(false);\n    cin.tie(nullptr);\n\n"
    "    // Example: int n; cin >> n; vector<long long> a(n); for (auto& x : a) cin >> x;\n"
    "    // TODO: write your solution and print the answer\n"
    "    return 0;\n}\n"
)
_JAVA = (
    "import java.io.*;\nimport java.util.*;\n\n"
    "public class Main {\n"
    "    public static void main(String[] args) throws IOException {\n"
    "        BufferedReader br = new BufferedReader(new InputStreamReader(System.in));\n"
    "        // Example: int n = Integer.parseInt(br.readLine().trim());\n"
    "        //          StringTokenizer st = new StringTokenizer(br.readLine());\n"
    "        // TODO: write your solution and print the answer\n"
    "    }\n}\n"
)
# Har language ka starting code.
STARTER = {"python": _PY, "c": _C, "cpp": _CPP, "java": _JAVA}

# Coding problems ab app/coding_bank me hain (50 authentic + 50 AI-generated, sab solver-verified).
