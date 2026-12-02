# ===== Yeh file kya karti hai =====
# Coding problem bank ka "engine": Problem ka structure, input validator, test builder aur verification.
# Har problem ke saath: reference solution (solve), brute-force solution (brute, jahan algorithm tricky hai),
# input validator (constraints check), random input generator, aur haath se likhe edge cases.
# Expected output HAMESHA reference solution se banta hai, aur verify() usse brute-force se cross-check karta hai.

"""Problem model, strict input reading, deterministic test building and self-verification."""

from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass, field
from typing import Callable

HIDDEN_TESTS = 100  # hidden tests per problem (edge cases first, then random of growing size)
MOD = 10**9 + 7


class BadInput(ValueError):
    """Input does not follow the problem's input format or constraints."""


@dataclass(frozen=True)
class Example:
    input: str
    output: str  # hand-written; verify() checks it equals the reference solution's output
    explanation: str = ""


@dataclass
class Problem:
    slug: str
    title: str
    origin: str  # "authentic" (classic, with source) | "ai_generated" (original, written by AI, solver-verified)
    difficulty: str  # easy | medium | hard
    topic: str
    statement: str
    input_format: str
    output_format: str
    constraints: list[str]
    examples: list[Example]
    solve: Callable[[str], str]
    validate: Callable[[str], None]
    gen: Callable[[random.Random, int], str]  # (rng, size 1..max_size) -> input
    max_size: int = 1000
    brute: Callable[[str], str] | None = None
    brute_size: int = 8  # brute is cross-checked on random inputs up to this size
    brute_chars: int = 400  # ...and on every built test whose input is at most this many characters
    edge: list[str] = field(default_factory=list)  # hand-picked hidden edge cases
    hints: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    source_name: str | None = None
    source_url: str | None = None
    company: str | None = None
    time_limit: float = 2.0
    hidden_count: int = HIDDEN_TESTS  # smaller only when the whole input space is tiny (e.g. n <= 90)


REGISTRY: dict[str, Problem] = {}


def add(p: Problem) -> Problem:
    if p.slug in REGISTRY:
        raise ValueError(f"duplicate slug {p.slug}")
    REGISTRY[p.slug] = p
    return p


# ---------------------------------------------------------------- strict reader (validators use it)

class Reader:
    """Reads input line by line and raises BadInput with a clear message on any format/constraint problem."""

    def __init__(self, text: str):
        if not text.endswith("\n"):
            raise BadInput("Input must end with a newline.")
        self.lines = text[:-1].split("\n")
        self.i = 0

    def line(self, what: str = "line") -> str:
        if self.i >= len(self.lines):
            raise BadInput(f"Missing {what} (line {self.i + 1}).")
        s = self.lines[self.i]
        self.i += 1
        return s

    def ints(self, count: int | None, lo: int, hi: int, what: str = "values") -> list[int]:
        raw = self.line(what)
        parts = raw.split(" ") if raw else []
        if raw != raw.strip() or "" in parts:
            raise BadInput(f"Line {self.i}: {what} must be separated by single spaces.")
        try:
            vals = [int(x) for x in parts]
        except ValueError:
            raise BadInput(f"Line {self.i}: {what} must be integers.") from None
        if count is not None and len(vals) != count:
            raise BadInput(f"Line {self.i}: expected {count} {what}, found {len(vals)}.")
        for v in vals:
            if not lo <= v <= hi:
                raise BadInput(f"Line {self.i}: {what} must be between {lo} and {hi} (found {v}).")
        return vals

    def int(self, lo: int, hi: int, what: str = "value") -> int:
        return self.ints(1, lo, hi, what)[0]

    def word(self, alphabet: str, lo: int, hi: int, what: str = "string") -> str:
        s = self.line(what)
        if not lo <= len(s) <= hi:
            raise BadInput(f"Line {self.i}: {what} length must be between {lo} and {hi} (found {len(s)}).")
        bad = next((c for c in s if c not in alphabet), None)
        if bad is not None:
            raise BadInput(f"Line {self.i}: {what} has an invalid character {bad!r}.")
        return s

    def end(self) -> None:
        if self.i != len(self.lines):
            raise BadInput(f"Unexpected extra input on line {self.i + 1}.")


def check(cond: bool, message: str) -> None:
    if not cond:
        raise BadInput(message)


