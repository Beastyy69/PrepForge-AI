# ===== Yeh file kya karti hai =====
# 50 AUTHENTIC problems: famous LeetCode / GeeksforGeeks problems (source link ke saath).
# Statement hamare apne shabdon me hai (copy nahi), input/output stdin-stdout format me (GFG jaisa).
# Har problem: reference solve + validator + generator; tricky algorithm wale problems me brute-force cross-check.

"""Authentic classic problems (20 easy, 20 medium, 10 hard) with source links."""

from __future__ import annotations

import heapq
from bisect import bisect_left
from collections import Counter, defaultdict, deque
from functools import lru_cache
from itertools import combinations

from app.coding_bank.core import (
    DIGITS, LOWER, UPPER, Example, Problem, Reader, add, arr, bool_text, check, ints, join, rand_arr,
)


def lc(num: int, name: str, slug: str) -> dict:
    return {"origin": "authentic", "source_name": f"LeetCode {num} · {name}",
            "source_url": f"https://leetcode.com/problems/{slug}/"}


def gfg(name: str, path: str) -> dict:
    return {"origin": "authentic", "source_name": f"GeeksforGeeks · {name}",
            "source_url": f"https://www.geeksforgeeks.org/{path}/"}


ARRAY_IN = "Line 1: n.\nLine 2: n space-separated integers."


def v_array(nlo, nhi, lo, hi):
    def v(s):
        r = Reader(s)
        n = r.int(nlo, nhi, "n")
        r.ints(n, lo, hi, "array values")
        r.end()
    return v


def g_array(lo, hi):
    return lambda r, n: arr(rand_arr(r, n, lo, hi))


# =========================================================================================== EASY

def _pair_count(a, t):
    seen, cnt = Counter(), 0
    for x in a:
        cnt += seen[t - x]
        seen[x] += 1
    return cnt


def _v_two_sum(s):
    r = Reader(s)
    n, t = r.ints(2, -10**9, 10**9, "n and target")
    check(2 <= n <= 10**4, "n must be between 2 and 10^4.")
    a = r.ints(n, -10**9, 10**9, "array values")
    r.end()
    check(_pair_count(a, t) == 1, "The input must have exactly one valid pair.")


def _g_two_sum(r, n):
    n = max(2, n)
    while True:
        a = [r.randint(-5 * 10**8, 5 * 10**8) if r.random() < 0.7 else r.randint(-50, 50) for _ in range(n)]
        i, j = r.sample(range(n), 2)
        t = a[i] + a[j]
        if _pair_count(a, t) == 1:
            return f"{n} {t}\n{join(a)}\n"


def _two_sum(s):
    v = ints(s)
    t, a = v[1], v[2:]
    pos = {}
    for j, x in enumerate(a):
        if t - x in pos:
            return f"{pos[t - x]} {j}"
        pos.setdefault(x, j)
    return "-1"


def _two_sum_brute(s):
    v = ints(s)
    t, a = v[1], v[2:]
    for i, j in combinations(range(len(a)), 2):
        if a[i] + a[j] == t:
            return f"{i} {j}"
    return "-1"


add(Problem(
    slug="two-sum", title="Two Sum", difficulty="easy", topic="Hashing", tags=["Array", "Hash Table"],
    statement="You are given an array of integers `a` and an integer `target`. Exactly one pair of different "
              "positions `i < j` has `a[i] + a[j] = target`. Print the two positions.\n\n"
              "Positions are 0-based. The same element cannot be used twice, but two equal values at different "
              "positions can form the pair.",
    input_format="Line 1: n and target.\nLine 2: n space-separated integers.",
    output_format="Two integers i and j (0-based, i < j) separated by a space.",
    constraints=["2 <= n <= 10^4", "-10^9 <= a[i], target <= 10^9", "Exactly one valid pair exists."],
    examples=[
        Example("4 9\n2 7 11 15\n", "0 1", "a[0] + a[1] = 2 + 7 = 9."),
        Example("3 6\n3 2 4\n", "1 2", "a[1] + a[2] = 2 + 4 = 6. Using a[0] twice is not allowed."),
        Example("2 6\n3 3\n", "0 1", "Equal values at different positions are fine."),
    ],
    solve=_two_sum, brute=_two_sum_brute, validate=_v_two_sum, gen=_g_two_sum, max_size=10**4,
    edge=["2 0\n-5 5\n", "2 -1000000000\n-500000000 -500000000\n", "5 10\n1 2 3 4 6\n"],
    hints=["For each element x, which value would complete the pair?",
           "Store every value you have already seen in a hash map (value -> index) and look up target - x."],
    company="amazon", **lc(1, "Two Sum", "two-sum"),
))


BRACKETS = "()[]{}"
PAIR = {")": "(", "]": "[", "}": "{"}


def _balanced(s):
    st = []
    for c in s:
        if c in "([{":
            st.append(c)
        elif not st or st.pop() != PAIR[c]:
            return False
    return not st


def _balanced_brute(s):
    prev = None
    while prev != s:
        prev = s
        s = s.replace("()", "").replace("[]", "").replace("{}", "")
    return s == ""


def _g_brackets(r, n):
    if r.random() < 0.5:  # balanced
        out, st = [], []
        for _ in range(n):
            if st and (r.random() < 0.5 or len(st) * 2 >= n - len(out)):
                out.append({"(": ")", "[": "]", "{": "}"}[st.pop()])
            else:
                c = r.choice("([{")
                st.append(c)
                out.append(c)
        out += [{"(": ")", "[": "]", "{": "}"}[c] for c in reversed(st)]
        s = "".join(out)
        if r.random() < 0.4 and len(s) > 1:  # one small corruption
            i = r.randrange(len(s))
            s = s[:i] + r.choice(BRACKETS) + s[i + 1:]
        return s[:10**4] + "\n"
    return "".join(r.choice(BRACKETS) for _ in range(n)) + "\n"


def _v_brackets(s):
    r = Reader(s)
    r.word(BRACKETS, 1, 10**4, "string")
    r.end()


add(Problem(
    slug="valid-parentheses", title="Valid Parentheses", difficulty="easy", topic="Stack", tags=["String", "Stack"],
    statement="A string contains only the characters `(`, `)`, `[`, `]`, `{` and `}`. It is valid when every "
              "opening bracket is closed by the same type of bracket, and brackets are closed in the correct order "
              "(the most recently opened bracket closes first). Print `true` if the string is valid, otherwise "
              "`false`.",
    input_format="A single line: the string.",
    output_format="true or false.",
    constraints=["1 <= length <= 10^4"],
    examples=[
        Example("()[]{}\n", "true", "Each pair closes right after it opens."),
        Example("([)]\n", "false", "`[` was opened after `(`, so `]` must come before `)`."),
        Example("{[]}\n", "true", "Nested pairs close in reverse order of opening."),
    ],
    solve=lambda s: bool_text(_balanced(s.strip())), brute=lambda s: bool_text(_balanced_brute(s.strip())),
    validate=_v_brackets, gen=_g_brackets, max_size=10**4, brute_size=12,
    edge=["(\n", ")\n", "((\n", "][\n", "(((((())))))\n", "{[()()]}\n", "(]\n"],
    hints=["Push every opening bracket on a stack.",
           "A closing bracket must match the top of the stack; at the end the stack must be empty."],
    company="google", **lc(20, "Valid Parentheses", "valid-parentheses"),
))


def _stock(s):
    best, low = 0, None
    for x in ints(s)[1:]:
        low = x if low is None else min(low, x)
        best = max(best, x - low)
    return str(best)


def _stock_brute(s):
    a = ints(s)[1:]
    return str(max([0] + [a[j] - a[i] for i in range(len(a)) for j in range(i + 1, len(a))]))


add(Problem(
    slug="best-time-to-buy-and-sell-stock", title="Best Time to Buy and Sell Stock", difficulty="easy",
    topic="Arrays", tags=["Array", "Greedy"],
    statement="`prices[i]` is the price of a stock on day `i`. You may buy one share on one day and sell it on a "
              "LATER day. Print the maximum profit you can make. If no profit is possible, print `0`.",
    input_format=ARRAY_IN, output_format="A single integer: the maximum profit.",
    constraints=["1 <= n <= 10^4", "0 <= prices[i] <= 10^4"],
    examples=[
        Example("6\n7 1 5 3 6 4\n", "5", "Buy on day 1 (price 1), sell on day 4 (price 6): profit 5."),
        Example("5\n7 6 4 3 1\n", "0", "Prices only fall, so do not trade."),
    ],
    solve=_stock, brute=_stock_brute, validate=v_array(1, 10**4, 0, 10**4), gen=g_array(0, 10**4),
    max_size=10**4, edge=["1\n5\n", "2\n1 2\n", "2\n2 1\n", "3\n0 0 0\n"],
    hints=["Selling on day j is best when you bought at the minimum price before day j.",
           "Keep the running minimum price and update the best profit in one pass."],
    company="amazon", **lc(121, "Best Time to Buy and Sell Stock", "best-time-to-buy-and-sell-stock"),
))


def _g_dup(r, n):
    if r.random() < 0.5:
        return arr(r.sample(range(-10**9, 10**9), n))
    return arr(rand_arr(r, n, -10**9, 10**9) if r.random() < 0.5 else [r.randint(-n, n) for _ in range(n)])


add(Problem(
    slug="contains-duplicate", title="Contains Duplicate", difficulty="easy", topic="Hashing",
    tags=["Array", "Hash Table"],
    statement="Print `true` if some value appears at least twice in the array, and `false` if every value is "
              "distinct.",
    input_format=ARRAY_IN, output_format="true or false.",
    constraints=["1 <= n <= 10^4", "-10^9 <= a[i] <= 10^9"],
    examples=[
        Example("4\n1 2 3 1\n", "true", "1 appears twice."),
        Example("4\n1 2 3 4\n", "false", "All values are different."),
    ],
    solve=lambda s: bool_text(len(set(ints(s)[1:])) < ints(s)[0]),
    brute=lambda s: bool_text(any(a == b for a, b in combinations(ints(s)[1:], 2))),
    validate=v_array(1, 10**4, -10**9, 10**9), gen=_g_dup, max_size=10**4,
    edge=["1\n7\n", "2\n-1000000000 -1000000000\n", "2\n1000000000 -1000000000\n"],
    hints=["A set only keeps distinct values. Compare its size with n."],
    **lc(217, "Contains Duplicate", "contains-duplicate"),
))


def _v_two_words(lo, hi, alphabet=LOWER):
    def v(s):
        r = Reader(s)
        r.word(alphabet, lo, hi, "s")
        r.word(alphabet, lo, hi, "t")
        r.end()
    return v


def _g_anagram(r, n):
    k = r.randint(1, 26)
    s = [r.choice(LOWER[:k]) for _ in range(n)]
    t = s[:]
    r.shuffle(t)
    c = r.random()
    if c < 0.25:
        t[r.randrange(n)] = r.choice(LOWER)
    elif c < 0.35:
        t = t[:-1] if n > 1 else t + ["a"]
    return "".join(s) + "\n" + "".join(t) + "\n"


add(Problem(
    slug="valid-anagram", title="Valid Anagram", difficulty="easy", topic="Hashing", tags=["String", "Sorting"],
    statement="Two words are anagrams when one can be made by rearranging ALL the letters of the other (each "
              "letter used exactly as many times). Print `true` if `t` is an anagram of `s`, else `false`.",
    input_format="Line 1: s.\nLine 2: t.\nBoth are lowercase English letters.",
    output_format="true or false.",
    constraints=["1 <= |s|, |t| <= 10^4"],
    examples=[
        Example("anagram\nnagaram\n", "true", "Both have a x3, n, g, r, m."),
        Example("rat\ncar\n", "false", "t has a 'c' but no 't'."),
        Example("aab\nab\n", "false", "Lengths differ, so letter counts differ."),
    ],
    solve=lambda s: bool_text(Counter(s.split("\n")[0]) == Counter(s.split("\n")[1])),
    brute=lambda s: bool_text(sorted(s.split("\n")[0]) == sorted(s.split("\n")[1])),
    validate=_v_two_words(1, 10**4), gen=_g_anagram, max_size=10**4,
    edge=["a\na\n", "a\nb\n", "ab\nba\n", "aa\na\n"],
    hints=["Count how many times each of the 26 letters appears in s and in t.",
           "Sorting both strings also works, in O(n log n)."],
    **lc(242, "Valid Anagram", "valid-anagram"),
))


def _v_majority(s):
    r = Reader(s)
    n = r.int(1, 10**4, "n")
    a = r.ints(n, -10**9, 10**9, "array values")
    r.end()
    check(Counter(a).most_common(1)[0][1] * 2 > n, "Some value must appear more than n/2 times.")


