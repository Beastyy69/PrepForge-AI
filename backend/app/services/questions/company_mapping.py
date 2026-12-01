# ===== Yeh file kya karti hai =====
# "General" (bina company wale) questions ko sabse sahi company dena.
#   1) Jis company ke topic map me wahi topic hai (sabse kam questions wali pehle - balance).
#   2) Warna jis company ke test me wahi category (section) hai.
#   3) Warna category ke hisaab se fixed list (HR -> service companies, behavioural -> Amazon/Google/Microsoft...).
# Migration 0005 aur seed dono yahi use karte hain - deterministic (same input = same answer).

"""Assign company-less questions to the most relevant company (used by migration 0005 and the seed)."""

from collections import Counter

# Categories that no company topic map lists as a test section (interview rounds, not tests).
CATEGORY_FALLBACK = {
    "hr": ["tcs", "infosys", "wipro", "cognizant", "accenture", "capgemini", "hcltech"],
    "behavioural": ["amazon", "microsoft", "google", "deloitte"],
    "managerial": ["deloitte", "accenture", "capgemini", "cognizant"],
    "technical": ["microsoft", "google", "amazon", "nvidia", "cognizant", "hcltech"],
    "numerical_ability": ["tcs", "accenture"],
    "data_interpretation": ["tcs", "infosys", "godrej"],
    "ui_ux_design": ["google", "microsoft", "amazon", "accenture", "deloitte"],
    "general": ["tcs", "infosys", "accenture"],
}


def _topics(topic_map: dict | None) -> list[tuple[str, str]]:
    """[(topic lower, category)] from a company topic map."""
    out = []
    for section in (topic_map or {}).get("sections", []):
        for t in section.get("topics", []):
            out.append((t.lower(), section.get("category")))
    return out


def assign_companies(questions: list[dict], companies: list[dict], counts: dict[int, int] | None = None) -> dict[int, int]:
    """questions: [{id, topic, category}]; companies: [{id, slug, topic_map}] -> {question_id: company_id}.

    Ties go to the company with the fewest questions so far, so the result stays balanced.
    """
    counts = Counter(counts or {})
    by_slug = {c["slug"]: c for c in companies}
    topic_index: dict[str, list[int]] = {}
    category_index: dict[str, list[int]] = {}
    for c in companies:
        for topic, category in _topics(c.get("topic_map")):
            topic_index.setdefault(topic, []).append(c["id"])
            category_index.setdefault(category, []).append(c["id"])
    result: dict[int, int] = {}
    for q in sorted(questions, key=lambda x: x["id"]):
        candidates = topic_index.get((q.get("topic") or "").lower())
        if not candidates:
            candidates = category_index.get(q.get("category") or "")
        if not candidates:
            candidates = [by_slug[s]["id"] for s in CATEGORY_FALLBACK.get(q.get("category") or "general", [])
                          if s in by_slug]
        if not candidates:
            candidates = [c["id"] for c in companies]
        if not candidates:
            continue  # no companies at all: caller decides (deactivate)
        chosen = min(dict.fromkeys(candidates), key=lambda cid: (counts[cid], cid))
        result[q["id"]] = chosen
        counts[chosen] += 1
    return result
