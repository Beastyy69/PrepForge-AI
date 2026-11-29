# ===== Yeh file kya karti hai =====
# Resume PDF ko check karna, text nikalna aur sections dhoondna (skills, projects...).
# Simple rules se kaam hota hai - koi AI nahi. Scanned PDF (photo) se text nahi nikalta.

"""Resume PDF validation, text extraction and rule-based section parsing.

Security notes:
- Validated by size, magic bytes (%PDF-) and page count; encrypted PDFs rejected.
- The raw PDF is processed in memory and NOT stored.
- Extracted text is untrusted data. It is only ever passed to an LLM inside
  clearly delimited "untrusted" blocks, never as instructions.
"""

import hashlib
import io
import re

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.core.config import settings
from app.core.errors import AppError

MAX_TEXT_CHARS = 40_000

# Section headings ke alag-alag naam (jaise 'Projects', 'Academic Projects').
SECTION_ALIASES = {
    "education": ["education", "academic", "academics", "qualification", "qualifications"],
    "experience": ["experience", "work experience", "employment", "professional experience"],
    "internships": ["internship", "internships"],
    "projects": ["projects", "project", "academic projects", "personal projects"],
    "skills": ["skills", "technical skills", "key skills", "core skills", "technologies", "tech stack"],
    "certifications": ["certifications", "certification", "certificates", "courses", "licenses"],
    "achievements": ["achievements", "awards", "honors", "honours", "accomplishments"],
}

# Skills ki list jo resume me dhoondhi jaati hai.
KNOWN_SKILLS = [
    "python", "java", "c++", "c", "c#", "javascript", "typescript", "go", "rust", "kotlin", "swift", "sql",
    "html", "css", "react", "next.js", "node.js", "express", "django", "flask", "fastapi", "spring", "spring boot",
    "angular", "vue", "postgresql", "mysql", "mongodb", "redis", "docker", "kubernetes", "aws", "azure", "gcp",
    "git", "linux", "machine learning", "deep learning", "tensorflow", "pytorch", "pandas", "numpy",
    "scikit-learn", "data structures", "algorithms", "rest api", "graphql", "power bi", "tableau", "excel",
    "figma", "android", "flutter", "dbms", "operating systems", "computer networks", "oop",
]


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


# Text se faltu spaces/lines hatao.
def _clean(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


# PDF ke pages se text nikalo (password wali PDF reject).
def extract_text(content: bytes) -> tuple[str, int]:
    try:
        reader = PdfReader(io.BytesIO(content))
        if reader.is_encrypted:
            raise AppError(422, "pdf_encrypted", "Password-protected PDFs are not supported")
        pages = len(reader.pages)
        if pages > settings.max_resume_pages:
            raise AppError(422, "too_many_pages", f"Resume must have at most {settings.max_resume_pages} pages")
        text = "\n".join((page.extract_text() or "") for page in reader.pages)
    except AppError:
        raise
    except (PdfReadError, ValueError, KeyError, TypeError) as exc:
        raise AppError(422, "pdf_unreadable", "The PDF could not be read. Try exporting it again.") from exc
    return _clean(text)[:MAX_TEXT_CHARS], pages


# Yeh line kisi section ki heading hai kya?
def _heading_for(line: str) -> str | None:
    norm = re.sub(r"[^a-z ]", "", line.lower()).strip()
    if not norm or len(norm) > 40:
        return None
    for key, aliases in SECTION_ALIASES.items():
        if norm in aliases:
            return key
    return None


# Bullet points saaf karke list banao.
def _bullets(lines: list[str]) -> list[str]:
    out = []
    for line in lines:
        item = re.sub(r"^[\-\*•●▪–>]+\s*", "", line).strip()
        if len(item) >= 3:
            out.append(item[:300])
    return out[:30]


# Text ko sections me baanto aur skills/projects dhoondo.
def parse_sections(text: str) -> dict:
    sections: dict[str, list[str]] = {}
    current = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        heading = _heading_for(line)
        if heading:
            current = heading
            sections.setdefault(current, [])
            continue
        if current:
            sections[current].append(line)

    lower = text.lower()
    skills_found = []
    for skill in KNOWN_SKILLS:
        pattern = r"(?<![a-z0-9+#.])" + re.escape(skill) + r"(?![a-z0-9+#])"
        if re.search(pattern, lower):
            skills_found.append(skill)
    # Single letter "c" is too ambiguous unless listed in a skills section.
    if "c" in skills_found and not any(
        re.search(r"(?<![a-z])c(?![a-z+#])", s.lower()) for s in sections.get("skills", [])
    ):
        skills_found.remove("c")

    # Drop a skill when a longer detected skill contains it ("spring" vs "spring boot").
    skills_found = [
        s for s in skills_found if not any(o != s and re.search(rf"\b{re.escape(s)}\b", o) for o in skills_found)
    ]

    projects = []
    for line in sections.get("projects", []):
        # A project title is usually a short line without a trailing period.
        if 3 <= len(line) <= 90 and not line.endswith(".") and not line.startswith(("-", "•", "*")):
            projects.append({"name": re.split(r"[|–\-:(]", line)[0].strip()[:80] or line[:80], "details": []})
        elif projects:
            projects[-1]["details"].append(line[:300])
    projects = [p for p in projects if p["name"]][:10]

    return {
        "skills": skills_found,
        "education": _bullets(sections.get("education", [])),
        "experience": _bullets(sections.get("experience", [])),
        "internships": _bullets(sections.get("internships", [])),
        "projects": projects,
        "certifications": _bullets(sections.get("certifications", [])),
        "achievements": _bullets(sections.get("achievements", [])),
        "sections_detected": sorted(sections.keys()),
        "method": "rule-based (headings + skill dictionary); may miss unusual layouts",
    }


# Poora kaam: check -> text -> sections. Text bahut kam ho to 'scanned PDF' message.
def process(content: bytes, content_type: str | None, filename: str) -> dict:
    validate_pdf(content, content_type)
    text, pages = extract_text(content)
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
    return {**result, "status": "parsed", "status_message": None, "extracted_text": text, "parsed": parse_sections(text)}
