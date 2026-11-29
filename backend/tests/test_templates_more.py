# ===== Yeh file kya karti hai =====
# Naye templates ke answer ALAG tareeke se check: question text padh ke brute force / Python library /
# chhota pseudocode interpreter. Template ka apna code use nahi hota. Har topic ke 300 random questions.
# Saath me: har company ke har quantitative topic ka template hai, aur variants seed se dobara bante hain.

import calendar
import math
import re
import statistics
from datetime import date
from fractions import Fraction
from itertools import combinations, permutations

import pytest

from app.seed.pattern_sources_data import PATTERNS
from app.services.questions import question_pool as pool
from app.services.questions.question_templates import TEMPLATES, generate_from_template, style_for
from app.services.questions.templates_more import MORE_TEMPLATES

NUM = re.compile(r"-?\d[\d,]*(?:\.\d+)?")


def nums(text: str) -> list[int]:
    return [int(x.replace(",", "")) for x in re.findall(r"\d[\d,]*", text)]


def val(option: str) -> Fraction:
    return Fraction(NUM.search(option).group(0).replace(",", ""))


# ---------- tiny pseudocode interpreter (independent of the template's own Python) ----------

def run_pseudocode(code: str) -> list:
    py, out = [], []
    for raw in code.splitlines():
        indent = raw[: len(raw) - len(raw.lstrip())]
        line = raw.strip()
        if not line or line.startswith("end "):
            continue
        line = line.replace(" mod ", " % ").replace(" / ", " // ")
        if line.startswith("Integer "):
            decls = [d.strip() for d in line[len("Integer "):].split(",")]
            py.append(indent + "; ".join(d for d in decls if "=" in d) if any("=" in d for d in decls) else indent + "pass")
        elif m := re.fullmatch(r"for \((\w+) = (.+) to (.+)\)", line):
            py.append(f"{indent}for {m[1]} in range({m[2]}, ({m[3]}) + 1):")
        elif m := re.fullmatch(r"(if|while) \((.+)\)", line):
            py.append(f"{indent}{m[1]} {m[2]}:")
        elif m := re.fullmatch(r"Function (\w+)\(Integer (\w+)\)", line):
            py.append(f"{indent}def {m[1]}({m[2]}):")
        elif line.startswith("Print "):
            py.append(f"{indent}out.append({line[6:]})")
        else:
            py.append(indent + line)
    exec("\n".join(py), {"out": out})  # noqa: S102 - test-only, our own generated pseudocode
    return out


# ---------- independent solvers ----------

