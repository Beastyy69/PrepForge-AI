# ===== Yeh file kya karti hai =====
# Answer kaise verify hota hai (jo pehle lagu ho):
#   a) CODE: templates (Python calculate karta hai) / code-output questions (Judge0 sandbox me chala ke asli output)
#   b) PUBLISHED SOURCE: reputable source me answer mila -> wahi key (AI ka answer override). Do source alag bole
#      -> publish nahi, admin ke liye log.
#   c) AI ONLY: 2 independent solves (options shuffle) + alag model agar set hai. Sab agree karein tabhi publish.

"""Answer verification helpers: published-source lookup and sandboxed code-output checks."""

import re
from dataclasses import dataclass, field

from app.core.config import settings
from app.core.errors import AppError
from app.providers import judge0
from prepforge_ai.providers import answer_search, nvidia
from prepforge_ai.providers.text import content_words

LETTERS = "ABCD"


@dataclass
class SourceVerdict:
    status: str  # "none" | "found" | "conflict"
    answer_index: int | None = None
    sources: list[dict] = field(default_factory=list)  # [{title, url, answer_index}]
    texts: list[str] = field(default_factory=list)  # fetched text (memory only) for the originality check
    note: str = ""


JUDGE_PROMPT = """You are checking a multiple-choice answer key against ONE published source.
Use ONLY the source text below - not your own knowledge. If the source clearly states the fact that decides the
question, reply with the letter of the option it supports. If the source does not clearly answer it, reply X.

SOURCE ({title}):
{text}

QUESTION:
{question}
{options}

Reply with ONLY JSON: {{"answer": "A"|"B"|"C"|"D"|"X"}}"""


def search_query(topic: str, question: str, options: list[str], correct: int) -> str:
    words = [w for w in content_words(question) if not w.isdigit()][:8]
    return f"{topic} {' '.join(words)} {options[correct]}"[:250]


def judge_source(doc: answer_search.SourceDoc, question: str, options: list[str]) -> int | None:
    prompt = JUDGE_PROMPT.format(
        title=doc.title, text=doc.text[:5000], question=question,
        options="\n".join(f"{LETTERS[i]}. {o}" for i, o in enumerate(options)),
    )
    reply = nvidia.chat([{"role": "user", "content": prompt}], max_tokens=3000, temperature=0, reasoning_effort="medium")
    letter = str(nvidia.extract_json(reply).get("answer", "X")).strip().upper()[:1]
    return LETTERS.index(letter) if letter in LETTERS else None


def lookup_published_answer(topic: str, question: str, options: list[str], ai_key: int) -> SourceVerdict:
    """Reputable sources me answer dhoondo. found = sab sources ek hi answer bole; conflict = alag-alag."""
    if not answer_search.enabled():
        return SourceVerdict("none", note="answer search disabled")
    try:
        docs = answer_search.search(search_query(topic, question, options, ai_key))
    except answer_search.SearchError as exc:
        return SourceVerdict("none", note=str(exc))
    verdict = SourceVerdict("none", texts=[d.text for d in docs])
    for d in docs:
        try:
            idx = judge_source(d, question, options)
        except nvidia.ProviderError:
            continue
        if idx is not None:
            verdict.sources.append({"title": d.title, "url": d.url, "answer_index": idx})
    answers = {s["answer_index"] for s in verdict.sources}
    if len(answers) == 1:
        verdict.status, verdict.answer_index = "found", answers.pop()
    elif len(answers) > 1:
        verdict.status = "conflict"
        verdict.note = "; ".join(f"{s['title']} supports '{options[s['answer_index']]}'" for s in verdict.sources)
    return verdict


EXPLAIN_PROMPT = """Write a short step-by-step explanation (in your own words, max 80 words) of why the answer to this
question is "{answer}". Do not copy any source text. Reply with ONLY JSON: {{"explanation": str}}

{question}"""


def rewrite_explanation(question: str, answer: str) -> str:
    reply = nvidia.chat([{"role": "user", "content": EXPLAIN_PROMPT.format(answer=answer, question=question)}],
                        max_tokens=1500, temperature=0.2)
    text = str(nvidia.extract_json(reply).get("explanation", "")).strip()
    if len(text) < 10:
        raise nvidia.ProviderError("empty explanation")
    return text


# ---------------- code-output questions ----------------

LANG_LABEL = {"c": "C", "cpp": "C++", "java": "Java", "python": "Python"}


@dataclass
class CodeRun:
    ok: bool
    output: str = ""
    reason: str = ""


def run_code(language: str, code: str) -> CodeRun:
    """AI ka code SIRF Judge0 sandbox me chalta hai (API server pe kabhi nahi)."""
    if language not in judge0.LANGUAGE_IDS:
        return CodeRun(False, reason=f"unsupported language '{language}'")
    if not judge0.available():
        return CodeRun(False, reason="code sandbox (Judge0) is not configured, so the output cannot be verified")
    try:
        result = judge0.run(language, code, "", 2.0, 128000)
    except AppError as exc:
        return CodeRun(False, reason=f"sandbox error: {exc.message}")
    if result["status"] != "accepted":
        detail = (result.get("compile_output") or result.get("stderr") or "")[:200]
        return CodeRun(False, reason=f"code did not run cleanly ({result['status']}) {detail}".strip())
    out = judge0.normalise_output(result["stdout"])
    if not out:
        return CodeRun(False, reason="code printed nothing")
    return CodeRun(True, output=out)


def _norm_output(s: str) -> str:
    return re.sub(r"\s+", " ", judge0.normalise_output(s)).strip()


def match_output(options: list[str], output: str) -> int | None:
    target = _norm_output(output)
    hits = [i for i, o in enumerate(options) if _norm_output(o) == target]
    return hits[0] if len(hits) == 1 else None


def code_question_text(language: str, code: str) -> str:
    return f"What is the output of the following {LANG_LABEL.get(language, language)} code?\n\n```{language}\n{code}\n```"


def verifier_model() -> str | None:
    m = settings.nvidia_verifier_model.strip()
    return m if m and m != settings.nvidia_chat_model else None
