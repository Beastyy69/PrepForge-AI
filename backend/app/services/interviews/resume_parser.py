# ===== Yeh file kya karti hai =====
# Resume PDF ko check karna, text nikalna aur sections dhoondna (contact, skills, projects, experience...).
# Text pdfplumber se nikalta hai: har word ki position milti hai, isliye do-column resume bhi sahi order me
# padha jaata hai (pehle left column, phir right). pdfplumber fail ho to pypdf fallback.
# Parsing rules-based hai (koi AI nahi): headings ke bahut saare naam, ALL CAPS / bold / bade font wali headings,
# "Skills: Python, Java" jaisi inline headings, toote hue bullet lines jodna, dates aur links pehchaanna.
# Scanned PDF (photo) se text nahi nikalta - uske liye saaf message.

"""Resume PDF validation, layout-aware text extraction and rule-based section parsing.

Security notes:
- Validated by size, magic bytes (%PDF-) and page count; encrypted PDFs rejected.
- The raw PDF is processed in memory and NOT stored.
- Extracted text is untrusted data. It is only ever passed to an LLM inside
  clearly delimited "untrusted" blocks, never as instructions.
"""

from __future__ import annotations

import hashlib
import io
import logging
import re
import unicodedata
from dataclasses import dataclass

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.core.config import settings
from app.core.errors import AppError

logger = logging.getLogger("prepforge.resume")

MAX_TEXT_CHARS = 40_000
METHOD = "layout-aware text extraction + rule-based sections (headings, contact details, skill dictionary)"

# ----------------------------------------------------------------------------- headings

# Section headings ke alag-alag naam (jaise 'Projects', 'Academic Projects', 'Technical Skills').
SECTION_ALIASES: dict[str, list[str]] = {
    "summary": ["summary", "professional summary", "profile", "profile summary", "career objective", "objective",
                "about me", "about", "career summary", "personal statement"],
    "education": ["education", "academic", "academics", "academic background", "academic details",
                  "educational qualification", "educational qualifications", "qualification", "qualifications",
                  "education and training", "academic qualifications", "scholastic achievements"],
    "experience": ["experience", "work experience", "professional experience", "employment", "employment history",
                   "work history", "industry experience", "relevant experience", "experience and internships",
                   "work experience and internships"],
    "internships": ["internship", "internships", "internship experience", "internships and training",
                     "industrial training", "training and internships"],
    "projects": ["projects", "project", "academic projects", "personal projects", "key projects", "major projects",
                 "minor projects", "technical projects", "project experience", "projects undertaken",
                 "selected projects", "side projects", "academic project", "personal project"],
    "skills": ["skills", "technical skills", "key skills", "core skills", "technologies", "tech stack", "skill set",
               "skillset", "skills and tools", "skills summary", "technical proficiency", "core competencies",
               "competencies", "tools and technologies", "technical expertise", "it skills", "computer skills",
               "programming skills", "areas of expertise", "expertise", "tools", "technical skills and tools"],
    "coursework": ["relevant coursework", "coursework", "relevant courses", "core subjects", "subjects"],
    "certifications": ["certifications", "certification", "certificates", "certificate", "courses",
                       "licenses", "licenses and certifications", "certifications and courses", "trainings",
                       "training", "online courses", "courses and certifications", "moocs"],
    "achievements": ["achievements", "awards", "honors", "honours", "accomplishments", "awards and achievements",
                     "achievements and awards", "honors and awards", "awards and honors", "competitive programming",
                     "hackathons"],
    "positions": ["positions of responsibility", "position of responsibility", "leadership", "leadership experience",
                  "extracurricular activities", "extra curricular activities", "extracurricular", "extra curricular",
                  "activities", "volunteering", "volunteer experience", "co curricular activities", "por"],
    "publications": ["publications", "research", "research papers", "papers"],
    "languages": ["languages", "languages known", "spoken languages"],
    "interests": ["interests", "hobbies", "hobbies and interests", "interests and hobbies"],
    "contact": ["contact", "contact details", "contact information", "personal details", "personal information"],
}
_ALIAS_TO_KEY = {alias: key for key, aliases in SECTION_ALIASES.items() for alias in aliases}
# Letter-spaced headings lose their word gaps ("T E C H N I C A L  S K I L L S"), so also match without spaces.
_NOSPACE_TO_KEY = {alias.replace(" ", ""): key for alias, key in _ALIAS_TO_KEY.items()}

