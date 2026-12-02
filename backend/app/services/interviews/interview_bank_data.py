# ===== Yeh file kya karti hai =====
# Interview question bank ka CONTENT (MCQ question bank se alag).
#   AUTHENTIC: commonly asked interview questions jo public interview-prep pages pe documented hain (source link
#              ke saath). Question hamare apne shabdon me hai.
#   AI_WRITTEN: AI ke likhe original interview questions (HR / behavioural / managerial / UI-UX).
#   TECH_CONCEPTS + TECH_PATTERNS: naye technical AI questions banane ke liye (concept x question style).
# Har question ke saath "key points" hain - interviewer answer ko inhi se compare karta hai.

"""Content for the interview question bank: authentic (sourced) questions and AI material."""

from __future__ import annotations

SRC = {
    "dbms": ("GeeksforGeeks · Commonly asked DBMS interview questions",
             "https://www.geeksforgeeks.org/commonly-asked-dbms-interview-questions/"),
    "sql": ("GeeksforGeeks · SQL interview questions", "https://www.geeksforgeeks.org/sql-interview-questions/"),
    "os": ("GeeksforGeeks · Commonly asked operating systems interview questions",
           "https://www.geeksforgeeks.org/commonly-asked-operating-systems-interview-questions/"),
    "oop": ("GeeksforGeeks · OOPs interview questions", "https://www.geeksforgeeks.org/oops-interview-questions/"),
    "cn": ("GeeksforGeeks · Networking interview questions",
           "https://www.geeksforgeeks.org/networking-interview-questions/"),
    "ds": ("GeeksforGeeks · Commonly asked data structure interview questions",
           "https://www.geeksforgeeks.org/commonly-asked-data-structure-interview-questions-set-1/"),
    "java": ("GeeksforGeeks · Java interview questions", "https://www.geeksforgeeks.org/java-interview-questions/"),
    "hr": ("GeeksforGeeks · HR interview questions", "https://www.geeksforgeeks.org/hr-interview-questions/"),
    "indeed_top": ("Indeed · Top interview questions and answers",
                   "https://www.indeed.com/career-advice/interviewing/top-interview-questions-and-answers"),
    "behav": ("GeeksforGeeks · Behavioral interview questions",
              "https://www.geeksforgeeks.org/behavioral-interview-questions/"),
    "coursera_behav": ("Coursera · Behavioral interview questions",
                       "https://www.coursera.org/articles/behavioral-interview-questions"),
    "amazon_lp": ("Amazon · Leadership Principles", "https://www.amazon.jobs/content/en/our-workplace/leadership-principles"),
    "star": ("Indeed · The STAR interview response technique",
             "https://www.indeed.com/career-advice/interviewing/how-to-use-the-star-interview-response-technique"),
    "mgr": ("Coursera · Interview questions for managers", "https://www.coursera.org/articles/interview-questions-for-managers"),
    "mgmt": ("Indeed · Management interview questions",
             "https://www.indeed.com/career-advice/interviewing/management-interview-questions"),
    "ixd": ("Interaction Design Foundation · UX design", "https://www.interaction-design.org/literature/topics/ux-design"),
    "nng_heur": ("Nielsen Norman Group · 10 usability heuristics", "https://www.nngroup.com/articles/ten-usability-heuristics/"),
    "nng_methods": ("Nielsen Norman Group · UX research cheat sheet", "https://www.nngroup.com/articles/ux-research-cheat-sheet/"),
    "nng_5": ("Nielsen Norman Group · Why you only need to test with 5 users",
              "https://www.nngroup.com/articles/why-you-only-need-to-test-with-5-users/"),
    "nng_persona": ("Nielsen Norman Group · Personas", "https://www.nngroup.com/articles/persona/"),
    "nng_cards": ("Nielsen Norman Group · Card sorting", "https://www.nngroup.com/articles/card-sorting-definition/"),
    "nng_tree": ("Nielsen Norman Group · Tree testing", "https://www.nngroup.com/articles/tree-testing/"),
    "nng_empathy": ("Nielsen Norman Group · Empathy mapping", "https://www.nngroup.com/articles/empathy-mapping/"),
    "nng_pd": ("Nielsen Norman Group · Progressive disclosure", "https://www.nngroup.com/articles/progressive-disclosure/"),
    "w3_contrast": ("W3C · WCAG 2.1 Contrast (minimum)",
                    "https://www.w3.org/WAI/WCAG21/Understanding/contrast-minimum.html"),
    "dd": ("Design Council · The Double Diamond", "https://www.designcouncil.org.uk/our-resources/the-double-diamond/"),
}

