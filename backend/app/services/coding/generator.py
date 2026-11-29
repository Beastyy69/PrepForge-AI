# ===== Yeh file kya karti hai =====
# Coding problem GENERATOR. Har "family" ek classic problem type hai (Kadane, two-sum, BFS, LCS ...) jaisa
# company OAs / GfG / LeetCode me aata hai - par statement hamara apna likha hua hai (kisi site ka text copy nahi).
# Ek seed se: theme (warehouse, library, metro ...), twist (max/min, left/right ...), title, statement aur
# 2 sample + 100+ hidden tests banta hai. Expected output REFERENCE SOLVER calculate karta hai, isliye hamesha sahi.
# Same (family, seed) => same problem + same tests, isliye tests DB me store nahi hote - zarurat pe dobara bante hain.

"""Seeded coding-problem generator: original statements of classic problem types, 100+ solver-checked tests."""

from __future__ import annotations

import heapq
import random
from bisect import bisect_left, bisect_right
from collections import Counter, deque
from dataclasses import dataclass
from functools import lru_cache
from math import gcd
from typing import Callable

GENERATOR_VERSION = 1
HIDDEN_TESTS = 100  # + 2 visible samples = 102 tests per problem
MOD = 10**9 + 7


@dataclass
class Spec:
    title: str
    topic: str
    statement: str
    input_format: str
    output_format: str
    constraints: str
    gen: Callable[[random.Random, int], str]  # (rng, size) -> input text
    solve: Callable[[str], str]  # input text -> expected output
    min_n: int = 1
    max_n: int = 2000
    time_limit: float = 2.0


@dataclass(frozen=True)
class Theme:
    place: str
    items: str
    item: str
    value: str
    person: str


THEMES = [
    Theme("warehouse", "crates", "crate", "weight", "loader"),
    Theme("library", "books", "book", "page count", "librarian"),
    Theme("cricket academy", "overs", "over", "runs", "coach"),
    Theme("metro line", "stations", "station", "passenger count", "controller"),
    Theme("farm", "fields", "field", "harvest", "farmer"),
    Theme("data centre", "servers", "server", "request load", "engineer"),
    Theme("exam hall", "students", "student", "marks", "invigilator"),
    Theme("bakery", "trays", "tray", "cookie count", "baker"),
    Theme("port", "containers", "container", "cargo tonnage", "harbour master"),
    Theme("video platform", "videos", "video", "view count", "analyst"),
    Theme("marathon", "checkpoints", "checkpoint", "split time", "organiser"),
    Theme("solar plant", "panels", "panel", "energy output", "technician"),
]


def _cap(s: str) -> str:
    return " ".join(w[:1].upper() + w[1:] for w in s.split())


# ---------- tiny I/O helpers ----------

def ints(s: str) -> list[int]:
    return list(map(int, s.split()))


def arr_in(a: list[int], head: str | None = None) -> str:
    return f"{head if head is not None else len(a)}\n{' '.join(map(str, a))}\n"


def join(a) -> str:
    return " ".join(map(str, a))


def rand_arr(rng: random.Random, n: int, lo: int, hi: int) -> list[int]:
    # sometimes a narrow range so duplicates/ties appear
    if rng.random() < 0.3:
        hi = min(hi, lo + rng.randint(1, 10))
    return [rng.randint(lo, hi) for _ in range(n)]


ARR_FMT = "First line: n. Second line: n space-separated integers."


# =====================================================================================
# EASY
# =====================================================================================

def e_sum_filter(rng, th):
    twist = rng.choice(["even", "odd", "mult"])
    k = rng.randint(3, 9)
    desc = {"even": "an even number", "odd": "an odd number", "mult": f"a multiple of {k}"}[twist]
    keep = {"even": lambda x: x % 2 == 0, "odd": lambda x: x % 2 == 1, "mult": lambda x: x % k == 0}[twist]
    return Spec(
        f"Selective {_cap(th.value)} Total", "Arrays",
        f"The {th.place} logs the {th.value} of n {th.items}. Print the total {th.value} of only those {th.items} "
        f"whose {th.value} is {desc}. Print 0 if there are none.",
        ARR_FMT, "A single integer.", "1 <= n <= 10^5, 1 <= value <= 10^9",
        lambda r, n: arr_in(rand_arr(r, n, 1, r.choice([20, 10**4, 10**9]))),
        lambda s: str(sum(x for x in ints(s)[1:] if keep(x))), max_n=5000,
    )


def e_max_min(rng, th):
    twist = rng.choice(["diff", "second"])
    if twist == "diff":
        return Spec(
            f"{_cap(th.value)} Spread", "Arrays",
            f"Given the {th.value} of n {th.items} at the {th.place}, print the difference between the largest "
            f"and the smallest {th.value}.",
            ARR_FMT, "A single integer.", "1 <= n <= 10^5, -10^9 <= value <= 10^9",
            lambda r, n: arr_in(rand_arr(r, n, -10**9, 10**9)),
            lambda s: (lambda a: str(max(a) - min(a)))(ints(s)[1:]), max_n=5000,
        )
    return Spec(
        f"Runner-up {_cap(th.item)}", "Arrays",
        f"Given the {th.value} of n {th.items}, print the second largest DISTINCT {th.value}. "
        f"If all values are equal (no second distinct value), print -1.",
        ARR_FMT, "A single integer.", "1 <= n <= 10^5, 0 <= value <= 10^9",
        lambda r, n: arr_in(rand_arr(r, n, 0, r.choice([3, 10**9]))),
        lambda s: (lambda d: str(d[-2]) if len(d) > 1 else "-1")(sorted(set(ints(s)[1:]))), max_n=5000,
    )


def e_avg(rng, th):
    above = rng.random() < 0.5
    word = "strictly greater than" if above else "strictly less than"
    def solve(s):
        a = ints(s)[1:]
        n, t = len(a), sum(a)
        return str(sum(1 for x in a if (x * n > t if above else x * n < t)))
    return Spec(
        f"{_cap(th.items)} {'Above' if above else 'Below'} Average", "Arrays",
        f"The {person_s(th)} wants to know how many of the n {th.items} have a {th.value} {word} the average "
        f"{th.value} of all {th.items}. The average may be a fraction - compare exactly.",
        ARR_FMT, "A single integer.", "1 <= n <= 10^5, 0 <= value <= 10^6",
        lambda r, n: arr_in(rand_arr(r, n, 0, 10**6)), solve, max_n=5000,
    )


def person_s(th):
    return th.person


def e_rotate(rng, th):
    left = rng.random() < 0.5
    def solve(s):
        v = ints(s)
        n, k, a = v[0], v[1], v[2:]
        k %= n
        if not left:
            k = (n - k) % n
        return join(a[k:] + a[:k])
    return Spec(
        f"Rotate the {_cap(th.items)}", "Arrays",
        f"n {th.items} stand in a circle-like row at the {th.place}. Rotate the row {'LEFT' if left else 'RIGHT'} "
        f"by k positions (k may be larger than n) and print the new order of {th.value} values.",
        "First line: n and k. Second line: n space-separated integers.", "n space-separated integers.",
        "1 <= n <= 10^5, 0 <= k <= 10^9, -10^9 <= value <= 10^9",
        lambda r, n: arr_in(rand_arr(r, n, -10**9, 10**9), f"{n} {r.choice([0, r.randint(0, 2 * n), r.randint(0, 10**9)])}"),
        solve, max_n=5000,
    )