def _g_majority(r, n):
    m = r.randint(-10**9, 10**9)
    c = r.randint(n // 2 + 1, n)
    a = [m] * c + [r.choice([r.randint(-10**9, 10**9), r.randint(-3, 3)]) for _ in range(n - c)]
    r.shuffle(a)
    return arr(a)


def _boyer_moore(s):
    cand, cnt = None, 0
    for x in ints(s)[1:]:
        if cnt == 0:
            cand = x
        cnt += 1 if x == cand else -1
    return str(cand)


add(Problem(
    slug="majority-element", title="Majority Element", difficulty="easy", topic="Arrays",
    tags=["Array", "Counting"],
    statement="The majority element of an array of size n is the value that appears MORE than n/2 times. The "
              "input always has a majority element. Print it.",
    input_format=ARRAY_IN, output_format="A single integer.",
    constraints=["1 <= n <= 10^4", "-10^9 <= a[i] <= 10^9", "A majority element always exists."],
    examples=[
        Example("3\n3 2 3\n", "3", "3 appears 2 times, and 2 > 3/2."),
        Example("7\n2 2 1 1 1 2 2\n", "2", "2 appears 4 times out of 7."),
    ],
    solve=_boyer_moore, brute=lambda s: str(Counter(ints(s)[1:]).most_common(1)[0][0]),
    validate=_v_majority, gen=_g_majority, max_size=10**4, edge=["1\n-7\n", "2\n5 5\n"],
    hints=["Counting with a hash map works in O(n) extra space.",
           "Boyer-Moore voting: keep a candidate and a counter; equal values add 1, others subtract 1."],
    **lc(169, "Majority Element", "majority-element"),
))


def _g_zeros(r, n):
    p = r.random()
    return arr([0 if r.random() < p else r.randint(-10**4, 10**4) for _ in range(n)])


add(Problem(
    slug="move-zeroes", title="Move Zeroes", difficulty="easy", topic="Two Pointers",
    tags=["Array", "Two Pointers"],
    statement="Move every `0` in the array to the end while keeping the relative order of the non-zero values. "
              "Print the resulting array.",
    input_format=ARRAY_IN, output_format="n space-separated integers.",
    constraints=["1 <= n <= 10^4", "-10^4 <= a[i] <= 10^4"],
    examples=[
        Example("5\n0 1 0 3 12\n", "1 3 12 0 0", "Non-zero values keep the order 1, 3, 12."),
        Example("1\n0\n", "0"),
    ],
    solve=lambda s: join([x for x in ints(s)[1:] if x] + [0] * ints(s)[1:].count(0)),
    validate=v_array(1, 10**4, -10**4, 10**4), gen=_g_zeros, max_size=10**4,
    edge=["3\n0 0 0\n", "3\n1 2 3\n", "4\n-1 0 0 -2\n"],
    hints=["Keep a write pointer: copy each non-zero value to the write position, then fill the rest with zeros."],
    company="tcs", **lc(283, "Move Zeroes", "move-zeroes"),
))


def _v_missing(s):
    r = Reader(s)
    n = r.int(1, 10**4, "n")
    a = r.ints(n, 0, n, "array values")
    r.end()
    check(len(set(a)) == n, "All values must be distinct.")


def _g_missing(r, n):
    a = list(range(n + 1))
    a.remove(r.choice([0, n, r.randint(0, n)]))
    r.shuffle(a)
    return arr(a)


add(Problem(
    slug="missing-number", title="Missing Number", difficulty="easy", topic="Math", tags=["Array", "Math", "Bit Manipulation"],
    statement="The array has n DISTINCT numbers taken from the range `0..n` (n + 1 possible values), so exactly "
              "one number of the range is missing. Print it.",
    input_format=ARRAY_IN, output_format="A single integer.",
    constraints=["1 <= n <= 10^4", "0 <= a[i] <= n", "All values are distinct."],
    examples=[
        Example("3\n3 0 1\n", "2", "The range is 0..3; 2 is missing."),
        Example("2\n0 1\n", "2", "The range is 0..2; 2 is missing."),
        Example("9\n9 6 4 2 3 5 7 0 1\n", "8"),
    ],
    solve=lambda s: str(ints(s)[0] * (ints(s)[0] + 1) // 2 - sum(ints(s)[1:])),
    brute=lambda s: str(min(set(range(ints(s)[0] + 1)) - set(ints(s)[1:]))),
    validate=_v_missing, gen=_g_missing, max_size=10**4, edge=["1\n0\n", "1\n1\n"],
    hints=["The sum 0 + 1 + ... + n is n(n+1)/2. Subtract the array's sum.",
           "XOR also works: x ^ x = 0."],
    **lc(268, "Missing Number", "missing-number"),
))


def _v_single(s):
    r = Reader(s)
    n = r.int(1, 2 * 10**4 - 1, "n")
    a = r.ints(n, -3 * 10**4, 3 * 10**4, "array values")
    r.end()
    c = Counter(a)
    check(n % 2 == 1 and sorted(c.values()).count(1) == 1 and all(v in (1, 2) for v in c.values()),
          "Every value must appear exactly twice except one value that appears once.")


def _g_single(r, n):
    k = (n - 1) // 2
    vals = r.sample(range(-3 * 10**4, 3 * 10**4 + 1), k + 1)
    a = vals[:k] * 2 + [vals[k]]
    r.shuffle(a)
    return arr(a)


def _xor_all(s):
    x = 0
    for v in ints(s)[1:]:
        x ^= v
    return str(x)


add(Problem(
    slug="single-number", title="Single Number", difficulty="easy", topic="Bit Manipulation",
    tags=["Array", "Bit Manipulation"],
    statement="Every value in the array appears exactly twice, except one value that appears only once. Print "
              "that value. Try to use O(1) extra memory.",
    input_format=ARRAY_IN, output_format="A single integer.",
    constraints=["1 <= n < 2 * 10^4 (n is odd)", "-3 * 10^4 <= a[i] <= 3 * 10^4"],
    examples=[
        Example("3\n2 2 1\n", "1"),
        Example("5\n4 1 2 1 2\n", "4", "1 and 2 appear twice; 4 appears once."),
    ],
    solve=_xor_all, brute=lambda s: str(next(k for k, v in Counter(ints(s)[1:]).items() if v == 1)),
    validate=_v_single, gen=_g_single, max_size=2 * 10**4 - 1, edge=["1\n-30000\n", "3\n-1 5 -1\n"],
    hints=["XOR of a number with itself is 0, and XOR is order-independent."],
    **lc(136, "Single Number", "single-number"),
))


def _fib_ways(n):
    a, b = 1, 1
    for _ in range(n):
        a, b = b, a + b
    return a


def _v_single_int(lo, hi, what="n"):
    def v(s):
        r = Reader(s)
        r.int(lo, hi, what)
        r.end()
    return v


add(Problem(
    slug="climbing-stairs", title="Climbing Stairs", difficulty="easy", topic="Dynamic Programming",
    tags=["Dynamic Programming", "Math"],
    statement="A staircase has n steps. Each move climbs either 1 or 2 steps. Print the number of different "
              "sequences of moves that reach the top exactly.\n\nThe answer can exceed 32 bits; use a 64-bit "
              "integer (`long long` / `long`).",
    input_format="A single integer n.", output_format="A single integer.",
    constraints=["1 <= n <= 90"],
    examples=[
        Example("2\n", "2", "1+1 or 2."),
        Example("3\n", "3", "1+1+1, 1+2, 2+1."),
    ],
    solve=lambda s: str(_fib_ways(int(s))),
    brute=lambda s: str(_ways_brute(int(s))), hidden_count=88,
    validate=_v_single_int(1, 90), gen=lambda r, n: f"{r.randint(1, 90)}\n", max_size=90, brute_size=90,
    edge=[f"{n}\n" for n in range(1, 91)],
    hints=["To stand on step n, the last move came from step n-1 or n-2.",
           "ways(n) = ways(n-1) + ways(n-2) - Fibonacci numbers."],
    **lc(70, "Climbing Stairs", "climbing-stairs"),
))


def _ways_brute(n):
    from math import comb
    return sum(comb(n - k, k) for k in range(n // 2 + 1))  # choose positions of k two-steps


def _pivot(s):
    a = ints(s)[1:]
    total, left = sum(a), 0
    for i, x in enumerate(a):
        if left == total - left - x:
            return str(i)
        left += x
    return "-1"


def _pivot_brute(s):
    a = ints(s)[1:]
    return str(next((i for i in range(len(a)) if sum(a[:i]) == sum(a[i + 1:])), -1))


def _g_pivot(r, n):
    a = [r.randint(-1000, 1000) for _ in range(n)]
    if n >= 2 and r.random() < 0.6:  # plant a pivot
        i = r.randrange(n)
        diff = sum(a[:i]) - sum(a[i + 1:])
        j = r.randrange(n)
        if j != i:
            fix = -diff if j > i else diff
            if -1000 <= a[j] + fix <= 1000:
                a[j] += fix
    return arr(a)


add(Problem(
    slug="find-pivot-index", title="Find Pivot Index", difficulty="easy", topic="Prefix Sum",
    tags=["Array", "Prefix Sum"],
    statement="The pivot index is a position `i` where the sum of all values strictly to its left equals the "
              "sum of all values strictly to its right (an empty side has sum 0). Print the LEFTMOST pivot index "
              "(0-based), or `-1` if there is none.",
    input_format=ARRAY_IN, output_format="A single integer.",
    constraints=["1 <= n <= 10^4", "-1000 <= a[i] <= 1000"],
    examples=[
        Example("6\n1 7 3 6 5 6\n", "3", "Left of index 3: 1+7+3 = 11. Right: 5+6 = 11."),
        Example("3\n1 2 3\n", "-1"),
        Example("3\n2 1 -1\n", "0", "Left side is empty (0); right side is 1 + (-1) = 0."),
    ],
    solve=_pivot, brute=_pivot_brute, validate=v_array(1, 10**4, -1000, 1000), gen=_g_pivot, max_size=10**4,
    edge=["1\n5\n", "2\n0 0\n", "3\n-1 -1 -1\n"],
    hints=["With the total sum known, right sum = total - left sum - a[i]."],
    **lc(724, "Find Pivot Index", "find-pivot-index"),
))


def _v_plus_one(s):
    r = Reader(s)
    n = r.int(1, 100, "n")
    d = r.ints(n, 0, 9, "digits")
    r.end()
    check(n == 1 or d[0] != 0, "The number has no leading zeros.")


def _g_plus_one(r, n):
    n = min(n, 100)
    d = [r.randint(1, 9)] + [r.randint(0, 9) for _ in range(n - 1)]
    if r.random() < 0.4:
        k = r.randint(0, n)
        d = d[:n - k] + [9] * k
    return arr(d)


add(Problem(
    slug="plus-one", title="Plus One", difficulty="easy", topic="Arrays", tags=["Array", "Math"],
    statement="A large non-negative integer is given as its digits, most significant digit first, with no "
              "leading zeros. Add one to the number and print the digits of the result.",
    input_format="Line 1: n (number of digits).\nLine 2: n digits separated by spaces.",
    output_format="The digits of the result separated by spaces.",
    constraints=["1 <= n <= 100", "0 <= digit <= 9"],
    examples=[
        Example("3\n1 2 3\n", "1 2 4", "123 + 1 = 124."),
        Example("2\n9 9\n", "1 0 0", "99 + 1 = 100: the carry adds a new digit."),
    ],
    solve=lambda s: join(str(int("".join(map(str, ints(s)[1:]))) + 1)),
    validate=_v_plus_one, gen=_g_plus_one, max_size=100, edge=["1\n0\n", "1\n9\n", "3\n1 9 9\n"],
    hints=["Walk from the last digit: 9 becomes 0 and carries; any other digit just increases and you stop."],
    **lc(66, "Plus One", "plus-one"),
))


def _v_merge(s):
    r = Reader(s)
    m, n = r.ints(2, 0, 10**4, "m and n")
    check(1 <= m + n <= 10**4, "1 <= m + n <= 10^4.")
    a = r.ints(m, -10**9, 10**9, "first array")
    b = r.ints(n, -10**9, 10**9, "second array")
    r.end()
    check(a == sorted(a) and b == sorted(b), "Both arrays must be sorted in non-decreasing order.")


def _g_merge(r, n):
    m = r.randint(0, n)
    k = n - m
    lo, hi = r.choice([(-10**9, 10**9), (-5, 5)])
    a = sorted(r.randint(lo, hi) for _ in range(m))
    b = sorted(r.randint(lo, hi) for _ in range(k))
    return f"{m} {k}\n{join(a)}\n{join(b)}\n"


def _merge(s):
    lines = s.split("\n")
    a, b = ints(lines[1]), ints(lines[2])
    i = j = 0
    out = []
    while i < len(a) or j < len(b):
        if j == len(b) or (i < len(a) and a[i] <= b[j]):
            out.append(a[i])
            i += 1
        else:
            out.append(b[j])
            j += 1
    return join(out)


add(Problem(
    slug="merge-sorted-array", title="Merge Sorted Array", difficulty="easy", topic="Two Pointers",
    tags=["Array", "Two Pointers", "Sorting"],
    statement="Two arrays are each sorted in non-decreasing order. Merge them into one sorted array and print "
              "it. Do it in O(m + n) time with two pointers.",
    input_format="Line 1: m and n.\nLine 2: m sorted integers (empty line if m = 0).\nLine 3: n sorted integers "
                 "(empty line if n = 0).",
    output_format="m + n space-separated integers.",
    constraints=["0 <= m, n and 1 <= m + n <= 10^4", "-10^9 <= values <= 10^9"],
    examples=[
        Example("3 3\n1 2 3\n2 5 6\n", "1 2 2 3 5 6"),
        Example("1 0\n1\n\n", "1", "The second array is empty."),
    ],
    solve=_merge, brute=lambda s: join(sorted(ints(s)[2:])), validate=_v_merge, gen=_g_merge, max_size=10**4,
    edge=["0 1\n\n-4\n", "2 2\n5 5\n5 5\n"],
    hints=["Compare the smallest unused element of each array and take the smaller one."],
    **lc(88, "Merge Sorted Array", "merge-sorted-array"),
))


def _v_sorted_arr(nlo, nhi, lo, hi):
    def v(s):
        r = Reader(s)
        n = r.int(nlo, nhi, "n")
        a = r.ints(n, lo, hi, "array values")
        r.end()
        check(a == sorted(a), "The array must be sorted in non-decreasing order.")
    return v


add(Problem(
    slug="remove-duplicates-from-sorted-array", title="Remove Duplicates from Sorted Array", difficulty="easy",
    topic="Two Pointers", tags=["Array", "Two Pointers"],
    statement="The array is sorted in non-decreasing order. Keep only the first occurrence of each value (in "
              "place, in the original order). Print `k`, the number of distinct values, and then the first `k` "
              "elements of the array after removing duplicates.",
    input_format=ARRAY_IN, output_format="Line 1: k.\nLine 2: the k distinct values in order.",
    constraints=["1 <= n <= 10^4", "-100 <= a[i] <= 100", "The array is sorted."],
    examples=[
        Example("3\n1 1 2\n", "2\n1 2"),
        Example("10\n0 0 1 1 1 2 2 3 3 4\n", "5\n0 1 2 3 4"),
    ],
    solve=lambda s: (lambda d: f"{len(d)}\n{join(d)}")(sorted(set(ints(s)[1:]))),
    validate=_v_sorted_arr(1, 10**4, -100, 100), gen=lambda r, n: arr(sorted(rand_arr(r, n, -100, 100))),
    max_size=10**4, edge=["1\n-100\n", "4\n7 7 7 7\n"],
    hints=["A slow pointer marks where the next new value goes; a fast pointer scans the array."],
    **lc(26, "Remove Duplicates from Sorted Array", "remove-duplicates-from-sorted-array"),
))


def _v_lcp(s):
    r = Reader(s)
    n = r.int(1, 200, "n")
    for _ in range(n):
        r.word(LOWER, 1, 200, "string")
    r.end()


def _g_lcp(r, n):
    n = min(n, 200)
    base = "".join(r.choice("ab" if r.random() < 0.5 else LOWER) for _ in range(r.randint(0, 12)))
    words = []
    for _ in range(n):
        w = base[:r.randint(len(base) - 2 if r.random() < 0.7 else 0, len(base))] if base else ""
        w += "".join(r.choice("abc") for _ in range(r.randint(0, 5)))
        words.append(w or r.choice(LOWER))
    return f"{n}\n" + "\n".join(words) + "\n"


def _lcp(s):
    w = s.split("\n")[1:-1]
    p = min(w)
    q = max(w)
    k = 0
    while k < len(p) and p[k] == q[k]:
        k += 1
    return p[:k] or "-1"


def _lcp_brute(s):
    w = s.split("\n")[1:-1]
    best = ""
    for k in range(1, min(map(len, w)) + 1):
        if all(x[:k] == w[0][:k] for x in w):
            best = w[0][:k]
    return best or "-1"


add(Problem(
    slug="longest-common-prefix", title="Longest Common Prefix", difficulty="easy", topic="Strings",
    tags=["String"],
    statement="Print the longest string that is a prefix of EVERY given word. If the words share no common "
              "prefix, print `-1`.",
    input_format="Line 1: n.\nNext n lines: one lowercase word per line.",
    output_format="The common prefix, or -1.",
    constraints=["1 <= n <= 200", "1 <= length of each word <= 200"],
    examples=[
        Example("3\nflower\nflow\nflight\n", "fl"),
        Example("3\ndog\nracecar\ncar\n", "-1", "The first letters already differ."),
    ],
    solve=_lcp, brute=_lcp_brute, validate=_v_lcp, gen=_g_lcp, max_size=200,
    edge=["1\nalone\n", "2\nab\nab\n", "2\na\nab\n"],
    hints=["Compare character by character across all words, stopping at the first mismatch.",
           "Neat trick: the prefix shared by the alphabetically smallest and largest words is shared by all."],
    company="infosys", **lc(14, "Longest Common Prefix", "longest-common-prefix"),
))


PRINTABLE = "".join(chr(c) for c in range(32, 127))


def _v_palin(s):
    r = Reader(s)
    t = r.word(PRINTABLE, 1, 10**4, "line")
    r.end()
    check(t == t.strip(), "The line must not start or end with a space.")


def _clean(s):
    return [c.lower() for c in s.rstrip("\n") if c.isalnum()]


def _g_palin(r, n):
    alpha = r.choice(["ab", "abc1", LOWER + DIGITS])
    half = [r.choice(alpha) for _ in range((n + 1) // 2)]
    core = half + half[::-1][n % 2:] if r.random() < 0.55 else [r.choice(alpha) for _ in range(n)]
    out = []
    for c in core:
        out.append(c.upper() if r.random() < 0.3 else c)
        if r.random() < 0.2:
            out.append(r.choice(" ,.:!?'-"))
    s = "".join(out).strip() or "a"
    return s[:10**4].strip() + "\n"


add(Problem(
    slug="valid-palindrome", title="Valid Palindrome", difficulty="easy", topic="Two Pointers",
    tags=["String", "Two Pointers"],
    statement="Convert all uppercase letters to lowercase and remove every character that is not a letter or a "
              "digit. If the result reads the same forwards and backwards, the line is a palindrome. Print "
              "`true` or `false`. (A line with no letters or digits is a palindrome.)",
    input_format="A single line of printable ASCII characters.",
    output_format="true or false.",
    constraints=["1 <= length <= 10^4"],
    examples=[
        Example("A man, a plan, a canal: Panama\n", "true", "Cleaned text: amanaplanacanalpanama."),
        Example("race a car\n", "false", "Cleaned text: raceacar."),
        Example("?!\n", "true", "Nothing is left after cleaning; an empty string is a palindrome."),
    ],
    solve=lambda s: bool_text(_clean(s) == _clean(s)[::-1]),
    validate=_v_palin, gen=_g_palin, max_size=10**4, edge=["a\n", "0P\n", "Ab1 1bA\n"],
    hints=["Use two pointers from both ends, skipping characters that are not letters or digits."],
    **lc(125, "Valid Palindrome", "valid-palindrome"),
))


def _pascal(s):
    k = int(s)
    row = [1]
    for i in range(k):
        row.append(row[-1] * (k - i) // (i + 1))
    return join(row)


def _pascal_brute(s):
    row = [1]
    for _ in range(int(s)):
        row = [1] + [row[i] + row[i + 1] for i in range(len(row) - 1)] + [1]
    return join(row)


add(Problem(
    slug="pascals-triangle-ii", title="Pascal's Triangle Row", difficulty="easy", topic="Math",
    tags=["Array", "Dynamic Programming"],
    statement="In Pascal's triangle each number is the sum of the two numbers directly above it; every row starts "
              "and ends with 1. Row 0 is `1`, row 1 is `1 1`, row 2 is `1 2 1`. Print row k.\n\nValues can exceed "
              "32 bits; use 64-bit integers.",
    input_format="A single integer k.", output_format="k + 1 space-separated integers.",
    constraints=["0 <= k <= 60"],
    examples=[Example("3\n", "1 3 3 1"), Example("0\n", "1"), Example("1\n", "1 1")],
    solve=_pascal, brute=_pascal_brute, validate=_v_single_int(0, 60, "k"),
    gen=lambda r, n: f"{r.randint(0, 60)}\n", max_size=60, brute_size=60,
    edge=[f"{k}\n" for k in range(61)], hidden_count=58,
    hints=["Build each row from the previous one, or use C(k, i+1) = C(k, i) * (k - i) / (i + 1)."],
    **lc(119, "Pascal's Triangle II", "pascals-triangle-ii"),
))


def _v_bsearch(s):
    r = Reader(s)
    n, _t = r.ints(2, -10**4, 10**4, "n and target")
    check(1 <= n <= 10**4, "1 <= n <= 10^4.")
    a = r.ints(n, -10**4, 10**4, "array values")
    r.end()
    check(all(a[i] < a[i + 1] for i in range(n - 1)), "The array must be strictly increasing.")


def _g_bsearch(r, n):
    a = sorted(r.sample(range(-10**4, 10**4 + 1), n))
    t = r.choice(a) if r.random() < 0.6 else r.randint(-10**4, 10**4)
    return f"{n} {t}\n{join(a)}\n"


def _bsearch(s):
    v = ints(s)
    t, a = v[1], v[2:]
    i = bisect_left(a, t)
    return str(i if i < len(a) and a[i] == t else -1)


add(Problem(
    slug="binary-search", title="Binary Search", difficulty="easy", topic="Binary Search",
    tags=["Array", "Binary Search"],
    statement="The array is sorted in strictly increasing order. Print the index (0-based) of `target`, or `-1` "
              "if it is not present. Your solution should run in O(log n) per search.",
    input_format="Line 1: n and target.\nLine 2: n strictly increasing integers.",
    output_format="A single integer.",
    constraints=["1 <= n <= 10^4", "-10^4 <= a[i], target <= 10^4"],
    examples=[
        Example("6 9\n-1 0 3 5 9 12\n", "4", "9 is at index 4."),
        Example("6 2\n-1 0 3 5 9 12\n", "-1", "2 is not in the array."),
    ],
    solve=_bsearch, brute=lambda s: str(ints(s)[2:].index(ints(s)[1]) if ints(s)[1] in ints(s)[2:] else -1),
    validate=_v_bsearch, gen=_g_bsearch, max_size=10**4, edge=["1 5\n5\n", "1 4\n5\n", "2 10000\n-10000 10000\n"],
    hints=["Keep a range [lo, hi] that may contain target and halve it by comparing with the middle element."],
    **lc(704, "Binary Search", "binary-search"),
))


add(Problem(
    slug="squares-of-a-sorted-array", title="Squares of a Sorted Array", difficulty="easy", topic="Two Pointers",
    tags=["Array", "Two Pointers"],
    statement="The array is sorted in non-decreasing order and may contain negative numbers. Print the squares of "
              "all numbers, sorted in non-decreasing order. Aim for O(n) using two pointers.",
    input_format=ARRAY_IN, output_format="n space-separated integers.",
    constraints=["1 <= n <= 10^4", "-10^4 <= a[i] <= 10^4", "The array is sorted."],
    examples=[
        Example("5\n-4 -1 0 3 10\n", "0 1 9 16 100", "Squares: 16 1 0 9 100, then sorted."),
        Example("5\n-7 -3 2 3 11\n", "4 9 9 49 121"),
    ],
    solve=lambda s: join(sorted(x * x for x in ints(s)[1:])),
    validate=_v_sorted_arr(1, 10**4, -10**4, 10**4), gen=lambda r, n: arr(sorted(rand_arr(r, n, -10**4, 10**4))),
    max_size=7000, edge=["1\n-10000\n", "3\n-3 -2 -1\n"],
    hints=["The largest square is at one of the two ends. Fill the answer from the back."],
    **lc(977, "Squares of a Sorted Array", "squares-of-a-sorted-array"),
))


def _leaders(s):
    a = ints(s)[1:]
    out, best = [], None
    for x in reversed(a):
        if best is None or x >= best:
            out.append(x)
            best = x
    return join(reversed(out))


add(Problem(
    slug="leaders-in-an-array", title="Leaders in an Array", difficulty="easy", topic="Arrays",
    tags=["Array", "Suffix Max"],
    statement="An element is a leader if it is greater than or equal to every element to its right. The last "
              "element is always a leader. Print all leaders in the order they appear in the array.",
    input_format=ARRAY_IN, output_format="The leaders, space-separated.",
    constraints=["1 <= n <= 10^4", "0 <= a[i] <= 10^6"],
    examples=[
        Example("6\n16 17 4 3 5 2\n", "17 5 2", "17 >= everything after it; so are 5 and 2."),
        Example("5\n10 4 2 4 1\n", "10 4 4 1", "Both 4s are leaders because equality is allowed."),
    ],
    solve=_leaders,
    brute=lambda s: (lambda a: join(a[i] for i in range(len(a)) if all(a[i] >= y for y in a[i + 1:])))(ints(s)[1:]),
    validate=v_array(1, 10**4, 0, 10**6), gen=g_array(0, 10**6), max_size=10**4,
    edge=["1\n0\n", "4\n5 5 5 5\n", "4\n1 2 3 4\n"],
    hints=["Scan from the right while tracking the maximum seen so far."],
    company="tcs", **gfg("Leaders in an array", "leaders-in-an-array"),
))


# ========================================================================================= MEDIUM

def _kadane(s):
    best, cur = None, 0
    for x in ints(s)[1:]:
        cur = max(x, cur + x)
        best = cur if best is None else max(best, cur)
    return str(best)


def _kadane_brute(s):
    a = ints(s)[1:]
    return str(max(sum(a[i:j]) for i in range(len(a)) for j in range(i + 1, len(a) + 1)))


add(Problem(
    slug="maximum-subarray", title="Maximum Subarray", difficulty="medium", topic="Dynamic Programming",
    tags=["Array", "Kadane"],
    statement="Find the contiguous subarray (at least one element) with the largest sum and print that sum.",
    input_format=ARRAY_IN, output_format="A single integer.",
    constraints=["1 <= n <= 10^4", "-10^4 <= a[i] <= 10^4"],
    examples=[
        Example("9\n-2 1 -3 4 -1 2 1 -5 4\n", "6", "The subarray 4 -1 2 1 has sum 6."),
        Example("1\n1\n", "1"),
        Example("3\n-3 -1 -2\n", "-1", "All values are negative: take the single largest one."),
    ],
    solve=_kadane, brute=_kadane_brute, validate=v_array(1, 10**4, -10**4, 10**4), gen=g_array(-10**4, 10**4),
    max_size=10**4, edge=["2\n-10000 -10000\n", "4\n5 -1 -1 5\n"],
    hints=["Kadane: the best subarray ending at i either extends the best one ending at i-1 or starts fresh at i."],
    company="amazon", **lc(53, "Maximum Subarray", "maximum-subarray"),
))


ALNUM = LOWER + DIGITS


def _v_one_word(alphabet, lo, hi, what="string"):
    def v(s):
        r = Reader(s)
        r.word(alphabet, lo, hi, what)
        r.end()
    return v


def _longest_unique(s):
    s = s.rstrip("\n")
    last, start, best = {}, 0, 0
    for i, c in enumerate(s):
        if last.get(c, -1) >= start:
            start = last[c] + 1
        last[c] = i
        best = max(best, i - start + 1)
    return str(best)


def _longest_unique_brute(s):
    s = s.rstrip("\n")
    return str(max(j - i for i in range(len(s)) for j in range(i + 1, len(s) + 1) if len(set(s[i:j])) == j - i))


add(Problem(
    slug="longest-substring-without-repeating-characters", title="Longest Substring Without Repeating Characters",
    difficulty="medium", topic="Sliding Window", tags=["String", "Sliding Window", "Hash Table"],
    statement="Print the length of the longest substring (contiguous) in which no character repeats.",
    input_format="A single line: the string (lowercase letters and digits).",
    output_format="A single integer.",
    constraints=["1 <= length <= 10^4"],
    examples=[
        Example("abcabcbb\n", "3", "\"abc\" is the longest; \"abca\" repeats 'a'."),
        Example("bbbbb\n", "1"),
        Example("pwwkew\n", "3", "\"wke\". Note \"pwke\" is a subsequence, not a substring."),
    ],
    solve=_longest_unique, brute=_longest_unique_brute, validate=_v_one_word(ALNUM, 1, 10**4),
    gen=lambda r, n: "".join(r.choice(ALNUM[:r.choice([2, 5, 26, 36])]) for _ in range(n)) + "\n",
    max_size=10**4, brute_size=30, edge=["a\n", "abcdefghijklmnopqrstuvwxyz0123456789\n", "abba\n"],
    hints=["Use a window [start, i]. When s[i] already appears inside the window, move start past its last "
           "position."],
    company="amazon", **lc(3, "Longest Substring Without Repeating Characters",
                           "longest-substring-without-repeating-characters"),
))


LIM32 = 2**31


def _prefix_ok(a):
    p = 1
    for x in a:
        p *= x
        if abs(p) >= LIM32:
            return False
    p = 1
    for x in reversed(a):
        p *= x
        if abs(p) >= LIM32:
            return False
    return True


def _v_product(s):
    r = Reader(s)
    n = r.int(2, 10**4, "n")
    a = r.ints(n, -30, 30, "array values")
    r.end()
    check(_prefix_ok(a), "Every prefix and suffix product must fit in a 32-bit signed integer.")


def _g_product(r, n):
    n = max(2, n)
    while True:
        a = [r.choice([1, -1, 1, -1, 1, 2, -2, 3, 0 if r.random() < 0.05 else 1]) for _ in range(n)]
        if r.random() < 0.15:
            a[r.randrange(n)] = 0
        if r.random() < 0.3:
            a[r.randrange(n)] = r.randint(-30, 30)
        if _prefix_ok(a):
            return arr(a)


def _product(s):
    a = ints(s)[1:]
    n = len(a)
    out = [1] * n
    p = 1
    for i in range(n):
        out[i] = p
        p *= a[i]
    p = 1
    for i in range(n - 1, -1, -1):
        out[i] *= p
        p *= a[i]
    return join(out)


def _product_brute(s):
    a = ints(s)[1:]
    res = []
    for i in range(len(a)):
        p = 1
        for j, x in enumerate(a):
            if j != i:
                p *= x
        res.append(p)
    return join(res)


add(Problem(
    slug="product-of-array-except-self", title="Product of Array Except Self", difficulty="medium",
    topic="Prefix Sum", tags=["Array", "Prefix Product"],
    statement="For every index i print the product of all elements EXCEPT `a[i]`. Do not use division (zeros make "
              "it fail) and aim for O(n) time.\n\nEvery prefix and suffix product fits in a 32-bit integer, so "
              "every answer fits in 64 bits.",
    input_format=ARRAY_IN, output_format="n space-separated integers.",
    constraints=["2 <= n <= 10^4", "-30 <= a[i] <= 30", "Prefix and suffix products fit in 32-bit signed integers."],
    examples=[
        Example("4\n1 2 3 4\n", "24 12 8 6", "For index 0: 2 * 3 * 4 = 24."),
        Example("5\n-1 1 0 -3 3\n", "0 0 9 0 0", "Only index 2 skips the zero: (-1)(1)(-3)(3) = 9."),
    ],
    solve=_product, brute=_product_brute, validate=_v_product, gen=_g_product, max_size=10**4,
    edge=["2\n0 0\n", "2\n-30 30\n", "3\n0 4 5\n"],
    hints=["answer[i] = (product of everything left of i) * (product of everything right of i).",
           "Fill left products in one pass and multiply by right products in a second pass."],
    company="microsoft", **lc(238, "Product of Array Except Self", "product-of-array-except-self"),
))


def _three_sum(s):
    a = sorted(ints(s)[1:])
    n = len(a)
    res = []
    for i in range(n - 2):
        if i and a[i] == a[i - 1]:
            continue
        lo, hi = i + 1, n - 1
        while lo < hi:
            t = a[i] + a[lo] + a[hi]
            if t < 0:
                lo += 1
            elif t > 0:
                hi -= 1
            else:
                res.append((a[i], a[lo], a[hi]))
                lo += 1
                while lo < hi and a[lo] == a[lo - 1]:
                    lo += 1
                hi -= 1
    return "\n".join([str(len(res))] + [join(t) for t in res])


def _three_sum_brute(s):
    a = ints(s)[1:]
    res = sorted({tuple(sorted(c)) for c in combinations(a, 3) if sum(c) == 0})
    return "\n".join([str(len(res))] + [join(t) for t in res])


add(Problem(
    slug="3sum", title="3Sum", difficulty="medium", topic="Two Pointers", tags=["Array", "Two Pointers", "Sorting"],
    statement="Find all UNIQUE triplets of values `a[i], a[j], a[k]` with distinct indices i, j, k whose sum is 0. "
              "Two triplets are the same if they contain the same three values.\n\nPrint the number of triplets, "
              "then each triplet on its own line with its values in non-decreasing order. Print the triplets in "
              "lexicographic (dictionary) order.",
    input_format=ARRAY_IN,
    output_format="Line 1: t, the number of triplets.\nNext t lines: three integers each.",
    constraints=["3 <= n <= 500", "-10^5 <= a[i] <= 10^5"],
    examples=[
        Example("6\n-1 0 1 2 -1 -4\n", "2\n-1 -1 2\n-1 0 1", "(-1)+(-1)+2 = 0 and (-1)+0+1 = 0."),
        Example("3\n0 1 1\n", "0", "No triplet sums to 0."),
        Example("3\n0 0 0\n", "1\n0 0 0"),
    ],
    solve=_three_sum, brute=_three_sum_brute, validate=v_array(3, 500, -10**5, 10**5),
    gen=lambda r, n: arr([r.randint(-k, k) for k in [r.choice([3, 10, 50, 10**5])] for _ in range(max(3, n))]),
    max_size=500, brute_size=40, edge=["4\n0 0 0 0\n", "3\n-100000 50000 50000\n", "5\n1 2 3 4 5\n"],
    hints=["Sort the array. Fix the first value, then find pairs for the rest with two pointers.",
           "Skip equal neighbours to avoid printing the same triplet twice."],
    company="amazon", **lc(15, "3Sum", "3sum"),
))


def _water(s):
    h = ints(s)[1:]
    i, j, best = 0, len(h) - 1, 0
    while i < j:
        best = max(best, (j - i) * min(h[i], h[j]))
        if h[i] < h[j]:
            i += 1
        else:
            j -= 1
    return str(best)


add(Problem(
    slug="container-with-most-water", title="Container With Most Water", difficulty="medium",
    topic="Two Pointers", tags=["Array", "Two Pointers", "Greedy"],
    statement="There are n vertical lines; line i is at x = i and has height `h[i]`. Two lines together with the "
              "x-axis form a container. Its capacity is (distance between the lines) x (height of the shorter "
              "line). Print the largest capacity.",
    input_format=ARRAY_IN, output_format="A single integer.",
    constraints=["2 <= n <= 10^4", "0 <= h[i] <= 10^4"],
    examples=[
        Example("9\n1 8 6 2 5 4 8 3 7\n", "49", "Lines at x = 1 (height 8) and x = 8 (height 7): 7 * 7 = 49."),
        Example("2\n1 1\n", "1"),
    ],
    solve=_water,
    brute=lambda s: (lambda h: str(max((j - i) * min(h[i], h[j]) for i, j in combinations(range(len(h)), 2))))(ints(s)[1:]),
    validate=v_array(2, 10**4, 0, 10**4), gen=lambda r, n: arr(rand_arr(r, max(2, n), 0, 10**4)), max_size=10**4,
    edge=["2\n0 0\n", "3\n10000 0 10000\n"],
    hints=["Start with the widest container. Moving the taller line inward can never help; move the shorter one."],
    **lc(11, "Container With Most Water", "container-with-most-water"),
))


def _v_subk(s):
    r = Reader(s)
    n = r.int(1, 10**4, "n")
    r.int(-10**7, 10**7, "k")
    r.ints(n, -1000, 1000, "array values")
    r.end()


def _g_subk(r, n):
    a = rand_arr(r, n, -1000, 1000) if r.random() < 0.5 else [r.randint(-3, 3) for _ in range(n)]
    i, j = sorted(r.sample(range(n + 1), 2)) if n >= 1 else (0, 1)
    k = sum(a[i:j]) if r.random() < 0.8 else r.randint(-50, 50)
    return f"{n}\n{k}\n{join(a)}\n"


def _subk(s):
    v = ints(s)
    k, a = v[1], v[2:]
    seen, p, cnt = Counter({0: 1}), 0, 0
    for x in a:
        p += x
        cnt += seen[p - k]
        seen[p] += 1
    return str(cnt)


def _subk_brute(s):
    v = ints(s)
    k, a = v[1], v[2:]
    return str(sum(1 for i in range(len(a)) for j in range(i + 1, len(a) + 1) if sum(a[i:j]) == k))


add(Problem(
    slug="subarray-sum-equals-k", title="Subarray Sum Equals K", difficulty="medium", topic="Prefix Sum",
    tags=["Array", "Hash Table", "Prefix Sum"],
    statement="Count the contiguous non-empty subarrays whose sum is exactly k. Values can be negative, so a "
              "sliding window does not work.",
    input_format="Line 1: n.\nLine 2: k.\nLine 3: n space-separated integers.",
    output_format="A single integer: the number of subarrays.",
    constraints=["1 <= n <= 10^4", "-1000 <= a[i] <= 1000", "-10^7 <= k <= 10^7"],
    examples=[
        Example("3\n2\n1 1 1\n", "2", "[1,1] starting at index 0 and at index 1."),
        Example("3\n3\n1 2 3\n", "2", "[1,2] and [3]."),
        Example("4\n0\n1 -1 1 -1\n", "4", "[1,-1] twice, [-1,1] once and the whole array."),
    ],
    solve=_subk, brute=_subk_brute, validate=_v_subk, gen=_g_subk, max_size=10**4, brute_size=25,
    edge=["1\n0\n0\n", "5\n0\n0 0 0 0 0\n", "1\n5\n4\n"],
    hints=["sum(i..j) = prefix[j+1] - prefix[i]. Count how many earlier prefixes equal prefix - k.",
           "Start the hash map with {0: 1} so subarrays starting at index 0 are counted."],
    company="google", **lc(560, "Subarray Sum Equals K", "subarray-sum-equals-k"),
))


def _v_words_list(nhi, wlo, whi):
    def v(s):
        r = Reader(s)
        n = r.int(1, nhi, "n")
        line = r.line("words")
        w = line.split(" ")
        check(len(w) == n, f"Expected {n} words separated by single spaces.")
        for x in w:
            check(wlo <= len(x) <= whi and all(c in LOWER for c in x), "Words are lowercase letters only.")
        r.end()
    return v


def _groups(s):
    w = s.split("\n")[1].split()
    g = defaultdict(list)
    for x in w:
        g["".join(sorted(x))].append(x)
    groups = sorted(sorted(v) for v in g.values())
    return "\n".join([str(len(groups))] + [join(v) for v in groups])


def _g_groups(r, n):
    bases = ["".join(r.choice("abcde") for _ in range(r.randint(1, 5))) for _ in range(max(1, n // 3))]
    words = []
    for _ in range(n):
        b = list(r.choice(bases))
        r.shuffle(b)
        words.append("".join(b))
    return f"{n}\n{join(words)}\n"


add(Problem(
    slug="group-anagrams", title="Group Anagrams", difficulty="medium", topic="Hashing",
    tags=["String", "Hash Table", "Sorting"],
    statement="Group the words so that words which are anagrams of each other (same letters, same counts) are in "
              "the same group. Repeated words stay as separate entries.\n\nTo make the answer unique: sort the "
              "words inside each group, then sort the groups by comparing them as lists of words. Print the number "
              "of groups, then one group per line.",
    input_format="Line 1: n.\nLine 2: n lowercase words separated by spaces.",
    output_format="Line 1: g, the number of groups.\nNext g lines: the words of one group, space-separated.",
    constraints=["1 <= n <= 2000", "1 <= length of each word <= 10"],
    examples=[
        Example("6\neat tea tan ate nat bat\n", "3\nate eat tea\nbat\nnat tan",
                "Groups: {eat, tea, ate}, {tan, nat}, {bat}; sorted as described."),
        Example("1\na\n", "1\na"),
    ],
    solve=_groups, validate=_v_words_list(2000, 1, 10), gen=_g_groups, max_size=2000,
    edge=["3\nab ba ab\n", "2\nabc def\n"],
    hints=["Two words are anagrams exactly when their sorted letters are equal. Use that as a hash map key."],
    company="amazon", **lc(49, "Group Anagrams", "group-anagrams"),
))


def _v_intervals(s):
    r = Reader(s)
    n = r.int(1, 2000, "n")
    for _ in range(n):
        a, b = r.ints(2, 0, 10**4, "interval")
        check(a <= b, "Each interval needs start <= end.")
    r.end()


def _g_intervals(r, n):
    span = r.choice([20, 200, 10**4])
    out = []
    for _ in range(n):
        a = r.randint(0, span)
        out.append(f"{a} {min(10**4, a + r.randint(0, max(1, span // 10)))}")
    return f"{n}\n" + "\n".join(out) + "\n"


def _merge_iv(s):
    v = ints(s)[1:]
    iv = sorted(zip(v[::2], v[1::2]))
    out = [list(iv[0])]
    for a, b in iv[1:]:
        if a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return "\n".join(f"{a} {b}" for a, b in out)


def _merge_iv_brute(s):
    v = ints(s)[1:]
    pts = set()
    for a, b in zip(v[::2], v[1::2]):
        pts.update(x / 2 for x in range(2 * a, 2 * b + 1))  # half-steps join touching intervals
    xs = sorted(pts)
    out, start = [], xs[0]
    for p, q in zip(xs, xs[1:] + [None]):
        if q is None or q - p > 0.5:
            out.append(f"{int(start)} {int(p)}")
            start = q
    return "\n".join(out)


add(Problem(
    slug="merge-intervals", title="Merge Intervals", difficulty="medium", topic="Sorting",
    tags=["Array", "Sorting", "Intervals"],
    statement="Merge all overlapping intervals and print the result sorted by start. Intervals that only touch "
              "(one ends where the next starts, like [1,4] and [4,5]) also merge.",
    input_format="Line 1: n.\nNext n lines: start and end of one interval.",
    output_format="One merged interval per line: start and end.",
    constraints=["1 <= n <= 2000", "0 <= start <= end <= 10^4"],
    examples=[
        Example("4\n1 3\n2 6\n8 10\n15 18\n", "1 6\n8 10\n15 18", "[1,3] and [2,6] overlap."),
        Example("2\n1 4\n4 5\n", "1 5", "Touching intervals merge."),
    ],
    solve=_merge_iv, brute=_merge_iv_brute, validate=_v_intervals, gen=_g_intervals, max_size=2000, brute_size=6,
    edge=["1\n0 0\n", "3\n5 5\n5 5\n1 2\n", "2\n1 10\n2 3\n"],
    hints=["Sort by start. Each interval either extends the last merged interval or starts a new one."],
    company="google", **lc(56, "Merge Intervals", "merge-intervals"),
))


def _v_rot(s):
    r = Reader(s)
    n, _t = r.ints(2, -10**4, 10**4, "n and target")
    check(1 <= n <= 5000, "1 <= n <= 5000.")
    a = r.ints(n, -10**4, 10**4, "array values")
    r.end()
    k = next((i for i in range(1, n) if a[i] < a[i - 1]), 0)
    b = a[k:] + a[:k]
    check(all(b[i] < b[i + 1] for i in range(n - 1)), "The array must be a rotated strictly increasing array.")


def _g_rot(r, n):
    n = min(n, 5000)
    a = sorted(r.sample(range(-10**4, 10**4 + 1), n))
    k = r.randrange(n)
    a = a[k:] + a[:k]
    t = r.choice(a) if r.random() < 0.6 else r.randint(-10**4, 10**4)
    return f"{n} {t}\n{join(a)}\n"


def _rot(s):
    v = ints(s)
    t, a = v[1], v[2:]
    lo, hi = 0, len(a) - 1
    while lo <= hi:
        m = (lo + hi) // 2
        if a[m] == t:
            return str(m)
        if a[lo] <= a[m]:
            if a[lo] <= t < a[m]:
                hi = m - 1
            else:
                lo = m + 1
        else:
            if a[m] < t <= a[hi]:
                lo = m + 1
            else:
                hi = m - 1
    return "-1"


add(Problem(
    slug="search-in-rotated-sorted-array", title="Search in Rotated Sorted Array", difficulty="medium",
    topic="Binary Search", tags=["Array", "Binary Search"],
    statement="A strictly increasing array was rotated at an unknown point (for example `0 1 2 4 5 6 7` can "
              "become `4 5 6 7 0 1 2`). Print the index of `target`, or `-1` if it is absent. Aim for O(log n).",
    input_format="Line 1: n and target.\nLine 2: the rotated array.",
    output_format="A single integer.",
    constraints=["1 <= n <= 5000", "-10^4 <= a[i], target <= 10^4", "All values are distinct."],
    examples=[
        Example("7 0\n4 5 6 7 0 1 2\n", "4"),
        Example("7 3\n4 5 6 7 0 1 2\n", "-1"),
        Example("1 0\n1\n", "-1"),
    ],
    solve=_rot, brute=lambda s: str(ints(s)[2:].index(ints(s)[1]) if ints(s)[1] in ints(s)[2:] else -1),
    validate=_v_rot, gen=_g_rot, max_size=5000, edge=["2 1\n3 1\n", "2 3\n3 1\n", "3 5\n5 1 3\n"],
    hints=["After picking the middle, at least one half [lo..mid] or [mid..hi] is sorted.",
           "Check whether target lies inside the sorted half; if not, search the other half."],
    company="microsoft", **lc(33, "Search in Rotated Sorted Array", "search-in-rotated-sorted-array"),
))


def _v_coins(s):
    r = Reader(s)
    n, amount = r.ints(2, 0, 10**4, "n and amount")
    check(1 <= n <= 12, "1 <= n <= 12.")
    r.ints(n, 1, 10**4, "coins")
    r.end()


def _g_coins(r, n):
    k = r.randint(1, 12)
    coins = r.sample(range(1, r.choice([12, 50, 10**4]) + 1), k) if r.random() < 0.8 else [r.choice([2, 3, 5]) * r.randint(1, 4) for _ in range(k)]
    return f"{len(coins)} {min(10**4, n * r.randint(1, 3))}\n{join(coins)}\n"


def _coins(s):
    v = ints(s)
    amount, coins = v[1], v[2:]
    inf = amount + 1
    dp = [0] + [inf] * amount
    for x in range(1, amount + 1):
        for c in coins:
            if c <= x and dp[x - c] + 1 < dp[x]:
                dp[x] = dp[x - c] + 1
    return str(dp[amount] if dp[amount] <= amount else -1)


def _coins_brute(s):
    v = ints(s)
    amount, coins = v[1], v[2:]
    dist = {0: 0}
    q = deque([0])
    while q:
        x = q.popleft()
        for c in coins:
            y = x + c
            if y <= amount and y not in dist:
                dist[y] = dist[x] + 1
                q.append(y)
    return str(dist.get(amount, -1))


add(Problem(
    slug="coin-change", title="Coin Change", difficulty="medium", topic="Dynamic Programming",
    tags=["Dynamic Programming", "BFS"],
    statement="You have unlimited coins of each given denomination. Print the fewest coins that add up to "
              "`amount` exactly, or `-1` if it is impossible. The amount 0 needs 0 coins.",
    input_format="Line 1: n (number of denominations) and amount.\nLine 2: n coin values.",
    output_format="A single integer.",
    constraints=["1 <= n <= 12", "1 <= coin <= 10^4", "0 <= amount <= 10^4"],
    examples=[
        Example("3 11\n1 2 5\n", "3", "11 = 5 + 5 + 1."),
        Example("1 3\n2\n", "-1", "Only even amounts can be made from 2s."),
        Example("1 0\n1\n", "0"),
    ],
    solve=_coins, brute=_coins_brute, validate=_v_coins, gen=_g_coins, max_size=3000, brute_size=300,
    edge=["2 6\n4 3\n", "3 10000\n7 9 11\n", "1 10000\n10000\n"],
    hints=["Greedy (largest coin first) fails, e.g. coins 1 3 4 and amount 6.",
           "dp[x] = 1 + min(dp[x - c]) over all coins c <= x."],
    company="amazon", **lc(322, "Coin Change", "coin-change"),
))


def _lis(s):
    tails = []
    for x in ints(s)[1:]:
        i = bisect_left(tails, x)
        if i == len(tails):
            tails.append(x)
        else:
            tails[i] = x
    return str(len(tails))


def _lis_brute(s):
    a = ints(s)[1:]
    dp = [1] * len(a)
    for i in range(len(a)):
        for j in range(i):
            if a[j] < a[i]:
                dp[i] = max(dp[i], dp[j] + 1)
    return str(max(dp))


add(Problem(
    slug="longest-increasing-subsequence", title="Longest Increasing Subsequence", difficulty="medium",
    topic="Dynamic Programming", tags=["Dynamic Programming", "Binary Search"],
    statement="A subsequence keeps some elements in their original order (they need not be adjacent). Print the "
              "length of the longest STRICTLY increasing subsequence.",
    input_format=ARRAY_IN, output_format="A single integer.",
    constraints=["1 <= n <= 2500", "-10^4 <= a[i] <= 10^4"],
    examples=[
        Example("8\n10 9 2 5 3 7 101 18\n", "4", "One answer is 2 3 7 101."),
        Example("6\n0 1 0 3 2 3\n", "4", "0 1 2 3."),
        Example("7\n7 7 7 7 7 7 7\n", "1", "Equal values are not strictly increasing."),
    ],
    solve=_lis, brute=_lis_brute, validate=v_array(1, 2500, -10**4, 10**4), gen=g_array(-10**4, 10**4),
    max_size=2500, brute_size=60, edge=["1\n5\n", "5\n1 2 3 4 5\n", "5\n5 4 3 2 1\n"],
    hints=["O(n^2): dp[i] = 1 + max(dp[j]) over j < i with a[j] < a[i].",
           "O(n log n): keep the smallest possible tail for each length and binary-search into it."],
    company="google", **lc(300, "Longest Increasing Subsequence", "longest-increasing-subsequence"),
))


def _rob(s):
    take, skip = 0, 0
    for x in ints(s)[1:]:
        take, skip = skip + x, max(take, skip)
    return str(max(take, skip))


def _rob_brute(s):
    a = ints(s)[1:]
    n = len(a)
    best = 0
    for mask in range(1 << n):
        if mask & (mask << 1):
            continue
        best = max(best, sum(a[i] for i in range(n) if mask >> i & 1))
    return str(best)


add(Problem(
    slug="house-robber", title="House Robber", difficulty="medium", topic="Dynamic Programming",
    tags=["Dynamic Programming"],
    statement="Houses stand in a row and house i holds `a[i]` money. You cannot take money from two ADJACENT "
              "houses. Print the maximum total you can collect.",
    input_format=ARRAY_IN, output_format="A single integer.",
    constraints=["1 <= n <= 10^4", "0 <= a[i] <= 10^4"],
    examples=[
        Example("4\n1 2 3 1\n", "4", "Houses 0 and 2: 1 + 3."),
        Example("5\n2 7 9 3 1\n", "12", "Houses 0, 2 and 4: 2 + 9 + 1."),
    ],
    solve=_rob, brute=_rob_brute, validate=v_array(1, 10**4, 0, 10**4), gen=g_array(0, 10**4), max_size=10**4,
    brute_size=14, brute_chars=40, edge=["1\n0\n", "2\n5 9\n", "3\n10 1 10\n"],
    hints=["For each house decide: take it (plus best up to i-2) or skip it (best up to i-1)."],
    **lc(198, "House Robber", "house-robber"),
))


def _grid_in(rows):
    return f"{len(rows)} {len(rows[0])}\n" + "\n".join(rows) + "\n"


def _v_grid(alphabet, hi):
    def v(s):
        r = Reader(s)
        n, m = r.ints(2, 1, hi, "rows and columns")
        for _ in range(n):
            r.word(alphabet, m, m, "grid row")
        r.end()
    return v


def _g_grid01(r, n):
    rows, cols = r.randint(1, n), r.randint(1, n)
    p = r.choice([0.2, 0.45, 0.6, 0.9])
    return _grid_in(["".join("1" if r.random() < p else "0" for _ in range(cols)) for _ in range(rows)])


def _islands(s):
    lines = s.split("\n")
    n, m = map(int, lines[0].split())
    g = [list(x) for x in lines[1:n + 1]]
    cnt = 0
    for i in range(n):
        for j in range(m):
            if g[i][j] == "1":
                cnt += 1
                g[i][j] = "0"
                st = [(i, j)]
                while st:
                    x, y = st.pop()
                    for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                        if 0 <= nx < n and 0 <= ny < m and g[nx][ny] == "1":
                            g[nx][ny] = "0"
                            st.append((nx, ny))
    return str(cnt)


def _islands_brute(s):
    lines = s.split("\n")
    n, m = map(int, lines[0].split())
    g = lines[1:n + 1]
    parent = {(i, j): (i, j) for i in range(n) for j in range(m) if g[i][j] == "1"}

    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x
    for (i, j) in list(parent):
        for nb in ((i + 1, j), (i, j + 1)):
            if nb in parent:
                parent[find(nb)] = find((i, j))
    return str(len({find(x) for x in parent}))


add(Problem(
    slug="number-of-islands", title="Number of Islands", difficulty="medium", topic="Graphs",
    tags=["Graph", "DFS", "BFS", "Matrix"],
    statement="The grid has `1` for land and `0` for water. An island is a group of land cells connected "
              "horizontally or vertically (not diagonally). Print the number of islands.",
    input_format="Line 1: r and c.\nNext r lines: a string of c characters, each 0 or 1.",
    output_format="A single integer.",
    constraints=["1 <= r, c <= 100"],
    examples=[
        Example("4 5\n11110\n11010\n11000\n00000\n", "1"),
        Example("4 5\n11000\n11000\n00100\n00011\n", "3"),
        Example("2 2\n10\n01\n", "2", "Diagonal cells are not connected."),
    ],
    solve=_islands, brute=_islands_brute, validate=_v_grid("01", 100), gen=_g_grid01, max_size=100,
    brute_size=12, edge=["1 1\n0\n", "1 1\n1\n", "3 3\n111\n101\n111\n"],
    hints=["Scan every cell. When you find unvisited land, count an island and flood-fill (DFS/BFS) all of it."],
    company="amazon", **lc(200, "Number of Islands", "number-of-islands"),
))


def _rot_oranges(s):
    lines = s.split("\n")
    n, m = map(int, lines[0].split())
    g = [list(x) for x in lines[1:n + 1]]
    q = deque((i, j, 0) for i in range(n) for j in range(m) if g[i][j] == "2")
    fresh = sum(row.count("1") for row in g)
    t = 0
    while q:
        x, y, d = q.popleft()
        t = max(t, d)
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < n and 0 <= ny < m and g[nx][ny] == "1":
                g[nx][ny] = "2"
                fresh -= 1
                q.append((nx, ny, d + 1))
    return str(t if fresh == 0 else -1)


def _rot_brute(s):
    lines = s.split("\n")
    n, m = map(int, lines[0].split())
    g = [list(x) for x in lines[1:n + 1]]
    t = 0
    while True:
        new = [(i, j) for i in range(n) for j in range(m) if g[i][j] == "1" and any(
            0 <= a < n and 0 <= b < m and g[a][b] == "2" for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)))]
        if not new:
            break
        for i, j in new:
            g[i][j] = "2"
        t += 1
    return str(-1 if any("1" in row for row in g) else t)


add(Problem(
    slug="rotting-oranges", title="Rotting Oranges", difficulty="medium", topic="Graphs", tags=["BFS", "Matrix"],
    statement="Each cell is `0` (empty), `1` (fresh orange) or `2` (rotten orange). Every minute, each fresh "
              "orange next to a rotten one (up, down, left, right) becomes rotten. Print the minimum minutes until "
              "no fresh orange is left, or `-1` if some orange can never rot.",
    input_format="Line 1: r and c.\nNext r lines: a string of c characters (0, 1 or 2).",
    output_format="A single integer.",
    constraints=["1 <= r, c <= 100"],
    examples=[
        Example("3 3\n211\n110\n011\n", "4"),
        Example("3 3\n211\n011\n101\n", "-1", "The orange in the bottom-left corner is never reached."),
        Example("1 2\n02\n", "0", "There are no fresh oranges at the start."),
    ],
    solve=_rot_oranges, brute=_rot_brute, validate=_v_grid("012", 100),
    gen=lambda r, n: _grid_in(["".join(r.choice("0111112" if r.random() < 0.7 else "012") for _ in range(c))
                               for c in [r.randint(1, n)] for _ in range(r.randint(1, n))]),
    max_size=100, brute_size=10, edge=["1 1\n1\n", "1 1\n2\n", "1 1\n0\n", "1 3\n120\n"],
    hints=["Multi-source BFS: start with ALL rotten oranges in the queue at minute 0."],
    company="amazon", **lc(994, "Rotting Oranges", "rotting-oranges"),
))


def _v_kth(s):
    r = Reader(s)
    n, k = r.ints(2, 1, 10**4, "n and k")
    check(k <= n, "k must be at most n.")
    r.ints(n, -10**4, 10**4, "array values")
    r.end()


add(Problem(
    slug="kth-largest-element-in-an-array", title="Kth Largest Element in an Array", difficulty="medium",
    topic="Heaps", tags=["Heap", "Quickselect", "Sorting"],
    statement="Print the k-th largest element in sorted order (not the k-th DISTINCT element). Try to beat "
              "O(n log n) with a size-k min-heap or quickselect.",
    input_format="Line 1: n and k.\nLine 2: n space-separated integers.",
    output_format="A single integer.",
    constraints=["1 <= k <= n <= 10^4", "-10^4 <= a[i] <= 10^4"],
    examples=[
        Example("6 2\n3 2 1 5 6 4\n", "5", "Sorted descending: 6 5 4 3 2 1."),
        Example("9 4\n3 2 3 1 2 4 5 5 6\n", "4", "Sorted descending: 6 5 5 4 ... duplicates count."),
    ],
    solve=lambda s: str(heapq.nlargest(ints(s)[1], ints(s)[2:])[-1]),
    brute=lambda s: str(sorted(ints(s)[2:], reverse=True)[ints(s)[1] - 1]),
    validate=_v_kth, gen=lambda r, n: (lambda a: f"{n} {r.randint(1, n)}\n{join(a)}\n")(rand_arr(r, n, -10**4, 10**4)),
    max_size=10**4, edge=["1 1\n-10000\n", "3 3\n2 2 2\n"],
    hints=["Keep a min-heap of the k largest values seen; its top is the answer."],
    company="microsoft", **lc(215, "Kth Largest Element in an Array", "kth-largest-element-in-an-array"),
))


def _daily(s):
    t = ints(s)[1:]
    res = [0] * len(t)
    st = []
    for i, x in enumerate(t):
        while st and t[st[-1]] < x:
            j = st.pop()
            res[j] = i - j
        st.append(i)
    return join(res)


def _daily_brute(s):
    t = ints(s)[1:]
    return join(next((j - i for j in range(i + 1, len(t)) if t[j] > t[i]), 0) for i in range(len(t)))


add(Problem(
    slug="daily-temperatures", title="Daily Temperatures", difficulty="medium", topic="Stack",
    tags=["Array", "Monotonic Stack"],
    statement="For each day, print how many days you must wait until a STRICTLY warmer day. If no warmer day "
              "comes later, print 0 for that day.",
    input_format=ARRAY_IN, output_format="n space-separated integers.",
    constraints=["1 <= n <= 10^4", "30 <= t[i] <= 100"],
    examples=[
        Example("8\n73 74 75 71 69 72 76 73\n", "1 1 4 2 1 1 0 0",
                "Day 2 (75) waits until day 6 (76): 4 days."),
        Example("4\n30 40 50 60\n", "1 1 1 0"),
        Example("3\n30 60 90\n", "1 1 0"),
    ],
    solve=_daily, brute=_daily_brute, validate=v_array(1, 10**4, 30, 100), gen=g_array(30, 100), max_size=10**4,
    edge=["1\n50\n", "3\n50 50 50\n", "4\n100 90 80 70\n"],
    hints=["Keep a stack of days still waiting for a warmer day, with temperatures decreasing from bottom to top."],
    **lc(739, "Daily Temperatures", "daily-temperatures"),
))


def _v_rev_words(s):
    r = Reader(s)
    t = r.word(LOWER + UPPER + DIGITS + " ", 1, 10**4, "line")
    r.end()
    check(t.strip() != "", "The line must contain at least one word.")


def _g_rev_words(r, n):
    words = ["".join(r.choice(LOWER + UPPER + DIGITS) for _ in range(r.randint(1, 8))) for _ in range(max(1, n // 5))]
    gaps = [" " * (1 if r.random() < 0.7 else r.randint(2, 4)) for _ in range(len(words) - 1)]
    s = words[0] + "".join(g + w for g, w in zip(gaps, words[1:]))
    if r.random() < 0.3:
        s = " " * r.randint(1, 3) + s
    if r.random() < 0.3:
        s += " " * r.randint(1, 3)
    if len(s) > 10**4:
        s = s[:10**4]
    return s + "\n"


add(Problem(
    slug="reverse-words-in-a-string", title="Reverse Words in a String", difficulty="medium", topic="Strings",
    tags=["String", "Two Pointers"],
    statement="A line contains words (letters and digits) separated by spaces. There may be leading spaces, "
              "trailing spaces and several spaces between two words. Print the words in reverse order, separated by "
              "exactly ONE space, with no leading or trailing spaces.",
    input_format="A single line.", output_format="A single line: the words in reverse order.",
    constraints=["1 <= length <= 10^4", "There is at least one word."],
    examples=[
        Example("the sky is blue\n", "blue is sky the"),
        Example("  hello world  \n", "world hello", "Leading and trailing spaces are removed."),
        Example("a good   example\n", "example good a", "Several spaces between words become one."),
    ],
    solve=lambda s: " ".join(reversed(s.split())), validate=_v_rev_words, gen=_g_rev_words, max_size=10**4,
    edge=["word\n", "   x\n", "A1 b2  C3\n"],
    hints=["Split on whitespace (ignoring empty pieces), reverse the list, join with single spaces.",
           "Careful: in many languages split(\" \") keeps empty strings for repeated spaces."],
    company="tcs", **lc(151, "Reverse Words in a String", "reverse-words-in-a-string"),
))


def _v_matrix(hi_dim, lo, hi):
    def v(s):
        r = Reader(s)
        n, m = r.ints(2, 1, hi_dim, "rows and columns")
        for _ in range(n):
            r.ints(m, lo, hi, "matrix row")
        r.end()
    return v


def _g_matrix(lo, hi):
    def g(r, n):
        a, b = r.randint(1, n), r.randint(1, n)
        return f"{a} {b}\n" + "".join(join(r.randint(lo, hi) for _ in range(b)) + "\n" for _ in range(a))
    return g


def _spiral(s):
    v = ints(s)
    n, m = v[0], v[1]
    g = [v[2 + i * m: 2 + (i + 1) * m] for i in range(n)]
    out = []
    top, bot, left, right = 0, n - 1, 0, m - 1
    while top <= bot and left <= right:
        out += g[top][left:right + 1]
        out += [g[i][right] for i in range(top + 1, bot + 1)]
        if top < bot:
            out += g[bot][left:right][::-1]
        if left < right:
            out += [g[i][left] for i in range(bot - 1, top, -1)]
        top, bot, left, right = top + 1, bot - 1, left + 1, right - 1
    return join(out)


def _spiral_brute(s):
    v = ints(s)
    n, m = v[0], v[1]
    g = [v[2 + i * m: 2 + (i + 1) * m] for i in range(n)]
    seen = [[False] * m for _ in range(n)]
    dirs = [(0, 1), (1, 0), (0, -1), (-1, 0)]
    x = y = d = 0
    out = []
    for _ in range(n * m):
        out.append(g[x][y])
        seen[x][y] = True
        nx, ny = x + dirs[d][0], y + dirs[d][1]
        if not (0 <= nx < n and 0 <= ny < m and not seen[nx][ny]):
            d = (d + 1) % 4
            nx, ny = x + dirs[d][0], y + dirs[d][1]
        x, y = nx, ny
    return join(out)


add(Problem(
    slug="spiral-matrix", title="Spiral Matrix", difficulty="medium", topic="Matrices", tags=["Matrix", "Simulation"],
    statement="Print all elements of the matrix in spiral order: go right along the top row, down the right "
              "column, left along the bottom row, up the left column, then repeat on the inner part.",
    input_format="Line 1: r and c.\nNext r lines: c integers each.",
    output_format="r * c space-separated integers.",
    constraints=["1 <= r, c <= 60", "-100 <= value <= 100"],
    examples=[
        Example("3 3\n1 2 3\n4 5 6\n7 8 9\n", "1 2 3 6 9 8 7 4 5"),
        Example("3 4\n1 2 3 4\n5 6 7 8\n9 10 11 12\n", "1 2 3 4 8 12 11 10 9 5 6 7"),
    ],
    solve=_spiral, brute=_spiral_brute, validate=_v_matrix(60, -100, 100), gen=_g_matrix(-100, 100), max_size=60,
    edge=["1 1\n5\n", "1 4\n1 2 3 4\n", "4 1\n1\n2\n3\n4\n", "2 2\n1 2\n3 4\n"],
    hints=["Keep four boundaries (top, bottom, left, right) and shrink them after each side.",
           "Single rows and single columns are where most solutions print values twice."],
    company="microsoft", **lc(54, "Spiral Matrix", "spiral-matrix"),
))


def _v_graph(nhi, mhi, weighted=False, directed=True, allow_self=True):
    def v(s):
        r = Reader(s)
        n, m = r.ints(2, 0, max(nhi, mhi), "n and m")
        check(1 <= n <= nhi and 0 <= m <= mhi, f"1 <= n <= {nhi} and 0 <= m <= {mhi}.")
        for _ in range(m):
            e = r.ints(3 if weighted else 2, 0, 10**9, "edge")
            check(1 <= e[0] <= n and 1 <= e[1] <= n, "Vertices are numbered 1..n.")
            check(allow_self or e[0] != e[1], "No self loops.")
        r.end()
    return v


def _g_prereq(r, n):
    m = r.randint(0, min(5000, n * 2))
    order = list(range(1, n + 1))
    r.shuffle(order)
    rank = {v: i for i, v in enumerate(order)}
    edges = []
    cyc = r.random() < 0.45
    for _ in range(m):
        a, b = r.randint(1, n), r.randint(1, n)
        if not cyc and rank[a] < rank[b]:
            a, b = b, a
        if a != b or cyc:
            edges.append(f"{a} {b}")
    return f"{n} {len(edges)}\n" + "".join(e + "\n" for e in edges)


def _can_finish(s):
    v = ints(s)
    n, m = v[0], v[1]
    adj = [[] for _ in range(n + 1)]
    indeg = [0] * (n + 1)
    for i in range(m):
        a, b = v[2 + 2 * i], v[3 + 2 * i]
        adj[b].append(a)
        indeg[a] += 1
    q = deque(i for i in range(1, n + 1) if indeg[i] == 0)
    done = 0
    while q:
        x = q.popleft()
        done += 1
        for y in adj[x]:
            indeg[y] -= 1
            if indeg[y] == 0:
                q.append(y)
    return bool_text(done == n)


def _can_finish_brute(s):
    v = ints(s)
    n, m = v[0], v[1]
    edges = [(v[2 + 2 * i], v[3 + 2 * i]) for i in range(m)]
    left = set(range(1, n + 1))
    while True:
        free = [x for x in left if not any(a == x and b in left for a, b in edges)]
        if not free:
            break
        left -= set(free)
    return bool_text(not left)


add(Problem(
    slug="course-schedule", title="Course Schedule", difficulty="medium", topic="Graphs",
    tags=["Graph", "Topological Sort", "Cycle Detection"],
    statement="There are n courses numbered 1..n. A pair `a b` means you must finish course b before course a. "
              "Print `true` if it is possible to finish all courses, otherwise `false` (it is impossible exactly "
              "when the prerequisites contain a cycle, including a course that requires itself).",
    input_format="Line 1: n and m.\nNext m lines: a and b.",
    output_format="true or false.",
    constraints=["1 <= n <= 2000", "0 <= m <= 5000"],
    examples=[
        Example("2 1\n2 1\n", "true", "Take course 1, then course 2."),
        Example("2 2\n2 1\n1 2\n", "false", "Each course needs the other first."),
        Example("3 0\n", "true", "No prerequisites."),
    ],
    solve=_can_finish, brute=_can_finish_brute, validate=_v_graph(2000, 5000), gen=_g_prereq, max_size=2000,
    brute_size=8, edge=["1 1\n1 1\n", "1 0\n", "4 3\n2 1\n3 2\n4 3\n"],
    hints=["Kahn's algorithm: repeatedly take courses with no unfinished prerequisites. If some remain, there is "
           "a cycle."],
    company="google", **lc(207, "Course Schedule", "course-schedule"),
))


def _consec(s):
    a = set(ints(s)[1:])
    best = 0
    for x in a:
        if x - 1 not in a:
            y = x
            while y + 1 in a:
                y += 1
            best = max(best, y - x + 1)
    return str(best)


def _consec_brute(s):
    a = sorted(set(ints(s)[1:]))
    best = cur = 1
    for i in range(1, len(a)):
        cur = cur + 1 if a[i] == a[i - 1] + 1 else 1
        best = max(best, cur)
    return str(best)


add(Problem(
    slug="longest-consecutive-sequence", title="Longest Consecutive Sequence", difficulty="medium",
    topic="Hashing", tags=["Array", "Hash Table", "Union Find"],
    statement="Print the length of the longest run of consecutive integers (x, x+1, x+2, ...) whose values all "
              "appear in the array. The values can be in any order. Aim for O(n).",
    input_format=ARRAY_IN, output_format="A single integer.",
    constraints=["1 <= n <= 10^4", "-10^9 <= a[i] <= 10^9"],
    examples=[
        Example("6\n100 4 200 1 3 2\n", "4", "1 2 3 4."),
        Example("10\n0 3 7 2 5 8 4 6 0 1\n", "9", "0 through 8; the repeated 0 counts once."),
    ],
    solve=_consec, brute=_consec_brute, validate=v_array(1, 10**4, -10**9, 10**9),
    gen=lambda r, n: arr([r.randint(c - n, c + n) for c in [r.randint(-10**9 + n, 10**9 - n)] for _ in range(n)]),
    max_size=10**4, edge=["1\n-1000000000\n", "3\n5 5 5\n", "2\n1000000000 999999999\n"],
    hints=["Put all values in a set. Only start counting from x when x - 1 is NOT in the set."],
    company="google", **lc(128, "Longest Consecutive Sequence", "longest-consecutive-sequence"),
))


# =========================================================================================== HARD

def _trap(s):
    h = ints(s)[1:]
    i, j, lm, rm, w = 0, len(h) - 1, 0, 0, 0
    while i < j:
        if h[i] < h[j]:
            lm = max(lm, h[i])
            w += lm - h[i]
            i += 1
        else:
            rm = max(rm, h[j])
            w += rm - h[j]
            j -= 1
    return str(w)


def _trap_brute(s):
    h = ints(s)[1:]
    return str(sum(max(0, min(max(h[:i + 1]), max(h[i:])) - h[i]) for i in range(len(h))))


add(Problem(
    slug="trapping-rain-water", title="Trapping Rain Water", difficulty="hard", topic="Two Pointers",
    tags=["Array", "Two Pointers", "Monotonic Stack"],
    statement="`h[i]` is the height of a bar of width 1. After heavy rain, water collects between bars. Print the "
              "total units of water trapped.",
    input_format=ARRAY_IN, output_format="A single integer.",
    constraints=["1 <= n <= 10^4", "0 <= h[i] <= 10^5"],
    examples=[
        Example("12\n0 1 0 2 1 0 1 3 2 1 2 1\n", "6"),
        Example("6\n4 2 0 3 2 5\n", "9", "Water above each bar: 0 2 4 1 2 0."),
    ],
    solve=_trap, brute=_trap_brute, validate=v_array(1, 10**4, 0, 10**5), gen=g_array(0, 10**5), max_size=10**4,
    edge=["1\n7\n", "2\n5 5\n", "3\n5 0 5\n", "5\n1 2 3 4 5\n"],
    hints=["Water above bar i = min(highest bar on the left, highest bar on the right) - h[i].",
           "Two pointers: the side with the smaller maximum decides the water level."],
    company="amazon", **lc(42, "Trapping Rain Water", "trapping-rain-water"),
))


def _hist(s):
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


def _hist_brute(s):
    h = ints(s)[1:]
    best = 0
    for i in range(len(h)):
        m = h[i]
        for j in range(i, len(h)):
            m = min(m, h[j])
            best = max(best, m * (j - i + 1))
    return str(best)


add(Problem(
    slug="largest-rectangle-in-histogram", title="Largest Rectangle in Histogram", difficulty="hard",
    topic="Stack", tags=["Array", "Monotonic Stack"],
    statement="A histogram has n bars of width 1 and heights `h[i]`. Print the area of the largest rectangle that "
              "fits completely inside the histogram.",
    input_format=ARRAY_IN, output_format="A single integer.",
    constraints=["1 <= n <= 10^4", "0 <= h[i] <= 10^4"],
    examples=[
        Example("6\n2 1 5 6 2 3\n", "10", "Bars 5 and 6 give height 5 over width 2."),
        Example("2\n2 4\n", "4"),
    ],
    solve=_hist, brute=_hist_brute, validate=v_array(1, 10**4, 0, 10**4), gen=g_array(0, 10**4), max_size=10**4,
    brute_size=30, edge=["1\n0\n", "1\n10000\n", "5\n3 3 3 3 3\n", "4\n1 2 3 4\n"],
    hints=["For each bar, find how far it can extend left and right while bars stay at least as tall.",
           "A monotonic increasing stack finds both boundaries in O(n)."],
    company="google", **lc(84, "Largest Rectangle in Histogram", "largest-rectangle-in-histogram"),
))


def _edit(s):
    a, b = s.split("\n")[:2]
    prev = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        cur = [i] + [0] * len(b)
        for j in range(1, len(b) + 1):
            cur[j] = prev[j - 1] if a[i - 1] == b[j - 1] else 1 + min(prev[j - 1], prev[j], cur[j - 1])
        prev = cur
    return str(prev[-1])


def _edit_brute(s):
    a, b = s.split("\n")[:2]

    @lru_cache(None)
    def f(i, j):
        if i == len(a) or j == len(b):
            return len(a) - i + len(b) - j
        if a[i] == b[j]:
            return f(i + 1, j + 1)
        return 1 + min(f(i + 1, j), f(i, j + 1), f(i + 1, j + 1))
    return str(f(0, 0))


def _g_edit(r, n):
    k = r.choice([2, 4, 26])
    a = "".join(r.choice(LOWER[:k]) for _ in range(r.randint(1, n)))
    b = list(a)
    for _ in range(r.randint(0, max(1, len(a) // 3))):
        op = r.random()
        i = r.randrange(len(b) + 1)
        if op < 0.33 and len(b) > 1 and i < len(b):
            del b[i]
        elif op < 0.66:
            b.insert(i, r.choice(LOWER[:k]))
        elif i < len(b):
            b[i] = r.choice(LOWER[:k])
    return a + "\n" + ("".join(b) or "a") + "\n"


add(Problem(
    slug="edit-distance", title="Edit Distance", difficulty="hard", topic="Dynamic Programming",
    tags=["String", "Dynamic Programming"],
    statement="In one operation you may insert a character, delete a character, or replace a character. Print the "
              "minimum number of operations to turn word1 into word2.",
    input_format="Line 1: word1.\nLine 2: word2.\nBoth are lowercase letters.",
    output_format="A single integer.",
    constraints=["1 <= length of each word <= 500"],
    examples=[
        Example("horse\nros\n", "3", "horse -> rorse (replace h) -> rose (delete r) -> ros (delete e)."),
        Example("intention\nexecution\n", "5"),
    ],
    solve=_edit, brute=_edit_brute, validate=_v_two_words(1, 500), gen=_g_edit, max_size=500, brute_size=10,
    edge=["a\na\n", "a\nb\n", "abc\nabcdef\n", "zzzz\na\n"],
    hints=["dp[i][j] = answer for the first i letters of word1 and first j letters of word2.",
           "Equal last letters: dp[i-1][j-1]. Otherwise 1 + min(insert, delete, replace)."],
    company="google", **lc(72, "Edit Distance", "edit-distance"),
))


def _v_window_max(s):
    r = Reader(s)
    n, k = r.ints(2, 1, 10**4, "n and k")
    check(k <= n, "k must be at most n.")
    r.ints(n, -10**4, 10**4, "array values")
    r.end()


def _window_max(s):
    v = ints(s)
    k, a = v[1], v[2:]
    dq, out = deque(), []
    for i, x in enumerate(a):
        while dq and a[dq[-1]] <= x:
            dq.pop()
        dq.append(i)
        if dq[0] <= i - k:
            dq.popleft()
        if i >= k - 1:
            out.append(a[dq[0]])
    return join(out)


add(Problem(
    slug="sliding-window-maximum", title="Sliding Window Maximum", difficulty="hard", topic="Sliding Window",
    tags=["Array", "Monotonic Queue", "Sliding Window"],
    statement="A window of size k slides from the left end of the array to the right end, one position at a time. "
              "Print the maximum of each window (n - k + 1 values).",
    input_format="Line 1: n and k.\nLine 2: n space-separated integers.",
    output_format="n - k + 1 space-separated integers.",
    constraints=["1 <= k <= n <= 10^4", "-10^4 <= a[i] <= 10^4"],
    examples=[
        Example("8 3\n1 3 -1 -3 5 3 6 7\n", "3 3 5 5 6 7", "Windows: [1 3 -1], [3 -1 -3], [-1 -3 5], ..."),
        Example("1 1\n1\n", "1"),
    ],
    solve=_window_max,
    brute=lambda s: (lambda v: join(max(v[2:][i:i + v[1]]) for i in range(v[0] - v[1] + 1)))(ints(s)),
    validate=_v_window_max,
    gen=lambda r, n: f"{n} {r.choice([1, n, r.randint(1, n)])}\n{join(rand_arr(r, n, -10**4, 10**4))}\n",
    max_size=10**4, brute_size=30, edge=["3 3\n-1 -2 -3\n", "4 1\n4 3 2 1\n"],
    hints=["Keep a deque of indices whose values are decreasing; the front is the window maximum.",
           "Drop the front when it leaves the window, and drop smaller values from the back before pushing."],
    company="amazon", **lc(239, "Sliding Window Maximum", "sliding-window-maximum"),
))


LETTERS = LOWER + UPPER


def _min_window(s):
    a, b = s.split("\n")[:2]
    need = Counter(b)
    missing = len(b)
    best = None
    left = 0
    for right, c in enumerate(a):
        if need[c] > 0:
            missing -= 1
        need[c] -= 1
        if missing == 0:
            while need[a[left]] < 0:
                need[a[left]] += 1
                left += 1
            if best is None or right - left + 1 < best[1] - best[0]:
                best = (left, right + 1)
            need[a[left]] += 1
            missing += 1
            left += 1
    return a[best[0]:best[1]] if best else "-1"


def _min_window_brute(s):
    a, b = s.split("\n")[:2]
    need = Counter(b)
    for length in range(len(b), len(a) + 1):
        for i in range(len(a) - length + 1):
            if not need - Counter(a[i:i + length]):
                return a[i:i + length]
    return "-1"


def _g_min_window(r, n):
    k = r.choice([2, 3, 6, 52])
    alpha = LETTERS[:k] if k < 52 else LETTERS
    a = "".join(r.choice(alpha) for _ in range(n))
    m = r.randint(1, max(1, min(n, 6) if r.random() < 0.7 else n))
    b = "".join(r.choice(a) for _ in range(m)) if r.random() < 0.8 else "".join(r.choice(alpha) for _ in range(m))
    return a + "\n" + b + "\n"


add(Problem(
    slug="minimum-window-substring", title="Minimum Window Substring", difficulty="hard", topic="Sliding Window",
    tags=["String", "Sliding Window", "Hash Table"],
    statement="Print the shortest substring of s that contains every character of t, counting duplicates (if t has "
              "two 'a', the window needs at least two 'a'). If several shortest windows exist, print the one that "
              "starts EARLIEST. If no window exists, print `-1`. Letters are case-sensitive.",
    input_format="Line 1: s.\nLine 2: t.\nBoth contain only English letters.",
    output_format="The window, or -1.",
    constraints=["1 <= |s|, |t| <= 10^4"],
    examples=[
        Example("ADOBECODEBANC\nABC\n", "BANC", "BANC contains A, B and C and no shorter window does."),
        Example("a\na\n", "a"),
        Example("a\naa\n", "-1", "t needs two 'a' but s has only one."),
    ],
    solve=_min_window, brute=_min_window_brute, validate=_v_two_words(1, 10**4, LETTERS), gen=_g_min_window,
    max_size=10**4, brute_size=12, edge=["ab\nb\n", "abcabc\ncba\n", "aA\nA\n", "abc\nd\n"],
    hints=["Expand the right end until the window has everything, then shrink the left end as far as possible.",
           "Track how many characters of t are still missing instead of comparing whole maps each step."],
    company="google", **lc(76, "Minimum Window Substring", "minimum-window-substring"),
))


def _v_median(s):
    r = Reader(s)
    m, n = r.ints(2, 0, 1000, "m and n")
    check(m + n >= 1, "m + n must be at least 1.")
    a = r.ints(m, -10**6, 10**6, "first array")
    b = r.ints(n, -10**6, 10**6, "second array")
    r.end()
    check(a == sorted(a) and b == sorted(b), "Both arrays must be sorted.")


def _fmt_half(twice: int) -> str:
    sign = "-" if twice < 0 else ""
    q, rem = divmod(abs(twice), 2)
    return f"{sign}{q}.{5 if rem else 0}"


def _median_kth(a, b, k):
    # k-th smallest (0-based) of two sorted arrays in O(log)
    i, j = 0, 0
    while True:
        if i == len(a):
            return b[j + k]
        if j == len(b):
            return a[i + k]
        if k == 0:
            return min(a[i], b[j])
        h = (k + 1) // 2
        ai = min(len(a), i + h) - 1
        bj = min(len(b), j + h) - 1
        if a[ai] <= b[bj]:
            k -= ai - i + 1
            i = ai + 1
        else:
            k -= bj - j + 1
            j = bj + 1


def _median(s):
    lines = s.split("\n")
    a, b = ints(lines[1]), ints(lines[2])
    t = len(a) + len(b)
    if t % 2:
        return _fmt_half(2 * _median_kth(a, b, t // 2))
    return _fmt_half(_median_kth(a, b, t // 2 - 1) + _median_kth(a, b, t // 2))


def _median_brute(s):
    c = sorted(ints(s)[2:])
    t = len(c)
    return _fmt_half(2 * c[t // 2] if t % 2 else c[t // 2 - 1] + c[t // 2])


def _g_median(r, n):
    m = r.randint(0, min(n, 1000))
    k = min(1000, max(0 if m else 1, n - m))
    lo, hi = r.choice([(-10**6, 10**6), (-3, 3)])
    a = sorted(r.randint(lo, hi) for _ in range(m))
    b = sorted(r.randint(lo, hi) for _ in range(k))
    return f"{m} {k}\n{join(a)}\n{join(b)}\n"


add(Problem(
    slug="median-of-two-sorted-arrays", title="Median of Two Sorted Arrays", difficulty="hard",
    topic="Binary Search", tags=["Array", "Binary Search", "Divide and Conquer"],
    statement="Two arrays are sorted in non-decreasing order. Print the median of all m + n values together. For "
              "an even count the median is the average of the two middle values.\n\nPrint it with exactly ONE digit "
              "after the decimal point (the median is always a whole number or ends in .5), e.g. `2.0`, `2.5`, "
              "`-0.5`. Aim for O(log(m + n)).",
    input_format="Line 1: m and n.\nLine 2: m sorted integers (empty line if m = 0).\nLine 3: n sorted integers "
                 "(empty line if n = 0).",
    output_format="The median with one digit after the decimal point.",
    constraints=["0 <= m, n <= 1000 and m + n >= 1", "-10^6 <= values <= 10^6"],
    examples=[
        Example("2 1\n1 3\n2\n", "2.0", "Merged: 1 2 3. Median is 2."),
        Example("2 2\n1 2\n3 4\n", "2.5", "Merged: 1 2 3 4. Median is (2 + 3) / 2."),
        Example("0 2\n\n-1 0\n", "-0.5"),
    ],
    solve=_median, brute=_median_brute, validate=_v_median, gen=_g_median, max_size=2000,
    edge=["1 0\n5\n\n", "0 1\n\n-1000000\n", "1 1\n1000000 \n1000000\n".replace(" \n", "\n")],
    hints=["Merging is O(m + n) and passes; the O(log) solution binary-searches a partition of the smaller array.",
           "Print with one decimal: in C/C++ use printf(\"%.1f\"), in Java String.format(\"%.1f\", x)."],
    company="google", **lc(4, "Median of Two Sorted Arrays", "median-of-two-sorted-arrays"),
))


def _lvp(s):
    s = s.rstrip("\n")
    st, best = [-1], 0
    for i, c in enumerate(s):
        if c == "(":
            st.append(i)
        else:
            st.pop()
            if not st:
                st.append(i)
            else:
                best = max(best, i - st[-1])
    return str(best)


def _lvp_brute(s):
    s = s.rstrip("\n")
    best = 0
    for i in range(len(s)):
        bal = 0
        for j in range(i, len(s)):
            bal += 1 if s[j] == "(" else -1
            if bal < 0:
                break
            if bal == 0:
                best = max(best, j - i + 1)
    return str(best)


add(Problem(
    slug="longest-valid-parentheses", title="Longest Valid Parentheses", difficulty="hard", topic="Stack",
    tags=["String", "Stack", "Dynamic Programming"],
    statement="The string contains only `(` and `)`. Print the length of the longest contiguous substring that is "
              "a correctly matched parentheses sequence. Print 0 if there is none.",
    input_format="A single line: the string.", output_format="A single integer.",
    constraints=["1 <= length <= 10^4"],
    examples=[
        Example("(()\n", "2", "\"()\"."),
        Example(")()())\n", "4", "\"()()\"."),
        Example("))((\n", "0"),
    ],
    solve=_lvp, brute=_lvp_brute, validate=_v_one_word("()", 1, 10**4),
    gen=lambda r, n: "".join("(" if r.random() < r.choice([0.5, 0.55, 0.45]) else ")" for _ in range(n)) + "\n",
    max_size=10**4, brute_size=40, edge=["(\n", ")\n", "()\n", "()(())\n", "(()())(\n"],
    hints=["Keep a stack of indices, with the index of the last unmatched ')' at the bottom.",
           "After a match, the current valid length is i - (index on top of the stack)."],
    company="amazon", **lc(32, "Longest Valid Parentheses", "longest-valid-parentheses"),
))


def _v_delay(s):
    r = Reader(s)
    n, m, k = r.ints(3, 0, 3000, "n, m and k")
    check(1 <= n <= 500 and 1 <= k <= n, "1 <= n <= 500 and 1 <= k <= n.")
    pairs = set()
    for _ in range(m):
        u, v, w = r.ints(3, 0, 500, "edge")
        check(1 <= u <= n and 1 <= v <= n and u != v, "Edges join two different nodes in 1..n.")
        check(w <= 100, "Edge weights are between 0 and 100.")
        check((u, v) not in pairs, "No repeated directed edges.")
        pairs.add((u, v))
    r.end()


def _g_delay(r, n):
    n = max(1, min(n, 500))
    m = r.randint(0, min(3000, n * (n - 1), n * r.choice([1, 2, 5])))
    pairs = set()
    while len(pairs) < m:
        u, v = r.randint(1, n), r.randint(1, n)
        if u != v:
            pairs.add((u, v))
    edges = [f"{u} {v} {r.randint(0, 100)}" for u, v in sorted(pairs, key=lambda _: r.random())]
    return f"{n} {m} {r.randint(1, n)}\n" + "".join(e + "\n" for e in edges)


def _delay(s):
    v = ints(s)
    n, m, k = v[:3]
    adj = [[] for _ in range(n + 1)]
    for i in range(m):
        a, b, w = v[3 + 3 * i: 6 + 3 * i]
        adj[a].append((b, w))
    dist = [None] * (n + 1)
    pq = [(0, k)]
    while pq:
        d, x = heapq.heappop(pq)
        if dist[x] is not None:
            continue
        dist[x] = d
        for y, w in adj[x]:
            if dist[y] is None:
                heapq.heappush(pq, (d + w, y))
    return str(-1 if any(d is None for d in dist[1:]) else max(dist[1:]))


def _delay_brute(s):
    v = ints(s)
    n, m, k = v[:3]
    inf = float("inf")
    dist = [inf] * (n + 1)
    dist[k] = 0
    for _ in range(n):
        for i in range(m):
            a, b, w = v[3 + 3 * i: 6 + 3 * i]
            dist[b] = min(dist[b], dist[a] + w)
    worst = max(dist[1:])
    return str(-1 if worst == inf else worst)


add(Problem(
    slug="network-delay-time", title="Network Delay Time", difficulty="hard", topic="Graphs",
    tags=["Graph", "Dijkstra", "Shortest Path"],
    statement="A network has n nodes (1..n) and directed edges `u v w`: a signal sent from u reaches v after w "
              "time units. A signal starts at node k at time 0. Print the time when ALL nodes have received it, or "
              "`-1` if some node can never receive it.",
    input_format="Line 1: n, m and k.\nNext m lines: u v w.",
    output_format="A single integer.",
    constraints=["1 <= n <= 500", "0 <= m <= 3000", "0 <= w <= 100", "No self loops or repeated directed edges."],
    examples=[
        Example("4 3 2\n2 1 1\n2 3 1\n3 4 1\n", "2", "Node 4 is reached last: 2 -> 3 -> 4."),
        Example("2 1 1\n1 2 1\n", "1"),
        Example("2 1 2\n1 2 1\n", "-1", "Edges are one-way; node 1 is never reached."),
    ],
    solve=_delay, brute=_delay_brute, validate=_v_delay, gen=_g_delay, max_size=500, brute_size=8,
    edge=["1 0 1\n", "3 3 1\n1 2 5\n1 3 1\n3 2 1\n"],
    hints=["This is single-source shortest paths with non-negative weights: Dijkstra with a min-heap.",
           "The answer is the largest shortest distance."],
    company="google", **lc(743, "Network Delay Time", "network-delay-time"),
))


def _inversions(s):
    a = ints(s)[1:]

    def sort(lo, hi):
        if hi - lo <= 1:
            return 0
        mid = (lo + hi) // 2
        c = sort(lo, mid) + sort(mid, hi)
        left, right = a[lo:mid], a[mid:hi]
        i = j = 0
        k = lo
        while i < len(left) and j < len(right):
            if left[i] <= right[j]:
                a[k] = left[i]
                i += 1
            else:
                a[k] = right[j]
                j += 1
                c += len(left) - i
            k += 1
        a[k:hi] = left[i:] + right[j:]
        return c
    return str(sort(0, len(a)))


add(Problem(
    slug="count-inversions", title="Count Inversions", difficulty="hard", topic="Sorting",
    tags=["Array", "Merge Sort", "Divide and Conquer"],
    statement="An inversion is a pair of positions `i < j` with `a[i] > a[j]` (equal values are not an inversion). "
              "Print the number of inversions. The count can exceed 32 bits. Aim for O(n log n).",
    input_format=ARRAY_IN, output_format="A single integer.",
    constraints=["1 <= n <= 10^4", "1 <= a[i] <= 10^9"],
    examples=[
        Example("5\n2 4 1 3 5\n", "3", "(2,1), (4,1) and (4,3)."),
        Example("5\n2 3 4 5 6\n", "0", "Already sorted."),
        Example("3\n10 10 10\n", "0", "Equal values do not count."),
    ],
    solve=_inversions,
    brute=lambda s: (lambda a: str(sum(1 for i, j in combinations(range(len(a)), 2) if a[i] > a[j])))(ints(s)[1:]),
    validate=v_array(1, 10**4, 1, 10**9), gen=g_array(1, 10**9), max_size=10**4, brute_size=40,
    edge=["1\n1\n", "4\n4 3 2 1\n"],
    hints=["During merge sort, when an element of the right half is placed before remaining left-half elements, "
           "each of those left elements forms an inversion with it."],
    company="amazon", **gfg("Count Inversions", "inversion-count-in-array-using-merge-sort"),
))


def _v_regex(s):
    r = Reader(s)
    r.word(LOWER, 1, 20, "s")
    p = r.word(LOWER + ".*", 1, 20, "p")
    r.end()
    check(p[0] != "*" and "**" not in p, "Every '*' must follow a letter or '.'.")


def _regex(s):
    a, p = s.split("\n")[:2]
    n, m = len(a), len(p)
    dp = [[False] * (m + 1) for _ in range(n + 1)]
    dp[n][m] = True
    for i in range(n, -1, -1):
        for j in range(m - 1, -1, -1):
            first = i < n and p[j] in (a[i], ".")
            if j + 1 < m and p[j + 1] == "*":
                dp[i][j] = dp[i][j + 2] or (first and dp[i + 1][j])
            else:
                dp[i][j] = first and dp[i + 1][j + 1]
    return bool_text(dp[0][0])


def _regex_brute(s):
    a, p = s.split("\n")[:2]

    def match(i, j):
        if j == len(p):
            return i == len(a)
        first = i < len(a) and p[j] in (a[i], ".")
        if j + 1 < len(p) and p[j + 1] == "*":
            return match(i, j + 2) or (first and match(i + 1, j))
        return first and match(i + 1, j + 1)
    return bool_text(match(0, 0))


def _g_regex(r, n):
    k = r.choice([2, 3])
    s = "".join(r.choice(LOWER[:k]) for _ in range(r.randint(1, min(20, n + 2))))
    p = []
    i = 0
    while i < len(s) and len(p) < 18:
        c = r.random()
        if c < 0.25:
            ch = s[i]
            p += [ch if r.random() < 0.7 else ".", "*"]
            while i < len(s) and s[i] == ch and r.random() < 0.8:
                i += 1
        elif c < 0.4:
            p.append(".")
            i += 1
        elif c < 0.5:
            p += [r.choice(LOWER[:k]), "*"]
        else:
            p.append(s[i])
            i += 1
    if r.random() < 0.35 and p:
        j = r.randrange(len(p))
        if p[j] != "*":
            p[j] = r.choice(LOWER[:k] + ".")
    pat = "".join(p)[:20]
    if not pat or pat[0] == "*":
        pat = "a" + pat.lstrip("*")
    pat = pat.replace("**", "*")[:20]
    return f"{s}\n{pat}\n"


add(Problem(
    slug="regular-expression-matching", title="Regular Expression Matching", difficulty="hard",
    topic="Dynamic Programming", tags=["String", "Dynamic Programming", "Recursion"],
    statement="Pattern p may contain lowercase letters, `.` and `*`:\n- `.` matches any single character.\n- `*` "
              "matches zero or more copies of the character just before it.\n\nThe pattern must match the WHOLE "
              "string s, not just part of it. Print `true` or `false`.",
    input_format="Line 1: s (lowercase letters).\nLine 2: p.",
    output_format="true or false.",
    constraints=["1 <= |s|, |p| <= 20", "Every '*' follows a letter or '.'."],
    examples=[
        Example("aa\na\n", "false", "'a' matches only one character, not the whole string."),
        Example("aa\na*\n", "true", "'a*' means zero or more 'a'."),
        Example("ab\n.*\n", "true", "'.*' matches any string."),
        Example("aab\nc*a*b\n", "true", "'c*' matches zero c, 'a*' matches 'aa'."),
    ],
    solve=_regex, brute=_regex_brute, validate=_v_regex, gen=_g_regex, max_size=20, brute_size=12,
    edge=["a\n.\n", "a\nab*\n", "mississippi\nmis*is*p*.\n", "aaa\na*a\n"],
    hints=["Let dp[i][j] mean s[i:] matches p[j:].",
           "If p[j+1] is '*', either skip 'p[j]*' entirely or, when p[j] matches s[i], consume s[i] and stay at j."],
    company="google", **lc(10, "Regular Expression Matching", "regular-expression-matching"),
))
