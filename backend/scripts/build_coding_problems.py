# ===== Yeh file kya karti hai =====
# Company-style coding problems ka source. Har problem ke saath ek reference solution hai;
# expected outputs khud calculate hote hain (haath se type nahi kiye), phir
# app/seed/coding_problems.json generate hoti hai jise seed padhta hai.
#
# Chalane ke liye (repo root se):
#   .\.venv\Scripts\python.exe backend\scripts\build_coding_problems.py
# Phir: cd backend; ..\.venv\Scripts\python.exe -m app.seed.seed
#
# Problems are ORIGINAL practice problems written to match the problem TYPES reported for each
# company's online assessment (topics from public candidate reports and prep sites). They are
# never presented as real past questions.

"""Build app/seed/coding_problems.json from reference solutions (expected outputs are computed)."""

import heapq
import json
import random
from bisect import bisect_left
from collections import Counter, deque
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "app" / "seed" / "coding_problems.json"
R = random.Random(20261129)  # fixed seed: same tests every build


def ints(s):
    return list(map(int, s.split()))


def arr_input(a):
    return f"{len(a)}\n{' '.join(map(str, a))}\n"


PROBLEMS = []

# Har problem me kam se kam itne HIDDEN tests hone chahiye (+ 2 samples). Naya problem add karo to uska
# @gen(...) random-input generator bhi likho, warna build fail ho jayega.
MIN_HIDDEN_TESTS = 100


def problem(slug, title, company, topic, difficulty, statement, input_format, output_format, constraints,
            samples, hidden, time_limit=2.0):
    def deco(solve):
        tests = [(i, solve(i), False) for i in samples] + [(i, solve(i), True) for i in hidden]
        PROBLEMS.append({
            "slug": slug, "title": title, "statement": statement, "input_format": input_format,
            "output_format": output_format, "constraints": constraints, "difficulty": difficulty,
            "topic": topic, "company": company, "time_limit": time_limit, "tests": tests, "_solve": solve,
        })
        return solve
    return deco


# slug -> (rng, size) -> input text. Extra hidden tests ke liye (main() me lagte hain).
GENERATORS = {}
# Jin problems ka poora input-space hi 100 se chhota hai: wahan har possible input test hota hai.
EXHAUSTIVE = {}


def gen(slug):
    def deco(fn):
        GENERATORS[slug] = fn
        return fn
    return deco


# =====================================================================================
# Starter problems (pehle app/seed/data.py me the)
# =====================================================================================

@problem(
    "reverse-words", "Reverse the Words", "tcs", "Strings", "easy",
    "Given a line of text, print its words in reverse order separated by single spaces.",
    "A single line containing words separated by one or more spaces.",
    "The words in reverse order, separated by a single space.",
    "1 <= length of line <= 10^5",
    ["hello world\n", "PrepForge helps you practise\n"],
    ["one\n", "  a   b  c \n", "x y z w v\n"],
)
def _(s):
    return " ".join(reversed(s.split()))


@problem(
    "second-largest-distinct", "Second Largest Distinct Number", "infosys", "Arrays", "easy",
    "Given n integers, print the second largest DISTINCT value. If it does not exist, print -1.",
    "First line: n. Second line: n space-separated integers.",
    "A single integer.",
    "1 <= n <= 10^5, -10^9 <= a[i] <= 10^9",
    ["5\n3 1 4 1 5\n", "3\n7 7 7\n"],
    ["1\n42\n", "4\n-5 -2 -9 -2\n", "6\n10 20 20 30 30 5\n"],
)
def _(s):
    d = sorted(set(ints(s)[1:]))
    return str(d[-2] if len(d) >= 2 else -1)


@problem(
    "count-vowels", "Count the Vowels", "accenture", "Strings", "easy",
    "Count how many vowels (a, e, i, o, u - upper or lower case) appear in the given line.",
    "A single line of text.",
    "A single integer.",
    "1 <= length <= 10^5",
    ["Hello World\n", "PrepForge AI\n"],
    ["rhythm\n", "AEIOU aeiou\n", "Programming is fun\n"],
)
def _(s):
    return str(sum(ch in "aeiouAEIOU" for ch in s))


@problem(
    "balanced-brackets", "Balanced Brackets", None, "Stacks", "medium",
    "Given a string of brackets ()[]{}, print YES if it is balanced, otherwise NO.",
    "A single line containing only bracket characters.",
    "YES or NO.",
    "1 <= length <= 10^5",
    ["([]{})\n", "([)]\n"],
    ["((((\n", "{[()()]}\n", "}\n"],
)
def _(s):
    pair, st = {")": "(", "]": "[", "}": "{"}, []
    for ch in s.strip():
        if ch in pair:
            if not st or st.pop() != pair[ch]:
                return "NO"
        else:
            st.append(ch)
    return "NO" if st else "YES"


