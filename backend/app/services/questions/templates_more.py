# ===== Yeh file kya karti hai =====
# Aur templates: company topic maps ke baaki saare quantitative / computable topics.
# Har template random values chunta hai aur SAHI ANSWER Python khud nikalta hai.
# `params` me input values rakhte hain taaki tests alag tareeke (brute force / library) se answer check kar sakein.
# Style: company ke hisaab se naam aur thoda framing (jaise Infosys = thode mushkil multi-step).

"""More parametric templates (answers computed by code, never by AI)."""

import calendar
import random
from dataclasses import dataclass, field
from datetime import date
from fractions import Fraction
from math import comb, factorial, gcd

from app.services.questions.question_templates import Generated, _fmt, _num_distractors, _options


@dataclass(frozen=True)
class Style:
    """Company style: kaunse naam, numeric-entry questions, difficulty shift."""

    key: str = "generic"
    names: tuple[str, ...] = ("Asha", "Ravi", "Meena", "Karan", "Neha", "Vikram", "Priya", "Arjun")
    numeric_entry: bool = False  # TCS NQT style: kuch answers number type karke
    difficulty_shift: int = 0  # Infosys maths reportedly harder
    intro: tuple[str, ...] = field(default=("",))


GENERIC = Style()
STYLES = {
    "tcs": Style("tcs", numeric_entry=True),
    "infosys": Style("infosys", difficulty_shift=1),
    "amazon": Style("amazon", names=("Alex", "Sam", "Jordan", "Priya", "Chen", "Maria", "Omar", "Lee")),
    "microsoft": Style("microsoft", names=("Alex", "Sam", "Jordan", "Priya", "Chen", "Maria", "Omar", "Lee")),
    "google": Style("google", names=("Alex", "Sam", "Jordan", "Priya", "Chen", "Maria", "Omar", "Lee")),
    "nvidia": Style("nvidia", difficulty_shift=1),
}
DIFFS = ("easy", "medium", "hard")


def shift(difficulty: str, style: Style) -> str:
    i = DIFFS.index(difficulty) if difficulty in DIFFS else 1
    return DIFFS[max(0, min(2, i + style.difficulty_shift))]


def _two_names(rng: random.Random, style: Style) -> tuple[str, str]:
    a, b = rng.sample(list(style.names), 2)
    return a, b


def _g(text, opts, idx, expl, topic, category, difficulty, value, **params) -> Generated:
    return Generated(text, opts, idx, expl, topic, category, difficulty, value, params)


Q = "quantitative_aptitude"
LR = "logical_reasoning"
PL = "programming_logic"
DI = "data_interpretation"
N = lambda x: _fmt(x)  # noqa: E731


# ---------------------------------------------------------------- Number system