# (category, topic, difficulty, question, key points, source key)
AUTHENTIC: list[tuple[str, str, str, str, str, str]] = [
    # ---------------- technical
    ("technical", "DBMS", "medium", "What is normalization? Explain 1NF, 2NF and 3NF with a small example.",
     "Removes redundancy and update/insert/delete anomalies. 1NF: atomic values, no repeating groups. 2NF: 1NF + no "
     "partial dependency on part of a composite key. 3NF: 2NF + no transitive dependency (non-key -> non-key).", "dbms"),
    ("technical", "DBMS", "easy", "What are the ACID properties of a database transaction? Explain each with a bank-transfer example.",
     "Atomicity: all or nothing. Consistency: valid state to valid state, constraints hold. Isolation: concurrent "
     "transactions do not see each other's partial work. Durability: committed data survives crashes (logs).", "dbms"),
    ("technical", "DBMS", "easy", "What is the difference between a primary key, a unique key and a foreign key?",
     "Primary key: unique + not null, one per table, identifies a row. Unique key: unique values, can allow NULL, "
     "many per table. Foreign key: refers to another table's key, enforces referential integrity.", "dbms"),
    ("technical", "DBMS", "medium", "What is an index in a database? How does it make queries faster, and what does it cost?",
     "Data structure (usually B-tree/B+ tree) for fast lookup instead of a full scan. Faster reads/filters/joins; "
     "slower inserts/updates, extra storage. Clustered vs non-clustered. Index columns used in WHERE/JOIN.", "dbms"),
    ("technical", "SQL", "easy", "What is the difference between INNER JOIN, LEFT JOIN, RIGHT JOIN and FULL OUTER JOIN?",
     "INNER: only matching rows. LEFT: all left rows + matches (NULL otherwise). RIGHT: all right rows + matches. "
     "FULL OUTER: all rows from both, NULLs where no match.", "sql"),
    ("technical", "SQL", "easy", "What is the difference between DELETE, TRUNCATE and DROP?",
     "DELETE: removes chosen rows (WHERE), logged row by row, can roll back, triggers fire. TRUNCATE: removes all "
     "rows fast, keeps table structure, resets identity. DROP: removes the table itself (structure + data).", "sql"),
    ("technical", "SQL", "easy", "What is the difference between WHERE and HAVING in SQL?",
     "WHERE filters rows before grouping and cannot use aggregates. HAVING filters groups after GROUP BY and can use "
     "aggregates like COUNT/SUM. Example: departments with more than 5 employees.", "sql"),
    ("technical", "Operating systems", "easy", "What is the difference between a process and a thread?",
     "Process: independent program in execution with its own address space. Threads: run inside a process, share "
     "memory/resources, own stack and registers. Threads are cheaper to create/switch but need synchronization.", "os"),
    ("technical", "Operating systems", "medium", "What is a deadlock? What are the four necessary conditions, and how can deadlocks be handled?",
     "Processes wait forever for each other's resources. Conditions: mutual exclusion, hold and wait, no preemption, "
     "circular wait. Handling: prevention (break a condition), avoidance (Banker's algorithm), detection + recovery.", "os"),
    ("technical", "Operating systems", "medium", "What is virtual memory? How does paging work?",
     "Gives each process a large logical address space backed by RAM + disk. Memory is split into fixed-size pages "
     "and frames; page table maps them; page fault loads a page from disk; TLB caches translations.", "os"),
    ("technical", "Operating systems", "medium", "What is thrashing in an operating system and how can it be reduced?",
     "System spends more time swapping pages than executing because processes lack enough frames (high page-fault "
     "rate). Reduce by working-set model, page-fault-frequency control, lowering multiprogramming, more RAM.", "os"),
    ("technical", "Operating systems", "medium", "What is the difference between a mutex and a semaphore?",
     "Mutex: lock with ownership, one thread in the critical section, the owner unlocks. Semaphore: counter allowing "
     "up to N concurrent users; binary vs counting; used for signalling (producer-consumer).", "os"),
    ("technical", "Operating systems", "medium", "Compare the FCFS, SJF and Round Robin CPU scheduling algorithms.",
     "FCFS: simple, convoy effect. SJF: minimum average waiting time, needs burst estimate, can starve long jobs. "
     "Round Robin: time quantum, fair and responsive; quantum size trades overhead vs response time.", "os"),
    ("technical", "OOP", "easy", "What are the four pillars of object-oriented programming? Give an example of each.",
     "Encapsulation (data + methods, hide state), abstraction (expose what, hide how), inheritance (reuse via is-a), "
     "polymorphism (same interface, different behaviour: overloading/overriding).", "oop"),
    ("technical", "OOP", "easy", "What is the difference between method overloading and method overriding?",
     "Overloading: same name, different parameters, same class, resolved at compile time. Overriding: subclass "
     "redefines a parent method with the same signature, resolved at runtime (dynamic dispatch).", "oop"),
    ("technical", "OOP", "medium", "What is the difference between an abstract class and an interface? When would you use each?",
     "Abstract class: can have state, constructors and implemented methods; single inheritance. Interface: a "
     "contract, a class can implement many. Use abstract class for shared base code, interface for capabilities.", "oop"),
    ("technical", "OOP", "easy", "What is a constructor? What types of constructors are there, and can a constructor be private?",
     "Special method that initialises an object, same name as class, no return type. Default, parameterised, copy. "
     "Private constructor prevents outside creation (singleton, factory/utility classes).", "oop"),
    ("technical", "Computer networks", "easy", "Explain the seven layers of the OSI model with one protocol for each.",
     "Physical, Data link (Ethernet), Network (IP), Transport (TCP/UDP), Session, Presentation (TLS/encoding), "
     "Application (HTTP, DNS). Each layer serves the one above.", "cn"),
    ("technical", "Computer networks", "easy", "What is the difference between TCP and UDP? Give a use case for each.",
     "TCP: connection-oriented, reliable, ordered, flow/congestion control (web, email). UDP: connectionless, no "
     "guarantees, low overhead and latency (video calls, gaming, DNS).", "cn"),
    ("technical", "Computer networks", "medium", "What happens when you type a URL into a browser and press Enter?",
     "DNS lookup (cache, resolver), TCP handshake, TLS handshake for HTTPS, HTTP request, server processing, "
     "response, browser parses HTML, loads CSS/JS/images, renders the page.", "cn"),
    ("technical", "Computer networks", "easy", "What is DNS and how does a DNS lookup work?",
     "Maps domain names to IP addresses. Browser/OS cache -> recursive resolver -> root -> TLD -> authoritative "
     "server; answers cached by TTL. Record types: A, AAAA, CNAME, MX.", "cn"),
    ("technical", "Computer networks", "easy", "What is the difference between HTTP and HTTPS?",
     "HTTPS is HTTP over TLS: encryption, integrity and server authentication with certificates. Default ports 80 "
     "vs 443. Protects against eavesdropping and tampering.", "cn"),
    ("technical", "Data structures", "easy", "What is the difference between an array and a linked list? When would you choose each?",
     "Array: contiguous, O(1) index access, costly insert/delete in the middle, fixed or amortised resize. Linked "
     "list: nodes with pointers, O(1) insert/delete at a known node, O(n) access, extra memory.", "ds"),
    ("technical", "Data structures", "easy", "What is the difference between a stack and a queue? Give real-world uses of each.",
     "Stack: LIFO (push/pop) - undo, function calls, bracket matching. Queue: FIFO (enqueue/dequeue) - scheduling, "
     "BFS, print queue. Both O(1) operations.", "ds"),
    ("technical", "Data structures", "medium", "How does a hash table work, and how are collisions handled?",
     "Hash function maps keys to buckets for O(1) average lookup. Collisions: chaining (lists per bucket) or open "
     "addressing (linear/quadratic probing, double hashing). Load factor and resizing; worst case O(n).", "ds"),
    ("technical", "Data structures", "medium", "What is a binary search tree? What are the time complexities of search and insert?",
     "Left subtree smaller, right subtree larger. Search/insert/delete O(h): O(log n) when balanced, O(n) when "
     "skewed. Inorder traversal gives sorted order. Balanced variants: AVL, red-black.", "ds"),
    ("technical", "Data structures", "medium", "Explain BFS and DFS. When would you use each?",
     "BFS: level by level with a queue, shortest path in unweighted graphs. DFS: goes deep with a stack/recursion, "
     "used for cycle detection, topological sort, connected components. Both O(V + E).", "ds"),
    ("technical", "Java", "easy", "What is the difference between JDK, JRE and JVM?",
     "JVM runs bytecode (platform-specific, JIT, garbage collection). JRE = JVM + libraries to run programs. JDK = "
     "JRE + development tools (javac, debugger).", "java"),
    ("technical", "Java", "medium", "Why are Strings immutable in Java? When would you use StringBuilder instead?",
     "Immutability enables the string pool, thread safety, safe hashing (HashMap keys) and security. Repeated "
     "concatenation creates many objects; StringBuilder is mutable and efficient in loops (StringBuffer is synchronised).", "java"),
    # ---------------- hr
    ("hr", "Introduction", "easy", "Tell me about yourself.",
     "Short, structured: present (degree, focus), past (projects/internships with results), future (why this role). "
     "1-2 minutes, relevant to the job, no full life story.", "hr"),
    ("hr", "Motivation", "easy", "Why do you want to join our company?",
     "Shows research: products, values, recent news, training/growth. Links own skills and goals to the company. "
     "Avoid only salary or brand name.", "hr"),
    ("hr", "Self-awareness", "easy", "What are your strengths and weaknesses?",
     "Strengths relevant to the role with evidence. A real weakness that is not critical for the job, plus concrete "
     "steps taken to improve it. Honest, not a disguised strength.", "indeed_top"),
    ("hr", "Career goals", "easy", "Where do you see yourself in five years?",
     "Realistic growth inside the field/company: deeper skills, more responsibility, possibly leading. Shows "
     "commitment and learning; aligned with the role.", "hr"),
    ("hr", "Fit", "easy", "Why should we hire you?",
     "Match between job needs and own skills with proof (projects, results), attitude to learn, what is unique. "
     "Confident but not arrogant.", "indeed_top"),
    ("hr", "Flexibility", "easy", "Are you willing to relocate or work in shifts if the project needs it?",
     "Honest answer; show flexibility and understanding of business needs; mention any genuine constraints politely.", "hr"),
    ("hr", "Compensation", "medium", "What are your salary expectations?",
     "Research the range for the role; for freshers, the company's standard package is fine; focus on learning and "
     "role; give a range if pushed; stay flexible.", "indeed_top"),
    ("hr", "Projects", "easy", "Tell me about your final-year project. What was your own contribution?",
     "Problem, approach, tech stack, own role clearly separated from the team's, challenges and how they were solved, "
     "results/learning.", "hr"),
    ("hr", "Company knowledge", "easy", "What do you know about our company?",
     "Business areas, key clients/products, size, recent achievements, culture/values; connect it to why you applied.", "hr"),
    ("hr", "Closing", "easy", "Do you have any questions for us?",
     "Always ask 1-2 thoughtful questions: training, team, day-to-day work, growth, technologies. Avoid only salary "
     "or leave questions.", "indeed_top"),
    ("hr", "Stress", "easy", "How do you handle pressure or stressful situations?",
     "Calm approach: prioritise, break work down, communicate early; a real example with the outcome.", "indeed_top"),
    ("hr", "Motivation", "easy", "What motivates you to do your best work?",
     "Genuine drivers (learning, solving problems, impact, team success) with a short example; linked to the role.", "hr"),
    # ---------------- behavioural
    ("behavioural", "Teamwork", "medium", "Tell me about a time you disagreed with a teammate. How did you resolve it?",
     "STAR answer: situation, the disagreement, listening to their view, using data/discussion, compromise or "
     "escalation, positive outcome and relationship kept.", "behav"),
    ("behavioural", "Learning from failure", "medium", "Describe a time you failed at something. What did you learn?",
     "Real failure owned without blaming others, what went wrong, concrete lesson, how it changed later behaviour.", "coursera_behav"),
    ("behavioural", "Time management", "medium", "Tell me about a time you had to meet a very tight deadline.",
     "Prioritisation, planning, cutting scope sensibly, communication with stakeholders, result delivered; STAR.", "behav"),
    ("behavioural", "Ownership", "medium", "Describe a situation where you took ownership of a problem that was not strictly yours.",
     "Amazon 'Ownership': noticed the problem, acted beyond role, long-term thinking, measurable result.", "amazon_lp"),
    ("behavioural", "Feedback", "medium", "Tell me about a time you received critical feedback. What did you do with it?",
     "Listened without being defensive, clarified, made a concrete change, showed improvement afterwards.", "coursera_behav"),
    ("behavioural", "Learning agility", "medium", "Tell me about a time you had to learn something new very quickly.",
     "Amazon 'Learn and Be Curious': what had to be learned, method (docs, mentors, small experiments), how fast it "
     "was applied, result.", "amazon_lp"),
    ("behavioural", "Customer focus", "medium", "Describe a time you went out of your way to help a user or customer.",
     "Amazon 'Customer Obsession': understood the user's real need, extra effort, impact on the user, feedback.", "amazon_lp"),
    ("behavioural", "Decision making", "hard", "Tell me about a decision you had to make with incomplete information.",
     "Amazon 'Bias for Action': what was known/unknown, risk assessment, reversible vs irreversible, decision, "
     "outcome, what you would change.", "amazon_lp"),
    ("behavioural", "Courage", "hard", "Tell me about a time you disagreed with a senior person, such as a manager or professor.",
     "Amazon 'Have Backbone; Disagree and Commit': respectful challenge with data, listened, then committed fully to "
     "the final decision.", "amazon_lp"),
    ("behavioural", "Simplification", "medium", "Describe a time you made a process simpler or more efficient.",
     "Amazon 'Invent and Simplify': the old process, the idea, how it was tested/adopted, measurable improvement.", "amazon_lp"),
    ("behavioural", "Teamwork", "medium", "Tell me about a team project where one member was not contributing. What did you do?",
     "Private conversation to understand why, offered help or re-split tasks, involved the guide only if needed, "
     "project completed; STAR.", "star"),
    ("behavioural", "Prioritisation", "medium", "Describe a time you had to handle several priorities at once.",
     "How tasks were listed and ranked (urgency/impact), communication about trade-offs, tools used, outcome.", "star"),
    # ---------------- managerial
    ("managerial", "People management", "medium", "How would you handle a team member who keeps missing deadlines?",
     "Private conversation to find the cause, clear expectations, support/resources, follow-up plan with check-ins, "
     "escalate or document if no improvement; fair and respectful.", "mgmt"),
    ("managerial", "Prioritisation", "medium", "How do you prioritise when everything seems urgent?",
     "Clarify impact and deadlines with stakeholders, urgent/important matrix, agree on order, communicate trade-offs, "
     "re-check regularly.", "mgr"),
    ("managerial", "Delegation", "medium", "How do you decide what to delegate and to whom?",
     "Match tasks to skills and growth goals, clear outcome and deadline, give authority, check in without "
     "micromanaging, keep accountability.", "mgr"),
    ("managerial", "Stakeholders", "hard", "A client changes the requirements one week before delivery. What do you do?",
     "Understand the change and why, assess impact on scope/time/quality, present options (phase it, extend, trade "
     "features), agree in writing, re-plan with the team.", "mgmt"),
    ("managerial", "Motivation", "medium", "How do you keep a team motivated during a long, difficult project?",
     "Clear purpose, small milestones and recognition, remove blockers, listen to concerns, fair workload, celebrate wins.", "mgr"),
    ("managerial", "Conflict", "medium", "How would you resolve a conflict between two members of your team?",
     "Hear both sides privately, focus on facts and shared goals, facilitate a joint conversation, agree on actions, follow up.", "mgmt"),
    ("managerial", "Leadership", "easy", "How would you describe your leadership style?",
     "A named style with an example (e.g. situational/servant), adapting to people, how decisions are made, results.", "mgr"),
    ("managerial", "Feedback", "medium", "How do you give difficult feedback to someone on your team?",
     "Private, timely, specific behaviour + impact (SBI), listen to their side, agree next steps, follow up, balanced tone.", "mgmt"),
    # ---------------- ui/ux
    ("ui_ux_design", "Design process", "easy", "Walk me through your design process on a recent project.",
     "Understand users and goals (research), define the problem, ideate, prototype, test with users, iterate; "
     "mention collaboration and how decisions were validated.", "ixd"),
    ("ui_ux_design", "Usability", "medium", "Name Nielsen's usability heuristics you use most and give an example of each.",
     "e.g. visibility of system status, match with the real world, user control and freedom, consistency, error "
     "prevention, recognition over recall; each with a concrete UI example.", "nng_heur"),
    ("ui_ux_design", "User research", "medium", "How do you choose which user research method to use?",
     "Depends on the question: attitudinal vs behavioural, qualitative vs quantitative, product stage. Interviews, "
     "usability tests, surveys, analytics, A/B tests.", "nng_methods"),
    ("ui_ux_design", "User research", "medium", "How many users do you need for a usability test, and why?",
     "About 5 users find most usability problems in qualitative testing; run several small rounds and iterate; "
     "quantitative studies need more users.", "nng_5"),
    ("ui_ux_design", "Fundamentals", "easy", "What is the difference between UX design and UI design?",
     "UX: the whole experience - research, flows, information architecture, usability. UI: the visual and "
     "interactive layer - layout, typography, colour, components. They overlap and work together.", "ixd"),
    ("ui_ux_design", "User research", "easy", "What is a persona and how do you create a useful one?",
     "Fictional but research-based representation of a user group: goals, needs, behaviours, pain points; built from "
     "real research data, used to guide decisions; avoid stereotypes.", "nng_persona"),
    ("ui_ux_design", "Information architecture", "medium", "What is card sorting and when would you use it?",
     "Users group topics into categories to reveal their mental model; open vs closed sorts; used to design "
     "navigation and information architecture.", "nng_cards"),
    ("ui_ux_design", "Accessibility", "medium", "How do you make sure your designs are accessible?",
     "WCAG: text contrast at least 4.5:1, don't rely on colour alone, keyboard access, focus states, alt text, "
     "touch target size, test with assistive tech.", "w3_contrast"),
    ("ui_ux_design", "Interaction design", "medium", "What is progressive disclosure? Give an example.",
     "Show only essential options first and reveal advanced ones on request; reduces complexity and errors (e.g. "
     "'Advanced settings').", "nng_pd"),
    ("ui_ux_design", "Design process", "easy", "Explain the Double Diamond design process.",
     "Discover (diverge on the problem), Define (converge on the problem), Develop (diverge on solutions), Deliver "
     "(converge, test, launch).", "dd"),
    ("ui_ux_design", "Information architecture", "medium", "What is tree testing and how is it different from card sorting?",
     "Tree testing evaluates an existing hierarchy by asking users to find items in a text-only tree; card sorting "
     "helps create the hierarchy.", "nng_tree"),
    ("ui_ux_design", "User research", "easy", "What is an empathy map and how do you use it?",
     "Captures what users say, think, do and feel from research; builds shared understanding; feeds personas and "
     "problem statements.", "nng_empathy"),
]