# ----------------------------------------------------------------------------- skills

# canonical skill -> extra spellings found in resumes
SKILL_ALIASES: dict[str, list[str]] = {
    "python": [], "java": [], "c++": ["cpp"], "c": [], "c#": ["csharp"], "javascript": ["js", "es6"],
    "typescript": ["ts"], "go": ["golang"], "rust": [], "kotlin": [], "swift": [], "php": [], "ruby": [], "r": [],
    "scala": [], "dart": [], "matlab": [], "bash": ["shell scripting", "shell"], "sql": [], "nosql": [],
    "html": ["html5"], "css": ["css3"], "sass": ["scss"], "tailwind css": ["tailwind", "tailwindcss"],
    "bootstrap": [], "react": ["react.js", "reactjs", "react js"], "next.js": ["nextjs", "next js"],
    "redux": [], "angular": ["angularjs", "angular.js"], "vue": ["vue.js", "vuejs"], "svelte": [],
    "node.js": ["nodejs", "node js", "node"], "express": ["express.js", "expressjs"], "nestjs": ["nest.js"],
    "django": [], "flask": [], "fastapi": [], "spring": [], "spring boot": ["springboot"], "hibernate": [],
    ".net": ["dotnet", "asp.net"], "laravel": [], "graphql": [], "rest api": ["rest apis", "restful apis",
    "restful api", "rest"], "microservices": [], "websockets": ["websocket", "socket.io"],
    "postgresql": ["postgres"], "mysql": [], "mongodb": ["mongo"], "redis": [], "sqlite": [], "oracle": [],
    "firebase": [], "supabase": [], "elasticsearch": [], "cassandra": [], "dynamodb": [],
    "docker": [], "kubernetes": ["k8s"], "aws": ["amazon web services"], "azure": ["microsoft azure"],
    "gcp": ["google cloud", "google cloud platform"], "terraform": [], "ansible": [], "jenkins": [],
    "github actions": [], "ci/cd": ["cicd", "ci cd"], "nginx": [], "linux": ["unix"], "git": [],
    "github": [], "gitlab": [], "jira": [], "postman": [], "figma": [], "adobe xd": [], "photoshop": [],
    "machine learning": ["ml"], "deep learning": ["dl"], "natural language processing": ["nlp"],
    "computer vision": ["opencv"], "generative ai": ["genai", "gen ai", "llm", "llms"], "langchain": [],
    "tensorflow": [], "pytorch": [], "keras": [], "scikit-learn": ["sklearn", "scikit learn"], "pandas": [],
    "numpy": [], "matplotlib": [], "seaborn": [], "hugging face": ["huggingface", "transformers"],
    "data analysis": ["data analytics"], "data visualization": [], "statistics": [], "power bi": ["powerbi"],
    "tableau": [], "excel": ["ms excel", "microsoft excel", "advanced excel"], "spark": ["pyspark", "apache spark"],
    "hadoop": [], "airflow": [], "kafka": ["apache kafka"], "data structures": ["dsa", "data structures and algorithms"],
    "algorithms": [], "oop": ["oops", "object oriented programming", "object-oriented programming"],
    "dbms": ["database management systems"], "operating systems": ["os"], "computer networks": ["cn", "networking"],
    "system design": [], "android": ["android development"], "flutter": [], "react native": [], "ios": [],
    "unity": [], "selenium": [], "jest": [], "pytest": [], "junit": [], "cypress": [], "blockchain": [],
    "solidity": [], "embedded systems": ["embedded c"], "arduino": [], "iot": [], "verilog": [], "autocad": [],
    "solidworks": [], "salesforce": [], "sap": [], "ui/ux": ["ui ux", "ux design", "ui design"],
    "agile": ["scrum"], "communication": [], "leadership": [], "teamwork": [],
}
# Short / ambiguous spellings are only trusted inside a skills section (e.g. "C", "R", "Go", "OS", "ML").
_SECTION_ONLY = {"c", "r", "go", "os", "cn", "ml", "dl", "ts", "js", "rest", "node", "shell", "networking", "sap",
                 "unity", "spring", "communication", "leadership", "teamwork", "statistics", "tools", "ios", "es6",
                 "mongo", "sklearn", "llm", "llms", "transformers", "unix", "algorithms", "excel", "agile", "scrum"}