def solve(topic: str, q: str, opts: list[str]):
    n = nums(q)
    if topic == "Number system":
        if "remainder" in q:
            return Fraction(n[0] - n[1] * (n[0] // n[1]))
        if "unit digit" in q:
            return Fraction(int(str(n[0] ** n[1])[-1]))
        lim, p, r = n[1], n[2], n[3]
        return Fraction(sum(1 for i in range(1, lim + 1) if i % p == 0 or i % r == 0))
    if topic == "LCM and HCF":
        if "bells" in q:
            return Fraction(math.lcm(*n[:3]))
        return Fraction(math.gcd(n[0], n[1]) if "HCF" in q else math.lcm(n[0], n[1]))
    if topic == "Ages":
        p, qq, yrs, r, s = n[:5]
        sols = [p * x for x in range(1, 200) if Fraction(p * x + yrs, qq * x + yrs) == Fraction(r, s)]
        assert len(sols) == 1
        return Fraction(sols[0])
    if topic == "Mixtures and alligations":
        x, y, m = n[:3]
        ok = [o for o in opts if (lambda a, b: Fraction(a * x + b * y, a + b) == m)(*map(int, o.split(":")))]
        assert len(ok) == 1, (q, opts)
        return ok[0]
    if topic == "Mensuration":
        pi = Fraction(22, 7)
        if "rectangle" in q:
            length, per = n[0], n[1]
            return Fraction(length * (per // 2 - length))
        if "cylinder" in q:
            return pi * n[0] ** 2 * n[1]
        if "circle" in q:
            return pi * n[0] ** 2
        return Fraction(6 * n[0] ** 2)
    if topic == "Elementary statistics":
        data = [int(x) for x in q.split(":")[1].strip(" .").split(", ")]
        if "mean" in q:
            return Fraction(sum(data), len(data))
        if "median" in q:
            return Fraction(statistics.median(data))
        if "mode" in q:
            return Fraction(statistics.mode(data))
        return Fraction(max(data) - min(data))
    if topic == "Data interpretation":
        lines = q.splitlines()
        years = [int(y) for y in lines[1].split("|")[1:]]
        table = {ln.split("|")[0].strip(): [int(v) for v in ln.split("|")[1:]] for ln in lines[2:6]}
        ask = lines[-1]
        if "total number" in ask:
            y = years.index(int(re.search(r"in (\d{4})", ask)[1]))
            return Fraction(sum(v[y] for v in table.values()))
        if "percentage" in ask:
            p = re.search(r"did (\w+) sales", ask)[1]
            return Fraction(table[p][2] - table[p][0], table[p][0]) * 100
        if "average" in ask:
            p = re.search(r"of (\w+) over", ask)[1]
            return Fraction(sum(table[p]), 3)
        m = re.search(r"ratio of (\w+) sales to (\w+) sales in (\d{4})", ask)
        y = years.index(int(m[3]))
        a, b = table[m[1]][y], table[m[2]][y]
        ok = [o for o in opts if Fraction(*map(int, o.split(":"))) == Fraction(a, b)]
        assert len(ok) == 1
        return ok[0]
    if topic == "Permutations and combinations":
        if "letters of the word" in q:
            word = re.search(r"word ([A-Z]+)", q)[1]
            return Fraction(len(set(permutations(word))))
        if "committee" in q:
            km, kw, men, women = n[:4]
            return Fraction(len(list(combinations(range(men), km))) * len(list(combinations(range(women), kw))))
        people = n[0]
        return Fraction(math.factorial(people), people)
    if topic == "Logarithms":
        if "Given log 2" in q:
            return ("approx", math.log10(n[-1]))
        b, x = n[0], n[1]
        return Fraction(round(math.log(x, b)))
    if topic == "Calendars":
        m = re.search(r"was (\d+) (\w+) (\d{4})\?", q)
        d = date(int(m[3]), list(calendar.month_name).index(m[2]), int(m[1]))
        return d.strftime("%A")
    if topic == "Direction sense":
        heading, x, y = None, 0, 0
        vec = {"north": (0, 1), "east": (1, 0), "south": (0, -1), "west": (-1, 0)}
        order = ["north", "east", "south", "west"]
        for part in re.findall(r"(walks \d+ m \w+|turns \w+ and walks \d+ m(?: back)?)", q):
            dist = int(re.search(r"(\d+) m", part)[1])
            if part.startswith("walks"):
                heading = part.split()[-1]
            else:
                turn = part.split()[1]
                step = {"right": 1, "left": -1, "around": 2}[turn]
                heading = order[(order.index(heading) + step) % 4]
            x += vec[heading][0] * dist
            y += vec[heading][1] * dist
        return Fraction(math.isqrt(x * x + y * y)) if math.isqrt(x * x + y * y) ** 2 == x * x + y * y else None
    if topic == "Coding-decoding":
        m = re.search(r"code, (\w+) is written as (\w+)\. How is (\w+)", q)
        w1, c1, w2 = m[1], m[2], m[3]
        enc = lambda w, k: "".join(chr((ord(ch) - 65 + k) % 26 + 65) for ch in w)  # noqa: E731
        rules = [(k, rev) for k in range(26) for rev in (False, True)
                 if (enc(w1, k)[::-1] if rev else enc(w1, k)) == c1]
        answers = {(enc(w2, k)[::-1] if rev else enc(w2, k)) for k, rev in rules}
        assert len(answers) == 1, (q, rules)
        return answers.pop()
    if topic == "Bit manipulation":
        if "bits are set" in q:
            return Fraction(format(n[-1], "b").count("1"))
        if "x & (x - 1)" in q:
            x = n[-1]
            return Fraction(x & (x - 1))
        expr = re.search(r"\((\d+ (?:&|\||\^|<<|>>) \d+)\)", q)[1]
        return Fraction(eval(expr))  # noqa: S307 - digits and one operator only
    if topic == "Pseudocode output":
        code = q.split("\n\n", 1)[1]
        out = run_pseudocode(code)
        assert len(out) == 1
        return Fraction(out[0])
    raise AssertionError(f"no independent solver for {topic}")


@pytest.mark.parametrize("topic", sorted(MORE_TEMPLATES))
def test_new_template_answers_are_independently_correct(topic):
    styles = [style_for(s) for s in (None, "tcs", "infosys", "google", "nvidia")]
    for i in range(300):
        rng = __import__("random").Random(1000 + i)
        g = generate_from_template(topic, ["easy", "medium", "hard"][i % 3], rng, styles[i % len(styles)])
        assert len(g.options) == 4 and len(set(g.options)) == 4, g.options
        keyed = g.options[g.correct_option_index]
        expected = solve(topic, g.question_text, g.options)
        assert expected is not None, g.question_text
        if isinstance(expected, str):
            assert keyed == expected, (g.question_text, g.options)
            assert g.options.count(expected) == 1
        elif isinstance(expected, tuple):  # approximate logs (given 4-decimal values)
            assert abs(float(keyed) - expected[1]) < 0.002, (g.question_text, g.options)
            assert sum(abs(float(o) - expected[1]) < 0.002 for o in g.options) == 1, g.options
        else:
            assert abs(val(keyed) - expected) <= Fraction(1, 200), (g.question_text, g.options, float(expected))
            others = [o for j, o in enumerate(g.options) if j != g.correct_option_index]
            assert all(abs(val(o) - expected) > Fraction(1, 200) for o in others), (g.question_text, g.options)
        assert len(g.explanation) > 10


def test_pseudocode_interpreter_sanity():
    assert run_pseudocode("Integer s = 0, i\nfor (i = 1 to 4)\n    s = s + i\nend for\nPrint s") == [10]


# ---------- coverage: every quantitative topic in every researched company map has a template ----------

QUANT = {"quantitative_aptitude", "numerical_ability", "data_interpretation"}


def test_every_quantitative_topic_has_a_template():
    missing = {(slug, t) for slug, p in PATTERNS.items() for s in p["sections"] if s["category"] in QUANT
               for t in s["topics"] if t not in TEMPLATES}
    assert not missing, missing


def test_research_covers_at_least_10_companies_with_links():
    assert len(PATTERNS) >= 10
    for slug, p in PATTERNS.items():
        assert p["sources"], slug
        for s in p["sources"]:
            assert s["url"].startswith("https://") and s["title"] and len(s["summary"]) > 20
            assert s["confidence"] in ("official", "multiple_reports", "single_report")
        # verified only when an official source exists
        if p["pattern_verified"]:
            assert any(s["confidence"] == "official" for s in p["sources"]), slug


# ---------- per-user variants ----------

def test_variants_differ_per_user_and_attempt_and_rebuild_exactly():
    texts = set()
    for user in (1, 2, 3):
        for attempt in (10, 11):
            snap = pool.build_variant("tcs", "Time and work", "medium", pool.variant_seed(user, attempt, 0))
            texts.add(snap["question_text"])
            again = pool.rebuild_variant(snap["variant"])
            assert again == snap  # same seed -> identical question, options and key (for review)
    assert len(texts) >= 5  # 6 (user, attempt) pairs -> practically all different


def test_tcs_style_sometimes_uses_numeric_entry():
    kinds = {pool.build_variant("tcs", "Percentages", "easy", s)["question_type"] for s in range(60)}
    assert kinds == {"mcq", "numeric"}
    assert {pool.build_variant("infosys", "Percentages", "easy", s)["question_type"] for s in range(60)} == {"mcq"}