def normalise_custom_input(text: str) -> str:
    """User-typed input: CRLF -> LF, trailing spaces and trailing blank lines removed, one final newline."""
    lines = [ln.rstrip() for ln in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- tiny helpers for problem files

LOWER = "abcdefghijklmnopqrstuvwxyz"
UPPER = LOWER.upper()
DIGITS = "0123456789"


def ints(s: str) -> list[int]:
    return list(map(int, s.split()))


def join(a) -> str:
    return " ".join(map(str, a))


def arr(a: list[int], head: str | None = None) -> str:
    return f"{len(a) if head is None else head}\n{join(a)}\n"


def rand_arr(r: random.Random, n: int, lo: int, hi: int) -> list[int]:
    """Random values; 30% of the time from a narrow range so duplicates and ties appear."""
    if r.random() < 0.3:
        a = r.randint(lo, hi)
        b = min(hi, a + r.randint(0, 6))
        return [r.randint(a, b) for _ in range(n)]
    return [r.randint(lo, hi) for _ in range(n)]


def bool_text(b: bool) -> str:
    return "true" if b else "false"


# ---------------------------------------------------------------- tests

def _seed(slug: str) -> int:
    return int.from_bytes(hashlib.sha256(f"bank|{slug}".encode()).digest()[:8], "big")


def _sizes(r: random.Random, hi: int) -> list[int]:
    """Random-test sizes: many small, some medium, the last few at the size limit."""
    small = [r.randint(1, min(hi, 10)) for _ in range(50)]
    mid = [r.randint(min(hi, 11), max(min(hi, 11), hi // 4)) for _ in range(40)]
    big = [r.randint(max(1, hi // 4), max(1, hi // 2)) for _ in range(8)]
    return small + mid + big + [hi, hi]


PUBLIC_EXTRA = 3  # extra visible testcases (LeetCode/GfG style) besides the examples


def _public_extras(p: Problem, seen: set[str]) -> list[str]:
    """Small visible testcases shown in the Testcase tab: tricky edge cases first, then small random inputs."""
    if p.hidden_count < HIDDEN_TESTS:  # tiny input space: keep every possible input for the hidden set
        return []
    r = random.Random(_seed(p.slug) ^ 0x5EED)
    picks = [e for e in p.edge if e not in seen and len(e) <= 300][:2]
    tries = 0
    while len(picks) < PUBLIC_EXTRA and tries < 200:
        tries += 1
        inp = p.gen(r, r.randint(2, min(p.max_size, 6)))
        if inp not in seen and inp not in picks and len(inp) <= 300:
            picks.append(inp)
    return picks


def build_tests(p: Problem) -> list[tuple[str, str, bool]]:
    """Examples + PUBLIC_EXTRA small visible cases + exactly `hidden_count` hidden tests. Deterministic per slug."""
    r = random.Random(_seed(p.slug))
    tests = [(e.input, p.solve(e.input), False) for e in p.examples]
    seen = {e.input for e in p.examples}
    for inp in _public_extras(p, seen):
        tests.append((inp, p.solve(inp), False))
        seen.add(inp)
    hidden: list[str] = []
    for inp in p.edge:
        if inp not in seen:
            seen.add(inp)
            hidden.append(inp)
    n_edge = len(hidden)
    want = min(p.hidden_count, HIDDEN_TESTS)
    sizes = _sizes(r, p.max_size)
    attempts = 0
    while len(hidden) < want:
        size = sizes[(len(hidden) + attempts) % len(sizes)] if attempts < 4 * HIDDEN_TESTS else r.randint(1, p.max_size)
        inp = p.gen(r, max(1, size))
        attempts += 1
        if inp in seen:
            if attempts > 50 * HIDDEN_TESTS:
                raise RuntimeError(f"{p.slug}: generator cannot make {HIDDEN_TESTS} distinct tests")
            continue
        seen.add(inp)
        hidden.append(inp)
    # small hidden tests first so a wrong answer is usually shown on a small input
    hidden = hidden[:n_edge] + sorted(hidden[n_edge:want], key=len)
    return tests + [(inp, p.solve(inp), True) for inp in hidden[:want]]


def expected_for(p: Problem, raw_input: str) -> tuple[str, str]:
    """(normalised input, expected output) for a user's custom input. Raises BadInput if it breaks the format."""
    text = normalise_custom_input(raw_input)
    if len(text) > 20_000:
        raise BadInput("Custom input is too long (max 20,000 characters).")
    p.validate(text)
    return text, p.solve(text)


# ---------------------------------------------------------------- self-verification (pytest + build)

def verify(p: Problem, brute_rounds: int = 250) -> list[str]:
    """Returns a list of problems found (empty = OK)."""
    errors: list[str] = []
    if p.origin not in ("authentic", "ai_generated"):
        errors.append("bad origin")
    if p.origin == "authentic" and not (p.source_name and p.source_url):
        errors.append("authentic problem needs source_name and source_url")
    if p.difficulty not in ("easy", "medium", "hard"):
        errors.append("bad difficulty")
    if len(p.examples) < 2:
        errors.append("needs at least 2 examples")
    if len(p.hints) < 1:
        errors.append("needs a hint")
    for i, e in enumerate(p.examples):
        try:
            p.validate(e.input)
        except BadInput as exc:
            errors.append(f"example {i + 1} invalid: {exc}")
        got = p.solve(e.input)
        if got != e.output.rstrip("\n"):
            errors.append(f"example {i + 1}: written output {e.output!r} != solver {got!r}")
    tests = build_tests(p)
    outputs = set()
    for inp, out, hidden in tests:
        try:
            p.validate(inp)
        except BadInput as exc:
            errors.append(f"generated test invalid: {exc}: {inp[:80]!r}")
            break
        if not out or any(line != line.rstrip() for line in out.split("\n")):
            errors.append(f"bad expected output {out[:40]!r}")
            break
        if hidden:
            outputs.add(out)
        if p.brute and len(inp) <= p.brute_chars and p.brute(inp) != out:
            errors.append(f"brute mismatch on {inp!r}: solve={out!r} brute={p.brute(inp)!r}")
            break
    if len(outputs) < 2:
        errors.append("all hidden tests have the same answer")
    if p.brute:
        r = random.Random(_seed(p.slug) ^ 0xB2)
        for _ in range(brute_rounds):
            inp = p.gen(r, r.randint(1, min(p.max_size, p.brute_size)))
            a, b = p.solve(inp), p.brute(inp)
            if a != b:
                errors.append(f"brute mismatch on {inp!r}: solve={a!r} brute={b!r}")
                break
    size = sum(len(i) + len(o) for i, o, _ in tests)
    if size > 1_200_000:
        errors.append(f"tests too large ({size} bytes)")
    return errors