# ----------------------------------------------------------------------------- regexes

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?<![\w])(?:\+?\d{1,3}[\s\-.]?)?(?:\(?\d{2,5}\)?[\s\-.]?)?\d{3,5}[\s\-.]?\d{4,5}(?![\w])")
# A link needs a scheme, "www." or a path, so words like "B.Tech" or "Node.js" are not taken for websites.
URL_RE = re.compile(
    r"(?:https?://[^\s|,;)]+|www\.[A-Za-z0-9\-.]+\.[A-Za-z]{2,}(?:/[^\s|,;)]*)?"
    r"|(?<![@\w.])[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.(?:com|in|io|dev|me|org|net|app|ai|co|tech|site|xyz|page)/[^\s|,;)]*"
    r"|(?<![@\w.])[A-Za-z0-9\-]+\.(?:github\.io|vercel\.app|netlify\.app)(?:/[^\s|,;)]*)?)",
    re.I,
)
_MONTH = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
_DATE = rf"(?:{_MONTH}\.?,?\s*'?\d{{2,4}}|(?:0?[1-9]|1[0-2])/(?:19|20)\d{{2}}|(?<![\d.])(?:19|20)\d{{2}}(?![\d.]))"
DATE_RANGE_RE = re.compile(rf"{_DATE}\s*(?:-|–|—|to|till|until)\s*(?:{_DATE}|present|current|now|ongoing|date)|{_DATE}", re.I)
GRADE_RE = re.compile(r"(?:cgpa|gpa|sgpa|cpi)\s*[:\-]?\s*(\d{1,2}(?:\.\d{1,2})?)\s*(?:/\s*(\d{1,2}(?:\.\d)?))?|(\d{2}(?:\.\d{1,2})?)\s*%", re.I)
DEGREE_RE = re.compile(r"\b(b\.?\s?tech|b\.?\s?e\b|m\.?\s?tech|m\.?\s?e\b|b\.?\s?sc|m\.?\s?sc|bca|mca|mba|bba|b\.?\s?com|m\.?\s?com|ph\.?\s?d|bachelor|master|diploma|hsc|ssc|class\s*(?:x|xii|10|12)(?:th)?|(?:10|12)th|higher secondary|secondary|intermediate|cbse|icse)\b", re.I)
# "Tech Stack: React, Node" / "Technologies used - Python" / "Built with: ..."
TECH_LINE_RE = re.compile(r"(?:tech(?:nologies|nology)?(?:\s*stack)?|tools(?:\s*used)?|technologies\s*used|built\s*with|stack)\s*[:\-–]\s*(.+)$", re.I)
BULLET_RE = re.compile(r"^\s*(?:[\-\*•●▪■□◦○‣⁃∙·➢➤►▶✓✔❖◆◇→»>]|\d{1,2}[.)])\s*")

_LIGATURES = {"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl", "ﬅ": "st", "ﬆ": "st"}


# ============================================================================ validation / extraction

# PDF check: khaali nahi, 5 MB se chhoti, asli PDF (%PDF- se shuru).
def validate_pdf(content: bytes, content_type: str | None) -> None:
    if len(content) == 0:
        raise AppError(400, "empty_file", "The uploaded file is empty")
    if len(content) > settings.max_resume_bytes:
        mb = settings.max_resume_bytes // (1024 * 1024)
        raise AppError(413, "file_too_large", f"Resume must be at most {mb} MB")
    if content_type not in ("application/pdf", "application/x-pdf"):
        raise AppError(415, "unsupported_media_type", "Only PDF resumes are accepted")
    if not content.startswith(b"%PDF-"):
        raise AppError(415, "unsupported_media_type", "File is not a valid PDF")


def normalise(text: str) -> str:
    """Fix ligatures, odd spaces and bullet glyphs that PDF fonts produce."""
    for a, b in _LIGATURES.items():
        text = text.replace(a, b)
    text = re.sub(r"\(cid:\d+\)", "•", text)
    # private-use-area glyphs are almost always icon/bullet fonts (FontAwesome, Wingdings ...)
    text = "".join("•" if 0xE000 <= ord(ch) <= 0xF8FF else ch for ch in text)
    text = unicodedata.normalize("NFKC", text)
    text = text.replace(" ", " ").replace("​", "").replace("\x00", " ")
    text = text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return text


@dataclass
class Line:
    text: str
    size: float = 0.0  # font size (0 = unknown)
    bold: bool = False


