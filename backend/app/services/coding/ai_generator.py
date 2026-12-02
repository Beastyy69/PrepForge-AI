# ===== Yeh file kya karti hai =====
# Admin ka AI CODING problem generator.
#   1. LLM (NVIDIA) ek original DSA problem likhta hai + 3 Python programs: reference solution, brute-force
#      solution aur test-input generator.
#   2. Teeno programs SANDBOX (Wandbox/Judge0) me chalte hain - is server pe kabhi nahi.
#   3. Problem tabhi save hota hai jab: generator 40+ alag valid inputs bana de, solution har input pe bina error
#      chale, brute-force har chhote input pe solution se exactly match kare, aur answers sab ek jaise na hon.
#   4. Save hota hai DRAFT (published = false). Admin preview karke publish ya delete karta hai.

"""Admin AI generator for coding problems, verified in the sandbox before it is saved as a draft."""

from __future__ import annotations

import hashlib
import logging
import random
import re
import threading
import uuid
from datetime import UTC, datetime

from app.coding_bank.core import normalise_custom_input
from app.db.connection import Database, Jsonb, open_database
from app.providers import judge0
from app.providers.judge0 import normalise_output
from app.seed.data import STARTER
from prepforge_ai.providers import nvidia

logger = logging.getLogger("prepforge.coding_generator")

TOPICS = ["Arrays", "Strings", "Hashing", "Two Pointers", "Sliding Window", "Stack", "Binary Search", "Sorting",
          "Greedy", "Prefix Sum", "Dynamic Programming", "Graphs", "Trees", "Heaps", "Math", "Bit Manipulation",
          "Matrices", "Simulation"]
SMALL_TESTS, LARGE_TESTS = 60, 45  # generator calls; duplicates are dropped
MIN_TESTS = 40
MAX_INPUT_CHARS = 6000  # sandbox returns full text only for short outputs
SANDBOX_TL = 5.0
run_inline = False  # tests: run the job inside the request

_jobs: dict[str, dict] = {}
_lock = threading.Lock()


class Rejected(Exception):
    """The generated problem failed a check; the message says which."""


# ---------------------------------------------------------------- LLM

PROMPT = """Write ONE original {difficulty} coding problem on the topic "{topic}" for campus placement practice
(the style of company online assessments). It must NOT copy the text of any LeetCode/GeeksforGeeks problem.
Do not repeat any of these existing titles: {avoid}.

Rules:
- Input from standard input, output to standard output. Integers and lowercase strings only: NO floating point.
- Exactly one correct output for every valid input (never "print any valid answer").
- Clear input format, output format and constraints; 2 or 3 examples with a one-sentence explanation each.
- "solution": an efficient, correct Python 3 program (reads all of stdin, prints the answer).
- "brute": a SEPARATE, deliberately simple Python 3 program that is obviously correct (try every possibility),
  used only to cross-check the solution on small inputs (size <= 8).
- "generator": a Python 3 program that reads one line "SEED SIZE" from stdin, does random.seed(SEED), and prints
  ONE valid input that follows the constraints exactly. SIZE (1..100) controls how big the input is; the printed
  input must stay under 5000 characters. Include edge cases sometimes (smallest values, equal values, extremes).
- 2 short hints that guide without giving the full solution.

Return JSON only:
{{"title": str, "statement": str, "input_format": str, "output_format": str, "constraints": [str],
 "examples": [{{"input": str, "explanation": str}}], "hints": [str], "tags": [str],
 "solution": str, "brute": str, "generator": str}}"""


def ask_llm(topic: str, difficulty: str, avoid: list[str]) -> dict:
    reply = nvidia.chat(
        [{"role": "system", "content": "You are an expert competitive-programming problem setter. Return JSON only."},
         {"role": "user", "content": PROMPT.format(topic=topic, difficulty=difficulty,
                                                   avoid=", ".join(avoid[:80]) or "none")}],
        max_tokens=6000,
        temperature=0.7,
    )
    return nvidia.extract_json(reply)


# ---------------------------------------------------------------- checks (all code runs in the sandbox)

def _clean_code(code: str) -> str:
    code = code.strip()
    m = re.match(r"^```[a-zA-Z0-9]*\n(.*?)\n```$", code, re.S)
    return (m.group(1) if m else code) + "\n"


def _run(source: str, inputs: list[str]) -> list[dict | None]:
    return judge0.run_many("python", source, inputs, SANDBOX_TL, 256_000, stop=False)