def e_move_zeros(rng, th):
    front = rng.random() < 0.5
    def solve(s):
        a = ints(s)[1:]
        nz = [x for x in a if x]
        z = [0] * (len(a) - len(nz))
        return join(z + nz if front else nz + z)
    return Spec(
        f"Empty {_cap(th.items)} to the {'Front' if front else 'Back'}", "Arrays",
        f"At the {th.place}, a {th.item} with {th.value} 0 is empty. Move all empty {th.items} to the "
        f"{'front' if front else 'end'} of the row, keeping the relative order of the non-empty ones, and print the row.",
        ARR_FMT, "n space-separated integers.", "1 <= n <= 10^5, 0 <= value <= 10^9",
        lambda r, n: arr_in([r.choice([0, 0, r.randint(1, 10**9)]) for _ in range(n)]), solve, max_n=5000,
    )


def e_palindrome(rng, th):
    loose = rng.random() < 0.5
    def gen(r, n):
        half = "".join(r.choice("abcde") for _ in range((n + 1) // 2))
        s = half + half[::-1][n % 2:] if r.random() < 0.5 else "".join(r.choice("abcde") for _ in range(n))
        if loose:
            s = "".join(c.upper() if r.random() < 0.3 else c for c in s)
            s = "".join(c + (r.choice(" ,.!") if r.random() < 0.15 else "") for c in s)
        return s.strip() + "\n" if s.strip() else "a\n"
    def solve(s):
        t = s.rstrip("\n")
        if loose:
            t = "".join(c.lower() for c in t if c.isalnum())
        return "YES" if t == t[::-1] else "NO"
    return Spec(
        "Mirror Message" if loose else "Palindrome Tag", "Strings",
        ("A message is a mirror message if it reads the same forwards and backwards after ignoring case and every "
         "character that is not a letter or digit. Print YES or NO.") if loose else
        (f"Every {th.item} at the {th.place} has a tag made of lowercase letters. Print YES if the tag reads the same "
         "forwards and backwards, otherwise NO."),
        "A single line (the message)." if loose else "A single line: the tag.", "YES or NO.",
        "1 <= length <= 10^5", gen, solve, max_n=5000,
    )


def e_vowels(rng, th):
    twist = rng.choice(["v", "c", "both"])
    def solve(s):
        t = s.rstrip("\n")
        v = sum(1 for c in t if c in "aeiou")
        c = sum(1 for ch in t if ch.isalpha() and ch not in "aeiou")
        return {"v": str(v), "c": str(c), "both": f"{v} {c}"}[twist]
    what = {"v": "the number of vowels", "c": "the number of consonants",
            "both": "the number of vowels and the number of consonants, separated by a space"}[twist]
    return Spec(
        "Vowel Census" if twist != "c" else "Consonant Census", "Strings",
        f"Given a line of lowercase words separated by spaces, print {what}. Vowels are a, e, i, o, u; "
        "every other letter is a consonant. Spaces are not letters.",
        "A single line of lowercase letters and spaces.", "See statement.", "1 <= length <= 10^5",
        lambda r, n: (" ".join("".join(r.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(r.randint(1, 8)))
                               for _ in range(max(1, n // 5)))) + "\n",
        solve, max_n=5000,
    )


def e_digits(rng, th):
    twist = rng.choice(["sum", "rev", "even"])
    f = {"sum": lambda x: sum(map(int, str(x))), "rev": lambda x: int(str(x)[::-1]),
         "even": lambda x: sum(1 for d in str(x) if d in "02468")}[twist]
    what = {"sum": "the sum of its digits", "rev": "the number written backwards (drop leading zeros)",
            "even": "how many of its digits are even"}[twist]
    return Spec(
        {"sum": "Digit Sum Tickets", "rev": "Backwards Ticket Numbers", "even": "Even Digit Count"}[twist], "Math",
        f"The {th.place} issues T ticket numbers. For each ticket number N print {what}.",
        "First line: T. Next T lines: one integer N each.", "T lines, one integer each.",
        "1 <= T <= 10^4, 0 <= N <= 10^18",
        lambda r, n: f"{n}\n" + "".join(f"{r.choice([r.randint(0, 9), r.randint(0, 10**6), r.randint(0, 10**18)])}\n" for _ in range(n)),
        lambda s: "\n".join(str(f(x)) for x in ints(s)[1:]), max_n=3000,
    )


def e_leaders(rng, th):
    ge = rng.random() < 0.5
    def solve(s):
        a = ints(s)[1:]
        out, best = [], None
        for x in reversed(a):
            if best is None or (x >= best if ge else x > best):
                out.append(x)
            best = x if best is None else max(best, x)
        return join(reversed(out))
    return Spec(
        f"Leading {_cap(th.items)}", "Arrays",
        f"A {th.item} is a leader if its {th.value} is {'greater than or equal to' if ge else 'strictly greater than'} "
        f"the {th.value} of EVERY {th.item} to its right. The last {th.item} is always a leader. "
        "Print all leaders from left to right.",
        ARR_FMT, "Space-separated leader values.", "1 <= n <= 10^5, 0 <= value <= 10^9",
        lambda r, n: arr_in(rand_arr(r, n, 0, 10**9)), solve, max_n=5000,
    )


def e_records(rng, th):
    high = rng.random() < 0.5
    def solve(s):
        a = ints(s)[1:]
        cnt, best = 0, None
        for x in a:
            if best is None or (x > best if high else x < best):
                cnt += 1
                best = x
        return str(cnt)
    return Spec(
        f"Record {'Highs' if high else 'Lows'}", "Arrays",
        f"Day by day the {th.place} notes one {th.value}. A day is a record day if its {th.value} is strictly "
        f"{'greater' if high else 'smaller'} than on every earlier day (day 1 is always a record). Count record days.",
        ARR_FMT, "A single integer.", "1 <= n <= 10^5, -10^9 <= value <= 10^9",
        lambda r, n: arr_in(rand_arr(r, n, -10**9, 10**9)), solve, max_n=5000,
    )


def e_find_x(rng, th):
    twist = rng.choice(["count", "pos"])
    def gen(r, n):
        a = rand_arr(r, n, 1, r.choice([5, 100]))
        return arr_in(a, f"{n} {r.choice(a) if r.random() < 0.8 else 1000}")
    def solve(s):
        v = ints(s)
        x, a = v[1], v[2:]
        if twist == "count":
            return str(a.count(x))
        idx = [i + 1 for i, y in enumerate(a) if y == x]
        return f"{idx[0]} {idx[-1]}" if idx else "-1 -1"
    return Spec(
        f"Find the {_cap(th.value)}", "Searching",
        (f"Count how many {th.items} have {th.value} exactly x.") if twist == "count" else
        (f"Print the 1-based positions of the FIRST and LAST {th.item} whose {th.value} is exactly x, "
         "or -1 -1 if there is none."),
        "First line: n and x. Second line: n space-separated integers.",
        "A single integer." if twist == "count" else "Two integers.", "1 <= n <= 10^5, 1 <= values, x <= 1000",
        gen, solve, max_n=5000,
    )


def e_gcd(rng, th):
    twist = rng.choice(["gcd", "eq"])
    def solve(s):
        a = ints(s)[1:]
        g = 0
        for x in a:
            g = gcd(g, x)
        return str(g) if twist == "gcd" else str(a.count(g))
    def gen(r, n):
        m = r.choice([1, 2, 3, 6, 7, 12])
        return arr_in([m * r.randint(1, r.choice([3, 1000])) for _ in range(n)])
    return Spec(
        "Common Pack Size" if twist == "gcd" else "Perfect Divisors", "Math",
        (f"Print the largest number that divides the {th.value} of every {th.item} (the GCD of all values).")
        if twist == "gcd" else
        (f"Let G be the greatest common divisor of all {th.value} values. Print how many {th.items} have {th.value} exactly G."),
        ARR_FMT, "A single integer.", "1 <= n <= 10^5, 1 <= value <= 10^9", gen, solve, max_n=5000,
    )


def e_digit_range(rng, th):
    k = rng.randint(3, 11)
    def solve(s):
        lo, hi = ints(s)
        return str(sum(1 for x in range(lo, hi + 1) if sum(map(int, str(x))) % k == 0))
    def gen(r, n):
        hi = r.randint(1, max(1, n * 40))
        return f"{r.randint(1, hi)} {hi}\n"
    return Spec(
        "Lucky Token Range", "Math",
        f"A token number is lucky if the sum of its digits is divisible by {k}. Given L and R, count lucky "
        "token numbers in the range L..R (both inclusive).",
        "A single line: L and R.", "A single integer.", "1 <= L <= R <= 2 * 10^5", gen, solve, max_n=5000,
    )


def e_words(rng, th):
    order = rng.random() < 0.5
    def solve(s):
        w = s.split()
        return " ".join(reversed(w)) if order else " ".join(x[::-1] for x in w)
    return Spec(
        "Reverse the Announcement" if order else "Mirror Each Word", "Strings",
        ("Print the words of the line in reverse order.") if order else
        ("Reverse the letters of every word but keep the words in their original order."),
        "A single line of words separated by single spaces.", "A single line.", "1 <= length <= 10^5",
        lambda r, n: " ".join("".join(r.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(r.randint(1, 7)))
                              for _ in range(max(1, n // 4))) + "\n", solve, max_n=5000,
    )


def e_missing(rng, th):
    dup = rng.random() < 0.5
    def gen(r, n):
        n = max(2, n)
        a = list(range(1, n + 1))
        if dup:
            a = list(range(1, n)) + [r.randint(1, n - 1)]
        else:
            a.remove(r.randint(1, n))
        r.shuffle(a)
        return arr_in(a, str(n))
    def solve(s):
        v = ints(s)
        n, a = v[0], v[1:]
        return str(sum(a) - (n - 1) * n // 2) if dup else str(n * (n + 1) // 2 - sum(a))
    return Spec(
        f"The {'Duplicate' if dup else 'Missing'} {_cap(th.item)} Number", "Math",
        (f"The {th.items} are numbered 1 to n-1, but the list below has n entries: every number appears once except "
         "one number that appears twice. Print that number.") if dup else
        (f"The {th.items} are numbered 1 to n, but one number is missing from the list of n-1 numbers. Print it."),
        f"First line: n. Second line: {'n' if dup else 'n-1'} space-separated integers.", "A single integer.",
        "2 <= n <= 10^5", gen, solve, min_n=2, max_n=5000,
    )


def e_bits(rng, th):
    twist = rng.choice(["pop", "bin", "pow"])
    f = {"pop": lambda x: str(bin(x).count("1")), "bin": lambda x: bin(x)[2:],
         "pow": lambda x: "YES" if x > 0 and x & (x - 1) == 0 else "NO"}[twist]
    what = {"pop": "the number of 1 bits in its binary form", "bin": "its binary form (no leading zeros)",
            "pow": "YES if it is a power of two, otherwise NO"}[twist]
    return Spec(
        {"pop": "Count the Set Bits", "bin": "Binary Badge", "pow": "Power of Two Check"}[twist], "Bit Manipulation",
        f"For each of the T numbers print {what}.",
        "First line: T. Next T lines: one integer N each.", "T lines.", "1 <= T <= 10^4, 1 <= N <= 10^18",
        lambda r, n: f"{n}\n" + "".join(f"{r.choice([1 << r.randint(0, 59), r.randint(1, 100), r.randint(1, 10**18)])}\n" for _ in range(n)),
        lambda s: "\n".join(f(x) for x in ints(s)[1:]), max_n=3000,
    )


def e_max_run(rng, th):
    bit = rng.choice([0, 1])
    def solve(s):
        best = cur = 0
        for x in ints(s)[1:]:
            cur = cur + 1 if x == bit else 0
            best = max(best, cur)
        return str(best)
    return Spec(
        f"Longest {'Online' if bit else 'Offline'} Streak", "Arrays",
        f"Each minute a {th.item} is online (1) or offline (0). Print the length of the longest run of consecutive "
        f"{'1s' if bit else '0s'}.",
        "First line: n. Second line: n space-separated values, each 0 or 1.", "A single integer.", "1 <= n <= 10^5",
        lambda r, n: arr_in([1 if r.random() < r.choice([0.2, 0.5, 0.8]) else 0 for _ in range(n)]), solve, max_n=5000,
    )


def e_first_unique(rng, th):
    idx = rng.random() < 0.5
    def solve(s):
        t = s.strip()
        c = Counter(t)
        for i, ch in enumerate(t):
            if c[ch] == 1:
                return str(i + 1) if idx else ch
        return "-1"
    return Spec(
        "First Unique Character", "Strings",
        "Given a string of lowercase letters, find the first character that appears exactly once. "
        + ("Print its 1-based position, or -1 if there is none." if idx else "Print it, or -1 if there is none."),
        "A single line: the string.", "See statement.", "1 <= length <= 10^5",
        lambda r, n: "".join(r.choice("abcdefghijklmnopqrstuvwxyz"[: r.choice([3, 8, 26])]) for _ in range(n)) + "\n",
        solve, max_n=5000,
    )


# =====================================================================================
# MEDIUM
# =====================================================================================

def m_kadane(rng, th):
    mx = rng.random() < 0.5
    def solve(s):
        a = ints(s)[1:]
        best = cur = a[0]
        for x in a[1:]:
            cur = max(x, cur + x) if mx else min(x, cur + x)
            best = max(best, cur) if mx else min(best, cur)
        return str(best)
    return Spec(
        f"{'Best' if mx else 'Worst'} Stretch", "Dynamic Programming",
        f"The daily change in {th.value} at the {th.place} is given (it can be negative). Choose a non-empty block of "
        f"consecutive days with the {'largest' if mx else 'smallest'} total and print that total.",
        ARR_FMT, "A single integer.", "1 <= n <= 10^5, -10^4 <= value <= 10^4",
        lambda r, n: arr_in(rand_arr(r, n, -10**4, 10**4)), solve, max_n=5000,
    )


def m_unique_sub(rng, th):
    two = rng.random() < 0.4
    def solve(s):
        t = s.strip()
        c, lo, best = Counter(), 0, 0
        for hi, ch in enumerate(t):
            c[ch] += 1
            while (len(c) > 2) if two else (c[ch] > 1):
                c[t[lo]] -= 1
                if c[t[lo]] == 0:
                    del c[t[lo]]
                lo += 1
            best = max(best, hi - lo + 1)
        return str(best)
    return Spec(
        "Two-Flavour Window" if two else "No Repeat Window", "Sliding Window",
        ("Print the length of the longest substring that contains at most 2 distinct characters.") if two else
        ("Print the length of the longest substring in which no character repeats."),
        "A single line: a string of lowercase letters.", "A single integer.", "1 <= length <= 10^5",
        lambda r, n: "".join(r.choice("abcdefghijklmnopqrstuvwxyz"[: r.choice([2, 4, 10, 26])]) for _ in range(n)) + "\n",
        solve, max_n=5000,
    )


def m_pairs(rng, th):
    diff = rng.random() < 0.5
    def gen(r, n):
        a = rand_arr(r, n, 1, r.choice([10, 1000]))
        k = r.randint(1, 20) if diff else r.randint(2, 2 * max(a))
        return arr_in(a, f"{n} {k}")
    def solve(s):
        v = ints(s)
        k, a = v[1], v[2:]
        c = Counter(a)
        if diff:
            return str(sum(c[x] * c[x + k] for x in c))
        tot = 0
        for x in c:
            y = k - x
            if x < y:
                tot += c[x] * c.get(y, 0)
            elif x == y:
                tot += c[x] * (c[x] - 1) // 2
        return str(tot)
    return Spec(
        "Pairs with Gap K" if diff else "Pairs that Sum to K", "Hashing",
        (f"Count pairs of positions i < j where the {th.value} values differ by exactly K.") if diff else
        (f"Count pairs of positions i < j where the two {th.value} values add up to exactly K."),
        "First line: n and K. Second line: n space-separated integers.", "A single integer.",
        "1 <= n <= 10^5, 1 <= value <= 10^9, 1 <= K <= 2*10^9", gen, solve, max_n=5000,
    )


def m_subarray_k(rng, th):
    div = rng.random() < 0.5
    def gen(r, n):
        a = rand_arr(r, n, -5, 5)
        return arr_in(a, f"{n} {r.randint(1, 7) if div else r.randint(-6, 6)}")
    def solve(s):
        v = ints(s)
        k, a = v[1], v[2:]
        seen, pre, tot = Counter({0: 1}), 0, 0
        for x in a:
            pre += x
            key = pre % k if div else pre
            tot += seen[key if div else key - k]
            seen[key] += 1
        return str(tot)
    return Spec(
        "Blocks Divisible by K" if div else "Blocks Summing to K", "Prefix Sums",
        (f"Count the non-empty blocks of consecutive {th.items} whose total {th.value} is divisible by K.") if div else
        (f"Count the non-empty blocks of consecutive {th.items} whose total {th.value} is exactly K."),
        "First line: n and K. Second line: n space-separated integers (may be negative).", "A single integer.",
        "1 <= n <= 10^5, -10^4 <= value <= 10^4", gen, solve, max_n=5000,
    )


def m_stock(rng, th):
    many = rng.random() < 0.5
    def solve(s):
        p = ints(s)[1:]
        if many:
            return str(sum(max(0, b - a) for a, b in zip(p, p[1:])))
        lo, best = p[0], 0
        for x in p:
            lo = min(lo, x)
            best = max(best, x - lo)
        return str(best)
    return Spec(
        "Trade Many Times" if many else "One Buy, One Sell", "Greedy",
        ("The price of a share on each of n days is given. You may buy and sell as many times as you like but hold at "
         "most one share at a time. Print the maximum profit.") if many else
        ("The price of a share on each of n days is given. Buy once and sell once on a later day (or do nothing). "
         "Print the maximum profit."),
        ARR_FMT, "A single integer.", "1 <= n <= 10^5, 1 <= price <= 10^4",
        lambda r, n: arr_in(rand_arr(r, n, 1, 10**4)), solve, max_n=5000,
    )


def m_intervals(rng, th):
    def gen(r, n):
        span = r.choice([20, 1000, 10**6])
        rows = []
        for _ in range(n):
            a = r.randint(0, span)
            rows.append(f"{a} {a + r.randint(0, span // 10 + 1)}")
        return f"{n}\n" + "\n".join(rows) + "\n"
    def solve(s):
        v = ints(s)
        iv = sorted(zip(v[1::2], v[2::2]))
        merged = []
        for a, b in iv:
            if merged and a <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        return f"{len(merged)} {sum(b - a for a, b in merged)}"
    return Spec(
        "Booking Merger", "Sorting",
        f"The {th.place} has n bookings, each a time interval [l, r]. Overlapping or touching intervals "
        "(e.g. [1,3] and [3,5]) merge into one. Print the number of merged intervals and their total length "
        "(sum of r - l over merged intervals).",
        "First line: n. Next n lines: l and r.", "Two integers.", "1 <= n <= 10^5, 0 <= l <= r <= 10^9",
        gen, solve, max_n=3000,
    )


def m_next_greater(rng, th):
    twist = rng.choice(["ng", "ns", "pg"])
    def solve(s):
        a = ints(s)[1:]
        n, res, st = len(a), [-1] * len(a), []
        order = range(n) if twist == "pg" else range(n - 1, -1, -1)
        for i in order:
            while st and (st[-1] >= a[i] if twist == "ns" else st[-1] <= a[i]):
                st.pop()
            res[i] = st[-1] if st else -1
            st.append(a[i])
        return join(res)
    what = {"ng": "the first value to its RIGHT that is strictly greater",
            "ns": "the first value to its RIGHT that is strictly smaller",
            "pg": "the nearest value to its LEFT that is strictly greater"}[twist]
    return Spec(
        {"ng": "Next Taller", "ns": "Next Smaller", "pg": "Previous Taller"}[twist], "Stacks",
        f"For each {th.item}, print {what}, or -1 if none exists.",
        ARR_FMT, "n space-separated integers.", "1 <= n <= 10^5, 0 <= value <= 10^9",
        lambda r, n: arr_in(rand_arr(r, n, 0, 10**9)), solve, max_n=5000,
    )


def m_brackets(rng, th):
    fix = rng.random() < 0.5
    def gen(r, n):
        chars = "()" if fix else "()[]{}"
        if r.random() < 0.4 and not fix:
            st, out = [], []
            for _ in range(n):
                if st and r.random() < 0.5:
                    out.append({"(": ")", "[": "]", "{": "}"}[st.pop()])
                else:
                    c = r.choice("([{")
                    st.append(c)
                    out.append(c)
            out += [{"(": ")", "[": "]", "{": "}"}[c] for c in reversed(st)]
            return "".join(out) + "\n"
        return "".join(r.choice(chars) for _ in range(n)) + "\n"
    def solve(s):
        t = s.strip()
        if fix:
            open_, need = 0, 0
            for c in t:
                if c == "(":
                    open_ += 1
                elif open_:
                    open_ -= 1
                else:
                    need += 1
            return str(need + open_)
        st = []
        for c in t:
            if c in "([{":
                st.append(c)
            elif not st or {")": "(", "]": "[", "}": "{"}[c] != st.pop():
                return "NO"
        return "NO" if st else "YES"
    return Spec(
        "Fix the Brackets" if fix else "Balanced Brackets", "Stacks",
        ("Given a string of '(' and ')', print the minimum number of brackets you must insert to make it balanced.")
        if fix else ("Given a string of ()[]{} characters, print YES if every bracket is closed by the matching type in "
                     "the correct order, otherwise NO."),
        "A single line: the string.", "See statement.", "1 <= length <= 10^5", gen, solve, max_n=5000,
    )


def m_majority(rng, th):
    third = rng.random() < 0.4
    def gen(r, n):
        a = rand_arr(r, n, 1, r.choice([3, 50]))
        if r.random() < 0.5:
            x = r.randint(1, 50)
            for i in r.sample(range(n), n // 2 + 1):
                a[i] = x
        return arr_in(a)
    def solve(s):
        a = ints(s)[1:]
        c = Counter(a)
        lim = len(a) // 3 if third else len(a) // 2
        out = sorted(x for x, k in c.items() if k > lim)
        return join(out) if out else "-1"
    return Spec(
        "Strong Voices" if third else "Majority Vote", "Hashing",
        ("Print, in increasing order, every value that appears MORE than n/3 times (integer division), or -1 if none.")
        if third else ("Print the value that appears MORE than n/2 times (integer division), or -1 if there is no such value."),
        ARR_FMT, "See statement.", "1 <= n <= 10^5, 1 <= value <= 10^9", gen, solve, max_n=5000,
    )


def m_window(rng, th):
    count = rng.random() < 0.5
    def gen(r, n):
        a = rand_arr(r, n, 0, 1000)
        k = r.randint(1, n)
        return arr_in(a, f"{n} {k} {r.randint(0, 1000)}" if count else f"{n} {k}")
    def solve(s):
        v = ints(s)
        n, k = v[0], v[1]
        t = v[2] if count else None
        a = v[3:] if count else v[2:]
        cur = sum(a[:k])
        sums = [cur]
        for i in range(k, n):
            cur += a[i] - a[i - k]
            sums.append(cur)
        return str(sum(1 for x in sums if x >= t * k)) if count else str(max(sums))
    return Spec(
        "Good Windows" if count else "Best Window of K", "Sliding Window",
        (f"Count the blocks of exactly k consecutive {th.items} whose AVERAGE {th.value} is at least T.") if count else
        (f"Print the largest total {th.value} of any k consecutive {th.items}."),
        f"First line: n, k{', T' if count else ''}. Second line: n space-separated integers.", "A single integer.",
        "1 <= k <= n <= 10^5, 0 <= value, T <= 1000", gen, solve, max_n=5000,
    )


def m_lis(rng, th):
    strict = rng.random() < 0.5
    def solve(s):
        tails = []
        for x in ints(s)[1:]:
            i = bisect_left(tails, x) if strict else bisect_right(tails, x)
            if i == len(tails):
                tails.append(x)
            else:
                tails[i] = x
        return str(len(tails))
    return Spec(
        "Rising Sequence" if strict else "Never Dropping Sequence", "Dynamic Programming",
        f"Pick some {th.items} (keeping their order) so that the picked {th.value} values are "
        f"{'strictly increasing' if strict else 'non-decreasing'}. Print the largest number you can pick.",
        ARR_FMT, "A single integer.", "1 <= n <= 10^5, 0 <= value <= 10^9",
        lambda r, n: arr_in(rand_arr(r, n, 0, 10**9)), solve, max_n=5000,
    )


def m_anagrams(rng, th):
    largest = rng.random() < 0.5
    def gen(r, n):
        base = ["".join(r.choice("abcde") for _ in range(r.randint(1, 5))) for _ in range(max(1, n // 3))]
        words = []
        for _ in range(n):
            w = list(r.choice(base))
            r.shuffle(w)
            words.append("".join(w))
        return f"{n}\n" + " ".join(words) + "\n"
    def solve(s):
        w = s.split()[1:]
        c = Counter("".join(sorted(x)) for x in w)
        return str(max(c.values()) if largest else len(c))
    return Spec(
        "Largest Anagram Family" if largest else "Anagram Families", "Hashing",
        "Two words are in the same family if one is an anagram of the other (same letters, same counts). "
        + ("Print the size of the largest family." if largest else "Print the number of families."),
        "First line: m. Second line: m lowercase words.", "A single integer.", "1 <= m <= 10^5, word length <= 10",
        gen, solve, max_n=5000,
    )


def m_coins(rng, th):
    ways = rng.random() < 0.5
    def gen(r, n):
        coins = sorted(set(r.randint(1, 50) for _ in range(min(n, 30))))
        return arr_in(coins, f"{len(coins)} {r.randint(0, min(5000, 20 * n))}")
    def solve(s):
        v = ints(s)
        amt, coins = v[1], v[2:]
        if ways:
            dp = [1] + [0] * amt
            for c in coins:
                for x in range(c, amt + 1):
                    dp[x] = (dp[x] + dp[x - c]) % MOD
            return str(dp[amt])
        inf = 10**9
        dp = [0] + [inf] * amt
        for x in range(1, amt + 1):
            for c in coins:
                if c <= x and dp[x - c] + 1 < dp[x]:
                    dp[x] = dp[x - c] + 1
        return str(dp[amt] if dp[amt] < inf else -1)
    return Spec(
        "Ways to Pay" if ways else "Fewest Coins", "Dynamic Programming",
        ("Using unlimited coins of the given denominations, count the number of different combinations (order does "
         "not matter) that make exactly the amount. Print it modulo 1000000007.") if ways else
        ("Using unlimited coins of the given denominations, print the fewest coins that make exactly the amount, or "
         "-1 if it is impossible."),
        "First line: number of denominations and amount. Second line: the denominations.", "A single integer.",
        "1 <= denominations <= 30, 1 <= coin <= 50, 0 <= amount <= 5000", gen, solve, max_n=400,
    )


def m_platforms(rng, th):
    def gen(r, n):
        rows = []
        for _ in range(n):
            a = r.randint(0, 1439)
            rows.append(f"{a} {min(1439, a + r.randint(0, r.choice([10, 120])))}")
        return f"{n}\n" + "\n".join(rows) + "\n"
    def solve(s):
        v = ints(s)
        ev = []
        for a, b in zip(v[1::2], v[2::2]):
            ev.append((a, 0))
            ev.append((b, 1))
        ev.sort()
        cur = best = 0
        for _, kind in ev:
            cur += 1 if kind == 0 else -1
            best = max(best, cur)
        return str(best)
    return Spec(
        "Minimum Platforms", "Sorting",
        "n trains arrive and depart (minutes from midnight, arrival <= departure). A platform is busy from "
        "arrival to departure INCLUSIVE, so a train arriving at the same minute another departs needs its own "
        "platform. Print the minimum number of platforms needed.",
        "First line: n. Next n lines: arrival and departure.", "A single integer.",
        "1 <= n <= 10^5, 0 <= time <= 1439", gen, solve, max_n=3000,
    )


def m_matrix(rng, th):
    snake = rng.random() < 0.4
    def gen(r, n):
        rows, cols = r.randint(1, max(1, min(60, n))), r.randint(1, max(1, min(60, n)))
        return f"{rows} {cols}\n" + "\n".join(join(r.randint(0, 99) for _ in range(cols)) for _ in range(rows)) + "\n"
    def solve(s):
        v = ints(s)
        R, C = v[0], v[1]
        m = [v[2 + i * C: 2 + (i + 1) * C] for i in range(R)]
        if snake:
            return join(x for i, row in enumerate(m) for x in (row if i % 2 == 0 else row[::-1]))
        out, top, bot, lef, rig = [], 0, R - 1, 0, C - 1
        while top <= bot and lef <= rig:
            out += m[top][lef:rig + 1]
            out += [m[i][rig] for i in range(top + 1, bot + 1)]
            if top < bot:
                out += m[bot][lef:rig][::-1]
            if lef < rig:
                out += [m[i][lef] for i in range(bot - 1, top, -1)]
            top, bot, lef, rig = top + 1, bot - 1, lef + 1, rig - 1
        return join(out)
    return Spec(
        "Snake Walk" if snake else "Spiral Walk", "Matrix",
        ("Print the matrix in snake order: row 1 left to right, row 2 right to left, and so on.") if snake else
        ("Print the matrix in clockwise spiral order starting from the top-left cell."),
        "First line: R and C. Next R lines: C integers each.", "R*C space-separated integers.",
        "1 <= R, C <= 60, 0 <= value <= 99", gen, solve, max_n=60,
    )


def m_kth(rng, th):
    largest = rng.random() < 0.5
    def gen(r, n):
        return arr_in(rand_arr(r, n, -10**9, 10**9), f"{n} {r.randint(1, n)}")
    def solve(s):
        v = ints(s)
        k, a = v[1], sorted(v[2:])
        return str(a[-k] if largest else a[k - 1])
    return Spec(
        f"K-th {'Largest' if largest else 'Smallest'} {_cap(th.value)}", "Sorting",
        f"Print the k-th {'largest' if largest else 'smallest'} {th.value} (duplicates count separately).",
        "First line: n and k. Second line: n space-separated integers.", "A single integer.",
        "1 <= k <= n <= 10^5, -10^9 <= value <= 10^9", gen, solve, max_n=5000,
    )


def m_rle(rng, th):
    decode = rng.random() < 0.5
    def raw(r, n):
        out = []
        while len(out) < n:
            out += [r.choice("abcdxyz")] * r.randint(1, r.choice([1, 3, 15]))
        return "".join(out[:n])
    def enc(t):
        out, i = [], 0
        while i < len(t):
            j = i
            while j < len(t) and t[j] == t[i]:
                j += 1
            out.append(f"{t[i]}{j - i}")
            i = j
        return "".join(out)
    def solve(s):
        t = s.strip()
        if not decode:
            return enc(t)
        out, i = [], 0
        while i < len(t):
            ch, j = t[i], i + 1
            while j < len(t) and t[j].isdigit():
                j += 1
            out.append(ch * int(t[i + 1:j]))
            i = j
        return "".join(out)
    return Spec(
        "Expand the Code" if decode else "Compress the Code", "Strings",
        ("A string was compressed by writing each run of equal characters as the character followed by the run "
         "length (\"aaab\" -> \"a3b1\"). Print the original string.") if decode else
        ("Compress the string by replacing each run of equal consecutive characters by the character followed by "
         "the run length (\"aaab\" -> \"a3b1\")."),
        "A single line.", "A single line.", "1 <= length <= 10^5",
        lambda r, n: (enc(raw(r, n)) if decode else raw(r, n)) + "\n", solve, max_n=5000,
    )


def m_queries(rng, th):
    rng_q = rng.random() < 0.5
    def gen(r, n):
        a = rand_arr(r, n, 0, 10**6)
        q = max(1, n // 2)
        lines = []
        for _ in range(q):
            x, y = sorted((r.randint(0, 10**6), r.randint(0, 10**6)))
            lines.append(f"{x} {y}" if rng_q else str(y))
        return arr_in(a) + f"{q}\n" + "\n".join(lines) + "\n"
    def solve(s):
        lines = s.split("\n")
        a = sorted(ints(lines[1]))
        out = []
        for ln in lines[3:]:
            if not ln.strip():
                continue
            v = ints(ln)
            out.append(bisect_right(a, v[1]) - bisect_left(a, v[0]) if rng_q else bisect_right(a, v[0]))
        return "\n".join(map(str, out))
    return Spec(
        "Range Count Queries" if rng_q else "At Most X Queries", "Binary Search",
        (f"Answer q queries: how many {th.items} have {th.value} between L and R inclusive?") if rng_q else
        (f"Answer q queries: how many {th.items} have {th.value} at most X?"),
        f"Line 1: n. Line 2: n integers. Line 3: q. Next q lines: {'L R' if rng_q else 'X'}.", "q lines.",
        "1 <= n, q <= 10^5, 0 <= values <= 10^6", gen, solve, max_n=4000,
    )


# =====================================================================================
# HARD
# =====================================================================================

def h_strings_dp(rng, th):
    edit = rng.random() < 0.5
    def gen(r, n):
        al = "abcdefghij"[: r.choice([2, 4, 10])]
        return "".join(r.choice(al) for _ in range(max(1, n))) + "\n" + \
            "".join(r.choice(al) for _ in range(max(1, r.randint(1, n)))) + "\n"
    def solve(s):
        a, b = s.split("\n")[:2]
        m = len(b)
        if edit:
            prev = list(range(m + 1))
            for i, ca in enumerate(a, 1):
                cur = [i] + [0] * m
                for j, cb in enumerate(b, 1):
                    cur[j] = prev[j - 1] if ca == cb else 1 + min(prev[j - 1], prev[j], cur[j - 1])
                prev = cur
            return str(prev[m])
        prev = [0] * (m + 1)
        for ca in a:
            cur = [0] * (m + 1)
            for j, cb in enumerate(b, 1):
                cur[j] = prev[j - 1] + 1 if ca == cb else max(prev[j], cur[j - 1])
            prev = cur
        return str(prev[m])
    return Spec(
        "Edit the Log" if edit else "Common Thread", "Dynamic Programming",
        ("Print the minimum number of single-character insertions, deletions or replacements to turn string A "
         "into string B.") if edit else
        ("Print the length of the longest common subsequence of strings A and B (characters in order, not "
         "necessarily adjacent)."),
        "Line 1: A. Line 2: B (lowercase letters).", "A single integer.", "1 <= |A|, |B| <= 1000",
        gen, solve, max_n=400,
    )


def h_knapsack(rng, th):
    unbounded = rng.random() < 0.4
    def gen(r, n):
        cap = r.randint(1, 2000)
        rows = [f"{r.randint(1, 200)} {r.randint(1, 1000)}" for _ in range(n)]
        return f"{n} {cap}\n" + "\n".join(rows) + "\n"
    def solve(s):
        v = ints(s)
        n, cap = v[0], v[1]
        dp = [0] * (cap + 1)
        for i in range(n):
            w, val = v[2 + 2 * i], v[3 + 2 * i]
            rng_ = range(w, cap + 1) if unbounded else range(cap, w - 1, -1)
            for c in rng_:
                if dp[c - w] + val > dp[c]:
                    dp[c] = dp[c - w] + val
        return str(dp[cap])
    return Spec(
        f"Pack the {_cap(th.place)} Truck", "Dynamic Programming",
        f"There are n kinds of {th.items}; each has a weight and a value. The truck carries total weight at most W. "
        + ("You may take ANY number of each kind." if unbounded else "Each item can be taken at most once.")
        + " Print the maximum total value.",
        "First line: n and W. Next n lines: weight and value.", "A single integer.",
        "1 <= n <= 100, 1 <= W <= 2000, 1 <= weight <= 200, 1 <= value <= 1000", gen, solve, max_n=100,
    )


def _grid(r, n, wall, chars):
    R, C = r.randint(1, max(1, n)), r.randint(1, max(1, n))
    return R, C, ["".join(chars[1] if r.random() < wall else chars[0] for _ in range(C)) for _ in range(R)]


def h_grid_bfs(rng, th):
    def gen(r, n):
        R, C, g = _grid(r, min(n, 60), r.choice([0.1, 0.25, 0.35]), ".#")
        g[0] = "." + g[0][1:]
        g[-1] = g[-1][:-1] + "."
        return f"{R} {C}\n" + "\n".join(g) + "\n"
    def solve(s):
        lines = s.split("\n")
        R, C = ints(lines[0])
        g = lines[1:1 + R]
        dist = [[-1] * C for _ in range(R)]
        dist[0][0] = 0
        q = deque([(0, 0)])
        while q:
            x, y = q.popleft()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                a, b = x + dx, y + dy
                if 0 <= a < R and 0 <= b < C and g[a][b] == "." and dist[a][b] < 0:
                    dist[a][b] = dist[x][y] + 1
                    q.append((a, b))
        return str(dist[R - 1][C - 1])
    return Spec(
        f"Escape the {_cap(th.place)}", "Graphs (BFS)",
        "A grid has open cells '.' and walls '#'. Moving up, down, left or right costs 1 step. Print the minimum "
        "steps from the top-left cell to the bottom-right cell, or -1 if it cannot be reached.",
        "First line: R and C. Next R lines: C characters each.", "A single integer.", "1 <= R, C <= 60",
        gen, solve, max_n=60,
    )


def h_islands(rng, th):
    biggest = rng.random() < 0.5
    def gen(r, n):
        R, C, g = _grid(r, min(n, 60), r.choice([0.3, 0.5, 0.7]), "01")
        return f"{R} {C}\n" + "\n".join(g) + "\n"
    def solve(s):
        lines = s.split("\n")
        R, C = ints(lines[0])
        g = [list(x) for x in lines[1:1 + R]]
        count = best = 0
        for i in range(R):
            for j in range(C):
                if g[i][j] == "1":
                    count += 1
                    g[i][j] = "0"
                    st, size = [(i, j)], 0
                    while st:
                        x, y = st.pop()
                        size += 1
                        for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                            if 0 <= a < R and 0 <= b < C and g[a][b] == "1":
                                g[a][b] = "0"
                                st.append((a, b))
                    best = max(best, size)
        return str(best if biggest else count)
    return Spec(
        "Largest Island" if biggest else "Count the Islands", "Graphs (DFS)",
        "A map has land '1' and water '0'. Land cells connected up/down/left/right form one island. "
        + ("Print the number of cells in the largest island (0 if there is no land)." if biggest
           else "Print the number of islands."),
        "First line: R and C. Next R lines: C characters each.", "A single integer.", "1 <= R, C <= 60",
        gen, solve, max_n=60,
    )


def h_rain(rng, th):
    def solve(s):
        h = ints(s)[1:]
        lo, hi, lm, rm, tot = 0, len(h) - 1, 0, 0, 0
        while lo < hi:
            if h[lo] < h[hi]:
                lm = max(lm, h[lo])
                tot += lm - h[lo]
                lo += 1
            else:
                rm = max(rm, h[hi])
                tot += rm - h[hi]
                hi -= 1
        return str(tot)
    return Spec(
        "Rainwater Between Walls", "Two Pointers",
        f"n walls of width 1 stand side by side with the given heights. After heavy rain, print how many units of "
        "water stay trapped between them.",
        ARR_FMT, "A single integer.", "1 <= n <= 10^5, 0 <= height <= 10^4",
        lambda r, n: arr_in(rand_arr(r, n, 0, 10**4)), solve, max_n=5000,
    )


def h_histogram(rng, th):
    def solve(s):
        h = ints(s)[1:] + [0]
        st, best = [], 0
        for i, x in enumerate(h):
            start = i
            while st and st[-1][1] >= x:
                j, y = st.pop()
                best = max(best, y * (i - j))
                start = j
            st.append((start, x))
        return str(best)
    return Spec(
        "Largest Billboard", "Stacks",
        "n adjacent buildings of width 1 have the given heights. Print the area of the largest rectangle that fits "
        "completely inside the skyline.",
        ARR_FMT, "A single integer.", "1 <= n <= 10^5, 0 <= height <= 10^4",
        lambda r, n: arr_in(rand_arr(r, n, 0, 10**4)), solve, max_n=5000,
    )


def h_dijkstra(rng, th):
    def gen(r, n):
        n = max(2, n)
        m = r.randint(n - 1, min(5000, 3 * n)) if r.random() < 0.8 else r.randint(0, n)
        edges = [f"{r.randint(1, n)} {r.randint(1, n)} {r.randint(1, 1000)}" for _ in range(m)]
        return f"{n} {m}\n" + "\n".join(edges) + ("\n" if edges else "")
    def solve(s):
        v = ints(s)
        n, m = v[0], v[1]
        adj = [[] for _ in range(n + 1)]
        for i in range(m):
            a, b, w = v[2 + 3 * i: 5 + 3 * i]
            adj[a].append((b, w))
            adj[b].append((a, w))
        dist = [None] * (n + 1)
        pq = [(0, 1)]
        while pq:
            d, u = heapq.heappop(pq)
            if dist[u] is not None:
                continue
            dist[u] = d
            for b, w in adj[u]:
                if dist[b] is None:
                    heapq.heappush(pq, (d + w, b))
        return str(dist[n] if dist[n] is not None else -1)
    return Spec(
        f"Fastest Route Across the {_cap(th.place)}", "Graphs (Dijkstra)",
        "There are n junctions and m two-way roads, each with a travel time. Print the shortest travel time from "
        "junction 1 to junction n, or -1 if n cannot be reached.",
        "First line: n and m. Next m lines: u v w.", "A single integer.",
        "2 <= n <= 2000, 0 <= m <= 6000, 1 <= w <= 1000", gen, solve, min_n=2, max_n=2000,
    )


def h_palin_sub(rng, th):
    count = rng.random() < 0.5
    def solve(s):
        t = s.strip()
        n, best, tot = len(t), 0, 0
        for c in range(2 * n - 1):
            lo, hi = c // 2, c // 2 + c % 2
            while lo >= 0 and hi < n and t[lo] == t[hi]:
                tot += 1
                best = max(best, hi - lo + 1)
                lo -= 1
                hi += 1
        return str(tot if count else best)
    return Spec(
        "Count Palindromic Pieces" if count else "Longest Palindromic Piece", "Strings",
        ("Count the substrings (by position) that are palindromes.") if count else
        ("Print the length of the longest substring that is a palindrome."),
        "A single line: the string.", "A single integer.", "1 <= length <= 1000",
        lambda r, n: "".join(r.choice("abc"[: r.choice([1, 2, 3])]) for _ in range(n)) + "\n", solve, max_n=600,
    )


def h_jumps(rng, th):
    def solve(s):
        a = ints(s)[1:]
        n = len(a)
        if n == 1:
            return "0"
        jumps = end = far = 0
        for i in range(n - 1):
            far = max(far, i + a[i])
            if i == end:
                if far <= i:
                    return "-1"
                jumps += 1
                end = far
                if end >= n - 1:
                    return str(jumps)
        return str(jumps) if end >= n - 1 else "-1"
    return Spec(
        "Minimum Hops", "Greedy",
        f"Standing on the first {th.item}, the value on each {th.item} is the maximum number of positions you may "
        "jump forward from it. Print the minimum jumps to reach the last position, or -1 if impossible.",
        ARR_FMT, "A single integer.", "1 <= n <= 10^5, 0 <= value <= 10^5",
        lambda r, n: arr_in(rand_arr(r, n, 0, r.choice([2, 5, 50]))), solve, max_n=5000,
    )


def h_inversions(rng, th):
    def solve(s):
        a = ints(s)[1:]
        ranks = {x: i + 1 for i, x in enumerate(sorted(set(a)))}
        tree = [0] * (len(ranks) + 1)
        inv = 0
        for seen, x in enumerate(a):
            r_ = ranks[x]
            le, i = 0, r_
            while i:
                le += tree[i]
                i -= i & -i
            inv += seen - le
            i = r_
            while i < len(tree):
                tree[i] += 1
                i += i & -i
        return str(inv)
    return Spec(
        "Out-of-Order Pairs", "Divide and Conquer",
        f"Count pairs of positions i < j where the {th.value} at i is strictly greater than the {th.value} at j.",
        ARR_FMT, "A single integer.", "1 <= n <= 10^5, 0 <= value <= 10^9",
        lambda r, n: arr_in(rand_arr(r, n, 0, 10**9)), solve, max_n=5000,
    )


def h_topo(rng, th):
    order = rng.random() < 0.5
    def gen(r, n):
        m = r.randint(0, min(3 * n, 6000))
        perm = list(range(1, n + 1))
        r.shuffle(perm)
        acyclic = r.random() < 0.6
        edges = []
        for _ in range(m):
            i, j = r.randint(0, n - 1), r.randint(0, n - 1)
            if acyclic:
                if i == j:
                    continue
                i, j = min(i, j), max(i, j)
            edges.append(f"{perm[i]} {perm[j]}")
        return f"{n} {len(edges)}\n" + "\n".join(edges) + ("\n" if edges else "")
    def solve(s):
        v = ints(s)
        n, m = v[0], v[1]
        adj = [[] for _ in range(n + 1)]
        indeg = [0] * (n + 1)
        for i in range(m):
            a, b = v[2 + 2 * i], v[3 + 2 * i]
            adj[a].append(b)
            indeg[b] += 1
        pq = [i for i in range(1, n + 1) if indeg[i] == 0]
        heapq.heapify(pq)
        out = []
        while pq:
            u = heapq.heappop(pq)
            out.append(u)
            for b in adj[u]:
                indeg[b] -= 1
                if indeg[b] == 0:
                    heapq.heappush(pq, b)
        if len(out) < n:
            return "-1" if order else "YES"
        return join(out) if order else "NO"
    return Spec(
        "Task Order" if order else "Circular Dependency", "Graphs (Topological Sort)",
        ("n tasks have m rules 'u must be done before v'. Print the lexicographically smallest valid order of all "
         "tasks, or -1 if the rules contain a cycle.") if order else
        ("n tasks have m rules 'u must be done before v'. Print YES if the rules contain a cycle (no valid order "
         "exists), otherwise NO."),
        "First line: n and m. Next m lines: u v.", "See statement.", "1 <= n <= 2000, 0 <= m <= 6000",
        gen, solve, max_n=2000,
    )


FAMILIES: dict[str, tuple[str, Callable]] = {
    # easy
    "sum-filter": ("easy", e_sum_filter), "max-min": ("easy", e_max_min), "average": ("easy", e_avg),
    "rotate": ("easy", e_rotate), "move-zeros": ("easy", e_move_zeros), "palindrome": ("easy", e_palindrome),
    "vowels": ("easy", e_vowels), "digits": ("easy", e_digits), "leaders": ("easy", e_leaders),
    "records": ("easy", e_records), "find-x": ("easy", e_find_x), "gcd": ("easy", e_gcd),
    "digit-range": ("easy", e_digit_range), "words": ("easy", e_words), "missing": ("easy", e_missing),
    "bits": ("easy", e_bits), "max-run": ("easy", e_max_run), "first-unique": ("easy", e_first_unique),
    # medium
    "kadane": ("medium", m_kadane), "unique-window": ("medium", m_unique_sub), "pairs": ("medium", m_pairs),
    "subarray-k": ("medium", m_subarray_k), "stock": ("medium", m_stock), "intervals": ("medium", m_intervals),
    "next-greater": ("medium", m_next_greater), "brackets": ("medium", m_brackets), "majority": ("medium", m_majority),
    "window": ("medium", m_window), "lis": ("medium", m_lis), "anagrams": ("medium", m_anagrams),
    "coins": ("medium", m_coins), "platforms": ("medium", m_platforms), "matrix": ("medium", m_matrix),
    "kth": ("medium", m_kth), "rle": ("medium", m_rle), "queries": ("medium", m_queries),
    # hard
    "string-dp": ("hard", h_strings_dp), "knapsack": ("hard", h_knapsack), "grid-bfs": ("hard", h_grid_bfs),
    "islands": ("hard", h_islands), "rain": ("hard", h_rain), "histogram": ("hard", h_histogram),
    "dijkstra": ("hard", h_dijkstra), "palindromic": ("hard", h_palin_sub), "jumps": ("hard", h_jumps),
    "inversions": ("hard", h_inversions), "topo": ("hard", h_topo),
}


def spec_for(family: str, seed: int) -> Spec:
    rng = random.Random(seed)
    theme = rng.choice(THEMES)
    return FAMILIES[family][1](rng, theme)


def problem_meta(family: str, seed: int) -> dict:
    """Statement fields for a generated problem (stored on the coding_problems row)."""
    sp = spec_for(family, seed)
    return {
        "title": sp.title, "topic": sp.topic, "difficulty": FAMILIES[family][0], "statement": sp.statement,
        "input_format": sp.input_format, "output_format": sp.output_format, "constraints": sp.constraints,
        "time_limit": sp.time_limit,
    }


def _sizes(r: random.Random, lo: int, hi: int) -> list[int]:
    """100 hidden test sizes: edge cases, many small, some medium, a few at the size limit."""
    clamp = lambda x: max(lo, min(hi, x))
    sizes = [clamp(1)] * 4 + [clamp(2)] * 4
    sizes += [clamp(r.randint(2, 12)) for _ in range(56)]
    sizes += [clamp(r.randint(13, max(13, hi // 8))) for _ in range(28)]
    sizes += [clamp(r.randint(max(lo, hi // 2), hi)) for _ in range(7)]
    sizes += [hi]
    return sizes  # 100


@lru_cache(maxsize=256)
def build_tests(family: str, seed: int) -> tuple[tuple[str, str, bool], ...]:
    """2 visible samples + HIDDEN_TESTS hidden tests, expected outputs from the reference solver."""
    sp = spec_for(family, seed)
    r = random.Random(seed * 1_000_003 + 17)
    tests = []
    for _ in range(2):
        inp = sp.gen(r, max(sp.min_n, min(sp.max_n, r.randint(4, 7))))
        tests.append((inp, sp.solve(inp), False))
    for n in _sizes(r, sp.min_n, sp.max_n):
        inp = sp.gen(r, n)
        tests.append((inp, sp.solve(inp), True))
    return tuple(tests)