# AI-written originals for the non-technical categories: (category, topic, difficulty, question, key points)
AI_WRITTEN: list[tuple[str, str, str, str, str]] = [
    # ---------------- hr
    ("hr", "Career change", "medium", "Your degree is in a different branch. Why are you choosing a career in software?",
     "Genuine reason, steps already taken (courses, projects), transferable skills, commitment."),
    ("hr", "Academics", "medium", "Your marks dipped in one semester. What happened, and what did you change afterwards?",
     "Honest short reason, no excuses, concrete changes, improved results later."),
    ("hr", "Learning", "easy", "How do you keep your technical skills up to date outside the classroom?",
     "Specific habits: projects, courses, docs, communities, coding practice; a recent example of something learned."),
    ("hr", "Preferences", "medium", "Would you prefer to work in a product company or a service company? Why?",
     "Understands both models; honest preference tied to learning goals; shows flexibility for the current role."),
    ("hr", "Achievement", "easy", "What is the achievement you are most proud of so far?",
     "Specific achievement, own contribution, difficulty overcome, measurable result, why it matters."),
    ("hr", "Self-awareness", "easy", "How would your friends or teammates describe you?",
     "Two or three honest traits backed by short examples; relevant to teamwork."),
    ("hr", "Commitment", "medium", "The role has a service agreement for the first two years. How do you feel about that?",
     "Understands the reason (training investment), honest about commitment, focus on growth."),
    ("hr", "Gap", "medium", "You took a gap year after graduation. How did you use that time?",
     "Honest reason, productive activities (skills, exams, family responsibility), what was learned, ready now."),
    ("hr", "Ethics", "medium", "You find that a teammate copied code from the internet without permission. What would you do?",
     "Check licence/policy, talk to the teammate first, fix or attribute, escalate only if needed, integrity."),
    ("hr", "Work style", "easy", "Do you prefer working alone or in a team?",
     "Comfortable with both; examples of each; adapts to what the task needs."),
    ("hr", "Criticism", "easy", "How do you react when someone criticises your work in front of others?",
     "Stay calm and professional, listen for valid points, discuss details privately, improve."),
    ("hr", "Goals", "easy", "What does a successful first year in this job look like to you?",
     "Learn the stack and processes, deliver tasks reliably, get good feedback, own a small module, build relationships."),
    ("hr", "Decision", "medium", "You have two job offers. What factors will you use to choose between them?",
     "Learning and growth, role and technology, team/culture, stability, location; salary as one factor; honest."),
    ("hr", "Remote work", "easy", "How do you stay productive when working from home?",
     "Routine, dedicated space, clear goals, communication tools, avoiding distractions, regular updates."),
    ("hr", "Values", "easy", "Which of our company values connects most with you, and why?",
     "Names a real value from research, links it to own experience with an example."),
    # ---------------- behavioural
    ("behavioural", "Mistakes", "medium", "Tell me about a bug or mistake of yours that reached users. How did you handle it?",
     "Owned it quickly, informed people, fixed/rolled back, found root cause, added a test or check to prevent repeats."),
    ("behavioural", "Influence", "hard", "Describe a time you convinced your team to try your idea.",
     "Understood others' concerns, used data or a small prototype, invited feedback, outcome, credit shared."),
    ("behavioural", "Ambiguity", "medium", "Tell me about a task where the requirements were unclear at the start.",
     "Asked clarifying questions, wrote down assumptions, built a small first version, got early feedback, adjusted."),
    ("behavioural", "Helping others", "easy", "Describe a time you helped a classmate or teammate who was struggling.",
     "Noticed the problem, offered help without taking over, explained/paired, their improvement, team benefit."),
    ("behavioural", "Persistence", "medium", "Tell me about a problem that took you a long time to solve.",
     "Systematic debugging/research steps, asked for help at the right time, did not give up, what finally worked, lesson."),
    ("behavioural", "Leadership", "medium", "Describe a time you led a group without having a formal title.",
     "Took initiative, organised tasks, kept everyone aligned, handled a challenge, delivered result."),
    ("behavioural", "Adaptability", "medium", "Tell me about a time your plan suddenly changed. How did you adapt?",
     "What changed, quick re-planning, communication, stayed positive, outcome."),
    ("behavioural", "Quality", "medium", "Describe a time you chose to do something properly even though a shortcut was available.",
     "The shortcut and its risk, why quality mattered, extra effort, the benefit later."),
    ("behavioural", "Communication", "medium", "Tell me about a time you had to explain a technical idea to a non-technical person.",
     "Knew the audience, used analogies/visuals, avoided jargon, checked understanding, result."),
    ("behavioural", "Conflict", "hard", "Describe a time a teammate took credit for your work. How did you respond?",
     "Stayed calm, talked privately, focused on facts and future process (clear ownership), professional outcome."),
    ("behavioural", "Initiative", "medium", "Tell me about something you started on your own, like a club, project or event.",
     "Why it was started, planning, getting others involved, obstacles, measurable result."),
    ("behavioural", "Pressure", "medium", "Describe a time you had to deliver a presentation or demo with very little preparation.",
     "Quick prioritisation of key points, practised essentials, handled questions honestly, outcome and learning."),
    ("behavioural", "Customer focus", "medium", "Tell me about a time user feedback changed what you built.",
     "Collected feedback, found the real need, changed the design/feature, verified improvement."),
    ("behavioural", "Integrity", "hard", "Tell me about a time you had to admit you were wrong.",
     "Clear situation, recognised the error, admitted it openly, corrected course, trust gained."),
    ("behavioural", "Resilience", "medium", "Describe a rejection or setback and how you bounced back.",
     "Honest setback, managed disappointment, analysed reasons, made a plan, later progress."),
    # ---------------- managerial
    ("managerial", "Planning", "medium", "You are asked to lead a project with a new team and a fixed deadline. What do you do in the first week?",
     "Understand goals and constraints, meet team and stakeholders, break work down, estimate, identify risks, set communication rhythm."),
    ("managerial", "Risk", "hard", "Halfway through a project you realise the deadline cannot be met. What do you do?",
     "Raise early with data, find the cause, options (scope cut, more people, new date), recommend one, re-plan, keep quality."),
    ("managerial", "Hiring", "medium", "What would you look for when hiring a fresher for your team?",
     "Fundamentals, problem solving, learning attitude, communication, team fit; evidence from projects."),
    ("managerial", "Quality", "medium", "Your team ships fast but bugs keep reaching production. How would you fix this?",
     "Root-cause analysis, code reviews, automated tests/CI, definition of done, blameless postmortems, balance speed and quality."),
    ("managerial", "Decision making", "medium", "Two senior engineers propose different technical designs. How do you decide?",
     "Clear criteria (requirements, cost, risk, maintainability), written comparison, small spike if needed, decide and explain, disagree-and-commit."),
    ("managerial", "Growth", "easy", "How do you help people on your team grow?",
     "Regular 1:1s, stretch tasks, feedback, training, mentoring, recognising progress."),
    ("managerial", "Change", "medium", "How would you introduce a new tool or process that the team is resisting?",
     "Explain why, involve the team, pilot on a small scope, address concerns, show results, support adoption."),
    ("managerial", "Escalation", "medium", "When should an issue be escalated to senior management, and how?",
     "When it affects goals beyond your authority or needs a decision; escalate early with facts, impact and options."),
    ("managerial", "Remote teams", "medium", "How do you manage a team spread across different locations?",
     "Clear goals, written communication, overlapping hours, regular syncs, trust, tools, inclusion."),
    ("managerial", "Burnout", "medium", "A strong performer seems burned out. What do you do?",
     "Private conversation, listen, adjust workload/priorities, encourage time off, follow up, prevent recurrence."),
    ("managerial", "Metrics", "medium", "How do you measure whether your team is doing well?",
     "Outcome metrics (delivery, quality, customer impact) plus team health; avoid vanity metrics; review regularly."),
    ("managerial", "Budget", "hard", "Your project budget is cut by 20%. How do you respond?",
     "Re-prioritise scope with stakeholders, protect critical features, find efficiencies, communicate impact transparently."),
    # ---------------- ui/ux
    ("ui_ux_design", "Metrics", "medium", "How would you measure whether a redesign actually improved the user experience?",
     "Define goals first; task success, time on task, error rate, conversion, retention, satisfaction (SUS); compare before/after or A/B."),
    ("ui_ux_design", "Forms", "medium", "A signup form has a high drop-off rate. How would you investigate and improve it?",
     "Funnel analytics to find the step, session recordings/usability tests, reduce fields, inline validation, clear errors, social login."),
    ("ui_ux_design", "Mobile", "medium", "What changes when you design the same feature for mobile instead of desktop?",
     "Small screen and touch targets, thumb reach, priority of content, gestures, performance and connectivity, context of use."),
    ("ui_ux_design", "Design systems", "medium", "What is a design system and why do teams build one?",
     "Reusable components, tokens and guidelines; consistency, speed, accessibility; needs ownership and versioning."),
    ("ui_ux_design", "Stakeholders", "hard", "A stakeholder insists on a design you believe hurts usability. What do you do?",
     "Understand their goal, show evidence (research/tests), offer alternatives that meet their goal, test both if possible."),
    ("ui_ux_design", "Visual design", "easy", "How do you create a clear visual hierarchy on a page?",
     "Size, weight, colour/contrast, spacing, alignment, grouping; one primary action; test with a squint/5-second test."),
    ("ui_ux_design", "Empty states", "easy", "What makes a good empty state, error state or loading state?",
     "Explains what happened and what to do next, keeps context, friendly but clear, skeletons/progress for loading."),
    ("ui_ux_design", "Prototyping", "medium", "When would you use a low-fidelity prototype instead of a high-fidelity one?",
     "Low-fi early for concepts and flows (cheap, encourages honest feedback); high-fi for details, visual and interaction testing."),
    ("ui_ux_design", "Dark patterns", "medium", "What are dark patterns? Give two examples and explain why they are harmful.",
     "Designs that trick users (confirmshaming, hidden costs, forced continuity, hard cancellation); damage trust and may break law."),
    ("ui_ux_design", "Navigation", "medium", "How would you redesign the navigation of an app that users say is confusing?",
     "Research (analytics, interviews), card sorting/tree testing, simplify labels and structure, test the new IA, iterate."),
    ("ui_ux_design", "Onboarding", "medium", "How would you design onboarding for a new learning app?",
     "Show value quickly, minimal steps, progressive disclosure, personalisation, skip option, measure activation."),
    ("ui_ux_design", "Critique", "easy", "How do you give and receive feedback in a design critique?",
     "Focus on goals and users, specific and actionable, ask questions, separate person from work, decide next steps."),
    ("ui_ux_design", "Inclusive design", "medium", "How would you design for users with low digital literacy?",
     "Simple language, familiar patterns, clear feedback, large targets, local language, forgiving errors, test with real users."),
    ("ui_ux_design", "Handoff", "easy", "How do you hand over designs to developers so that the build matches the design?",
     "Specs and tokens, component names, states and edge cases, annotations, early involvement, review builds together."),
    ("ui_ux_design", "Portfolio", "easy", "Pick one case study from your portfolio and explain the problem, your role and the result.",
     "Clear problem and users, own role, process highlights, key decisions with reasons, measurable or observed outcome."),
]

