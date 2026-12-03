# ===== Yeh file kya karti hai =====
# Resume parser ke unit tests - alag-alag layout wale PDF (do column, spaced headings) sahi padhe jaate hain.

"""Unit tests for the PDF resume parser (no database or API involved)."""

from app.services.interviews import resume_parser as rp
from tests.pdf_utils import RESUME_LINES, make_pdf, spaced_heading_resume, two_column_resume


def _parse(pdf: bytes) -> dict:
    result = rp.process(pdf, "application/pdf", "resume.pdf")
    assert result["status"] == "parsed", result["status_message"]
    return result["parsed"]


def test_two_column_layout_keeps_columns_apart():
    p = _parse(two_column_resume())
    c = p["contact"]
    assert c["name"] == "Priya Sharma"
    assert c["email"] == "priya.sharma@example.com"
    assert c["phone"] == "+91 98765 43210"
    assert c["linkedin"] == "linkedin.com/in/priya-sharma"
    assert c["github"] == "github.com/priyasharma"
    assert {"python", "java", "c++", "django", "react", "spring boot", "docker", "postgresql"} <= set(p["skills"])
    # A wrapped bullet is joined back into one line instead of being split or mixed with the sidebar.
    assert any("cut manual checks by 40 percent" in i for i in p["internships"])
    names = [pr["name"] for pr in p["projects"]]
    assert names == ["Campus Placement Tracker", "Realtime Chat App"]
    assert p["projects"][0]["tech"] == ["React", "Django", "PostgreSQL"]
    assert p["projects"][1]["tech"] == ["Node.js", "Socket.io"]
    edu = p["education_details"][0]
    assert edu["degree"] == "B.Tech" and edu["dates"] == "2022 - 2026" and "8.7" in edu["score"]
    assert "Finalist, Smart India Hackathon 2024" in p["achievements"]


def test_letter_spaced_headings_and_inline_labels():
    p = _parse(spaced_heading_resume())
    assert set(p["sections_detected"]) >= {"summary", "skills", "experience", "projects", "education", "certifications", "positions"}
    assert p["summary"].startswith("Final-year CSE student")
    assert {"c", "c++", "python", "javascript", "mysql", "redis", "dbms", "computer networks"} <= set(p["skills"])
    assert not any(":" in s for s in p["skills"])  # "Databases:" style labels are not skills
    assert p["contact"]["portfolio"] == "https://rahulverma.dev"
    assert p["contact"]["coding_profiles"] == ["leetcode.com/u/rahulv"]
    # The intern role listed under "Work experience" is moved to internships.
    assert any(i.startswith("Backend Developer Intern") for i in p["internships"])
    assert p["experience_details"][0]["dates"] == "Jan 2025 - Apr 2025"
    project = p["projects"][0]
    assert project["name"] == "Expense Splitter"
    assert project["tech"] == ["React", "Express", "MongoDB"]
    assert project["details"] and project["details"][0].startswith("Greedy algorithm")
    scores = [e["score"] for e in p["education_details"]]
    assert "CGPA 8.9/10" in scores and "92.4%" in scores
    assert p["positions"] == ["Lead, Coding Club (organised 3 contests)"]


def test_simple_resume_and_text_fields():
    p = _parse(make_pdf(RESUME_LINES))
    assert p["contact"]["name"] == "Asha Kumar"
    assert p["projects"][0]["name"] == "Campus Canteen Ordering App"
    assert p["internships"] and p["certifications"] and p["education"]


def test_normalise_fixes_ligatures_and_glyph_bullets():
    assert rp.normalise("ﬁnance ﬂow") == "finance flow"
    assert rp.normalise("(cid:127) item").startswith("•")
