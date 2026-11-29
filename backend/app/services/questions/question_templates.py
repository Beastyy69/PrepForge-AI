# ===== Yeh file kya karti hai =====
# Maths/aptitude questions ke "saanche" (templates). Question hardcoded nahi hai:
# har baar random numbers chune jaate hain aur SAHI ANSWER Python khud calculate karta hai
# (Fraction se exact maths) - isliye answer hamesha 100% sahi hota hai, AI ki zaroorat nahi.
# Galat options (distractors) aam galtiyon se banaye jaate hain, taaki question asli jaisa lage.

"""Parametric question templates with computed answers (no AI, correct by construction)."""

import inspect
import random
from dataclasses import dataclass, field
from fractions import Fraction
from math import gcd


@dataclass
class Generated:
    question_text: str
    options: list[str]
    correct_option_index: int
    explanation: str
    topic: str
    category: str
    difficulty: str
    answer_value: Fraction | None  # exact correct value (for tests / audit)
    params: dict = field(default_factory=dict)  # input values (tests recompute the answer independently)


def _fmt(x: Fraction | int | float, unit: str = "", money: bool = False) -> str:
    """Number ko saaf text me likho: 12, 7.5, Rs 1,050.25"""
    x = Fraction(x)
    if x.denominator == 1:
        s = f"{x.numerator:,}" if money else str(x.numerator)
    else:
        s = f"{float(x):,.2f}" if money else f"{float(x):.2f}".rstrip("0").rstrip(".")
    if money:
        return f"Rs {s}"
    return f"{s}{unit}"


def _options(rng: random.Random, correct: str, wrong: list[str]) -> tuple[list[str], int]:
    """4 unique options banao (1 sahi + 3 galat), shuffle karo, sahi ka index lautao."""
    pool = []
    for w in wrong:
        if w != correct and w not in pool:
            pool.append(w)
    if len(pool) < 3:
        raise ValueError("not enough distinct distractors")
    opts = [correct] + pool[:3]
    rng.shuffle(opts)
    return opts, opts.index(correct)


def _num_distractors(value: Fraction, candidates: list[Fraction], fmt, upper: Fraction | None = None) -> list[str]:
    """Galat options: pehle common-mistake wale, kam pade to aas-paas ke numbers.
    upper: isse bada option nahi (jaise probability <= 1)."""
    ok = lambda c: c > 0 and (upper is None or c < upper)  # noqa: E731
    seen = {fmt(value)}
    out = []
    for c in candidates:
        if ok(c) and fmt(c) not in seen:
            seen.add(fmt(c))
            out.append(fmt(c))
    step = max(Fraction(1), value / 10) if upper is None else Fraction(1, 36)
    k = 1
    while len(out) < 3:
        for c in (value + step * k, value - step * k):
            if ok(c) and fmt(c) not in seen:
                seen.add(fmt(c))
                out.append(fmt(c))
        k += 1
        if k > 200:
            raise ValueError("could not build distractors")
    return out


