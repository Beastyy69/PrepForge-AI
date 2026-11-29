# ===== Yeh file kya karti hai =====
# 10 companies ke "topic maps" - unke online test me aam taur pe kaunse sections/topics aate hain.
# Yeh public jaankari (official syllabus pages + candidates ke reports) se banaya gaya hai,
# OFFICIAL SYLLABUS NAHI hai. Seed ke baad sab database me hai - admin page/API se badal sakte ho.

"""Company topic maps (seed only - the database is the source of truth after seeding)."""

NOTE = (
    "Topics compiled from publicly available syllabus pages and candidate reports. Not an official syllabus "
    "and it changes by year and role - always check the official careers site."
)

Q, LR, VA, PL, CS, DI = (
    "quantitative_aptitude",
    "logical_reasoning",
    "verbal_ability",
    "programming_logic",
    "cs_fundamentals",
    "data_interpretation",
)


def sec(name, category, topics):
    return {"name": name, "category": category, "topics": topics}


COMPANY_TOPICS = [
    {
        "slug": "tcs", "name": "TCS", "official_careers_url": "https://www.tcs.com/careers",
        "description": "Tata Consultancy Services - large IT services company that recruits freshers at scale.",
        "topic_map": {"test_name": "TCS NQT", "sources_note": NOTE, "sections": [
            sec("Numerical Ability", Q, ["Percentages", "Profit and loss", "Time and work", "Time, speed and distance",
                                        "Ratio and proportion", "Averages", "Simple interest", "Probability"]),
            sec("Reasoning Ability", LR, ["Number series", "Coding-decoding", "Blood relations", "Seating arrangement", "Syllogism"]),
            sec("Verbal Ability", VA, ["Sentence completion", "Error spotting", "Reading comprehension"]),
            sec("Programming Logic", PL, ["Pseudocode output", "Data structures basics"]),
        ]},
    },
    {
        "slug": "infosys", "name": "Infosys", "official_careers_url": "https://www.infosys.com/careers",
        "description": "Infosys - IT services and consulting company with campus and off-campus hiring.",
        "topic_map": {"test_name": "Infosys online assessment", "sources_note": NOTE, "sections": [
            sec("Logical Reasoning", LR, ["Syllogism", "Seating arrangement", "Data sufficiency", "Coding-decoding"]),
            sec("Mathematical Ability", Q, ["Probability", "Time, speed and distance", "Ratio and proportion", "Averages"]),
            sec("Verbal Ability", VA, ["Reading comprehension", "Sentence correction", "Error spotting"]),
            sec("Pseudocode", PL, ["Pseudocode output"]),
        ]},
    },
    {
        "slug": "accenture", "name": "Accenture", "official_careers_url": "https://www.accenture.com/in-en/careers",
        "description": "Accenture - professional services company hiring freshers for technology roles.",
        "topic_map": {"test_name": "Accenture cognitive and technical assessment", "sources_note": NOTE, "sections": [
            sec("Verbal Ability", VA, ["Sentence correction", "Synonyms and antonyms", "Reading comprehension"]),
            sec("Reasoning", LR, ["Coding-decoding", "Number series", "Direction sense"]),
            sec("Technical", CS, ["Computer networks", "Cloud fundamentals", "Operating systems"]),
            sec("Pseudocode", PL, ["Pseudocode output"]),
        ]},
    },
    {
        "slug": "cognizant", "name": "Cognizant", "official_careers_url": "https://careers.cognizant.com",
        "description": "Cognizant - IT services company with large fresher hiring programs.",
        "topic_map": {"test_name": "Cognizant GenC assessment", "sources_note": NOTE, "sections": [
            sec("Quantitative Aptitude", Q, ["Percentages", "Time and work", "Averages", "Simple interest", "Compound interest"]),
            sec("Logical Reasoning", LR, ["Number series", "Blood relations", "Coding-decoding"]),
            sec("Verbal Ability", VA, ["Error spotting", "Reading comprehension"]),
            sec("Technical", CS, ["OOP concepts", "DBMS", "SQL queries"]),
        ]},
    },
    {
        "slug": "wipro", "name": "Wipro", "official_careers_url": "https://careers.wipro.com",
        "description": "Wipro - IT services company hiring freshers through national-level tests.",
        "topic_map": {"test_name": "Wipro NLTH", "sources_note": NOTE, "sections": [
            sec("Quantitative Aptitude", Q, ["Profit and loss", "Probability", "Ratio and proportion", "Time, speed and distance"]),
            sec("Logical Reasoning", LR, ["Syllogism", "Seating arrangement", "Clocks"]),
            sec("Verbal Ability", VA, ["Error spotting", "Sentence completion"]),
            sec("Programming", PL, ["Pseudocode output", "Data structures basics"]),
        ]},
    },
    {
        "slug": "capgemini", "name": "Capgemini", "official_careers_url": "https://www.capgemini.com/careers",
        "description": "Capgemini - consulting and technology services company.",
        "topic_map": {"test_name": "Capgemini online assessment", "sources_note": NOTE, "sections": [
            sec("Pseudocode", PL, ["Pseudocode output"]),
            sec("English Communication", VA, ["Sentence correction", "Reading comprehension"]),
            sec("Quantitative", Q, ["Percentages", "Averages", "Boats and streams"]),
            sec("Logical", LR, ["Coding-decoding", "Number series"]),
        ]},
    },
    {
        "slug": "deloitte", "name": "Deloitte", "official_careers_url": None,
        "description": "Deloitte - professional services firm hiring analysts and technology graduates.",
        "topic_map": {"test_name": "Deloitte online assessment", "sources_note": NOTE, "sections": [
            sec("Quantitative", Q, ["Percentages", "Profit and loss", "Time and work", "Pipes and cisterns"]),
            sec("Logical Reasoning", LR, ["Seating arrangement", "Direction sense", "Clocks", "Data sufficiency"]),
            sec("Verbal", VA, ["Reading comprehension", "Sentence correction"]),
            sec("Technical", CS, ["OOP concepts", "DBMS", "Computer networks", "Operating systems"]),
        ]},
    },
    {
        "slug": "hcltech", "name": "HCLTech", "official_careers_url": "https://www.hcltech.com/careers",
        "description": "HCLTech - IT services company with campus hiring for engineers.",
        "topic_map": {"test_name": "HCLTech online assessment", "sources_note": NOTE, "sections": [
            sec("Quantitative", Q, ["Time and work", "Probability", "Averages"]),
            sec("Logical", LR, ["Number series", "Coding-decoding", "Blood relations"]),
            sec("Technical", CS, ["C programming output", "Data structures basics", "OOP concepts"]),
        ]},
    },
    {
        "slug": "nvidia", "name": "NVIDIA", "official_careers_url": "https://www.nvidia.com/en-us/about-nvidia/careers/",
        "description": "NVIDIA - semiconductor and AI computing company; engineering roles focus on strong technical fundamentals.",
        "topic_map": {"test_name": "NVIDIA technical assessment", "sources_note": NOTE, "sections": [
            sec("Programming", PL, ["C programming output", "Bit manipulation", "Pointers and memory"]),
            sec("Computer Systems", CS, ["Computer architecture", "Operating systems", "Digital logic"]),
            sec("Problem Solving", Q, ["Probability", "Number series"]),
        ]},
    },
    {
        "slug": "godrej", "name": "Godrej", "official_careers_url": None,
        "description": "Godrej group companies - campus hiring for management and engineering trainees.",
        "topic_map": {"test_name": "Godrej aptitude assessment", "sources_note": NOTE, "sections": [
            sec("Quantitative", Q, ["Percentages", "Profit and loss", "Ratio and proportion", "Averages"]),
            sec("Logical Reasoning", LR, ["Syllogism", "Seating arrangement", "Direction sense"]),
            sec("Verbal", VA, ["Reading comprehension", "Error spotting"]),
            sec("Data Interpretation", DI, ["Tables and charts"]),
        ]},
    },
]