def number_system(rng: random.Random, difficulty: str, style: Style = GENERIC) -> Generated:
    d = shift(difficulty, style)
    kind = rng.choice(["remainder", "unit_digit", "divisible_count"])
    if kind == "remainder":
        n = rng.randint(1000, 99999 if d == "hard" else 9999)
        m = rng.choice([7, 9, 11, 12, 13, 17])
        ans = n % m
        text = f"What is the remainder when {n} is divided by {m}?"
        expl = f"{n} = {m} x {n // m} + {ans}, so the remainder is {ans}."
        cands = [(ans + 1) % m, (ans + 2) % m, (ans + m - 1) % m, m - ans]
        opts, idx = _options(rng, str(ans), [str(c) for c in cands if c != ans] + [str((ans + k) % m) for k in range(3, m)])
        return _g(text, opts, idx, expl, "Number system", Q, d, Fraction(ans), kind=kind, n=n, m=m)
    if kind == "unit_digit":
        a = rng.choice([2, 3, 7, 8, 13, 17, 23, 27, 32, 47])
        b = rng.randint(20, 200)
        ans = pow(a, b, 10)
        text = f"What is the unit digit of {a}^{b}?"
        cycle = []
        x = a % 10
        while x not in cycle:
            cycle.append(x)
            x = (x * a) % 10
        expl = (f"Unit digits of powers of {a} repeat in the cycle {', '.join(map(str, cycle))} (length {len(cycle)}). "
                f"{b} mod {len(cycle)} = {b % len(cycle)}, so the unit digit is {ans}.")
        others = [str(c) for c in cycle if c != ans] + [str(k) for k in range(10) if k not in cycle]
        rng.shuffle(others)
        opts, idx = _options(rng, str(ans), others)
        return _g(text, opts, idx, expl, "Number system", Q, d, Fraction(ans), kind=kind, a=a, b=b)
    lim = rng.choice([100, 150, 200, 250, 300, 500])
    p, q = rng.sample([2, 3, 5, 7], 2)
    ans = lim // p + lim // q - lim // (p * q)
    text = f"How many integers from 1 to {lim} (inclusive) are divisible by {p} or {q}?"
    expl = (f"By inclusion-exclusion: {lim}//{p} + {lim}//{q} - {lim}//{p * q} = {lim // p} + {lim // q} - {lim // (p * q)} = {ans}.")
    cands = [Fraction(lim // p + lim // q), Fraction(lim // p + lim // q - 2 * (lim // (p * q))), Fraction(ans + 1)]
    opts, idx = _options(rng, N(Fraction(ans)), _num_distractors(Fraction(ans), cands, N))
    return _g(text, opts, idx, expl, "Number system", Q, d, Fraction(ans), kind=kind, lim=lim, p=p, q=q)


# ---------------------------------------------------------------- LCM and HCF

def lcm_hcf(rng: random.Random, difficulty: str, style: Style = GENERIC) -> Generated:
    d = shift(difficulty, style)
    kind = rng.choice(["hcf", "lcm", "bells"])
    if kind == "bells":
        ints = sorted(rng.sample([4, 6, 8, 9, 10, 12, 15, 18, 20, 24, 30], 3))
        lcm = ints[0]
        for x in ints[1:]:
            lcm = lcm * x // gcd(lcm, x)
        text = (f"Three bells ring at intervals of {ints[0]}, {ints[1]} and {ints[2]} seconds. If they ring together now, "
                "after how many seconds will they next ring together?")
        expl = f"They ring together after LCM({ints[0]}, {ints[1]}, {ints[2]}) = {lcm} seconds."
        cands = [Fraction(ints[0] * ints[1] * ints[2]), Fraction(sum(ints)), Fraction(lcm * 2), Fraction(ints[2] * 2)]
        fmt = lambda x: _fmt(x, " seconds")  # noqa: E731
        opts, idx = _options(rng, fmt(Fraction(lcm)), _num_distractors(Fraction(lcm), cands, fmt))
        return _g(text, opts, idx, expl, "LCM and HCF", Q, d, Fraction(lcm), kind=kind, ints=ints)
    h = rng.choice([4, 6, 8, 9, 12, 14, 15, 18])
    while True:
        x, y = rng.sample(range(2, 12), 2)
        if gcd(x, y) == 1:
            break
    a, b = h * x, h * y
    if kind == "hcf":
        ans = h
        text = f"What is the HCF (highest common factor) of {a} and {b}?"
        expl = f"{a} = {h} x {x} and {b} = {h} x {y}, where {x} and {y} share no common factor, so HCF = {h}."
        cands = [Fraction(h * 2), Fraction(h // 2) if h % 2 == 0 else Fraction(h + 3), Fraction(gcd(a, b * 2) * 2), Fraction(min(x, y))]
    else:
        ans = h * x * y
        text = f"What is the LCM (least common multiple) of {a} and {b}?"
        expl = f"LCM = (a x b) / HCF = ({a} x {b}) / {h} = {ans}."
        cands = [Fraction(a * b), Fraction(ans * 2), Fraction(ans // 2) if ans % 2 == 0 else Fraction(ans + h), Fraction(a + b)]
    opts, idx = _options(rng, N(Fraction(ans)), _num_distractors(Fraction(ans), cands, N))
    return _g(text, opts, idx, expl, "LCM and HCF", Q, d, Fraction(ans), kind=kind, a=a, b=b)


# ---------------------------------------------------------------- Ages

def ages(rng: random.Random, difficulty: str, style: Style = GENERIC) -> Generated:
    d = shift(difficulty, style)
    a_name, b_name = _two_names(rng, style)
    while True:
        p, q = rng.randint(2, 9), rng.randint(2, 9)
        k = rng.randint(2, 8)
        n = rng.randint(3, 12)
        if p == q or gcd(p, q) != 1:
            continue
        A, B = p * k, q * k
        g2 = gcd(A + n, B + n)
        r, s = (A + n) // g2, (B + n) // g2
        if (r, s) != (p, q) and r < 30 and s < 30:
            break
    text = (f"The present ages of {a_name} and {b_name} are in the ratio {p}:{q}. After {n} years the ratio of their ages "
            f"will be {r}:{s}. What is {a_name}'s present age?")
    expl = (f"Let the ages be {p}x and {q}x. Then ({p}x + {n}) / ({q}x + {n}) = {r}/{s}, so {s}({p}x + {n}) = {r}({q}x + {n}), "
            f"giving x = {k}. {a_name}'s age = {p} x {k} = {A} years.")
    fmt = lambda x: _fmt(x, " years")  # noqa: E731
    cands = [Fraction(B), Fraction(A + n), Fraction(p * (k + 1)), Fraction(abs(A - n))]
    opts, idx = _options(rng, fmt(Fraction(A)), _num_distractors(Fraction(A), cands, fmt))
    return _g(text, opts, idx, expl, "Ages", Q, d, Fraction(A), p=p, q=q, n=n, r=r, s=s)


# ---------------------------------------------------------------- Mixtures and alligations

def _ratio(a: int, b: int) -> str:
    g = gcd(a, b)
    return f"{a // g}:{b // g}"


def mixtures(rng: random.Random, difficulty: str, style: Style = GENERIC) -> Generated:
    d = shift(difficulty, style)
    item = rng.choice(["rice", "tea", "sugar", "wheat", "pulses"])
    while True:
        x = rng.randint(20, 60)
        y = x + rng.randint(6, 40)
        m = rng.randint(x + 1, y - 1)
        a, b = y - m, m - x
        if _ratio(a, b) != _ratio(b, a):
            break
    ans = _ratio(a, b)
    text = (f"In what ratio must {item} costing Rs {x} per kg be mixed with {item} costing Rs {y} per kg so that the "
            f"mixture costs Rs {m} per kg?")
    expl = (f"By alligation: (cheaper : dearer) = ({y} - {m}) : ({m} - {x}) = {a}:{b} = {ans}.")
    wrong = [_ratio(b, a), _ratio(a + b, b), _ratio(a, a + b), _ratio(y, x), _ratio(m - x + 1, y - m), _ratio(a + 1, b)]
    opts, idx = _options(rng, ans, [w for w in wrong if w != ans])
    return _g(text, opts, idx, expl, "Mixtures and alligations", Q, d, Fraction(a, b), x=x, y=y, m=m)


# ---------------------------------------------------------------- Mensuration

def mensuration(rng: random.Random, difficulty: str, style: Style = GENERIC) -> Generated:
    d = shift(difficulty, style)
    kind = rng.choice(["rect", "cylinder", "circle", "cube"])
    if kind == "rect":
        l, b = rng.randint(8, 40), rng.randint(3, 25)
        if l == b:
            l += 1
        per = 2 * (l + b)
        ans = Fraction(l * b)
        text = f"A rectangle has length {l} m and perimeter {per} m. What is its area?"
        expl = f"Breadth = {per}/2 - {l} = {b} m, so area = {l} x {b} = {l * b} sq m."
        cands = [Fraction(per * l), Fraction(l * l), Fraction(l * (b + 1)), Fraction(per)]
        fmt = lambda x: _fmt(x, " sq m")  # noqa: E731
        params = {"l": l, "per": per}
    elif kind == "cylinder":
        r = rng.choice([7, 14, 21])
        h = rng.randint(3, 20)
        ans = Fraction(22, 7) * r * r * h
        text = f"Find the volume of a cylinder with radius {r} cm and height {h} cm. (Take pi = 22/7)"
        expl = f"V = pi r^2 h = 22/7 x {r} x {r} x {h} = {_fmt(ans)} cu cm."
        cands = [Fraction(22, 7) * 2 * r * h, Fraction(22, 7) * r * h, ans * 2, Fraction(22, 7) * r * r]
        fmt = lambda x: _fmt(x, " cu cm")  # noqa: E731
        params = {"r": r, "h": h}
    elif kind == "circle":
        r = rng.choice([7, 14, 21, 28, 35])
        ans = Fraction(22, 7) * r * r
        text = f"What is the area of a circle of radius {r} cm? (Take pi = 22/7)"
        expl = f"Area = pi r^2 = 22/7 x {r} x {r} = {_fmt(ans)} sq cm."
        cands = [Fraction(22, 7) * 2 * r, ans * 2, Fraction(22, 7) * r * r / 2, Fraction(r * r)]
        fmt = lambda x: _fmt(x, " sq cm")  # noqa: E731
        params = {"r": r}
    else:
        a = rng.randint(3, 20)
        ans = Fraction(6 * a * a)
        text = f"What is the total surface area of a cube whose edge is {a} cm?"
        expl = f"Total surface area = 6a^2 = 6 x {a} x {a} = {6 * a * a} sq cm."
        cands = [Fraction(a ** 3), Fraction(4 * a * a), Fraction(12 * a), Fraction(6 * a)]
        fmt = lambda x: _fmt(x, " sq cm")  # noqa: E731
        params = {"a": a}
    opts, idx = _options(rng, fmt(ans), _num_distractors(ans, cands, fmt))
    return _g(text, opts, idx, expl, "Mensuration", Q, d, ans, kind=kind, **params)


# ---------------------------------------------------------------- Elementary statistics

def statistics(rng: random.Random, difficulty: str, style: Style = GENERIC) -> Generated:
    d = shift(difficulty, style)
    kind = rng.choice(["mean", "median", "mode", "range"])
    n = rng.choice([7, 9]) if kind == "median" else rng.randint(6, 9)
    while True:
        data = [rng.randint(10, 60) for _ in range(n)]
        if kind == "mode":
            m = rng.choice(data)
            data[rng.randrange(n)] = m
            data[rng.randrange(n)] = m
            counts = {v: data.count(v) for v in data}
            top = max(counts.values())
            if top >= 2 and sum(1 for v in counts.values() if v == top) == 1:
                break
        elif kind == "mean":
            if sum(data) % n == 0:
                break
        else:
            break
    s = sorted(data)
    if kind == "mean":
        ans = Fraction(sum(data), n)
        expl = f"Mean = sum / count = {sum(data)} / {n} = {_fmt(ans)}."
        cands = [Fraction(s[n // 2]), ans + 1, Fraction(sum(data), n - 1), Fraction(max(data) + min(data), 2)]
    elif kind == "median":
        ans = Fraction(s[n // 2])
        expl = f"Sorted: {', '.join(map(str, s))}. The middle ({n // 2 + 1}th) value is {s[n // 2]}."
        cands = [Fraction(data[n // 2]), Fraction(sum(data), n), Fraction(s[n // 2 - 1]), Fraction(s[n // 2 + 1])]
    elif kind == "mode":
        counts = {v: data.count(v) for v in data}
        mode = max(counts, key=counts.get)
        ans = Fraction(mode)
        expl = f"{mode} appears {counts[mode]} times, more than any other value, so the mode is {mode}."
        cands = [Fraction(s[n // 2]), Fraction(max(data)), Fraction(min(data)), Fraction(round(sum(data) / n))]
    else:
        ans = Fraction(max(data) - min(data))
        expl = f"Range = largest - smallest = {max(data)} - {min(data)} = {max(data) - min(data)}."
        cands = [Fraction(max(data)), Fraction(max(data) + min(data)), Fraction(s[-2] - s[1]), ans + 2]
    word = {"mean": "mean (average)", "median": "median", "mode": "mode", "range": "range"}[kind]
    text = f"Find the {word} of the following data: {', '.join(map(str, data))}."
    opts, idx = _options(rng, N(ans), _num_distractors(ans, cands, N))
    return _g(text, opts, idx, expl, "Elementary statistics", Q, d, ans, kind=kind, data=data)


# ---------------------------------------------------------------- Data interpretation (table)

def data_interpretation(rng: random.Random, difficulty: str, style: Style = GENERIC) -> Generated:
    d = shift(difficulty, style)
    years = [2021, 2022, 2023]
    products = rng.sample(["Laptops", "Phones", "Tablets", "Monitors", "Printers", "Routers"], 4)
    table = {p: [rng.randint(4, 40) * 10 for _ in years] for p in products}
    kind = rng.choice(["total", "pct_change", "average", "ratio"])
    p1, p2 = rng.sample(products, 2)
    header = "Units sold (in hundreds) by a store:\n" + "Product | " + " | ".join(map(str, years)) + "\n" + "\n".join(
        f"{p} | " + " | ".join(map(str, table[p])) for p in products
    )
    if kind == "total":
        y = rng.randrange(3)
        ans = Fraction(sum(table[p][y] for p in products))
        q = f"What is the total number of units (in hundreds) sold in {years[y]}?"
        expl = f"Add the {years[y]} column: " + " + ".join(str(table[p][y]) for p in products) + f" = {_fmt(ans)}."
        cands = [ans + 10, ans - 10, Fraction(sum(table[p][(y + 1) % 3] for p in products)), ans + 20]
        fmt = N
    elif kind == "pct_change":
        while table[p1][0] == table[p1][2]:
            table[p1][2] += 10
            header = "Units sold (in hundreds) by a store:\n" + "Product | " + " | ".join(map(str, years)) + "\n" + "\n".join(
                f"{p} | " + " | ".join(map(str, table[p])) for p in products)
        a, b = table[p1][0], table[p1][2]
        ans = Fraction(b - a, a) * 100
        q = f"By what percentage did {p1} sales change from 2021 to 2023? (negative = decrease)"
        expl = f"Change = ({b} - {a}) / {a} x 100 = {_fmt(ans)}%."
        cands = [Fraction(b - a, b) * 100, ans + 10, -ans, Fraction(b - a)]
        fmt = lambda x: _fmt(x, "%")  # noqa: E731
        opts, idx = _options(rng, fmt(ans), [fmt(c) for c in cands if fmt(c) != fmt(ans)] + [fmt(ans + k * 5) for k in (2, 3, 4)])
        return _g(header + "\n\n" + q, opts, idx, expl, "Data interpretation", DI, d, ans, kind=kind, table=table, p1=p1)
    elif kind == "average":
        ans = Fraction(sum(table[p1]), 3)
        q = f"What is the average yearly sales (in hundreds) of {p1} over the three years?"
        expl = f"({' + '.join(map(str, table[p1]))}) / 3 = {_fmt(ans)}."
        cands = [Fraction(sum(table[p1]), 2), ans + 10, Fraction(table[p1][1]), ans + 5]
        fmt = N
    else:
        y = rng.randrange(3)
        a, b = table[p1][y], table[p2][y]
        g = gcd(a, b)
        ans_s = f"{a // g}:{b // g}"
        q = f"What is the ratio of {p1} sales to {p2} sales in {years[y]}?"
        expl = f"{a}:{b} = {ans_s} (divide both by {g})."
        wrong = [f"{b // g}:{a // g}", f"{a // g + 1}:{b // g}", f"{a // g}:{b // g + 1}", f"{a // g + 2}:{b // g + 1}"]
        opts, idx = _options(rng, ans_s, [w for w in wrong if w != ans_s])
        return _g(header + "\n\n" + q, opts, idx, expl, "Data interpretation", DI, d, Fraction(a, b), kind=kind,
                  table=table, p1=p1, p2=p2, year=years[y])
    opts, idx = _options(rng, fmt(ans), _num_distractors(ans, cands, fmt))
    return _g(header + "\n\n" + q, opts, idx, expl, "Data interpretation", DI, d, ans, kind=kind, table=table, p1=p1)


# ---------------------------------------------------------------- Permutations and combinations

WORDS = ["BANANA", "LETTER", "APPLE", "COFFEE", "SUCCESS", "BALLOON", "OFFICE", "GARDEN", "PENCIL", "MANGO", "PUZZLE"]


def perm_comb(rng: random.Random, difficulty: str, style: Style = GENERIC) -> Generated:
    d = shift(difficulty, style)
    kind = rng.choice(["word", "committee", "circular"])
    if kind == "word":
        w = rng.choice(WORDS)
        ans = factorial(len(w))
        reps = []
        for ch in sorted(set(w)):
            c = w.count(ch)
            if c > 1:
                ans //= factorial(c)
                reps.append(f"{ch} x{c}")
        text = f"In how many different ways can the letters of the word {w} be arranged?"
        expl = f"{len(w)} letters" + (f" with repeats ({', '.join(reps)})" if reps else " all different") + f": {len(w)}! / (repeats)! = {ans}."
        cands = [Fraction(factorial(len(w))), Fraction(ans * 2), Fraction(factorial(len(w) - 1)), Fraction(ans + len(w))]
        params = {"word": w}
    elif kind == "committee":
        men, women = rng.randint(4, 8), rng.randint(3, 7)
        km, kw = rng.randint(1, 3), rng.randint(1, 3)
        km, kw = min(km, men - 1), min(kw, women - 1)
        ans = comb(men, km) * comb(women, kw)
        text = (f"A committee of {km} men and {kw} women is to be chosen from {men} men and {women} women. "
                "In how many ways can this be done?")
        expl = f"C({men},{km}) x C({women},{kw}) = {comb(men, km)} x {comb(women, kw)} = {ans}."
        cands = [Fraction(comb(men, km) + comb(women, kw)), Fraction(comb(men + women, km + kw)), Fraction(ans * 2), Fraction(men * women)]
        params = {"men": men, "women": women, "km": km, "kw": kw}
    else:
        n = rng.randint(4, 8)
        ans = factorial(n - 1)
        text = f"In how many ways can {n} people be seated around a circular table?"
        expl = f"Fix one person to remove rotations: ({n} - 1)! = {ans}."
        cands = [Fraction(factorial(n)), Fraction(factorial(n - 1) // 2), Fraction(factorial(n - 2)), Fraction(n * n)]
        params = {"n": n}
    a = Fraction(ans)
    opts, idx = _options(rng, N(a), _num_distractors(a, cands, N))
    return _g(text, opts, idx, expl, "Permutations and combinations", Q, d, a, kind=kind, **params)


# ---------------------------------------------------------------- Logarithms

def logarithms(rng: random.Random, difficulty: str, style: Style = GENERIC) -> Generated:
    d = shift(difficulty, style)
    if rng.random() < 0.5:
        b = rng.choice([2, 3, 4, 5, 6, 7])
        k = rng.randint(2, 6 if b < 5 else 4)
        j = rng.randint(1, 3)
        x = b ** (k + j)
        text = f"What is the value of log base {b} of {x}?"
        ans = Fraction(k + j)
        expl = f"{x} = {b}^{k + j}, so log_{b}({x}) = {k + j}."
        cands = [Fraction(x, b), ans + 1, ans - 1, Fraction(k * j)]
        params = {"kind": "exact", "b": b, "x": x}
    else:
        a2, a3 = rng.randint(0, 4), rng.randint(0, 3)
        if a2 + a3 == 0:
            a2 = 2
        x = 2 ** a2 * 3 ** a3
        ans = Fraction(3010, 10000) * a2 + Fraction(4771, 10000) * a3
        text = f"Given log 2 = 0.3010 and log 3 = 0.4771 (base 10), find log {x}."
        expl = f"{x} = 2^{a2} x 3^{a3}, so log {x} = {a2}(0.3010) + {a3}(0.4771) = {float(ans):.4f}."
        cands = [ans + Fraction(3010, 10000), ans - Fraction(1, 10), Fraction(3010, 10000) * a3 + Fraction(4771, 10000) * a2, ans * 2]
        params = {"kind": "given", "x": x}
    fmt = (lambda v: f"{float(v):.4f}") if params["kind"] == "given" else N
    opts, idx = _options(rng, fmt(ans), _num_distractors(ans, cands, fmt))
    return _g(text, opts, idx, expl, "Logarithms", Q, d, ans, **params)


# ---------------------------------------------------------------- Calendars

DAYS = list(calendar.day_name)  # Monday..Sunday
MONTHS = list(calendar.month_name)[1:]


def calendars(rng: random.Random, difficulty: str, style: Style = GENERIC) -> Generated:
    d = shift(difficulty, style)
    year = rng.randint(1995, 2035)
    month = rng.randint(1, 12)
    day = rng.randint(1, calendar.monthrange(year, month)[1])
    first = date(year, 1, 1)
    target = date(year, month, day)
    ans = DAYS[target.weekday()]
    if rng.random() < 0.6:
        text = (f"If 1 January {year} was a {DAYS[first.weekday()]}, what day of the week was "
                f"{day} {MONTHS[month - 1]} {year}?")
    else:
        text = f"What day of the week was {day} {MONTHS[month - 1]} {year}?"
    gap = (target - first).days
    leap = calendar.isleap(year)
    expl = (f"{year} is {'a leap' if leap else 'not a leap'} year. {day} {MONTHS[month - 1]} is {gap} days after 1 January; "
            f"{gap} mod 7 = {gap % 7} odd days, so move {gap % 7} days on from {DAYS[first.weekday()]}: {ans}.")
    wrong = [DAYS[(target.weekday() + k) % 7] for k in (1, 6, 2, 5)]
    opts, idx = _options(rng, ans, wrong)
    return _g(text, opts, idx, expl, "Calendars", LR, d, None, year=year, month=month, day=day)


# ---------------------------------------------------------------- Direction sense

TRIPLES = [(3, 4, 5), (6, 8, 10), (5, 12, 13), (8, 15, 17), (9, 12, 15), (12, 16, 20), (7, 24, 25)]
VEC = {"north": (0, 1), "east": (1, 0), "south": (0, -1), "west": (-1, 0)}
RIGHT = {"north": "east", "east": "south", "south": "west", "west": "north"}
LEFT = {v: k for k, v in RIGHT.items()}


def direction_sense(rng: random.Random, difficulty: str, style: Style = GENERIC) -> Generated:
    d = shift(difficulty, style)
    name = rng.choice(style.names)
    a, b, c = rng.choice(TRIPLES)
    k = rng.choice([1, 2, 3])
    a, b, c = a * k, b * k, c * k
    # Walk: a forward, turn, extra (d1) then turn twice (back d1) so net = (a, b) with an extra detour on hard.
    start = rng.choice(list(VEC))
    turn1 = rng.choice(["right", "left"])
    dir2 = RIGHT[start] if turn1 == "right" else LEFT[start]
    steps = [(start, a), (dir2, b)]
    words = [f"walks {a} m {start}", f"turns {turn1} and walks {b} m"]
    if d == "hard":
        extra = rng.randint(2, 9)
        dir3 = RIGHT[dir2] if rng.random() < 0.5 else LEFT[dir2]
        turn3 = "right" if dir3 == RIGHT[dir2] else "left"
        back = RIGHT[RIGHT[dir3]]
        turn4 = "right" if back == RIGHT[dir3] else "left"
        # dir3 then reverse of dir3 is two turns; use: forward extra, then turn back (two same turns) and walk extra
        steps += [(dir3, extra), (back, extra)]
        words += [f"turns {turn3} and walks {extra} m", f"turns around and walks {extra} m back"]
        del turn4
    x = sum(VEC[dd][0] * n for dd, n in steps)
    y = sum(VEC[dd][1] * n for dd, n in steps)
    dist = Fraction(c)
    text = f"{name} starts from a point, " + ", then ".join(words) + ". How far is " + name + " from the starting point?"
    expl = (f"Net displacement is {abs(x)} m {'east' if x > 0 else 'west'} and {abs(y)} m {'north' if y > 0 else 'south'}. "
            f"Distance = sqrt({abs(x)}^2 + {abs(y)}^2) = {c} m.")
    fmt = lambda v: _fmt(v, " m")  # noqa: E731
    cands = [Fraction(a + b), Fraction(abs(a - b)), dist + k, Fraction(a + b + (0 if d != "hard" else 2))]
    opts, idx = _options(rng, fmt(dist), _num_distractors(dist, cands, fmt))
    return _g(text, opts, idx, expl, "Direction sense", LR, d, dist, steps=steps)


# ---------------------------------------------------------------- Coding-decoding

CODE_WORDS = ["CAT", "DOG", "SUN", "PEN", "BOOK", "LAMP", "TREE", "FISH", "GOLD", "RAIN", "STAR", "MILK", "DESK",
              "COLD", "WIND", "ROSE", "BIRD", "SHIP", "FARM", "KITE"]


def _shift_word(w: str, k: int) -> str:
    return "".join(chr((ord(ch) - 65 + k) % 26 + 65) for ch in w)


def coding_decoding(rng: random.Random, difficulty: str, style: Style = GENERIC) -> Generated:
    d = shift(difficulty, style)
    w1, w2 = rng.sample(CODE_WORDS, 2)
    k = rng.choice([1, 2, 3, -1, -2, 4]) if d != "easy" else rng.choice([1, 2])
    reverse = d == "hard" and rng.random() < 0.6

    def enc(w: str) -> str:
        s = _shift_word(w, k)
        return s[::-1] if reverse else s

    ans = enc(w2)
    text = f"In a certain code, {w1} is written as {enc(w1)}. How is {w2} written in that code?"
    rule = f"each letter is shifted {abs(k)} place{'s' if abs(k) != 1 else ''} {'forward' if k > 0 else 'backward'}"
    expl = f"In the example {rule}" + (", and then the word is reversed" if reverse else "") + f". Applying the same to {w2} gives {ans}."
    wrong = [_shift_word(w2, k + 1), _shift_word(w2, -k), _shift_word(w2, k)[::-1] if not reverse else _shift_word(w2, k),
             _shift_word(w2, k - 1) if k != 1 else _shift_word(w2, 2), w2[::-1]]
    opts, idx = _options(rng, ans, [x for x in wrong if x != ans])
    return _g(text, opts, idx, expl, "Coding-decoding", LR, d, None, w1=w1, w2=w2)


# ---------------------------------------------------------------- Bit manipulation

def bit_manipulation(rng: random.Random, difficulty: str, style: Style = GENERIC) -> Generated:
    d = shift(difficulty, style)
    kind = rng.choice(["popcount", "and", "or", "xor", "shift", "clear_lowest"])
    a, b = rng.randint(5, 255), rng.randint(5, 255)
    if kind == "popcount":
        ans = bin(a).count("1")
        text = f"How many bits are set to 1 in the binary representation of the unsigned integer {a}?"
        expl = f"{a} in binary is {bin(a)[2:]}, which has {ans} ones."
        cands = [Fraction(ans + 1), Fraction(ans - 1) if ans > 1 else Fraction(ans + 2), Fraction(len(bin(a)) - 2), Fraction(8 - ans) if ans != 4 else Fraction(ans + 3)]
    elif kind in ("and", "or", "xor"):
        op = {"and": "&", "or": "|", "xor": "^"}[kind]
        ans = {"and": a & b, "or": a | b, "xor": a ^ b}[kind]
        text = f"In C, what is the value of ({a} {op} {b})?"
        expl = f"{a} = {bin(a)[2:].zfill(8)}, {b} = {bin(b)[2:].zfill(8)}; bitwise {kind.upper()} = {bin(ans)[2:].zfill(8)} = {ans}."
        cands = [Fraction(a & b), Fraction(a | b), Fraction(a ^ b), Fraction(a + b)]
    elif kind == "shift":
        k = rng.randint(1, 4)
        if rng.random() < 0.5:
            ans, opx = a << k, "<<"
        else:
            ans, opx = a >> k, ">>"
        text = f"In C, what is the value of ({a} {opx} {k}) for an unsigned int?"
        expl = f"{opx} {k} {'multiplies' if opx == '<<' else 'divides (integer)'} by 2^{k}: {ans}."
        cands = [Fraction(a << k if opx == ">>" else a >> k), Fraction(a * k), Fraction(ans + 1), Fraction(a)]
    else:
        ans = a & (a - 1)
        text = f"In C, what is the value of (x & (x - 1)) when x = {a}?"
        expl = f"x & (x - 1) clears the lowest set bit: {bin(a)[2:]} -> {bin(ans)[2:] if ans else '0'} = {ans}."
        cands = [Fraction(a - 1), Fraction(a & -a), Fraction(a | (a - 1)), Fraction(ans + 1)]
    v = Fraction(ans)
    opts, idx = _options(rng, N(v), _num_distractors(v, [c for c in cands if c >= 0], N))
    return _g(text, opts, idx, expl, "Bit manipulation", PL, d, v, kind=kind, a=a, b=b)


# ---------------------------------------------------------------- Pseudocode output

def _pseudo_sum_mod(rng):
    n, k = rng.randint(8, 25), rng.choice([2, 3, 4, 5])
    code = (f"Integer s = 0, i\nfor (i = 1 to {n})\n    if (i mod {k} == 0)\n        s = s + i\n    end if\nend for\nPrint s")
    s = sum(i for i in range(1, n + 1) if i % k == 0)
    return code, s, f"s adds every i from 1 to {n} that is a multiple of {k}: total {s}."


def _pseudo_reverse(rng):
    n = rng.randint(1203, 98765)
    while n % 10 == 0:
        n += 1
    code = (f"Integer n = {n}, r = 0\nwhile (n > 0)\n    r = r * 10 + n mod 10\n    n = n / 10\nend while\nPrint r")
    r = int(str(n)[::-1])
    return code, r, f"The loop takes the last digit each time and builds the reverse of {n}: {r} (/ is integer division)."


def _pseudo_recursion(rng):
    c = rng.randint(1, 4)
    m = rng.randint(4, 9)
    code = (f"Function f(Integer n)\n    if (n <= 1)\n        return 1\n    end if\n    return f(n - 1) + n * {c}\nend function\n"
            f"Print f({m})")

    def f(n):
        return 1 if n <= 1 else f(n - 1) + n * c

    return code, f(m), f"f({m}) = 1 + {c} x (2 + 3 + ... + {m}) = {f(m)}."


def _pseudo_nested(rng):
    n = rng.randint(3, 8)
    code = (f"Integer c = 0, i, j\nfor (i = 1 to {n})\n    for (j = i to {n})\n        c = c + 1\n    end for\nend for\nPrint c")
    cnt = n * (n + 1) // 2
    return code, cnt, f"For each i the inner loop runs {n} - i + 1 times: {n} + {n - 1} + ... + 1 = {cnt}."


def _pseudo_bitwise(rng):
    a, b = rng.randint(3, 60), rng.randint(3, 60)
    code = (f"Integer a = {a}, b = {b}\na = a ^ b\nb = a ^ b\na = a ^ b\nPrint a - b")
    return code, b - a, f"The three XOR steps swap a and b, so a = {b}, b = {a} and a - b = {b - a}."


def _pseudo_while_div(rng):
    n = rng.randint(40, 999)
    k = rng.choice([2, 3])
    code = (f"Integer n = {n}, c = 0\nwhile (n > 1)\n    n = n / {k}\n    c = c + 1\nend while\nPrint c")
    c, x = 0, n
    while x > 1:
        x //= k
        c += 1
    return code, c, f"Integer-dividing {n} by {k} until it is 1 or less takes {c} steps."


PSEUDO_KINDS = [_pseudo_sum_mod, _pseudo_reverse, _pseudo_recursion, _pseudo_nested, _pseudo_bitwise, _pseudo_while_div]


def pseudocode_output(rng: random.Random, difficulty: str, style: Style = GENERIC) -> Generated:
    d = shift(difficulty, style)
    maker = rng.choice(PSEUDO_KINDS)
    code, out, why = maker(rng)
    v = Fraction(out)
    text = "What will be the output of the following pseudocode? (/ is integer division)\n\n" + code
    cands = [v + 1, v - 1, v * 2 if v else Fraction(2), v + 10]
    opts, idx = _options(rng, N(v), [N(c) for c in cands if c != v] + [N(v + k) for k in (2, 3, -2, 5)])
    return _g(text, opts, idx, why, "Pseudocode output", PL, d, v, kind=maker.__name__, code=code)


MORE_TEMPLATES = {
    "Number system": number_system,
    "LCM and HCF": lcm_hcf,
    "Ages": ages,
    "Mixtures and alligations": mixtures,
    "Mensuration": mensuration,
    "Elementary statistics": statistics,
    "Data interpretation": data_interpretation,
    "Permutations and combinations": perm_comb,
    "Logarithms": logarithms,
    "Calendars": calendars,
    "Direction sense": direction_sense,
    "Coding-decoding": coding_decoding,
    "Bit manipulation": bit_manipulation,
    "Pseudocode output": pseudocode_output,
}