# Saaf answer wale number pairs (code se nikale, haath se nahi likhe)
_WORK_PAIRS = [(a, b) for a in range(4, 61) for b in range(a + 1, 91) if (a * b) % (a + b) == 0]
_PIPE_PAIRS = [(a, b) for a in range(2, 31) for b in range(a + 1, 61) if (a * b) % (b - a) == 0 and a * b // (b - a) <= 60]


# ---------- Templates (har ek: rng -> Generated) ----------

def percentage_of(rng: random.Random, difficulty: str) -> Generated:
    p = rng.choice([5, 12, 15, 18, 24, 35, 45, 62, 75] if difficulty != "easy" else [10, 20, 25, 40, 50])
    base = rng.choice([40, 60, 80, 120, 160, 240, 360, 480, 640, 840])
    ans = Fraction(p * base, 100)
    fmt = lambda x: _fmt(x)  # noqa: E731
    opts, idx = _options(rng, fmt(ans), _num_distractors(ans, [Fraction(base * 100, p), ans * 10, ans + p, Fraction(p * base, 10)], fmt))
    return Generated(
        f"What is {p}% of {base}?", opts, idx,
        f"{p}% of {base} = {p}/100 x {base} = {fmt(ans)}.",
        "Percentages", "quantitative_aptitude", difficulty, ans,
    )


def profit_loss(rng: random.Random, difficulty: str) -> Generated:
    cp = rng.choice(range(200, 2001, 40))
    r = rng.choice([10, 15, 20, 25, 30, 12, 8])
    gain = rng.random() < 0.6
    sp = Fraction(cp * (100 + r if gain else 100 - r), 100)
    word = "profit" if gain else "loss"
    fmt = lambda x: _fmt(x, money=True)  # noqa: E731
    wrong_dir = Fraction(cp * (100 - r if gain else 100 + r), 100)
    opts, idx = _options(rng, fmt(sp), _num_distractors(sp, [wrong_dir, Fraction(cp * r, 100), sp + cp * Fraction(r, 200)], fmt))
    return Generated(
        f"An article is bought for Rs {cp:,} and sold at a {word} of {r}%. What is the selling price?",
        opts, idx,
        f"SP = CP x (100 {'+' if gain else '-'} {r})/100 = {cp} x {100 + r if gain else 100 - r}/100 = {fmt(sp)}.",
        "Profit and loss", "quantitative_aptitude", difficulty, sp,
    )


def simple_interest(rng: random.Random, difficulty: str) -> Generated:
    p = rng.choice(range(2000, 20001, 500))
    r = rng.choice([4, 5, 6, 7, 8, 9, 10, 12])
    t = rng.choice([2, 3, 4, 5])
    si = Fraction(p * r * t, 100)
    fmt = lambda x: _fmt(x, money=True)  # noqa: E731
    ci = Fraction(p) * (Fraction(100 + r, 100) ** t) - p
    opts, idx = _options(rng, fmt(si), _num_distractors(si, [si + p, Fraction(p * r, 100), ci], fmt))
    return Generated(
        f"What is the simple interest on Rs {p:,} at {r}% per annum for {t} years?",
        opts, idx,
        f"SI = P x R x T / 100 = {p} x {r} x {t} / 100 = {fmt(si)}.",
        "Simple interest", "quantitative_aptitude", difficulty, si,
    )


def compound_interest(rng: random.Random, difficulty: str) -> Generated:
    r = rng.choice([5, 10, 20])
    p = rng.choice([4000, 8000, 10000, 12000, 16000, 20000])
    t = 2 if difficulty != "hard" else rng.choice([2, 3])
    ci = Fraction(p) * (Fraction(100 + r, 100) ** t) - p
    si = Fraction(p * r * t, 100)
    fmt = lambda x: _fmt(x, money=True)  # noqa: E731
    opts, idx = _options(rng, fmt(ci), _num_distractors(ci, [si, ci + p, Fraction(p) * (Fraction(100 + r, 100) ** (t + 1)) - p], fmt))
    return Generated(
        f"What is the compound interest on Rs {p:,} at {r}% per annum for {t} years, compounded annually?",
        opts, idx,
        f"Amount = {p} x (1 + {r}/100)^{t} = {fmt(ci + p)}. CI = Amount - Principal = {fmt(ci)}.",
        "Compound interest", "quantitative_aptitude", difficulty, ci,
    )


def time_and_work(rng: random.Random, difficulty: str) -> Generated:
    # Saare (a, b) pairs jinka answer poora number aata hai: a*b/(a+b)
    a, b = rng.choice(_WORK_PAIRS)
    ans = Fraction(a * b, a + b)
    fmt = lambda x: _fmt(x, " days")  # noqa: E731
    opts, idx = _options(rng, fmt(ans), _num_distractors(ans, [Fraction(a + b, 2), Fraction(abs(b - a)), Fraction(a * b, b - a) if b != a else ans + 1], fmt))
    return Generated(
        f"A can complete a piece of work in {a} days and B can complete it in {b} days. "
        "Working together, in how many days will they complete it?",
        opts, idx,
        f"Combined rate = 1/{a} + 1/{b} = {Fraction(1, a) + Fraction(1, b)} of the work per day, so time = {fmt(ans)}.",
        "Time and work", "quantitative_aptitude", difficulty, ans,
    )


def train_speed(rng: random.Random, difficulty: str) -> Generated:
    ms = rng.choice([10, 15, 20, 25, 30])  # m/s
    t = rng.choice([6, 8, 9, 10, 12, 15, 18])
    length = ms * t
    kmh = Fraction(ms * 18, 5)
    fmt = lambda x: _fmt(x, " km/h")  # noqa: E731
    opts, idx = _options(rng, fmt(kmh), _num_distractors(kmh, [Fraction(ms), Fraction(ms * 5, 18), kmh + 18], fmt))
    return Generated(
        f"A train {length} m long passes a pole in {t} seconds. What is its speed in km/h?",
        opts, idx,
        f"Speed = {length}/{t} = {ms} m/s = {ms} x 18/5 = {fmt(kmh)}.",
        "Time, speed and distance", "quantitative_aptitude", difficulty, kmh,
    )


def ratio_share(rng: random.Random, difficulty: str) -> Generated:
    while True:
        a, b = rng.randint(2, 9), rng.randint(2, 11)
        if a != b and gcd(a, b) == 1:
            break
    k = rng.randint(3, 12)
    total = (a + b) * k
    larger = max(a, b) * k
    fmt = lambda x: _fmt(x)  # noqa: E731
    opts, idx = _options(rng, fmt(Fraction(larger)), _num_distractors(Fraction(larger), [Fraction(min(a, b) * k), Fraction(total, 2), Fraction(larger + k)], fmt))
    return Generated(
        f"Two numbers are in the ratio {a}:{b} and their sum is {total}. What is the larger number?",
        opts, idx,
        f"Total parts = {a + b}, one part = {total}/{a + b} = {k}, larger = {max(a, b)} x {k} = {larger}.",
        "Ratio and proportion", "quantitative_aptitude", difficulty, Fraction(larger),
    )


def averages(rng: random.Random, difficulty: str) -> Generated:
    while True:
        n = rng.randint(5, 9)
        avg = rng.randint(20, 60)
        x = rng.randint(avg - 15, avg + 30)
        if x > 0 and (n * avg - x) % (n - 1) == 0 and x != avg:
            break
    new = Fraction(n * avg - x, n - 1)
    fmt = lambda x_: _fmt(x_)  # noqa: E731
    opts, idx = _options(rng, fmt(new), _num_distractors(new, [Fraction(n * avg - x, n), Fraction(avg), new + 2], fmt))
    return Generated(
        f"The average of {n} numbers is {avg}. If one number, {x}, is removed, what is the average of the remaining numbers?",
        opts, idx,
        f"Total = {n} x {avg} = {n * avg}. New total = {n * avg - x}, new average = {n * avg - x}/{n - 1} = {fmt(new)}.",
        "Averages", "quantitative_aptitude", difficulty, new,
    )


def boats_streams(rng: random.Random, difficulty: str) -> Generated:
    boat = rng.randint(8, 25)
    stream = rng.randint(2, 6)
    down, up = boat + stream, boat - stream
    fmt = lambda x: _fmt(x, " km/h")  # noqa: E731
    opts, idx = _options(rng, fmt(Fraction(boat)), _num_distractors(Fraction(boat), [Fraction(stream), Fraction(down), Fraction(up)], fmt))
    return Generated(
        f"A boat goes {down} km/h downstream and {up} km/h upstream. What is the speed of the boat in still water?",
        opts, idx,
        f"Speed in still water = (downstream + upstream)/2 = ({down} + {up})/2 = {boat} km/h.",
        "Boats and streams", "quantitative_aptitude", difficulty, Fraction(boat),
    )


def pipes_cisterns(rng: random.Random, difficulty: str) -> Generated:
    a, b = rng.choice(_PIPE_PAIRS)
    ans = Fraction(a * b, b - a)
    fmt = lambda x: _fmt(x, " hours")  # noqa: E731
    opts, idx = _options(rng, fmt(ans), _num_distractors(ans, [Fraction(a * b, a + b), Fraction(b - a), Fraction(a + b)], fmt))
    return Generated(
        f"Pipe A can fill a tank in {a} hours and pipe B can empty it in {b} hours. "
        "If both are opened together on an empty tank, how long will it take to fill it?",
        opts, idx,
        f"Net rate = 1/{a} - 1/{b} = {Fraction(1, a) - Fraction(1, b)} of the tank per hour, so time = {fmt(ans)}.",
        "Pipes and cisterns", "quantitative_aptitude", difficulty, ans,
    )


def number_series(rng: random.Random, difficulty: str) -> Generated:
    kind = rng.choice(["ap", "gp", "sq", "diff"])
    if kind == "ap":
        a, d = rng.randint(2, 20), rng.randint(3, 12)
        terms = [a + d * i for i in range(6)]
        rule = f"Add {d} each time."
    elif kind == "gp":
        a, r = rng.randint(2, 5), rng.choice([2, 3])
        terms = [a * r**i for i in range(6)]
        rule = f"Multiply by {r} each time."
    elif kind == "sq":
        s, c = rng.randint(1, 5), rng.choice([0, 1, 2, -1])
        terms = [(s + i) ** 2 + c for i in range(6)]
        rule = f"Terms are n^2 {'+' if c >= 0 else '-'} {abs(c)} for consecutive n." if c else "Consecutive perfect squares."
    else:
        a, d = rng.randint(1, 10), rng.randint(2, 5)
        terms = [a]
        for i in range(5):
            terms.append(terms[-1] + d * (i + 1))
        rule = f"Differences increase by {d}: {d}, {2 * d}, {3 * d}, ..."
    shown, ans = terms[:5], terms[5]
    fmt = lambda x: _fmt(x)  # noqa: E731
    opts, idx = _options(rng, fmt(Fraction(ans)), _num_distractors(Fraction(ans), [Fraction(ans + 1), Fraction(ans - 2), Fraction(2 * shown[-1] - shown[-2])], fmt))
    return Generated(
        f"Find the next term in the series: {', '.join(map(str, shown))}, ?",
        opts, idx, f"{rule} Next term = {ans}.",
        "Number series", "logical_reasoning", difficulty, Fraction(ans),
    )


def clock_angle(rng: random.Random, difficulty: str) -> Generated:
    h = rng.randint(1, 11)
    m = rng.choice(range(0, 60, 2 if difficulty == "hard" else 10))
    raw = abs(30 * h - Fraction(11, 2) * m)
    ans = min(raw, 360 - raw)
    fmt = lambda x: _fmt(x, " degrees")  # noqa: E731
    opts, idx = _options(rng, fmt(ans), _num_distractors(ans, [360 - ans, abs(30 * h - 6 * m), ans + 15], fmt))
    return Generated(
        f"What is the smaller angle between the hour and minute hands of a clock at {h}:{m:02d}?",
        opts, idx,
        f"Angle = |30 x H - 5.5 x M| = |30 x {h} - 5.5 x {m}| = {_fmt(raw)}; the smaller angle is {fmt(ans)}.",
        "Clocks", "logical_reasoning", difficulty, ans,
    )


CARD_EVENTS = [  # (event text, favourable cards out of 52) - standard deck facts
    ("a king", 4), ("a heart", 13), ("a face card (jack, queen or king)", 12), ("a red card", 26),
    ("a red king", 2), ("an ace or a king", 8), ("a black face card", 6), ("a spade or an ace", 16),
]


def probability(rng: random.Random, difficulty: str) -> Generated:
    """4 variants: do dice ka sum, coins, bag me balls, playing cards."""
    kind = rng.choice(["dice", "coins", "bag", "cards"])
    fmt = lambda x: f"{x.numerator}/{x.denominator}"  # noqa: E731
    if kind == "dice":
        return dice_probability(rng, difficulty)
    if kind == "coins":
        n = rng.randint(2, 5)
        k = rng.randint(0, n)
        from math import comb

        ways = comb(n, k)
        ans = Fraction(ways, 2**n)
        text = f"{n} fair coins are tossed together. What is the probability of getting exactly {k} head{'s' if k != 1 else ''}?"
        expl = f"Ways = C({n},{k}) = {ways}, total outcomes = 2^{n} = {2**n}, so P = {fmt(ans)}."
        cands = [Fraction(k, n) if 0 < k < n else Fraction(1, n + 1), Fraction(1, 2**n), Fraction(ways + 1, 2**n), Fraction(1, 2)]
    elif kind == "bag":
        r, b, g = rng.randint(2, 9), rng.randint(2, 9), rng.randint(1, 7)
        colour, cnt = rng.choice([("red", r), ("blue", b), ("green", g)])
        total = r + b + g
        ans = Fraction(cnt, total)
        text = (f"A bag contains {r} red, {b} blue and {g} green balls. One ball is drawn at random. "
                f"What is the probability that it is {colour}?")
        expl = f"Favourable = {cnt}, total = {r} + {b} + {g} = {total}, so P = {fmt(ans)}."
        cands = [Fraction(1, 3), Fraction(cnt, total - cnt) if total - cnt > cnt else Fraction(cnt + 1, total),
                 Fraction(total - cnt, total), Fraction(cnt, total + 1)]
    else:
        event, ways = rng.choice(CARD_EVENTS)
        ans = Fraction(ways, 52)
        text = f"One card is drawn at random from a well-shuffled standard deck of 52 cards. What is the probability that it is {event}?"
        expl = f"There are {ways} such cards out of 52, so P = {ways}/52 = {fmt(ans)}."
        cands = [Fraction(ways + 1, 52), Fraction(ways - 1, 52) if ways > 1 else Fraction(3, 52), Fraction(1, 4), Fraction(ways, 26)]
    opts, idx = _options(rng, fmt(ans), _num_distractors(ans, cands, fmt, upper=Fraction(1)))
    return Generated(text, opts, idx, expl, "Probability", "quantitative_aptitude", difficulty, ans)


def dice_probability(rng: random.Random, difficulty: str) -> Generated:
    target = rng.randint(3, 11)
    ways = sum(1 for x in range(1, 7) for y in range(1, 7) if x + y == target)
    ans = Fraction(ways, 36)
    fmt = lambda x: f"{x.numerator}/{x.denominator}"  # noqa: E731
    # Aam galtiyan: 36 ki jagah 6 se divide, ek outcome kam/zyada ginna, 1/sum
    cands = [Fraction(ways + 1, 36), Fraction(ways - 1, 36) if ways > 1 else Fraction(ways + 2, 36), Fraction(1, target)]
    if ways < 6:
        cands.insert(0, Fraction(ways, 6))
    opts, idx = _options(rng, fmt(ans), _num_distractors(ans, cands, fmt, upper=Fraction(1)))
    return Generated(
        f"Two fair dice are rolled together. What is the probability that the sum of the numbers is {target}?",
        opts, idx,
        f"There are {ways} favourable outcomes out of 36, so P = {ways}/36 = {fmt(ans)}.",
        "Probability", "quantitative_aptitude", difficulty, ans,
    )


# Topic naam -> template function. Company topic map ke topic isi naam se match hote hain.
TEMPLATES = {
    "Percentages": percentage_of,
    "Profit and loss": profit_loss,
    "Simple interest": simple_interest,
    "Compound interest": compound_interest,
    "Time and work": time_and_work,
    "Time, speed and distance": train_speed,
    "Ratio and proportion": ratio_share,
    "Averages": averages,
    "Boats and streams": boats_streams,
    "Pipes and cisterns": pipes_cisterns,
    "Number series": number_series,
    "Clocks": clock_angle,
    "Probability": probability,
}


# Baaki topics (number system, P&C, DI, calendars, pseudocode...) - templates_more.py
from app.services.questions.templates_more import GENERIC, MORE_TEMPLATES, STYLES, Style  # noqa: E402

TEMPLATES.update(MORE_TEMPLATES)


def style_for(company_slug: str | None) -> Style:
    return STYLES.get(company_slug or "", GENERIC)


def generate_from_template(topic: str, difficulty: str, rng: random.Random, style: Style | None = None) -> Generated:
    fn = TEMPLATES[topic]
    if style is not None and "style" in inspect.signature(fn).parameters:
        return fn(rng, difficulty, style=style)
    return fn(rng, difficulty)