def verify(spec: dict) -> tuple[dict, list[tuple[str, str, bool]], dict]:
    """(problem fields, tests, check report). Raises Rejected with the reason when any check fails."""
    for key in ("title", "statement", "input_format", "output_format", "solution", "brute", "generator"):
        if not isinstance(spec.get(key), str) or not spec[key].strip():
            raise Rejected(f"missing field '{key}'")
    examples = [e for e in spec.get("examples") or [] if isinstance(e, dict) and str(e.get("input", "")).strip()]
    if not 2 <= len(examples) <= 4:
        raise Rejected("needs 2 to 4 examples")
    solution, brute, generator = (_clean_code(spec[k]) for k in ("solution", "brute", "generator"))

    # 1. test inputs from the generator
    rng = random.Random()
    seeds = [(rng.randrange(10**9), rng.randint(1, 8)) for _ in range(SMALL_TESTS)]
    seeds += [(rng.randrange(10**9), rng.randint(10, 100)) for _ in range(LARGE_TESTS)]
    runs = _run(generator, [f"{s} {n}\n" for s, n in seeds])
    inputs: list[tuple[str, bool]] = []  # (input, small)
    seen: set[str] = set()
    for (_, n), r in zip(seeds, runs):
        if r is None or r["status"] != "accepted" or r.get("stdout_hash"):
            raise Rejected(f"generator failed ({(r or {}).get('status', 'not run')}): {(r or {}).get('stderr', '')[:200]}")
        text = normalise_custom_input(r["stdout"])
        if not text.strip() or len(text) > MAX_INPUT_CHARS:
            raise Rejected("generator printed an empty or too long input")
        if text not in seen:
            seen.add(text)
            inputs.append((text, n <= 8))
    example_inputs = [normalise_custom_input(str(e["input"])) for e in examples]
    hidden = [t for t, _ in inputs if t not in example_inputs]
    if len(hidden) < MIN_TESTS:
        raise Rejected(f"generator made only {len(hidden)} distinct inputs (need {MIN_TESTS})")

    # 2. reference solution on everything
    all_inputs = example_inputs + hidden
    sol = _run(solution, all_inputs)
    outputs = []
    for inp, r in zip(all_inputs, sol):
        if r is None or r["status"] != "accepted" or r.get("stdout_hash") or not r["stdout"].strip():
            raise Rejected(f"solution failed ({(r or {}).get('status', 'not run')}) on input {inp[:120]!r}")
        outputs.append(normalise_output(r["stdout"]))
    if len(set(outputs[len(example_inputs):])) < 2:
        raise Rejected("every hidden test has the same answer")

    # 3. brute force must agree on the examples and every small test
    small = set(t for t, is_small in inputs if is_small) | set(example_inputs)
    idx = [i for i, t in enumerate(all_inputs) if t in small and len(t) <= 400]
    br = _run(brute, [all_inputs[i] for i in idx])
    compared = 0
    for i, r in zip(idx, br):
        if r is None or r["status"] != "accepted":
            raise Rejected(f"brute force failed ({(r or {}).get('status', 'not run')}) on {all_inputs[i][:120]!r}")
        if normalise_output(r["stdout"]) != outputs[i]:
            raise Rejected(f"solution and brute force disagree on {all_inputs[i][:120]!r}")
        compared += 1
    if compared < 20:
        raise Rejected(f"only {compared} small tests could be cross-checked (need 20)")

    fields = {
        "title": spec["title"].strip()[:200],
        "statement": spec["statement"].strip(),
        "input_format": spec["input_format"].strip(),
        "output_format": spec["output_format"].strip(),
        "constraints": "\n".join(str(c).strip() for c in spec.get("constraints") or [] if str(c).strip()) or "See statement.",
        "examples": [{"input": example_inputs[i], "output": outputs[i], "explanation": str(e.get("explanation") or "")}
                     for i, e in enumerate(examples)],
        "hints": [str(h) for h in (spec.get("hints") or [])][:3],
        "tags": [str(t) for t in (spec.get("tags") or [])][:5],
    }
    n_ex = len(example_inputs)
    hidden_idx = sorted(range(n_ex, len(all_inputs)), key=lambda i: len(all_inputs[i]))
    public_idx = [i for i in hidden_idx if len(all_inputs[i]) <= 300][:3]  # extra visible testcases (LeetCode style)
    tests = [(example_inputs[i], outputs[i], False) for i in range(n_ex)]
    tests += [(all_inputs[i], outputs[i], False) for i in public_idx]
    tests += [(all_inputs[i], outputs[i], True) for i in hidden_idx if i not in public_idx]
    report = {"hidden_tests": sum(1 for t in tests if t[2]), "public_tests": n_ex + len(public_idx),
              "brute_force_compared": compared, "sandbox": judge0.provider_name()}
    return fields, tests, {**report, "programs": {"solution": solution, "brute": brute, "generator": generator}}