# Text se faltu spaces/lines hatao.
def _clean(text: str) -> str:
    text = normalise(text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _group_lines(words: list[dict]) -> list[list[dict]]:
    """Words -> rows (same baseline), each row sorted left to right."""
    rows: list[list[dict]] = []
    for w in sorted(words, key=lambda w: (round(w["top"]), w["x0"])):
        if rows and abs(rows[-1][0]["top"] - w["top"]) <= max(2.0, 0.35 * (w["bottom"] - w["top"])):
            rows[-1].append(w)
        else:
            rows.append([w])
    return [sorted(r, key=lambda w: w["x0"]) for r in rows]


def _find_gutter(rows: list[list[dict]], width: float) -> float | None:
    """x of a vertical gap shared by most rows (two-column layout), or None for single-column pages."""
    if len(rows) < 8:
        return None
    lo, hi = width * 0.2, width * 0.8
    step = 2.0
    best: tuple[float, float] | None = None
    x = lo
    while x <= hi:
        crossing = sum(1 for r in rows if any(w["x0"] < x < w["x1"] for w in r))
        left = sum(1 for r in rows if any(w["x1"] <= x for w in r))
        right = sum(1 for r in rows if any(w["x0"] >= x for w in r))
        # both sides used by many rows, almost nothing crosses the line
        if left >= len(rows) * 0.3 and right >= len(rows) * 0.3 and crossing <= len(rows) * 0.12:
            score = crossing - 0.01 * min(left, right)
            if best is None or score < best[0]:
                best = (score, x)
        x += step
    return best[1] if best else None


def _row_line(row: list[dict]) -> Line:
    parts: list[str] = []
    prev = None
    for w in row:
        if prev is not None:
            gap = w["x0"] - prev["x1"]
            size = max(1.0, prev.get("size") or 10.0)
            # a wide gap inside one row (e.g. "Software Intern        Jun 2024 - Aug 2024") becomes " | "
            parts.append(" | " if gap > size * 2.5 else " ")
        parts.append(w["text"])
        prev = w
    sizes = [w.get("size") or 0.0 for w in row]
    bold = sum(1 for w in row if "bold" in (w.get("fontname") or "").lower() or "black" in (w.get("fontname") or "").lower())
    return Line(text="".join(parts), size=max(sizes) if sizes else 0.0, bold=bold >= max(1, len(row) // 2 + 1) or bold == len(row))


def _page_lines(page) -> list[Line]:
    words = page.extract_words(keep_blank_chars=False, use_text_flow=False, extra_attrs=["size", "fontname"],
                               x_tolerance=1.5, y_tolerance=2)
    if not words:
        return []
    rows = _group_lines(words)
    gutter = _find_gutter(rows, float(page.width))
    if gutter is None:
        return [_row_line(r) for r in rows]
    # Bands: a row that spans the gutter (header, full-width heading) ends a band; inside a band the left
    # column is read first, then the right column.
    out: list[Line] = []
    left: list[Line] = []
    right: list[Line] = []

    def flush():
        out.extend(left)
        out.extend(right)
        left.clear()
        right.clear()

    for r in rows:
        if any(w["x0"] < gutter < w["x1"] for w in r):
            flush()
            out.append(_row_line(r))
            continue
        lw = [w for w in r if w["x1"] <= gutter]
        rw = [w for w in r if w["x0"] >= gutter]
        if lw:
            left.append(_row_line(lw))
        if rw:
            right.append(_row_line(rw))
    flush()
    return out


def _check_reader(content: bytes) -> int:
    try:
        reader = PdfReader(io.BytesIO(content))
        if reader.is_encrypted:
            raise AppError(422, "pdf_encrypted", "Password-protected PDFs are not supported")
        pages = len(reader.pages)
    except AppError:
        raise
    except (PdfReadError, ValueError, KeyError, TypeError, OSError) as exc:
        raise AppError(422, "pdf_unreadable", "The PDF could not be read. Try exporting it again.") from exc
    if pages > settings.max_resume_pages:
        raise AppError(422, "too_many_pages", f"Resume must have at most {settings.max_resume_pages} pages")
    return pages


def _pypdf_lines(content: bytes) -> list[Line]:
    reader = PdfReader(io.BytesIO(content))
    text = "\n".join((page.extract_text() or "") for page in reader.pages)
    return [Line(t) for t in _clean(text).splitlines()]


def extract_lines(content: bytes) -> tuple[list[Line], int]:
    """Layout-aware lines (pdfplumber), falling back to pypdf when that fails or finds less text."""
    pages = _check_reader(content)
    lines: list[Line] = []
    try:
        import pdfplumber

        with pdfplumber.open(io.BytesIO(content)) as pdf:
            for page in pdf.pages:
                lines.extend(_page_lines(page))
    except Exception as exc:  # pdfminer raises many exception types on odd files
        logger.warning("pdfplumber_failed", extra={"error_type": type(exc).__name__})
        lines = []
    plumber_chars = sum(len(l.text) for l in lines)
    try:
        fallback = _pypdf_lines(content) if plumber_chars < 200 else []
    except (PdfReadError, ValueError, KeyError, TypeError, OSError):
        fallback = []
    if sum(len(l.text) for l in fallback) > plumber_chars * 1.3:
        lines = fallback
    cleaned = []
    for l in lines:
        t = re.sub(r"[ \t]+", " ", normalise(l.text)).strip()
        if t:
            cleaned.append(Line(t, l.size, l.bold))
    return cleaned, pages


# PDF ke pages se text nikalo (password wali PDF reject).
def extract_text(content: bytes) -> tuple[str, int]:
    lines, pages = extract_lines(content)
    return "\n".join(l.text for l in lines)[:MAX_TEXT_CHARS], pages


# ============================================================================ parsing

def _collapse_spaced(line: str) -> str:
    """'E D U C A T I O N' -> 'EDUCATION' (letter-spaced headings)."""
    tokens = line.split(" ")
    if len(tokens) >= 4 and sum(len(t) == 1 for t in tokens) >= len(tokens) * 0.8:
        return re.sub(r"\s{2,}", " ", re.sub(r"(?<=\S) (?=\S)", "", line.replace("   ", "  ")))
    return line


def _norm_heading(text: str) -> str:
    text = _collapse_spaced(text.strip())
    text = text.replace("&", " and ").replace("/", " and ")
    text = re.sub(r"[^a-zA-Z ]", " ", text).lower()
    return re.sub(r"\s+", " ", text).strip()


def _heading_for(line: str, style: Line | None = None, body_size: float = 0.0) -> tuple[str | None, str]:
    """(section key, rest of line) if the line starts a section, else (None, line)."""
    raw = line.strip()
    # Inline heading: "Skills: Python, Java" / "Technical Skills - C++, SQL"
    m = re.match(r"^([A-Za-z &/]{3,40}?)\s*[:\-–|]\s*(.+)$", raw)
    if m:
        key = _ALIAS_TO_KEY.get(_norm_heading(m.group(1)))
        if key:
            return key, m.group(2).strip()
    norm = _norm_heading(raw)
    if not norm or len(norm) > 45 or len(norm.split()) > 6:
        return None, line
    if norm in _ALIAS_TO_KEY:
        return _ALIAS_TO_KEY[norm], ""
    if norm.replace(" ", "") in _NOSPACE_TO_KEY and len(norm.replace(" ", "")) >= 4:
        return _NOSPACE_TO_KEY[norm.replace(" ", "")], ""
    # Styled heading that contains an alias ("TECHNICAL SKILLS & TOOLS", bold "Projects (Selected)")
    letters = re.sub(r"[^A-Za-z]", "", raw)
    styled = (letters.isupper() and len(letters) >= 4) or (style is not None and (style.bold or (body_size and style.size >= body_size * 1.15)))
    if styled:
        for alias in sorted(_ALIAS_TO_KEY, key=len, reverse=True):
            if len(alias) >= 4 and re.search(rf"\b{re.escape(alias)}\b", norm):
                return _ALIAS_TO_KEY[alias], ""
    return None, line


def _is_bullet(line: str) -> bool:
    return bool(BULLET_RE.match(line))


def _strip_bullet(line: str) -> str:
    return BULLET_RE.sub("", line, count=1).strip()


_CONNECTORS = ("-", ",", "&", "/", " and", " with", " of", " to", " for", " the", " in", " using", " on", " a", " an")


def _items_with_kind(lines: list[str]) -> list[tuple[str, bool]]:
    """Join wrapped lines back into whole bullet points; remember which items started with a bullet."""
    wrap = max((len(l) for l in lines), default=0)
    items: list[list] = []  # [text, was_bullet, last_line_length]
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if _is_bullet(line):
            items.append([_strip_bullet(line), True, len(line)])
            continue
        if items:
            prev, prev_bullet, prev_len = items[-1]
            headerish = bool(DATE_RANGE_RE.search(line)) or " | " in line
            continuation = (
                line[:1].islower()
                or prev.endswith(_CONNECTORS)
                or (prev_bullet and not headerish and prev_len >= wrap * 0.8 and not re.search(r"[.!?]$", prev))
            )
            if continuation:
                items[-1][0] = (prev[:-1] + line) if prev.endswith("-") and line[:1].islower() else f"{prev} {line}"
                items[-1][2] = len(line)
                continue
        items.append([line, False, len(line)])
    return [(re.sub(r"\s+", " ", t).strip()[:400], k) for t, k, _ in items if len(t.strip()) >= 2]


def _items(lines: list[str]) -> list[str]:
    return [t for t, _ in _items_with_kind(lines)]


def _dates(text: str) -> str | None:
    m = DATE_RANGE_RE.search(text)
    return re.sub(r"\s+", " ", m.group(0)).strip() if m else None


def _without_dates(text: str) -> str:
    out = DATE_RANGE_RE.sub("", text)
    out = re.sub(r"\(\s*\)|\[\s*\]", "", out)
    return re.sub(r"\s{2,}", " ", out).strip(" |,-–—")


def _entries(lines: list[str]) -> list[dict]:
    """Group a section into entries: header line(s) (role / company / dates, project title, degree) + details."""
    kinds = _items_with_kind(lines)
    if kinds and all(bullet for _, bullet in kinds):
        # Only bullets, no headers: each bullet is one entry.
        return [{"heading": t[:160], "dates": _dates(t), "details": [], "header_lines": 1} for t, _ in kinds]
    entries: list[dict] = []
    for item, bullet in kinds:
        headerish = not bullet and len(item) <= 120 and not re.search(r"[.!?]$", item) and not TECH_LINE_RE.match(item)
        if not headerish:
            if entries:
                entries[-1]["details"].append(item)
            else:
                entries.append({"heading": item[:160], "dates": _dates(item), "details": [], "header_lines": 1})
            continue
        cur = entries[-1] if entries else None
        item_dates = _dates(item)
        # "SDE Intern" + "Acme Corp | Jun 2024 - Aug 2024": one entry with two header lines
        if cur and not cur["details"] and cur["header_lines"] < 3 and (bool(cur["dates"]) != bool(item_dates)):
            cur["heading"] = f"{cur['heading']} | {item}"
            cur["dates"] = cur["dates"] or item_dates
            cur["header_lines"] += 1
            continue
        entries.append({"heading": item, "dates": item_dates, "details": [], "header_lines": 1})
    for e in entries:
        e.pop("header_lines", None)
    return entries


def _summarise_entry(e: dict) -> str:
    head = _without_dates(e["heading"]) or e["heading"]
    head = re.sub(r"(?:\s*\|\s*)+", " | ", head).strip(" |")
    text = f"{head} ({e['dates']})" if e["dates"] else head
    if e["details"]:
        text += " — " + "; ".join(e["details"][:3])
    return text[:400]


def _split_list(text: str) -> list[str]:
    parts = re.split(r"\s*(?:,|;|\||•|·|/(?!\w{1,3}\b)|\band\b)\s*", text)
    return [p.strip(" .:-–") for p in parts if p.strip(" .:-–")]


def _skills(text: str, skill_lines: list[str]) -> list[str]:
    lower = " " + re.sub(r"\s+", " ", text.lower()) + " "
    skills_text = " " + " ".join(skill_lines).lower() + " "
    found: list[str] = []
    for canonical, extra in SKILL_ALIASES.items():
        for spelling in [canonical, *extra]:
            pattern = r"(?<![a-z0-9+#.])" + re.escape(spelling) + r"(?![a-z0-9+#]|\.[a-z])"
            haystack = skills_text if spelling in _SECTION_ONLY or len(spelling) <= 2 else lower
            if re.search(pattern, haystack):
                found.append(canonical)
                break
    # Drop a skill when a longer detected skill contains it ("spring" vs "spring boot", "react" vs "react native").
    found = [s for s in found if not any(o != s and re.search(rf"(?<![a-z0-9+#.]){re.escape(s)}(?![a-z0-9+#])", o)
                                         and re.search(rf"(?<![a-z0-9+#.]){re.escape(s)}(?![a-z0-9+#])", lower.replace(o, " ")) is None
                                         for o in found)]
    # Also keep short items written in the skills section that are not in the dictionary (e.g. "Streamlit").
    known = {s for s in found}
    extra_skills: list[str] = []
    for line in skill_lines:
        body = line.split(":", 1)[1] if ":" in line[:40] else line
        for part in _split_list(_strip_bullet(body)):
            p = part.split(":")[-1].strip().lower()  # "Databases: MySQL" -> "mysql"
            if 1 < len(p) <= 30 and len(p.split()) <= 3 and p not in known and not any(ch.isdigit() for ch in p[:1]) \
                    and p not in _ALIAS_TO_KEY and not EMAIL_RE.search(p):
                if not any(p in [k, *SKILL_ALIASES.get(k, [])] for k in known):
                    extra_skills.append(p)
                    known.add(p)
    return (found + extra_skills)[:60]


def _contact(lines: list[Line], text: str) -> dict:
    emails = EMAIL_RE.findall(text)
    links = []
    for m in URL_RE.finditer(text):
        url = m.group(0).rstrip(".")
        if "@" in text[max(0, m.start() - 1):m.start() + 1] or EMAIL_RE.search(url):
            continue
        if url.lower() not in (u.lower() for u in links):
            links.append(url)

    def pick(word: str) -> str | None:
        return next((u for u in links if word in u.lower()), None)

    phone = None
    for m in PHONE_RE.finditer(text[:1500]):
        digits = re.sub(r"\D", "", m.group(0))
        if 10 <= len(digits) <= 13 and not re.fullmatch(r"(19|20)\d{2}(19|20)\d{2}.*", digits):
            phone = m.group(0).strip()
            break
    name = None
    for l in lines[:6]:
        t = l.text.strip()
        candidate = re.split(r"\s*[|•,]\s*", t)[0].strip()
        words = candidate.split()
        if (2 <= len(words) <= 5 and all(re.fullmatch(r"[A-Za-z.'\-]+", w) for w in words)
                and _heading_for(candidate)[0] is None and not EMAIL_RE.search(t)
                and candidate.lower() not in ("curriculum vitae", "resume")):
            name = " ".join(w if not w.isupper() or len(w) <= 2 else w.title() for w in words)
            break
    return {
        "name": name,
        "email": emails[0] if emails else None,
        "phone": phone,
        "linkedin": pick("linkedin"),
        "github": pick("github.com"),
        "portfolio": next((u for u in links if not any(s in u.lower() for s in ("linkedin", "github.com", "leetcode",
                                                                                    "codechef", "codeforces", "hackerrank", "gmail"))), None),
        "coding_profiles": [u for u in links if any(s in u.lower() for s in ("leetcode", "codechef", "codeforces", "hackerrank", "geeksforgeeks"))][:5],
    }


def _education(lines: list[str]) -> tuple[list[str], list[dict]]:
    entries = _entries(lines)
    details = []
    for e in entries:
        block = " ".join([e["heading"], *e["details"]])
        degree = DEGREE_RE.search(block)
        grade = GRADE_RE.search(block)
        details.append({
            "text": _summarise_entry(e),
            "degree": degree.group(0) if degree else None,
            "dates": e["dates"] or _dates(block),
            "score": (grade.group(0).strip() if grade else None),
        })
    return [d["text"] for d in details][:15], details[:15]


def _projects(lines: list[str]) -> list[dict]:
    tech_re = TECH_LINE_RE
    projects = []
    for e in _entries(lines):
        heading = e["heading"]
        tech: list[str] = []
        m = re.search(r"(?:^|\s[|\-–]\s|\s)" + TECH_LINE_RE.pattern, heading, re.I)
        if m:
            tech = _split_list(m.group(1))
            heading = heading[:m.start()].rstrip(" |-–:")
        # "Name | React, Node | Jan 2025" / "Name - short tagline" / "Name: tagline"
        parts = re.split(r"\s+[|–—]\s+|\s+-\s+|:\s+", heading)
        name = _without_dates(parts[0]) or _without_dates(heading)
        b = re.search(r"\(([^)]{2,80})\)\s*$", name)
        if b and not DATE_RANGE_RE.search(b.group(1)):
            tech = tech or _split_list(b.group(1))
            name = name[:b.start()].strip()
        if not tech and len(parts) > 1:
            tech = [t for p in parts[1:] for t in _split_list(_without_dates(p))
                    if 1 < len(t) <= 30 and not URL_RE.fullmatch(t) and len(t.split()) <= 3][:10]
        details = []
        for d in e["details"]:
            t = tech_re.match(d)
            if t:
                tech = tech or _split_list(t.group(1))
            else:
                details.append(d)
        name = name.strip(" |-–:")
        if len(name) >= 3:
            projects.append({"name": name[:80], "details": details[:8], "tech": tech[:12], "dates": e["dates"]})
    return projects[:10]


# Text ko sections me baanto aur contact/skills/projects/experience dhoondo.
def parse_sections(text: str, lines: list[Line] | None = None) -> dict:
    lines = lines or [Line(t) for t in text.splitlines() if t.strip()]
    sizes = sorted(l.size for l in lines if l.size)
    body_size = sizes[len(sizes) // 2] if sizes else 0.0
    sections: dict[str, list[str]] = {}
    current = None
    for l in lines:
        line = l.text.strip()
        if not line:
            continue
        heading, rest = _heading_for(line, l, body_size)
        # Inside Skills, "Languages: ...", "Tools: ...", "Frameworks: ..." are sub-labels, not new sections.
        if heading and rest and current == "skills" and heading in ("languages", "skills", "coursework", "interests"):
            sections[current].append(line)
            continue
        # "Tech Stack: React, Node" / "Tools: ..." under a project or job belongs to that entry.
        if heading and rest and current in ("projects", "experience", "internships", "positions") and heading == "skills":
            sections[current].append(line)
            continue
        if heading:
            current = heading
            sections.setdefault(current, [])
            if rest:
                sections[current].append(rest)
            continue
        if current:
            sections[current].append(line)

    full = "\n".join(l.text for l in lines)
    experience_entries = _entries(sections.get("experience", []))
    internship_entries = _entries(sections.get("internships", []))
    # Internships listed under "Experience" also count as internships.
    if not internship_entries:
        internship_entries = [e for e in experience_entries if re.search(r"\bintern(ship)?\b", e["heading"], re.I)]
        experience_entries = [e for e in experience_entries if e not in internship_entries]
    education, education_details = _education(sections.get("education", []))
    summary = " ".join(_items(sections.get("summary", [])))[:800] or None

    return {
        "contact": _contact(lines, full),
        "summary": summary,
        "skills": _skills(full, sections.get("skills", [])),
        "education": education,
        "education_details": education_details,
        "experience": [_summarise_entry(e) for e in experience_entries][:15],
        "experience_details": experience_entries[:15],
        "internships": [_summarise_entry(e) for e in internship_entries][:15],
        "projects": _projects(sections.get("projects", [])),
        "certifications": _items(sections.get("certifications", []))[:20],
        "achievements": _items(sections.get("achievements", []))[:20],
        "positions": _items(sections.get("positions", []))[:15],
        "coursework": [c for line in sections.get("coursework", []) for c in _split_list(_strip_bullet(line))][:25],
        "publications": _items(sections.get("publications", []))[:10],
        "languages": [c for line in sections.get("languages", []) for c in _split_list(_strip_bullet(line))][:10],
        "sections_detected": sorted(k for k in sections if k != "contact"),
        "method": METHOD,
    }


# Poora kaam: check -> text -> sections. Text bahut kam ho to 'scanned PDF' message.
def process(content: bytes, content_type: str | None, filename: str) -> dict:
    validate_pdf(content, content_type)
    lines, pages = extract_lines(content)
    text = "\n".join(l.text for l in lines)[:MAX_TEXT_CHARS]
    result = {
        "original_filename": re.sub(r"[^\w.\- ]", "_", filename or "resume.pdf")[:255],
        "size_bytes": len(content),
        "page_count": pages,
        "sha256": hashlib.sha256(content).hexdigest(),
    }
    if len(text) < 80:
        return {
            **result,
            "status": "no_text",
            "status_message": (
                "Very little text could be extracted. This usually means a scanned or image-only PDF. "
                "OCR is not enabled - please upload a text-based PDF (e.g. exported from Word/Google Docs)."
            ),
            "extracted_text": text or None,
            "parsed": None,
        }
    return {**result, "status": "parsed", "status_message": None, "extracted_text": text, "parsed": parse_sections(text, lines)}