# Technical concepts for AI-generated questions: (topic, concept, key points)
TECH_CONCEPTS: list[tuple[str, str, str]] = [
    ("DBMS", "denormalization", "Adds controlled redundancy to speed up reads; fewer joins; risk of inconsistency; used in reporting/analytics."),
    ("DBMS", "transaction isolation levels", "Read uncommitted, read committed, repeatable read, serializable; dirty/non-repeatable/phantom reads; trade-off with concurrency."),
    ("DBMS", "database views", "Saved query acting as a virtual table; simplifies queries, restricts access; materialized views store results."),
    ("DBMS", "database sharding", "Splits data across servers by a shard key; scales writes; cross-shard queries and rebalancing are hard."),
    ("DBMS", "database replication", "Copies data to replicas for availability and read scaling; synchronous vs asynchronous; replication lag."),
    ("DBMS", "SQL vs NoSQL databases", "Schema and joins vs flexible documents/key-value; ACID vs eventual consistency; choose by data shape and scale."),
    ("DBMS", "stored procedures", "Precompiled SQL on the server; reuse, fewer round trips, security; harder to version and test."),
    ("DBMS", "query optimization with EXPLAIN", "Shows the execution plan; spot full scans, missing indexes, bad joins; fix with indexes or rewritten queries."),
    ("Operating systems", "context switching", "Saving/restoring CPU state between processes/threads; pure overhead; caused by scheduling and interrupts."),
    ("Operating systems", "race conditions", "Result depends on timing of threads sharing data; fix with locks, atomics, avoiding shared state."),
    ("Operating systems", "starvation and aging", "A process never gets resources due to priority; aging raises priority over time."),
    ("Operating systems", "LRU page replacement", "Evicts the least recently used page; good locality behaviour; costly to implement exactly; approximations."),
    ("Operating systems", "system calls", "Interface from user programs to kernel services (read, fork); mode switch user->kernel; overhead."),
    ("Operating systems", "inter-process communication", "Pipes, message queues, shared memory, sockets; trade-offs of speed and synchronisation."),
    ("Operating systems", "memory fragmentation", "Internal (wasted inside blocks) vs external (free gaps); paging removes external fragmentation; compaction."),
    ("OOP", "encapsulation", "Bundle data with methods and hide internal state behind an interface; protects invariants; easier change."),
    ("OOP", "runtime polymorphism", "Calling an overridden method through a base reference; dynamic dispatch; enables extensible code."),
    ("OOP", "composition over inheritance", "Build behaviour from contained objects instead of deep hierarchies; flexible, less coupling."),
    ("OOP", "the Single Responsibility Principle", "A class should have one reason to change; smaller, testable units; part of SOLID."),
    ("OOP", "dependency injection", "Pass dependencies in instead of creating them inside; easier testing and swapping implementations."),
    ("OOP", "the Singleton pattern", "One instance with global access; useful for config/logging; risks hidden global state and testing issues."),
    ("OOP", "exception handling", "try/catch/finally, checked vs unchecked, don't swallow errors, clean up resources, meaningful messages."),
    ("Computer networks", "subnetting", "Splits an IP network using a subnet mask/CIDR; organises and secures networks; host count calculation."),
    ("Computer networks", "load balancers", "Distribute traffic across servers; round robin/least connections; health checks; L4 vs L7."),
    ("Computer networks", "content delivery networks (CDNs)", "Cache content at edge servers near users; lower latency, less origin load; cache invalidation."),
    ("Computer networks", "REST APIs", "Resources with URLs, HTTP methods (GET/POST/PUT/DELETE), stateless, status codes, JSON."),
    ("Computer networks", "cookies vs sessions", "Cookie stored in browser; session data on server referenced by an ID cookie; security flags (HttpOnly, Secure)."),
    ("Computer networks", "the TCP three-way handshake", "SYN, SYN-ACK, ACK to establish a connection and sequence numbers; FIN to close."),
    ("Computer networks", "HTTP status codes", "2xx success, 3xx redirect, 4xx client error (400, 401, 403, 404), 5xx server error (500, 503)."),
    ("Computer networks", "WebSockets", "Full-duplex persistent connection after an HTTP upgrade; real-time apps like chat; vs polling."),
    ("Data structures", "Big-O notation", "Upper bound on growth of time/space with input size; compare O(1), O(log n), O(n), O(n log n), O(n^2)."),
    ("Data structures", "recursion vs iteration", "Recursion uses the call stack, elegant for trees; risk of stack overflow; iteration uses loops and less memory."),
    ("Data structures", "dynamic programming", "Overlapping subproblems + optimal substructure; memoization (top-down) vs tabulation (bottom-up)."),
    ("Data structures", "heaps and priority queues", "Complete binary tree with heap order; O(log n) insert/extract, O(1) peek; scheduling, Dijkstra, top-k."),
    ("Data structures", "graph representations", "Adjacency matrix (O(V^2) space, O(1) edge check) vs adjacency list (O(V+E), good for sparse graphs)."),
    ("Data structures", "stable sorting", "Equal elements keep their order (merge sort, insertion sort); matters when sorting by multiple keys."),
    ("Data structures", "the two-pointer technique", "Two indices moving through sorted data or a window; turns O(n^2) into O(n) for pair/window problems."),
    ("Data structures", "tries", "Tree of characters for prefix search; O(length) lookup; autocomplete; memory heavy."),
    ("Software engineering", "caching", "Store results closer/faster (memory, CDN); hit ratio; invalidation and staleness; eviction (LRU, TTL)."),
    ("Software engineering", "Git merge conflicts", "Same lines changed on two branches; resolve manually, test, commit; rebase vs merge; small frequent commits."),
    ("Software engineering", "unit testing", "Test small units in isolation; fast, repeatable; mocks for dependencies; catch regressions; part of CI."),
    ("Software engineering", "API rate limiting", "Limit requests per user/time window; protects servers; token bucket/sliding window; return 429."),
    ("Software engineering", "authentication vs authorization", "Authentication: who you are (login). Authorization: what you may do (roles/permissions)."),
    ("Software engineering", "JSON Web Tokens (JWT)", "Signed token with claims; stateless auth; expiry and refresh; cannot be revoked easily; keep secret safe."),
]

TECH_PATTERNS: list[str] = [
    "Explain {c} in simple terms and give one real example where it matters.",
    "What problem does {c} solve, and what could go wrong in a system without it?",
    "How would you explain {c} to a junior teammate? What is a common mistake people make with it?",
    "Where could {c} be used in a project you have built or would build? What are the trade-offs?",
]