def save_draft(db: Database, topic: str, difficulty: str, fields: dict, tests: list, report: dict) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", fields["title"].lower()).strip("-")[:70] or "problem"
    slug = f"{base}-ai-{hashlib.sha256(uuid.uuid4().bytes).hexdigest()[:6]}"
    pid = db.fetch_value(
        """
        INSERT INTO coding_problems (slug, title, statement, input_format, output_format, constraints, difficulty,
            topic, company_id, source_type, starter_code, time_limit_seconds, memory_limit_kb, origin, examples,
            hints, tags, published, generation_meta)
        VALUES (%(slug)s, %(title)s, %(statement)s, %(input_format)s, %(output_format)s, %(constraints)s,
            %(difficulty)s, %(topic)s, NULL, 'ai_generated_admin', %(starter)s, 2.0, 128000, 'ai_generated',
            %(examples)s, %(hints)s, %(tags)s, false, %(meta)s)
        RETURNING id
        """,
        {**fields, "slug": slug, "difficulty": difficulty, "topic": topic, "starter": Jsonb(dict(STARTER)),
         "examples": Jsonb(fields["examples"]), "hints": Jsonb(fields["hints"]), "tags": Jsonb(fields["tags"]),
         "meta": Jsonb({**report, "generator": "nvidia-llm", "created_at": datetime.now(UTC).isoformat()})},
    )
    for i, (inp, out, hidden) in enumerate(tests):
        db.execute(
            """
            INSERT INTO coding_test_cases (problem_id, position, input_data, expected_output, is_hidden)
            VALUES (%(p)s, %(i)s, %(inp)s, %(out)s, %(h)s)
            """,
            {"p": pid, "i": i, "inp": inp, "out": out, "h": hidden},
        )
    return slug


# ---------------------------------------------------------------- jobs

def _log(job_id: str, message: str) -> None:
    with _lock:
        _jobs[job_id]["log"].append(f"{datetime.now(UTC).strftime('%H:%M:%S')} {message}")


def _work(job_id: str, topic: str, difficulty: str, count: int, db: Database) -> None:
    with _lock:
        _jobs[job_id]["status"] = "running"
    try:
        avoid = [r["title"] for r in db.fetch_all("SELECT title FROM coding_problems ORDER BY id DESC LIMIT 200")]
        attempts = 0
        while len(_jobs[job_id]["saved"]) < count and attempts < count * 3:
            attempts += 1
            _log(job_id, f"attempt {attempts}: asking the AI for a {difficulty} {topic} problem")
            try:
                spec = ask_llm(topic, difficulty, avoid)
                _log(job_id, f"'{str(spec.get('title'))[:60]}': running generator, solution and brute force in the sandbox")
                fields, tests, report = verify(spec)
            except (Rejected, nvidia.ProviderError, ValueError, TypeError, AttributeError) as exc:
                _log(job_id, f"rejected: {str(exc)[:200]}")
                with _lock:
                    _jobs[job_id]["rejected"].append(str(exc)[:300])
                continue
            slug = save_draft(db, topic, difficulty, fields, tests, report)
            db.commit()
            avoid.append(fields["title"])
            with _lock:
                _jobs[job_id]["saved"].append(slug)
            _log(job_id, f"saved draft '{fields['title']}' ({len(tests)} tests, {report['brute_force_compared']} "
                         f"cross-checked)")
        with _lock:
            _jobs[job_id]["status"] = "finished"
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        logger.exception("coding_generation_failed")
        with _lock:
            _jobs[job_id].update(status="failed", error=str(exc)[:300])


def start_job(topic: str, difficulty: str, count: int, db: Database) -> dict:
    job_id = uuid.uuid4().hex[:10]
    with _lock:
        _jobs[job_id] = {"id": job_id, "topic": topic, "difficulty": difficulty, "requested": count,
                         "status": "queued", "saved": [], "rejected": [], "log": [], "error": None,
                         "started_at": datetime.now(UTC).isoformat()}
    if run_inline:
        _work(job_id, topic, difficulty, count, db)
    else:
        def run() -> None:
            with open_database() as own:
                _work(job_id, topic, difficulty, count, own)
        threading.Thread(target=run, name=f"coding-gen-{job_id}", daemon=True).start()
    return get_job(job_id)


def get_job(job_id: str) -> dict | None:
    with _lock:
        job = _jobs.get(job_id)
        return {**job, "log": list(job["log"]), "saved": list(job["saved"]), "rejected": list(job["rejected"])} if job else None