@problem(
    "count-primes", "Count Primes up to N", None, "Math", "medium",
    "Print how many prime numbers are less than or equal to N.",
    "A single integer N.",
    "A single integer.",
    "1 <= N <= 10^6",
    ["10\n", "1\n"],
    ["2\n", "100\n", "1000000\n"],
)
def _(s):
    n = int(s)
    if n < 2:
        return "0"
    sieve = bytearray([1]) * (n + 1)
    sieve[0] = sieve[1] = 0
    for i in range(2, int(n ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i::i] = bytearray(len(range(i * i, n + 1, i)))
    return str(sum(sieve))


# =====================================================================================
# TCS (NQT): arrays, strings, number logic, bit manipulation
# =====================================================================================

@problem(
    "move-zeros-to-end", "Shift the Empty Crates", "tcs", "Arrays", "easy",
    "A warehouse row has n crates. A crate with weight 0 is empty. Move all empty crates to the end of the "
    "row while keeping the order of the non-empty crates unchanged, then print the row.",
    "First line: n. Second line: n space-separated integers (crate weights).",
    "The rearranged weights, space-separated.",
    "1 <= n <= 10^5, 0 <= weight <= 10^9",
    ["6\n0 4 0 3 12 0\n", "3\n5 6 7\n"],
    ["1\n0\n", "5\n0 0 0 0 1\n", arr_input([R.choice([0, 0, R.randint(1, 10**9)]) for _ in range(5000)])],
)
def _(s):
    a = ints(s)[1:]
    nz = [x for x in a if x != 0]
    return " ".join(map(str, nz + [0] * (len(a) - len(nz))))


@problem(
    "toggle-bits-after-msb", "Flip the Bits", "tcs", "Bit Manipulation", "easy",
    "Given a positive integer N, flip every bit of N starting from its most significant set bit down to bit 0 "
    "(0 becomes 1 and 1 becomes 0) and print the resulting decimal number.\n\n"
    "Example: 10 is 1010 in binary; flipping gives 0101 = 5.",
    "A single integer N.",
    "A single integer.",
    "1 <= N <= 10^18",
    ["10\n", "5\n"],
    ["1\n", "8\n", "1023\n", "1000000000000000000\n"],
)
def _(s):
    n = int(s)
    return str(n ^ ((1 << n.bit_length()) - 1))


@problem(
    "distinct-in-every-window", "Distinct Visitors per Window", "tcs", "Hashing", "medium",
    "A website logs the visitor id of each of n consecutive requests. For every window of k consecutive "
    "requests, print how many distinct visitor ids appear in that window.",
    "First line: n and k. Second line: n integers (visitor ids).",
    "n - k + 1 integers, space-separated.",
    "1 <= k <= n <= 10^5, 1 <= id <= 10^9",
    ["7 4\n1 2 1 3 4 2 3\n", "5 2\n7 7 7 7 7\n"],
    ["1 1\n9\n", "4 4\n1 2 3 4\n",
     "10000 50\n" + " ".join(str(R.randint(1, 60)) for _ in range(10000)) + "\n"],
)
def _(s):
    v = ints(s)
    n, k, a = v[0], v[1], v[2:]
    c = Counter(a[:k])
    out = [len(c)]
    for i in range(k, n):
        c[a[i]] += 1
        c[a[i - k]] -= 1
        if c[a[i - k]] == 0:
            del c[a[i - k]]
        out.append(len(c))
    return " ".join(map(str, out))


@problem(
    "parking-fee-calculator", "Parking Fee Calculator", "tcs", "Simulation", "easy",
    "A parking lot charges Rs 20 for the first hour (or part of it) and Rs 10 for every additional hour or part "
    "of an hour. The fee is capped at Rs 150 per vehicle. Given entry and exit times (24-hour HH:MM, same day), "
    "print the fee for each vehicle and then the total collected.",
    "First line: v (vehicles). Next v lines: entry time and exit time, e.g. 09:15 11:20.",
    "v lines with each vehicle's fee, then one line with the total.",
    "1 <= v <= 1000, exit time is strictly after entry time",
    ["3\n09:15 11:20\n10:00 10:30\n06:00 23:59\n", "1\n12:00 13:00\n"],
    ["1\n00:00 00:01\n", "2\n08:00 10:00\n08:00 10:01\n",
     "".join([f"{200}\n"] + [
         (lambda a, b: f"{a // 60:02d}:{a % 60:02d} {b // 60:02d}:{b % 60:02d}\n")(
             x := R.randint(0, 1400), R.randint(x + 1, 1439))
         for _ in range(200)])],
)
def _(s):
    lines = s.split("\n")
    v = int(lines[0])
    fees = []
    for line in lines[1:v + 1]:
        a, b = line.split()
        t = lambda x: int(x[:2]) * 60 + int(x[3:])
        mins = t(b) - t(a)
        hours = -(-mins // 60)
        fees.append(min(150, 20 + 10 * (hours - 1)))
    return "\n".join(map(str, fees + [sum(fees)]))


# =====================================================================================
# Infosys (SP / DSE): DP, greedy, graphs
# =====================================================================================

@problem(
    "max-non-adjacent-sum", "Festival Stalls", "infosys", "Dynamic Programming", "medium",
    "Stalls are lined up along a street and stall i earns a[i] rupees. Two neighbouring stalls cannot both be "
    "open. Choose stalls to open to maximise total earnings (you may open none). Print the maximum.",
    "First line: n. Second line: n integers a[i].",
    "A single integer.",
    "1 <= n <= 10^5, -10^4 <= a[i] <= 10^4",
    ["5\n3 2 7 10 1\n", "4\n-1 -2 -3 -4\n"],
    ["1\n5\n", "6\n5 5 10 100 10 5\n", arr_input([R.randint(-10**4, 10**4) for _ in range(6000)])],
)
def _(s):
    a = ints(s)[1:]
    take, skip = 0, 0
    for x in a:
        take, skip = skip + x, max(take, skip)
    return str(max(take, skip, 0))


@problem(
    "minimum-coins", "Fewest Coins", "infosys", "Dynamic Programming", "medium",
    "You have unlimited coins of n denominations. Print the fewest coins needed to make exactly amount A, "
    "or -1 if it cannot be made.",
    "First line: n and A. Second line: n distinct denominations.",
    "A single integer.",
    "1 <= n <= 50, 0 <= A <= 10^4, 1 <= denomination <= 10^4",
    ["3 11\n1 2 5\n", "1 3\n2\n"],
    ["1 0\n7\n", "3 6249\n186 419 83\n", "4 9999\n7 13 29 101\n", "2 10000\n9999 10000\n"],
)
def _(s):
    v = ints(s)
    n, amount, coins = v[0], v[1], v[2:]
    inf = float("inf")
    dp = [0] + [inf] * amount
    for x in range(1, amount + 1):
        for c in coins:
            if c <= x and dp[x - c] + 1 < dp[x]:
                dp[x] = dp[x - c] + 1
    return str(dp[amount] if dp[amount] != inf else -1)


def _grid(rows, cols, p):
    return "\n".join("".join("1" if R.random() < p else "0" for _ in range(cols)) for _ in range(rows))


@problem(
    "count-islands", "Count the Islands", "infosys", "Graphs", "medium",
    "A map is a grid of '1' (land) and '0' (water). Land cells that touch up, down, left or right form one "
    "island. Print the number of islands.",
    "First line: r and c. Next r lines: strings of length c made of 0 and 1.",
    "A single integer.",
    "1 <= r, c <= 300",
    ["4 5\n11000\n11000\n00100\n00011\n", "3 3\n111\n010\n111\n"],
    ["1 1\n0\n", "2 2\n10\n01\n", "200 200\n" + _grid(200, 200, 0.45) + "\n"],
)
def _(s):
    lines = s.split()
    r, c = int(lines[0]), int(lines[1])
    g = [list(row) for row in lines[2:2 + r]]
    count = 0
    for i in range(r):
        for j in range(c):
            if g[i][j] == "1":
                count += 1
                g[i][j] = "0"
                q = deque([(i, j)])
                while q:
                    x, y = q.popleft()
                    for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                        if 0 <= nx < r and 0 <= ny < c and g[nx][ny] == "1":
                            g[nx][ny] = "0"
                            q.append((nx, ny))
    return str(count)


@problem(
    "longest-increasing-subsequence", "Longest Rising Streak", "infosys", "Dynamic Programming", "hard",
    "Given n integers, print the length of the longest strictly increasing subsequence (elements need not be "
    "next to each other, but must keep their order).",
    "First line: n. Second line: n integers.",
    "A single integer.",
    "1 <= n <= 10^5, -10^9 <= a[i] <= 10^9 (an O(n^2) solution will time out)",
    ["8\n10 9 2 5 3 7 101 18\n", "5\n5 5 5 5 5\n"],
    ["1\n42\n", "6\n1 2 3 4 5 6\n", arr_input([R.randint(-10**9, 10**9) for _ in range(5000)])],
)
def _(s):
    a = ints(s)[1:]
    tails = []
    for x in a:
        i = bisect_left(tails, x)
        if i == len(tails):
            tails.append(x)
        else:
            tails[i] = x
    return str(len(tails))


@problem(
    "job-sequencing-deadlines", "Deadline Projects", "infosys", "Greedy", "medium",
    "There are n projects. Each takes one day, has a deadline d (must finish on or before day d) and a profit p. "
    "Only one project can be done per day, starting from day 1. Print the number of projects done and the "
    "maximum total profit.",
    "First line: n. Next n lines: d and p.",
    "Two integers: count and maximum profit.",
    "1 <= n <= 10^4, 1 <= d <= n, 1 <= p <= 10^5",
    ["4\n4 20\n1 10\n1 40\n1 30\n", "5\n2 100\n1 19\n2 27\n1 25\n3 15\n"],
    ["1\n1 5\n", "3\n3 1\n3 2\n3 3\n",
     "3000\n" + "".join(f"{R.randint(1, 3000)} {R.randint(1, 10**5)}\n" for _ in range(3000))],
)
def _(s):
    v = ints(s)
    n = v[0]
    jobs = sorted(((v[1 + 2 * i], v[2 + 2 * i]) for i in range(n)))
    heap = []
    for d, p in jobs:
        heapq.heappush(heap, p)
        if len(heap) > d:
            heapq.heappop(heap)
    return f"{len(heap)} {sum(heap)}"


# =====================================================================================
# Accenture: strings, arrays, simple math functions
# =====================================================================================

@problem(
    "binary-operation-string", "Evaluate the Bit Expression", "accenture", "Strings", "easy",
    "A string alternates between bits (0 or 1) and operators: A means AND, B means OR, C means XOR. "
    "Evaluate it strictly from left to right (no precedence) and print the result.\n\n"
    "Example: 1C0C1C1A0B1 -> ((((1^0)^1)^1)&0)|1 = 1",
    "A single string of odd length.",
    "0 or 1.",
    "1 <= length <= 10^5",
    ["1C0C1C1A0B1\n", "1A0\n"],
    ["0\n", "1B0A1C1\n", "".join(R.choice("01") + R.choice("ABC") for _ in range(20000)) + "1\n"],
)
def _(s):
    s = s.strip()
    r = int(s[0])
    for i in range(1, len(s), 2):
        b = int(s[i + 1])
        r = r & b if s[i] == "A" else (r | b if s[i] == "B" else r ^ b)
    return str(r)


@problem(
    "houses-to-feed-rats", "Feed the Colony", "accenture", "Arrays", "easy",
    "r rats each need `unit` grams of food. Houses are visited in order and house i holds food[i] grams. "
    "Print the minimum number of houses (taken from the start, in order) whose total food feeds all rats. "
    "Print 0 if all houses together are not enough.",
    "First line: r, unit, n. Second line: n integers food[i].",
    "A single integer.",
    "1 <= r, unit <= 10^4, 1 <= n <= 10^5, 0 <= food[i] <= 10^6",
    ["7 2 8\n2 8 3 5 7 4 1 2\n", "5 10 3\n1 2 3\n"],
    ["1 1 1\n1\n", "3 3 4\n0 0 0 9\n",
     "10000 10000 10000\n" + " ".join(str(R.randint(0, 10**4)) for _ in range(10000)) + "\n"],
)
def _(s):
    v = ints(s)
    r, unit, n, food = v[0], v[1], v[2], v[3:]
    need, total = r * unit, 0
    for i, f in enumerate(food):
        total += f
        if total >= need:
            return str(i + 1)
    return "0"


@problem(
    "password-strength-check", "Password Policy Checker", "accenture", "Strings", "easy",
    "A password is VALID if it: has at least 8 characters, contains at least one digit, one uppercase letter "
    "and one lowercase letter, contains no space and does not start with a digit. For each password print "
    "VALID or INVALID.",
    "First line: t. Next t lines: one password each (may contain spaces).",
    "t lines: VALID or INVALID.",
    "1 <= t <= 1000, 1 <= length <= 100",
    ["4\nAbcdefg1\nabcdefg1\n1Abcdefgh\nPass word1\n", "1\nXy9xxxxx\n"],
    ["1\nA1b\n", "3\nZZZZZZZZ9a\nzzzzzzzz9A\naaaaaaaaaa\n",
     # spaces only inside a password, never at its ends (so input().strip() can't change the answer)
     "300\n" + "".join(("".join(R.choice("aB3 xY") for _ in range(R.randint(1, 15))).strip() or "a") + "\n"
                       for _ in range(300))],
)
def _(s):
    lines = s.split("\n")
    t = int(lines[0])
    out = []
    for p in lines[1:t + 1]:
        ok = (len(p) >= 8 and any(ch.isdigit() for ch in p) and any(ch.isupper() for ch in p)
              and any(ch.islower() for ch in p) and " " not in p and not p[0].isdigit())
        out.append("VALID" if ok else "INVALID")
    return "\n".join(out)


@problem(
    "sum-divisible-not-both", "Selective Range Sum", "accenture", "Math", "easy",
    "Given a range [L, R] and two numbers m and n, print the sum of all numbers in the range that are divisible "
    "by m but NOT divisible by n.",
    "A single line: L R m n.",
    "A single integer.",
    "1 <= L <= R <= 10^12, 1 <= m, n <= 10^6 (looping over the whole range will time out)",
    ["1 30 3 5\n", "10 10 5 2\n"],
    ["1 1 1 1\n", "1 1000000000000 7 3\n", "999999 1000000000000 1000 999\n"],
)
def _(s):
    lo, hi, m, n = ints(s)
    from math import gcd

    def sum_div(k):
        def upto(x):
            c = x // k
            return k * c * (c + 1) // 2
        return upto(hi) - upto(lo - 1)

    lcm = m * n // gcd(m, n)
    return str(sum_div(m) - sum_div(lcm))


# =====================================================================================
# Cognizant (GenC / Elevate / Next): arrays, stacks, recursion, DP
# =====================================================================================

@problem(
    "max-ones-with-k-flips", "Longest Lit Corridor", "cognizant", "Sliding Window", "medium",
    "A corridor has n bulbs, each on (1) or off (0). You may switch on at most k off bulbs. Print the length of "
    "the longest run of consecutive bulbs that can all be on.",
    "First line: n and k. Second line: n values, each 0 or 1.",
    "A single integer.",
    "1 <= n <= 10^5, 0 <= k <= n",
    ["11 2\n1 1 1 0 0 0 1 1 1 1 0\n", "5 0\n0 0 0 0 0\n"],
    ["1 1\n0\n", "6 0\n1 1 0 1 1 1\n", "20000 25\n" + " ".join(R.choice("1110") for _ in range(20000)) + "\n"],
)
def _(s):
    v = ints(s)
    n, k, a = v[0], v[1], v[2:]
    best = left = zeros = 0
    for right, x in enumerate(a):
        zeros += x == 0
        while zeros > k:
            zeros -= a[left] == 0
            left += 1
        best = max(best, right - left + 1)
    return str(best)


@problem(
    "next-greater-element", "Next Taller Building", "cognizant", "Stacks", "medium",
    "Buildings stand in a row with heights h[i]. For each building print the height of the first building to "
    "its right that is strictly taller, or -1 if there is none.",
    "First line: n. Second line: n integers h[i].",
    "n integers, space-separated.",
    "1 <= n <= 10^5, 1 <= h[i] <= 10^9",
    ["5\n4 5 2 25 10\n", "4\n9 7 5 3\n"],
    ["1\n7\n", "6\n1 1 1 2 2 3\n", arr_input([R.randint(1, 10**9) for _ in range(4000)])],
)
def _(s):
    a = ints(s)[1:]
    res = [-1] * len(a)
    st = []
    for i, x in enumerate(a):
        while st and a[st[-1]] < x:
            res[st.pop()] = x
        st.append(i)
    return " ".join(map(str, res))


@problem(
    "tower-of-hanoi-moves", "Move the Disk Tower", "cognizant", "Recursion", "easy",
    "n disks of different sizes sit on rod A, largest at the bottom. Move them all to rod C using rod B, moving "
    "one disk at a time and never placing a larger disk on a smaller one. Use the standard minimum-move "
    "recursive strategy. Print every move as 'disk X: FROM -> TO', then the total number of moves.",
    "A single integer n.",
    "One line per move, then the move count on the last line.",
    "1 <= n <= 12",
    ["2\n", "1\n"],
    ["3\n", "6\n", "10\n"],
)
def _(s):
    n = int(s)
    moves = []

    def go(k, a, b, c):
        if k == 0:
            return
        go(k - 1, a, c, b)
        moves.append(f"disk {k}: {a} -> {c}")
        go(k - 1, b, a, c)

    go(n, "A", "B", "C")
    return "\n".join(moves + [str(len(moves))])


@problem(
    "zero-one-knapsack", "Pack the Laptop Bag", "cognizant", "Dynamic Programming", "medium",
    "You have n items, item i has weight w[i] and value v[i]. Your bag holds total weight W. Each item can be "
    "taken at most once. Print the maximum total value.",
    "First line: n and W. Next n lines: w[i] and v[i].",
    "A single integer.",
    "1 <= n <= 200, 1 <= W <= 10^4, 1 <= w[i] <= 10^4, 1 <= v[i] <= 10^6",
    ["3 50\n10 60\n20 100\n30 120\n", "2 1\n2 10\n3 20\n"],
    ["1 5\n5 7\n", "4 7\n1 1\n3 4\n4 5\n5 7\n",
     "150 8000\n" + "".join(f"{R.randint(1, 600)} {R.randint(1, 10**6)}\n" for _ in range(150))],
)
def _(s):
    v = ints(s)
    n, cap = v[0], v[1]
    dp = [0] * (cap + 1)
    for i in range(n):
        w, val = v[2 + 2 * i], v[3 + 2 * i]
        for c in range(cap, w - 1, -1):
            if dp[c - w] + val > dp[c]:
                dp[c] = dp[c - w] + val
    return str(dp[cap])


# =====================================================================================
# Wipro (NLTH / Elite): arrays, matrices, strings
# =====================================================================================

@problem(
    "sort-three-colours", "Sort the Traffic Signals", "wipro", "Arrays", "easy",
    "An array holds only 0 (red), 1 (yellow) and 2 (green). Sort it so all 0s come first, then 1s, then 2s. "
    "Try to do it in one pass without a library sort.",
    "First line: n. Second line: n values (each 0, 1 or 2).",
    "The sorted values, space-separated.",
    "1 <= n <= 10^5",
    ["6\n2 0 2 1 1 0\n", "3\n2 2 2\n"],
    ["1\n1\n", "5\n2 1 0 1 2\n", arr_input([R.randint(0, 2) for _ in range(10000)])],
)
def _(s):
    return " ".join(map(str, sorted(ints(s)[1:])))


@problem(
    "spiral-matrix-print", "Spiral Walk", "wipro", "Matrices", "medium",
    "Print the elements of an r x c matrix in clockwise spiral order, starting from the top-left corner.",
    "First line: r and c. Next r lines: c integers each.",
    "All r*c elements on one line, space-separated.",
    "1 <= r, c <= 300",
    ["3 3\n1 2 3\n4 5 6\n7 8 9\n", "3 4\n1 2 3 4\n5 6 7 8\n9 10 11 12\n"],
    ["1 1\n5\n", "1 4\n1 2 3 4\n", "4 1\n1\n2\n3\n4\n",
     "60 45\n" + "".join(" ".join(str(R.randint(-99, 99)) for _ in range(45)) + "\n" for _ in range(60))],
)
def _(s):
    v = ints(s)
    r, c = v[0], v[1]
    m = [v[2 + i * c: 2 + (i + 1) * c] for i in range(r)]
    out = []
    top, bottom, left, right = 0, r - 1, 0, c - 1
    while top <= bottom and left <= right:
        out += m[top][left:right + 1]
        out += [m[i][right] for i in range(top + 1, bottom + 1)]
        if top < bottom:
            out += m[bottom][left:right][::-1]
        if left < right:
            out += [m[i][left] for i in range(bottom - 1, top, -1)]
        top, bottom, left, right = top + 1, bottom - 1, left + 1, right - 1
    return " ".join(map(str, out))


@problem(
    "anagram-groups", "Group the Anagrams", "wipro", "Hashing", "medium",
    "Two words are anagrams if one is a rearrangement of the other. Given n lowercase words, print the number "
    "of anagram groups and then the size of the largest group.",
    "First line: n. Second line: n words.",
    "Two integers: number of groups and largest group size.",
    "1 <= n <= 10^4, 1 <= word length <= 20",
    ["6\neat tea tan ate nat bat\n", "3\nabc def ghi\n"],
    ["1\na\n", "4\nab ba ab ba\n",
     "5000\n" + " ".join("".join(R.choice("abcd") for _ in range(R.randint(1, 4))) for _ in range(5000)) + "\n"],
)
def _(s):
    words = s.split()[1:]
    c = Counter("".join(sorted(w)) for w in words)
    return f"{len(c)} {max(c.values())}"


# =====================================================================================
# Capgemini: classic strings, Fibonacci, arrays
# =====================================================================================

@problem(
    "clean-palindrome", "Readable Palindrome", "capgemini", "Strings", "easy",
    "A sentence is a palindrome if, after removing every character that is not a letter or digit and ignoring "
    "case, it reads the same forwards and backwards. Print YES or NO.",
    "A single line of text.",
    "YES or NO.",
    "1 <= length <= 10^5",
    ["A man, a plan, a canal: Panama\n", "race a car\n"],
    ["!!\n", "No 'x' in Nixon\n", "ab" * 8000 + "\n"],
)
def _(s):
    t = [ch.lower() for ch in s.rstrip("\n") if ch.isalnum()]
    return "YES" if t == t[::-1] else "NO"


@problem(
    "fibonacci-mod", "Nth Fibonacci (mod 10^9+7)", "capgemini", "Dynamic Programming", "easy",
    "F(0) = 0, F(1) = 1 and F(n) = F(n-1) + F(n-2). Print F(n) modulo 1000000007.",
    "A single integer n.",
    "A single integer.",
    "0 <= n <= 10^6",
    ["10\n", "0\n"],
    ["1\n", "90\n", "1000000\n"],
)
def _(s):
    n = int(s)
    a, b = 0, 1
    for _ in range(n):
        a, b = b, (a + b) % 1_000_000_007
    return str(a)


@problem(
    "count-pairs-with-sum", "Pairs That Add Up", "capgemini", "Hashing", "easy",
    "Given n integers and a target T, print how many pairs of positions (i < j) have a[i] + a[j] = T.",
    "First line: n and T. Second line: n integers.",
    "A single integer.",
    "1 <= n <= 10^5, -10^9 <= a[i], T <= 10^9",
    ["5 6\n1 5 7 -1 5\n", "4 2\n1 1 1 1\n"],
    ["1 2\n1\n", "3 0\n0 0 0\n", "10000 10\n" + " ".join(str(R.randint(-5, 15)) for _ in range(10000)) + "\n"],
)
def _(s):
    v = ints(s)
    t, a = v[1], v[2:]
    seen, count = Counter(), 0
    for x in a:
        count += seen[t - x]
        seen[x] += 1
    return str(count)


@problem(
    "rotate-array-right", "Rotate the Queue", "capgemini", "Arrays", "easy",
    "Rotate an array of n integers to the right by k positions and print it.",
    "First line: n and k. Second line: n integers.",
    "The rotated array, space-separated.",
    "1 <= n <= 10^5, 0 <= k <= 10^9",
    ["7 3\n1 2 3 4 5 6 7\n", "2 5\n10 20\n"],
    ["1 100\n9\n", "4 4\n1 2 3 4\n", "8000 123456789\n" + " ".join(str(i) for i in range(8000)) + "\n"],
)
def _(s):
    v = ints(s)
    n, k, a = v[0], v[1], v[2:]
    k %= n
    return " ".join(map(str, a[n - k:] + a[:n - k]))


# =====================================================================================
# Deloitte: sorting, sliding window, intervals
# =====================================================================================

@problem(
    "sort-by-frequency", "Most Frequent First", "deloitte", "Sorting", "medium",
    "Sort n integers by how often they appear, most frequent first. Values with the same frequency go in "
    "increasing order. Print the full sorted list (repeats included).",
    "First line: n. Second line: n integers.",
    "n integers, space-separated.",
    "1 <= n <= 10^5, -10^9 <= a[i] <= 10^9",
    ["8\n2 5 2 8 5 6 8 8\n", "4\n4 3 2 1\n"],
    ["1\n0\n", "6\n-1 -1 2 2 3 3\n", arr_input([R.randint(-50, 50) for _ in range(8000)])],
)
def _(s):
    a = ints(s)[1:]
    c = Counter(a)
    return " ".join(map(str, sorted(a, key=lambda x: (-c[x], x))))


@problem(
    "longest-unique-substring", "Longest Unique Stretch", "deloitte", "Sliding Window", "medium",
    "Print the length of the longest substring (contiguous) that has no repeated character.",
    "A single line containing the string (printable ASCII, no spaces).",
    "A single integer.",
    "1 <= length <= 10^5",
    ["abcabcbb\n", "bbbbb\n"],
    ["a\n", "pwwkew\n", "".join(R.choice("abcdefghijklmnopqrstuvwxyz0123456789") for _ in range(20000)) + "\n"],
)
def _(s):
    s = s.strip()
    last, start, best = {}, 0, 0
    for i, ch in enumerate(s):
        if last.get(ch, -1) >= start:
            start = last[ch] + 1
        last[ch] = i
        best = max(best, i - start + 1)
    return str(best)


@problem(
    "merge-meeting-slots", "Merge Meeting Slots", "deloitte", "Sorting", "medium",
    "A calendar has n meetings [start, end]. Merge every group of overlapping meetings (touching counts: "
    "[1,3] and [3,5] merge) and print the merged meetings in order of start time.",
    "First line: n. Next n lines: start and end.",
    "One merged meeting per line: start end.",
    "1 <= n <= 10^5, 0 <= start <= end <= 10^9",
    ["4\n1 3\n2 6\n8 10\n15 18\n", "2\n1 4\n4 5\n"],
    ["1\n5 5\n", "3\n1 10\n2 3\n4 5\n",
     "3000\n" + "".join((lambda a: f"{a} {a + R.randint(0, 50)}\n")(R.randint(0, 100000)) for _ in range(3000))],
)
def _(s):
    v = ints(s)
    n = v[0]
    iv = sorted((v[1 + 2 * i], v[2 + 2 * i]) for i in range(n))
    out = [list(iv[0])]
    for a, b in iv[1:]:
        if a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return "\n".join(f"{a} {b}" for a, b in out)


# =====================================================================================
# HCLTech: arrays, strings, matrices
# =====================================================================================

@problem(
    "leaders-in-array", "Leaders of the Row", "hcltech", "Arrays", "easy",
    "An element is a leader if it is strictly greater than every element to its right. The last element is "
    "always a leader. Print all leaders in their original order.",
    "First line: n. Second line: n integers.",
    "The leaders, space-separated.",
    "1 <= n <= 10^5, 0 <= a[i] <= 10^9",
    ["6\n16 17 4 3 5 2\n", "4\n1 2 3 4\n"],
    ["1\n7\n", "5\n5 5 5 5 5\n", arr_input([R.randint(0, 10**9) for _ in range(4000)])],
)
def _(s):
    a = ints(s)[1:]
    out, best = [], -1
    for x in reversed(a):
        if x > best:
            out.append(x)
            best = x
    return " ".join(map(str, reversed(out)))


@problem(
    "run-length-encoding", "Compress the Log", "hcltech", "Strings", "easy",
    "Compress a string by replacing each run of the same character with the character followed by the run "
    "length. Example: aaabccdddd -> a3b1c2d4.",
    "A single line of lowercase letters.",
    "The compressed string.",
    "1 <= length <= 10^5",
    ["aaabccdddd\n", "abc\n"],
    ["z\n", "zzzzzzzzzzzz\n", "".join(R.choice("ab") * R.randint(1, 5) for _ in range(5000)) + "\n"],
)
def _(s):
    s = s.strip()
    out, i = [], 0
    while i < len(s):
        j = i
        while j < len(s) and s[j] == s[i]:
            j += 1
        out.append(f"{s[i]}{j - i}")
        i = j
    return "".join(out)


@problem(
    "rotate-matrix-90", "Rotate the Image", "hcltech", "Matrices", "medium",
    "Rotate an n x n matrix 90 degrees clockwise and print it.",
    "First line: n. Next n lines: n integers each.",
    "n lines with n integers each.",
    "1 <= n <= 300",
    ["3\n1 2 3\n4 5 6\n7 8 9\n", "2\n1 2\n3 4\n"],
    ["1\n5\n", "60\n" + "".join(" ".join(str(R.randint(0, 999)) for _ in range(60)) + "\n" for _ in range(60))],
)
def _(s):
    v = ints(s)
    n = v[0]
    m = [v[1 + i * n: 1 + (i + 1) * n] for i in range(n)]
    rot = [[m[n - 1 - j][i] for j in range(n)] for i in range(n)]
    return "\n".join(" ".join(map(str, row)) for row in rot)


# =====================================================================================
# NVIDIA: heaps, bits, tries, graphs, 2D DP
# =====================================================================================

@problem(
    "kth-largest-stream", "Top-K Scoreboard", "nvidia", "Heaps", "medium",
    "Scores arrive one at a time. After each new score, print the k-th largest score seen so far, or -1 if "
    "fewer than k scores have arrived.",
    "First line: n and k. Second line: n scores in arrival order.",
    "n integers, space-separated.",
    "1 <= k <= n <= 10^5, -10^9 <= score <= 10^9",
    ["6 3\n4 5 8 2 3 10\n", "3 1\n5 1 7\n"],
    ["1 1\n9\n", "4 4\n1 2 3 4\n",
     "4000 100\n" + " ".join(str(R.randint(-10**9, 10**9)) for _ in range(4000)) + "\n"],
)
def _(s):
    v = ints(s)
    k, a = v[1], v[2:]
    h, out = [], []
    for x in a:
        heapq.heappush(h, x)
        if len(h) > k:
            heapq.heappop(h)
        out.append(h[0] if len(h) == k else -1)
    return " ".join(map(str, out))


@problem(
    "total-set-bits", "Count All the Ones", "nvidia", "Bit Manipulation", "medium",
    "Print the total number of 1 bits in the binary representations of every integer from 1 to N.",
    "A single integer N.",
    "A single integer.",
    "1 <= N <= 10^15 (looping to N will time out)",
    ["3\n", "7\n"],
    ["1\n", "17\n", "1000000\n", "1000000000000000\n"],
)
def _(s):
    n = int(s)
    total, bit = 0, 1
    while bit <= n:
        cycle = bit * 2
        total += (n + 1) // cycle * bit + max(0, (n + 1) % cycle - bit)
        bit = cycle
    return str(total)


@problem(
    "prefix-count-trie", "Autocomplete Counter", "nvidia", "Tries", "medium",
    "A search box stores n words. For each of q queries (a prefix), print how many stored words start with that "
    "prefix. Duplicate words count separately.",
    "First line: n. Second line: n words. Third line: q. Fourth line: q prefixes.",
    "q integers, one per line.",
    "1 <= n, q <= 2*10^4, 1 <= word length <= 20, lowercase letters only",
    ["5\napple app apply bat batch\n4\nap bat c apple\n", "2\na a\n1\na\n"],
    ["1\nz\n1\nzz\n",
     (lambda w, q: f"{len(w)}\n{' '.join(w)}\n{len(q)}\n{' '.join(q)}\n")(
         ["".join(R.choice("abc") for _ in range(R.randint(1, 8))) for _ in range(5000)],
         ["".join(R.choice("abc") for _ in range(R.randint(1, 4))) for _ in range(5000)])],
)
def _(s):
    t = s.split()
    n = int(t[0])
    words = t[1:1 + n]
    queries = t[2 + n:]
    c = Counter()
    for w in words:
        for i in range(1, len(w) + 1):
            c[w[:i]] += 1
    return "\n".join(str(c[q]) for q in queries)


@problem(
    "shortest-delivery-route", "Fastest Delivery Route", "nvidia", "Graphs", "hard",
    "A city has n junctions (1..n) and m one-way roads, each with a travel time. Print the shortest travel time "
    "from junction 1 to every junction, or -1 if a junction cannot be reached.",
    "First line: n and m. Next m lines: u v w (road from u to v taking w minutes).",
    "n integers, space-separated (distance to junction 1 is 0).",
    "1 <= n <= 10^4, 0 <= m <= 5*10^4, 1 <= w <= 10^6",
    ["4 5\n1 2 4\n1 3 1\n3 2 2\n2 4 1\n3 4 5\n", "3 1\n2 3 5\n"],
    ["1 0\n", "2000 6000\n" + "".join(f"{R.randint(1, 2000)} {R.randint(1, 2000)} {R.randint(1, 10**6)}\n"
                                     for _ in range(6000))],
)
def _(s):
    v = ints(s)
    n, m = v[0], v[1]
    g = [[] for _ in range(n + 1)]
    for i in range(m):
        u, w_, c = v[2 + 3 * i], v[3 + 3 * i], v[4 + 3 * i]
        g[u].append((w_, c))
    dist = [-1] * (n + 1)
    pq = [(0, 1)]
    best = {1: 0}
    while pq:
        d, u = heapq.heappop(pq)
        if dist[u] != -1:
            continue
        dist[u] = d
        for w_, c in g[u]:
            nd = d + c
            if dist[w_] == -1 and nd < best.get(w_, float("inf")):
                best[w_] = nd
                heapq.heappush(pq, (nd, w_))
    return " ".join(map(str, dist[1:]))


@problem(
    "edit-distance", "Fix the Typo", "nvidia", "Dynamic Programming", "hard",
    "Print the minimum number of single-character insertions, deletions or replacements needed to turn word A "
    "into word B.",
    "Two lines: A, then B (lowercase letters).",
    "A single integer.",
    "1 <= |A|, |B| <= 1000",
    ["horse\nros\n", "intention\nexecution\n"],
    ["a\na\n", "abc\nxyz\n",
     "".join(R.choice("abcd") for _ in range(800)) + "\n" + "".join(R.choice("abcd") for _ in range(700)) + "\n"],
    time_limit=3.0,
)
def _(s):
    a, b = s.split()
    prev = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        cur = [i] + [0] * len(b)
        for j in range(1, len(b) + 1):
            cur[j] = prev[j - 1] if a[i - 1] == b[j - 1] else 1 + min(prev[j - 1], prev[j], cur[j - 1])
        prev = cur
    return str(prev[-1])


# =====================================================================================
# Godrej: simulation, greedy
# =====================================================================================

@problem(
    "inventory-restock", "Restock the Shelves", "godrej", "Simulation", "easy",
    "A store tracks one product. It starts with S units. Each day: first the morning delivery (if any) arrives, "
    "then customers try to buy d[i] units (sell only what is in stock). If stock at the end of a day is below "
    "the threshold T, a delivery of Q units is ordered and arrives the NEXT morning. Print the total units sold "
    "and the number of deliveries ordered.",
    "First line: n S T Q. Second line: n integers d[i] (demand per day).",
    "Two integers: units sold and deliveries ordered.",
    "1 <= n <= 10^5, 0 <= S, T, Q, d[i] <= 10^6",
    ["5 10 5 10\n4 3 8 2 6\n", "3 0 1 5\n1 1 1\n"],
    ["1 5 0 5\n10\n", "10000 100 40 120\n" + " ".join(str(R.randint(0, 60)) for _ in range(10000)) + "\n"],
)
def _(s):
    v = ints(s)
    n, stock, t, q, d = v[0], v[1], v[2], v[3], v[4:]
    sold = orders = 0
    pending = False
    for x in d:
        if pending:
            stock += q
            pending = False
        sell = min(stock, x)
        sold += sell
        stock -= sell
        if stock < t:
            orders += 1
            pending = True
    return f"{sold} {orders}"


@problem(
    "minimum-loading-docks", "Minimum Loading Docks", "godrej", "Greedy", "medium",
    "Trucks arrive and leave a factory at given times (minutes from midnight). A truck needs a dock from its "
    "arrival until its departure, inclusive, so a truck leaving at 600 and one arriving at 600 need two docks. "
    "Print the minimum number of docks needed.",
    "First line: n. Second line: n arrival times. Third line: n departure times (same order).",
    "A single integer.",
    "1 <= n <= 10^5, 0 <= arrival <= departure <= 2359",
    ["6\n900 940 950 1100 1500 1800\n910 1200 1120 1130 1900 2000\n", "2\n600 600\n600 700\n"],
    ["1\n0\n0\n",
     (lambda p: f"{len(p)}\n{' '.join(str(a) for a, _ in p)}\n{' '.join(str(b) for _, b in p)}\n")(
         [(a, min(2359, a + R.randint(0, 120))) for a in (R.randint(0, 2300) for _ in range(6000))])],
)
def _(s):
    v = ints(s)
    n = v[0]
    arr, dep = sorted(v[1:1 + n]), sorted(v[1 + n:1 + 2 * n])
    i = j = cur = best = 0
    while i < n:
        if arr[i] <= dep[j]:
            cur += 1
            best = max(best, cur)
            i += 1
        else:
            cur -= 1
            j += 1
    return str(best)


# =====================================================================================
# Random-input generators: (rng, size) -> input text. Expected output hamesha reference solver se aata hai.
# `size` 1..400 hota hai (edge cases, chhote, medium, kuch bade); har generator ise apne hisaab se use karta hai.
# =====================================================================================

LOWER = "abcdefghijklmnopqrstuvwxyz"


def _arr(r, n, lo, hi):
    return arr_input([r.randint(lo, hi) for _ in range(n)])


def _spread(r, big):
    """A value range: sometimes tiny (lots of repeats/ties), sometimes the full constraint."""
    return r.choice([1, 2, 5, 10, 100, big])


@gen("reverse-words")
def _(r, n):
    words = ["".join(r.choice(LOWER + "XYZ0123") for _ in range(r.randint(1, 8))) for _ in range(n)]
    return " " * r.randint(0, 2) + "".join(w + " " * r.randint(1, 3) for w in words).rstrip() \
        + " " * r.randint(0, 2) + "\n"


@gen("second-largest-distinct")
def _(r, n):
    m = _spread(r, 10**9)
    return _arr(r, n, -m, m)


@gen("count-vowels")
def _(r, n):
    text = "".join(r.choice(LOWER + "AEIOUBCD   ,.!") for _ in range(n * 3))
    return (text.strip() or "q") + "\n"


@gen("balanced-brackets")
def _(r, n):
    if r.random() < 0.5:  # build a balanced string, maybe break one character
        out, st = [], []
        for _ in range(2 * n):
            if st and (r.random() < 0.5 or len(out) + len(st) >= 2 * n):
                out.append({"(": ")", "[": "]", "{": "}"}[st.pop()])
            elif len(out) + len(st) < 2 * n:
                st.append(r.choice("([{"))
                out.append(st[-1])
        out += [{"(": ")", "[": "]", "{": "}"}[c] for c in reversed(st)]
        if r.random() < 0.4:
            out[r.randrange(len(out))] = r.choice("()[]{}")
        return "".join(out) + "\n"
    return "".join(r.choice("()[]{}") for _ in range(r.randint(1, 2 * n))) + "\n"


@gen("count-primes")
def _(r, n):
    return f"{r.randint(1, min(10**6, n * n * 10))}\n"


@gen("move-zeros-to-end")
def _(r, n):
    return arr_input([r.choice([0, r.randint(1, 10**9)]) for _ in range(n)])


@gen("toggle-bits-after-msb")
def _(r, n):
    return f"{r.randint(1, min(10**18, 2 ** r.randint(1, 60)))}\n"


@gen("distinct-in-every-window")
def _(r, n):
    k, m = r.randint(1, n), _spread(r, 10**9)
    return f"{n} {k}\n{' '.join(str(r.randint(1, m)) for _ in range(n))}\n"


def _hhmm(m):
    return f"{m // 60:02d}:{m % 60:02d}"


@gen("parking-fee-calculator")
def _(r, n):
    rows = []
    for _ in range(n):
        a = r.randint(0, 1438)
        b = r.randint(a + 1, min(1439, a + r.choice([1, 59, 60, 61, 120, 1439])))
        rows.append(f"{_hhmm(a)} {_hhmm(b)}\n")
    return f"{n}\n" + "".join(rows)


@gen("max-non-adjacent-sum")
def _(r, n):
    m = _spread(r, 10**4)
    return _arr(r, n, -m, m)


@gen("minimum-coins")
def _(r, n):
    top = r.choice([10, 100, 1000, 10**4])
    k = r.randint(1, min(50, top, max(1, n // 4)))
    coins = r.sample(range(1, top + 1), k)
    return f"{k} {r.randint(0, min(10**4, n * 50))}\n{' '.join(map(str, coins))}\n"


@gen("count-islands")
def _(r, n):
    rows, cols = r.randint(1, min(n, 80)), r.randint(1, min(n, 80))
    p = r.choice([0.0, 0.2, 0.45, 0.6, 1.0])
    grid = "\n".join("".join("1" if r.random() < p else "0" for _ in range(cols)) for _ in range(rows))
    return f"{rows} {cols}\n{grid}\n"


@gen("longest-increasing-subsequence")
def _(r, n):
    m = _spread(r, 10**9)
    a = [r.randint(-m, m) for _ in range(n)]
    if r.random() < 0.2:
        a.sort(reverse=r.random() < 0.5)
    return arr_input(a)


@gen("job-sequencing-deadlines")
def _(r, n):
    return f"{n}\n" + "".join(f"{r.randint(1, n)} {r.randint(1, _spread(r, 10**5))}\n" for _ in range(n))


@gen("binary-operation-string")
def _(r, n):
    return "".join(r.choice("01") + r.choice("ABC") for _ in range(n - 1)) + r.choice("01") + "\n"


@gen("houses-to-feed-rats")
def _(r, n):
    rats, unit = r.randint(1, min(10**4, 3 * n)), r.randint(1, r.choice([3, 20, 10**4]))
    return f"{rats} {unit} {n}\n{' '.join(str(r.randint(0, r.choice([10, 100, 10**6]))) for _ in range(n))}\n"


@gen("password-strength-check")
def _(r, n):
    pw = []
    for _ in range(n):
        if r.random() < 0.35:  # close to valid: right length and mix, maybe one rule broken
            p = [r.choice("ABCXYZ"), r.choice(LOWER), r.choice("0123456789")]
            p += [r.choice(LOWER + "ABC0123") for _ in range(r.randint(4, 12))]
            r.shuffle(p)
            p = "".join(p)
        else:
            p = "".join(r.choice("aB3 xY9z!") for _ in range(r.randint(1, 15))).strip() or "a"
        pw.append(p + "\n")
    return f"{n}\n" + "".join(pw)


@gen("sum-divisible-not-both")
def _(r, n):
    lo = r.randint(1, 10 ** r.randint(1, 12))
    hi = r.randint(lo, max(lo, min(10**12, 10 ** r.randint(1, 12))))
    return f"{lo} {hi} {r.randint(1, r.choice([10, 1000, 10**6]))} {r.randint(1, r.choice([10, 1000, 10**6]))}\n"


@gen("max-ones-with-k-flips")
def _(r, n):
    p = r.choice([0.1, 0.5, 0.75, 0.95])
    return f"{n} {r.randint(0, n)}\n{' '.join('1' if r.random() < p else '0' for _ in range(n))}\n"


@gen("next-greater-element")
def _(r, n):
    return _arr(r, n, 1, _spread(r, 10**9))


EXHAUSTIVE["tower-of-hanoi-moves"] = [f"{k}\n" for k in range(1, 13)]


@gen("zero-one-knapsack")
def _(r, n):
    k = min(200, n)
    wmax = r.choice([10, 100, 10**4])
    cap = r.randint(1, min(10**4, 40 * n))
    return f"{k} {cap}\n" + "".join(f"{r.randint(1, wmax)} {r.randint(1, _spread(r, 10**6))}\n" for _ in range(k))


@gen("sort-three-colours")
def _(r, n):
    return _arr(r, n, 0, 2)


@gen("spiral-matrix-print")
def _(r, n):
    rows, cols = r.randint(1, min(n, 40)), r.randint(1, min(n, 40))
    return f"{rows} {cols}\n" + "".join(
        " ".join(str(r.randint(-99, 99)) for _ in range(cols)) + "\n" for _ in range(rows))


@gen("anagram-groups")
def _(r, n):
    alpha = LOWER[:r.randint(1, 26)]
    top = r.randint(1, 20)
    return f"{n}\n{' '.join(''.join(r.choice(alpha) for _ in range(r.randint(1, top))) for _ in range(n))}\n"


@gen("clean-palindrome")
def _(r, n):
    half = [r.choice(LOWER + "0123") for _ in range(r.randint(0, n))]
    core = half + ([r.choice(LOWER)] if r.random() < 0.5 else []) + half[::-1]
    if r.random() < 0.4 and core:
        core[r.randrange(len(core))] = r.choice(LOWER)
    out = []
    for ch in core:
        out.append(ch.upper() if r.random() < 0.3 else ch)
        if r.random() < 0.3:
            out.append(r.choice(" ,.:'!-"))
    return ("".join(out).strip() or "!") + "\n"


@gen("fibonacci-mod")
def _(r, n):
    return f"{r.randint(0, min(10**6, n ** 3))}\n"


@gen("count-pairs-with-sum")
def _(r, n):
    m = _spread(r, 10**9)
    return f"{n} {r.randint(-m, m)}\n{' '.join(str(r.randint(-m, m)) for _ in range(n))}\n"


@gen("rotate-array-right")
def _(r, n):
    k = r.choice([0, n, r.randint(0, 2 * n), r.randint(0, 10**9)])
    return f"{n} {k}\n{' '.join(str(r.randint(-10**9, 10**9)) for _ in range(n))}\n"


@gen("sort-by-frequency")
def _(r, n):
    m = _spread(r, 10**9)
    return _arr(r, n, -m, m)


@gen("longest-unique-substring")
def _(r, n):
    alpha = r.choice(["ab", LOWER[:5], LOWER, LOWER + "0123456789!#$%&*+-/<=>?@^_~"])
    return "".join(r.choice(alpha) for _ in range(n)) + "\n"


@gen("merge-meeting-slots")
def _(r, n):
    top, span = r.choice([10, 100, 10**9]), r.choice([0, 5, 50, 10**6])
    rows = []
    for _ in range(n):
        a = r.randint(0, top)
        rows.append(f"{a} {min(10**9, a + r.randint(0, span))}\n")
    return f"{n}\n" + "".join(rows)


@gen("leaders-in-array")
def _(r, n):
    return _arr(r, n, 0, _spread(r, 10**9))


@gen("run-length-encoding")
def _(r, n):
    alpha = LOWER[:r.randint(1, 26)]
    return "".join(r.choice(alpha) * r.randint(1, r.choice([1, 3, 12])) for _ in range(n)) + "\n"


@gen("rotate-matrix-90")
def _(r, n):
    k = r.randint(1, min(n, 40))
    return f"{k}\n" + "".join(" ".join(str(r.randint(0, 999)) for _ in range(k)) + "\n" for _ in range(k))


@gen("kth-largest-stream")
def _(r, n):
    m = _spread(r, 10**9)
    return f"{n} {r.randint(1, n)}\n{' '.join(str(r.randint(-m, m)) for _ in range(n))}\n"


@gen("total-set-bits")
def _(r, n):
    return f"{r.randint(1, 10 ** r.randint(1, 15))}\n"


@gen("prefix-count-trie")
def _(r, n):
    alpha = LOWER[:r.randint(1, 5)]
    word = lambda lo, hi: "".join(r.choice(alpha) for _ in range(r.randint(lo, hi)))
    words = [word(1, 8) for _ in range(n)]
    queries = [word(1, 5) for _ in range(r.randint(1, n))]
    return f"{n}\n{' '.join(words)}\n{len(queries)}\n{' '.join(queries)}\n"


@gen("shortest-delivery-route")
def _(r, n):
    m = r.randint(0, 3 * n)
    wmax = r.choice([1, 10, 10**6])
    return f"{n} {m}\n" + "".join(
        f"{r.randint(1, n)} {r.randint(1, n)} {r.randint(1, wmax)}\n" for _ in range(m))


@gen("edit-distance")
def _(r, n):
    alpha = LOWER[:r.choice([2, 4, 26])]
    a = "".join(r.choice(alpha) for _ in range(r.randint(1, n)))
    b = "".join(r.choice(alpha) for _ in range(r.randint(1, n)))
    if r.random() < 0.3:  # B = A with a few edits
        b = list(a)
        for _ in range(r.randint(0, 3)):
            b[r.randrange(len(b))] = r.choice(alpha)
        b = "".join(b)
    return f"{a}\n{b}\n"


@gen("inventory-restock")
def _(r, n):
    top = r.choice([10, 100, 10**6])
    s, t, q = r.randint(0, top), r.randint(0, top), r.randint(0, top)
    return f"{n} {s} {t} {q}\n{' '.join(str(r.randint(0, top)) for _ in range(n))}\n"


@gen("minimum-loading-docks")
def _(r, n):
    pairs = []
    for _ in range(n):
        a = r.randint(0, r.choice([10, 2359]))
        pairs.append((a, min(2359, a + r.randint(0, r.choice([0, 30, 120, 2359])))))
    return f"{n}\n{' '.join(str(a) for a, _ in pairs)}\n{' '.join(str(b) for _, b in pairs)}\n"


def _sizes(r, count):
    """Edge cases first, then mostly small, some medium and a few large inputs."""
    base = [1] * 4 + [2] * 4
    base += [r.randint(3, 12) for _ in range(55)]
    base += [r.randint(13, 60) for _ in range(28)]
    base += [r.randint(100, 400) for _ in range(9)]
    while len(base) < count:
        base.append(r.randint(1, 60))
    return base


def add_generated_tests(p):
    """Top a problem up to MIN_HIDDEN_TESTS hidden tests (new inputs only, outputs from the solver)."""
    solve = p["_solve"]
    seen = {inp for inp, _, _ in p["tests"]}
    hidden = sum(1 for t in p["tests"] if t[2])
    if p["slug"] in EXHAUSTIVE:
        new = [inp for inp in EXHAUSTIVE[p["slug"]] if inp not in seen]
    else:
        fn = GENERATORS.get(p["slug"])
        assert fn, f"{p['slug']}: add a @gen generator so it gets {MIN_HIDDEN_TESTS}+ hidden tests"
        r = random.Random(f"extra-tests:{p['slug']}")  # own stream: older tests stay byte-identical
        new = []
        for size in _sizes(r, 4 * MIN_HIDDEN_TESTS):
            if hidden + len(new) >= MIN_HIDDEN_TESTS:
                break
            inp = fn(r, size)
            if inp not in seen:
                seen.add(inp)
                new.append(inp)
    p["tests"] += [(inp, solve(inp), True) for inp in new]


def main():
    slugs = [p["slug"] for p in PROBLEMS]
    assert len(slugs) == len(set(slugs)), "duplicate slug"
    unused = set(GENERATORS) - set(slugs)
    assert not unused, f"generator for unknown problem: {unused}"
    for p in PROBLEMS:
        add_generated_tests(p)
        hidden = sum(1 for t in p["tests"] if t[2])
        need = len(EXHAUSTIVE[p["slug"]]) - 2 if p["slug"] in EXHAUSTIVE else MIN_HIDDEN_TESTS
        assert hidden >= need, f"{p['slug']}: only {hidden} hidden tests"
        assert all(out.strip() for _, out, _ in p["tests"]), f"{p['slug']}: empty expected output"
        del p["_solve"]
    OUT.write_text(json.dumps(PROBLEMS, separators=(",", ":")), encoding="utf-8")
    by_company = Counter(p["company"] for p in PROBLEMS)
    print(f"Wrote {len(PROBLEMS)} problems to {OUT}: {dict(by_company)}")


if __name__ == "__main__":
    main()
