# ===== Yeh file kya karti hai =====
# 50 AI-GENERATED problems: AI (Claude) ne likhe ORIGINAL problems - real-life story (parking, metro, canteen ...)
# jaise TCS / Infosys / Accenture OA me aate hain. Inka koi "source" nahi hai, isliye inhe AI-generated mark karte hain.
# Phir bhi har ek ka reference solution, validator aur (jahan tricky hai) brute-force cross-check hai - isliye sahi.

"""AI-generated original problems (20 easy, 20 medium, 10 hard), verified like the authentic ones."""

from __future__ import annotations

import heapq
from collections import Counter, deque
from functools import lru_cache
from itertools import combinations

from app.coding_bank.core import (
    DIGITS, LOWER, MOD, UPPER, Example, Problem, Reader, add, arr, check, ints, join, rand_arr,
)

AI = {"origin": "ai_generated"}
ARRAY_IN = "Line 1: n.\nLine 2: n space-separated integers."


def v_array(nlo, nhi, lo, hi):
    def v(s):
        r = Reader(s)
        n = r.int(nlo, nhi, "n")
        r.ints(n, lo, hi, "array values")
        r.end()
    return v


def g_array(lo, hi, nmin=1):
    return lambda r, n: arr(rand_arr(r, max(nmin, n), lo, hi))


def v_word(alphabet, lo, hi):
    def v(s):
        r = Reader(s)
        r.word(alphabet, lo, hi, "string")
        r.end()
    return v


def v_n_k(nlo, nhi, klo, khi, lo, hi, kname="k"):
    """Line 1: n and k. Line 2: n values."""
    def v(s):
        r = Reader(s)
        n, k = r.ints(2, min(nlo, klo), max(nhi, khi), f"n and {kname}")
        check(nlo <= n <= nhi, f"{nlo} <= n <= {nhi}.")
        check(klo <= k <= khi, f"{klo} <= {kname} <= {khi}.")
        r.ints(n, lo, hi, "array values")
        r.end()
    return v


# =========================================================================================== EASY

def _hhmm(m):
    return f"{m // 60:02d}:{m % 60:02d}"


def _v_parking(s):
    r = Reader(s)
    t = r.int(1, 1000, "T")
    for _ in range(t):
        line = r.line("times")
        parts = line.split(" ")
        check(len(parts) == 2, f"Line {r.i}: expected two times HH:MM HH:MM.")
        mins = []
        for p in parts:
            check(len(p) == 5 and p[2] == ":" and p[:2].isdigit() and p[3:].isdigit(), f"Line {r.i}: bad time {p!r}.")
            h, m = int(p[:2]), int(p[3:])
            check(h < 24 and m < 60, f"Line {r.i}: bad time {p!r}.")
            mins.append(h * 60 + m)
        check(mins[0] < mins[1], f"Line {r.i}: exit must be after entry.")
    r.end()


def _parking(s):
    out = []
    for line in s.split("\n")[1:-1]:
        a, b = line.split()
        d = (int(b[:2]) * 60 + int(b[3:])) - (int(a[:2]) * 60 + int(a[3:]))
        hours = (d + 59) // 60
        out.append(str(min(200, 30 + 20 * (hours - 1))))
    return "\n".join(out)


def _parking_brute(s):
    out = []
    for line in s.split("\n")[1:-1]:
        a, b = line.split()
        d = (int(b[:2]) * 60 + int(b[3:])) - (int(a[:2]) * 60 + int(a[3:]))
        fee, started = 0, 0
        for minute in range(d):
            if minute % 60 == 0:
                started += 1
                fee += 30 if started == 1 else 20
        out.append(str(min(fee, 200)))
    return "\n".join(out)


def _g_parking(r, n):
    rows = []
    for _ in range(n):
        a = r.randint(0, 1438)
        b = r.choice([a + 1, a + 60, a + 61, r.randint(a + 1, 1439), a + 120])
        rows.append(f"{_hhmm(a)} {_hhmm(min(b, 1439))}")
    return f"{n}\n" + "\n".join(rows) + "\n"


add(Problem(
    slug="mall-parking-fee", title="Mall Parking Fee", difficulty="easy", topic="Simulation", tags=["Math", "Simulation"],
    statement="A mall car park charges by STARTED hour:\n- the first hour (or any part of it) costs 30,\n- every further "
              "started hour costs 20,\n- but nobody pays more than 200 for a day.\n\nFor each car you get its entry and "
              "exit time on the same day (24-hour HH:MM). The car is parked for (exit - entry) minutes. Print each "
              "car's fee.",
    input_format="Line 1: T, the number of cars.\nNext T lines: entry time and exit time (HH:MM HH:MM).",
    output_format="T lines: the fee of each car.",
    constraints=["1 <= T <= 1000", "00:00 <= entry < exit <= 23:59"],
    examples=[
        Example("3\n09:00 09:45\n09:00 11:01\n06:00 22:00\n", "30\n70\n200",
                "45 min = 1 started hour -> 30. 121 min = 3 started hours -> 30 + 20 + 20. 16 hours would be 330, "
                "capped at 200."),
        Example("1\n10:15 11:15\n", "30", "Exactly 60 minutes is still one started hour."),
    ],
    solve=_parking, brute=_parking_brute, validate=_v_parking, gen=_g_parking, max_size=1000, brute_size=6,
    brute_chars=200, edge=["1\n00:00 23:59\n", "1\n23:58 23:59\n", "2\n08:00 09:01\n08:00 17:00\n"],
    hints=["Started hours = ceil(minutes / 60) = (minutes + 59) / 60 in integer arithmetic."],
    company="tcs", **AI,
))


def _fine(d):
    f = min(d, 5) * 1 + max(0, min(d, 15) - 5) * 3 + max(0, d - 15) * 5
    return min(f, 100)


add(Problem(
    slug="library-late-fines", title="Library Late Fines", difficulty="easy", topic="Simulation",
    tags=["Math", "Simulation"],
    statement="A college library fines a late book per day of delay:\n- days 1 to 5: 1 per day,\n- days 6 to 15: 3 per "
              "day,\n- every day after day 15: 5 per day.\nThe fine for one book never exceeds 100.\n\nGiven the delay "
              "(in days) of each returned book, print the TOTAL fine collected.",
    input_format=ARRAY_IN + " (delays in days)", output_format="A single integer.",
    constraints=["1 <= n <= 10^4", "0 <= delay <= 365"],
    examples=[
        Example("3\n7 20 0\n", "71", "7 days: 5*1 + 2*3 = 11. 20 days: 5 + 30 + 25 = 60. 0 days: 0."),
        Example("1\n40\n", "100", "5 + 30 + 125 = 160, capped at 100."),
    ],
    solve=lambda s: str(sum(_fine(d) for d in ints(s)[1:])),
    brute=lambda s: str(sum(min(100, sum(1 if day <= 5 else 3 if day <= 15 else 5 for day in range(1, d + 1)))
                            for d in ints(s)[1:])),
    validate=v_array(1, 10**4, 0, 365), gen=lambda r, n: arr([r.choice([0, r.randint(1, 20), r.randint(0, 365)]) for _ in range(n)]),
    max_size=10**4, edge=["1\n5\n", "1\n6\n", "1\n15\n", "1\n16\n", "1\n365\n"],
    hints=["Compute each book's fine slab by slab, cap it at 100, then add."],
    company="infosys", **AI,
))


def _streak(s):
    v = ints(s)
    t, a = v[1], v[2:]
    best = cur = 0
    for x in a:
        cur = cur + 1 if x >= t else 0
        best = max(best, cur)
    return str(best)


add(Problem(
    slug="study-streak", title="Study Streak", difficulty="easy", topic="Arrays", tags=["Array"],
    statement="Riya logs how many minutes she studied each day. A day counts towards her streak if she studied AT "
              "LEAST t minutes. Print the length of her longest run of consecutive counting days.",
    input_format="Line 1: n and t.\nLine 2: n integers, minutes per day.",
    output_format="A single integer.",
    constraints=["1 <= n <= 10^4", "0 <= t, minutes <= 1440"],
    examples=[
        Example("7 60\n90 60 10 120 75 80 30\n", "3", "Days 4, 5 and 6 (120, 75, 80) form the longest run."),
        Example("3 30\n10 20 29\n", "0"),
    ],
    solve=_streak,
    brute=lambda s: (lambda v: str(max([0] + [j - i for i in range(v[0]) for j in range(i + 1, v[0] + 1)
                                              if all(x >= v[1] for x in v[2 + i:2 + j])])))(ints(s)),
    validate=v_n_k(1, 10**4, 0, 1440, 0, 1440, "t"),
    gen=lambda r, n: f"{n} {r.randint(0, 120)}\n{join(rand_arr(r, n, 0, 240))}\n", max_size=10**4, brute_size=20,
    edge=["1 0\n0\n", "1 1\n0\n", "4 5\n5 5 5 5\n"],
    hints=["Walk through the days keeping the current run length; reset it to 0 on a short day."],
    company="accenture", **AI,
))


def _turns(s):
    a = ints(s)[1:]
    dirs = [1 if b > x else -1 for x, b in zip(a, a[1:]) if b != x]
    return str(sum(1 for x, y in zip(dirs, dirs[1:]) if x != y))


add(Problem(
    slug="elevator-direction-changes", title="Elevator Direction Changes", difficulty="easy", topic="Arrays",
    tags=["Array", "Simulation"],
    statement="An elevator's log lists the floors where it stopped, in order. Between two stops it either goes up, "
              "goes down, or stays (same floor twice in a row - ignore those). Print how many times the elevator "
              "CHANGED direction (up -> down or down -> up).",
    input_format=ARRAY_IN, output_format="A single integer.",
    constraints=["1 <= n <= 10^4", "0 <= floor <= 200"],
    examples=[
        Example("6\n1 5 3 3 7 2\n", "3", "Moves: up, down, stay, up, down. The stay is ignored, so changes are "
                "up->down, down->up, up->down."),
        Example("4\n0 2 4 9\n", "0", "Always going up."),
    ],
    solve=_turns, validate=v_array(1, 10**4, 0, 200), gen=g_array(0, 200), max_size=10**4,
    edge=["1\n7\n", "3\n4 4 4\n", "5\n1 1 2 2 1\n"],
    hints=["Build the list of non-zero move directions, then count neighbouring pairs that differ."],
    company="tcs", **AI,
))


GRADES = [(90, "A"), (75, "B"), (60, "C"), (40, "D"), (0, "F")]


def _bands(s):
    c = Counter(next(g for lo, g in GRADES if m >= lo) for m in ints(s)[1:])
    return join(c[g] for _, g in GRADES)


add(Problem(
    slug="grade-bands", title="Grade Bands", difficulty="easy", topic="Arrays", tags=["Array", "Counting"],
    statement="A teacher converts marks (0 to 100) to grades:\n- A: 90 and above\n- B: 75 to 89\n- C: 60 to 74\n- D: "
              "40 to 59\n- F: below 40\n\nPrint how many students got A, B, C, D and F, in that order.",
    input_format=ARRAY_IN, output_format="Five integers: counts of A, B, C, D, F.",
    constraints=["1 <= n <= 10^4", "0 <= mark <= 100"],
    examples=[
        Example("6\n95 90 89 40 39 75\n", "2 2 0 1 1", "95, 90 -> A. 89, 75 -> B. 40 -> D. 39 -> F."),
        Example("1\n60\n", "0 0 1 0 0"),
    ],
    solve=_bands, validate=v_array(1, 10**4, 0, 100), gen=g_array(0, 100), max_size=10**4,
    edge=["5\n100 89 74 59 0\n", "4\n90 75 60 40\n"],
    hints=["Check the boundaries carefully: 90, 75, 60 and 40 belong to the HIGHER grade."],
    company="wipro", **AI,
))


def _split(s):
    a = ints(s)[1:]
    total, left, best = sum(a), 0, None
    for x in a[:-1]:
        left += x
        d = abs(2 * left - total)
        best = d if best is None else min(best, d)
    return str(best)


add(Problem(
    slug="relay-team-split", title="Relay Team Split", difficulty="easy", topic="Prefix Sum",
    tags=["Array", "Prefix Sum"],
    statement="n runners stand in a line with fitness scores (scores can be negative after a penalty). The coach cuts "
              "the line ONCE into a non-empty front team and a non-empty back team. Print the smallest possible "
              "absolute difference between the two teams' total scores.",
    input_format=ARRAY_IN, output_format="A single integer.",
    constraints=["2 <= n <= 10^4", "-10^4 <= score <= 10^4"],
    examples=[
        Example("5\n3 1 2 4 3\n", "1", "Cut after 3 runners: 3+1+2 = 6 and 4+3 = 7. Difference 1."),
        Example("2\n-5 5\n", "10"),
    ],
    solve=_split,
    brute=lambda s: (lambda a: str(min(abs(sum(a[:k]) - sum(a[k:])) for k in range(1, len(a)))))(ints(s)[1:]),
    validate=v_array(2, 10**4, -10**4, 10**4), gen=g_array(-10**4, 10**4, 2), max_size=10**4, brute_size=30,
    edge=["2\n0 0\n", "3\n10000 -10000 10000\n"],
    hints=["Front total for a cut after k runners is a prefix sum; back total is total - prefix."],
    company="cognizant", **AI,
))


def _v_metro(s):
    r = Reader(s)
    b, q = r.ints(2, 0, 10**6, "balance and q")
    check(1 <= q <= 10**4, "1 <= q <= 10^4.")
    for _ in range(q):
        line = r.line("operation")
        parts = line.split(" ")
        check(len(parts) == 2 and parts[0] in ("R", "T") and parts[1].isdigit(), f"Line {r.i}: expected 'R x' or 'T x'.")
        check(1 <= int(parts[1]) <= 1000, f"Line {r.i}: amount must be 1..1000.")
    r.end()


def _metro(s):
    lines = s.split("\n")
    bal = int(lines[0].split()[0])
    denied = 0
    for line in lines[1:-1]:
        op, x = line.split()
        x = int(x)
        if op == "R":
            bal += x
        elif bal >= x:
            bal -= x
        else:
            denied += 1
    return f"{bal} {denied}"


def _g_metro(r, n):
    ops = [f"{'R' if r.random() < 0.3 else 'T'} {r.randint(1, r.choice([60, 1000]))}" for _ in range(n)]
    return f"{r.randint(0, 200)} {n}\n" + "\n".join(ops) + "\n"


add(Problem(
    slug="metro-card-balance", title="Metro Card Balance", difficulty="easy", topic="Simulation", tags=["Simulation"],
    statement="A metro card starts with balance B. You get q operations in order:\n- `R x`: recharge, add x to the "
              "balance.\n- `T x`: a trip costing x. If the balance is at least x, pay it. Otherwise the gate stays "
              "closed: the trip is DENIED and the balance does not change.\n\nPrint the final balance and the number "
              "of denied trips.",
    input_format="Line 1: B and q.\nNext q lines: an operation.",
    output_format="Two integers: final balance and denied trips.",
    constraints=["0 <= B <= 10^6", "1 <= q <= 10^4", "1 <= x <= 1000"],
    examples=[
        Example("50 4\nT 30\nT 30\nR 20\nT 30\n", "10 1",
                "50 -> 20 after the first trip. The second trip (30) is denied. Recharge -> 40. Last trip -> 10."),
        Example("0 1\nT 5\n", "0 1"),
    ],
    solve=_metro, validate=_v_metro, gen=_g_metro, max_size=10**4, edge=["10 1\nT 10\n", "0 2\nR 1\nT 1\n"],
    hints=["Simulate exactly; a denied trip leaves the balance unchanged."],
    company="accenture", **AI,
))


PW_CHARS = "".join(chr(c) for c in range(33, 127))


def _pw_grade(p):
    score = sum([len(p) >= 8, any(c.islower() for c in p), any(c.isupper() for c in p),
                 any(c.isdigit() for c in p), any(not c.isalnum() for c in p)])
    return "STRONG" if score == 5 else "MEDIUM" if score >= 3 else "WEAK"


def _v_pw(s):
    r = Reader(s)
    t = r.int(1, 1000, "T")
    for _ in range(t):
        r.word(PW_CHARS, 1, 50, "password")
    r.end()


def _g_pw(r, n):
    pools = [LOWER, UPPER, DIGITS, "!@#$%^&*-_?"]
    out = []
    for _ in range(n):
        use = [p for p in pools if r.random() < 0.7] or [LOWER]
        out.append("".join(r.choice(r.choice(use)) for _ in range(r.randint(1, 14))))
    return f"{n}\n" + "\n".join(out) + "\n"


add(Problem(
    slug="password-grader", title="Password Grader", difficulty="easy", topic="Strings", tags=["String"],
    statement="A sign-up form checks five rules:\n1. length is at least 8,\n2. has a lowercase letter,\n3. has an "
              "uppercase letter,\n4. has a digit,\n5. has a special character (anything that is not a letter or a "
              "digit).\n\nPrint `STRONG` if all 5 rules hold, `MEDIUM` if 3 or 4 hold, and `WEAK` otherwise.",
    input_format="Line 1: T.\nNext T lines: one password (printable characters, no spaces).",
    output_format="T lines: STRONG, MEDIUM or WEAK.",
    constraints=["1 <= T <= 1000", "1 <= length <= 50"],
    examples=[
        Example("3\nPrep@2026\nprepforge\nAb1\n", "STRONG\nWEAK\nMEDIUM",
                "prepforge: length + lowercase = 2 rules. Ab1: lowercase, uppercase, digit = 3 rules."),
        Example("1\n!!!!!!!!\n", "WEAK", "Length and special character: 2 rules."),
    ],
    solve=lambda s: "\n".join(_pw_grade(p) for p in s.split("\n")[1:-1]), validate=_v_pw, gen=_g_pw, max_size=1000,
    edge=["1\na\n", "1\naA1!aA1!\n", "1\nAAAAAAA1\n"],
    hints=["Count the rules that hold with five boolean checks."],
    company="capgemini", **AI,
))


def _swing(s):
    a = ints(s)[1:]
    best, day = -1, 0
    for i in range(1, len(a)):
        d = abs(a[i] - a[i - 1])
        if d > best:
            best, day = d, i + 1
    return f"{best} {day}"


add(Problem(
    slug="biggest-temperature-swing", title="Biggest Temperature Swing", difficulty="easy", topic="Arrays",
    tags=["Array"],
    statement="A weather station records one temperature per day. The swing on day i (i >= 2) is the absolute "
              "change from day i-1. Print the biggest swing and the day it happened (days are numbered from 1). If "
              "several days tie, print the EARLIEST.",
    input_format=ARRAY_IN, output_format="Two integers: the swing and the day.",
    constraints=["2 <= n <= 10^4", "-50 <= temperature <= 60"],
    examples=[
        Example("5\n20 25 18 18 30\n", "12 5", "Swings: 5, 7, 0, 12. The biggest is on day 5."),
        Example("3\n10 4 10\n", "6 2", "Days 2 and 3 both swing by 6; the earlier one is day 2."),
    ],
    solve=_swing, validate=v_array(2, 10**4, -50, 60), gen=g_array(-50, 60, 2), max_size=10**4,
    edge=["2\n5 5\n", "2\n-50 60\n"],
    hints=["Use a strict > comparison so ties keep the earlier day."],
    company="tcs", **AI,
))


PRINTABLE = "".join(chr(c) for c in range(32, 127))


def _v_caesar(s):
    r = Reader(s)
    r.int(0, 25, "k")
    t = r.word(PRINTABLE, 1, 10**4, "message")
    check(t == t.strip(), "The message must not start or end with a space.")
    r.end()


def _decode(s):
    lines = s.split("\n")
    k = int(lines[0])
    out = []
    for c in lines[1]:
        if c.islower():
            out.append(chr((ord(c) - 97 - k) % 26 + 97))
        elif c.isupper():
            out.append(chr((ord(c) - 65 - k) % 26 + 65))
        else:
            out.append(c)
    return "".join(out)


def _decode_brute(s):
    lines = s.split("\n")
    k = int(lines[0])
    table = {}
    for alpha in (LOWER, UPPER):
        for i, c in enumerate(alpha):
            table[alpha[(i + k) % 26]] = c
    return "".join(table.get(c, c) for c in lines[1])


def _g_caesar(r, n):
    msg = "".join(r.choice(LOWER + UPPER + DIGITS + "   ,.!?-") for _ in range(n)).strip() or "Z"
    return f"{r.randint(0, 25)}\n{msg}\n"


add(Problem(
    slug="caesar-message-decoder", title="Caesar Message Decoder", difficulty="easy", topic="Strings",
    tags=["String"],
    statement="A message was encoded by shifting every letter k places FORWARD in the alphabet, wrapping around "
              "(with k = 3, `a` -> `d` and `y` -> `b`). Uppercase stays uppercase, lowercase stays lowercase, and "
              "every other character is unchanged. Print the original (decoded) message.",
    input_format="Line 1: k.\nLine 2: the encoded message.",
    output_format="The decoded message.",
    constraints=["0 <= k <= 25", "1 <= length <= 10^4"],
    examples=[
        Example("3\nKhoor, Zruog!\n", "Hello, World!", "Shift each letter 3 places back."),
        Example("1\nab Za 9\n", "za Yz 9", "'a' wraps around to 'z'."),
    ],
    solve=_decode, brute=_decode_brute, validate=_v_caesar, gen=_g_caesar, max_size=10**4,
    edge=["0\nSame text\n", "25\nZz\n"],
    hints=["Decoded letter = (position - k + 26) % 26. Handle the two cases separately."],
    company="infosys", **AI,
))


def _v_tank(s):
    r = Reader(s)
    c, n = r.ints(2, 1, 10**6, "C and n")
    check(n <= 10**4, "n <= 10^4.")
    e = r.ints(n, -1000, 1000, "events")
    check(all(x != 0 for x in e), "Events are never 0.")
    r.end()


def _tank(s):
    v = ints(s)
    cap, ev = v[0], v[2:]
    lvl = over = dry = 0
    for x in ev:
        if x > 0:
            if lvl + x > cap:
                over += 1
            lvl = min(cap, lvl + x)
        else:
            if -x > lvl:
                dry += 1
            lvl = max(0, lvl + x)
    return f"{lvl} {over} {dry}"


add(Problem(
    slug="rooftop-water-tank", title="Rooftop Water Tank", difficulty="easy", topic="Simulation",
    tags=["Simulation"],
    statement="A tank holds at most C litres and starts empty. Each event is a non-zero integer:\n- positive x: pump "
              "in x litres. If the tank would go above C it fills to C, the rest spills, and this counts as an "
              "OVERFLOW event.\n- negative x: residents try to use |x| litres. If the tank has less than |x| they get "
              "only what is there, it becomes 0, and this counts as a DRY event.\n\nPrint the final level, the number "
              "of overflow events and the number of dry events.",
    input_format="Line 1: C and n.\nLine 2: n events.",
    output_format="Three integers: level, overflows, dry events.",
    constraints=["1 <= C <= 10^6", "1 <= n <= 10^4", "-1000 <= event <= 1000, event != 0"],
    examples=[
        Example("10 4\n6 6 -3 -9\n", "0 1 1", "6 -> 10 (overflow, 2 spilled) -> 7 -> 0 (dry: needed 9)."),
        Example("100 2\n50 -50\n", "0 0 0", "Using exactly what is there is not a dry event."),
    ],
    solve=_tank, validate=_v_tank,
    gen=lambda r, n: f"{r.randint(1, r.choice([10, 1000]))} {n}\n{join(r.choice([1, -1]) * r.randint(1, r.choice([10, 1000])) for _ in range(n))}\n",
    max_size=10**4, edge=["1 1\n1\n", "1 1\n2\n", "5 2\n-1 -1\n"],
    hints=["Count the event BEFORE clamping the level."],
    company="wipro", **AI,
))


def _peaks(s):
    a = ints(s)[1:]
    return str(sum(1 for i in range(1, len(a) - 1) if a[i - 1] < a[i] > a[i + 1]))


add(Problem(
    slug="trail-peaks", title="Trail Peaks", difficulty="easy", topic="Arrays", tags=["Array"],
    statement="A hiking trail is described by the heights of n checkpoints in order. A checkpoint is a PEAK if it "
              "is strictly higher than both its neighbours. The first and last checkpoints are never peaks. Print the "
              "number of peaks.",
    input_format=ARRAY_IN, output_format="A single integer.",
    constraints=["1 <= n <= 10^4", "0 <= height <= 10^4"],
    examples=[
        Example("7\n1 3 2 2 5 4 6\n", "2", "3 (between 1 and 2) and 5 (between 2 and 4)."),
        Example("3\n2 2 1\n", "0", "The middle 2 is not STRICTLY higher than the first 2."),
    ],
    solve=_peaks, validate=v_array(1, 10**4, 0, 10**4), gen=g_array(0, 10**4), max_size=10**4,
    edge=["1\n9\n", "2\n1 9\n", "3\n0 1 0\n"],
    hints=["Check every middle position against both neighbours."],
    company="tcs", **AI,
))


def _compress(s):
    t = s.rstrip("\n")
    out, i = [], 0
    while i < len(t):
        j = i
        while j < len(t) and t[j] == t[i]:
            j += 1
        out.append(t[i] + (str(j - i) if j - i > 1 else ""))
        i = j
    return "".join(out)


def _compress_brute(s):
    t = s.rstrip("\n")
    out = ""
    run = 1
    for i in range(1, len(t) + 1):
        if i < len(t) and t[i] == t[i - 1]:
            run += 1
        else:
            out += t[i - 1] + (str(run) if run > 1 else "")
            run = 1
    return out


add(Problem(
    slug="signal-compression", title="Signal Compression", difficulty="easy", topic="Strings", tags=["String"],
    statement="A sensor sends a string of lowercase letters. Compress it: each maximal block of the same letter "
              "becomes the letter followed by the block length, but a block of length 1 is written as just the "
              "letter. Print the compressed string.",
    input_format="A single line: the signal.", output_format="The compressed signal.",
    constraints=["1 <= length <= 10^4"],
    examples=[
        Example("aaabcc\n", "a3bc2", "aaa -> a3, b -> b, cc -> c2."),
        Example("abc\n", "abc"),
        Example("zzzzzzzzzzzz\n", "z12", "Lengths can have more than one digit."),
    ],
    solve=_compress, brute=_compress_brute, validate=v_word(LOWER, 1, 10**4),
    gen=lambda r, n: "".join(r.choice("ab" if r.random() < 0.6 else LOWER) * (r.randint(1, 12) if r.random() < 0.4 else 1)
                             for _ in range(n))[:10**4] + "\n",
    max_size=3000, edge=["a\n", "ab\n", "aaaaaaaaaa\n"],
    hints=["Scan blocks with two indices i and j; append the count only when the block is longer than 1."],
    company="cognizant", **AI,
))


def _seats(s):
    t = s.rstrip("\n")
    return str(sum(1 for i in range(len(t) - 1) if t[i] == t[i + 1] == "0"))


add(Problem(
    slug="adjacent-free-seats", title="Adjacent Free Seats", difficulty="easy", topic="Strings", tags=["String"],
    statement="A cinema row is a string of `0` (free seat) and `1` (taken seat). Two friends want two ADJACENT free "
              "seats. Print the number of different pairs of neighbouring seats they could choose.",
    input_format="A single line: the row.", output_format="A single integer.",
    constraints=["1 <= length <= 10^4"],
    examples=[
        Example("00100\n", "2", "Seats 1-2 and seats 4-5."),
        Example("000\n", "2", "Seats 1-2 and seats 2-3 (pairs may share a seat)."),
        Example("0101\n", "0"),
    ],
    solve=_seats, validate=v_word("01", 1, 10**4),
    gen=lambda r, n: "".join("0" if r.random() < p else "1" for p in [r.random()] for _ in range(n)) + "\n",
    max_size=10**4, edge=["0\n", "1\n", "00\n"],
    hints=["Count positions i where s[i] and s[i+1] are both 0."],
    company="accenture", **AI,
))


def _v_bill(s):
    r = Reader(s)
    n = r.int(1, 10**4, "n")
    a = r.ints(n, 0, 10**6, "amounts")
    r.end()
    check(sum(a) % n == 0, "The total must be divisible by n.")


def _g_bill(r, n):
    a = [r.randint(0, r.choice([100, 10**6])) for _ in range(n)]
    extra = (-sum(a)) % n
    a[r.randrange(n)] += extra
    if max(a) > 10**6:
        a = [x % 1000 for x in a]
        a[0] += (-sum(a)) % n
    return arr(a)


add(Problem(
    slug="trip-bill-split", title="Trip Bill Split", difficulty="easy", topic="Math", tags=["Array", "Math"],
    statement="n friends went on a trip and friend i paid `a[i]`. Everyone should pay an equal share (the total is "
              "always divisible by n). For each friend print `a[i] - share`: positive means they should get money "
              "back, negative means they owe money.",
    input_format=ARRAY_IN, output_format="n space-separated integers.",
    constraints=["1 <= n <= 10^4", "0 <= a[i] <= 10^6", "sum is divisible by n"],
    examples=[
        Example("3\n300 0 150\n", "150 -150 0", "Total 450, share 150."),
        Example("1\n99\n", "0"),
    ],
    solve=lambda s: (lambda a: join(x - sum(a) // len(a) for x in a))(ints(s)[1:]), validate=_v_bill, gen=_g_bill,
    max_size=8000, edge=["2\n0 0\n", "2\n1000000 1000000\n"],
    hints=["share = total / n. Use 64-bit integers for the total (up to 10^10)."],
    company="infosys", **AI,
))


def _droot(x):
    return 0 if x == 0 else 1 + (x - 1) % 9


def _droot_brute(x):
    while x >= 10:
        x = sum(map(int, str(x)))
    return x


add(Problem(
    slug="lucky-digit-root", title="Lucky Digit Root", difficulty="easy", topic="Math", tags=["Math"],
    statement="To get the LUCKY DIGIT of a ticket number, add its digits; if the result has more than one digit, add "
              "its digits again, and repeat until one digit is left. Print the lucky digit of each ticket.",
    input_format="Line 1: T.\nNext T lines: one ticket number N.",
    output_format="T lines: the lucky digit.",
    constraints=["1 <= T <= 10^4", "0 <= N <= 10^18"],
    examples=[
        Example("3\n38\n0\n999999999999999999\n", "2\n0\n9", "3+8 = 11, 1+1 = 2. 18 nines sum to 162 -> 9."),
        Example("1\n7\n", "7"),
    ],
    solve=lambda s: "\n".join(str(_droot(x)) for x in ints(s)[1:]),
    brute=lambda s: "\n".join(str(_droot_brute(x)) for x in ints(s)[1:]),
    validate=lambda s: (lambda r: (lambda t: ([r.int(0, 10**18, "N") for _ in range(t)], r.end()))(r.int(1, 10**4, "T")))(Reader(s)),
    gen=lambda r, n: f"{n}\n" + "".join(f"{r.choice([r.randint(0, 9), r.randint(0, 10**6), r.randint(0, 10**18)])}\n" for _ in range(n)),
    max_size=5000, edge=["1\n1000000000000000000\n", "2\n9\n10\n"],
    hints=["Simulation works. There is also a formula: for N > 0 the answer is 1 + (N - 1) % 9."],
    company="tcs", **AI,
))


def _shelf_ok(c):
    if len(c) != 10 or c[3] != "-" or c[8] != "-":
        return False
    if not all(ch in UPPER for ch in c[:3]) or not all(ch in DIGITS for ch in c[4:8]) or c[9] not in DIGITS:
        return False
    return sum(int(ch) for ch in c[4:8]) % 10 == int(c[9])


def _shelf_brute(c):
    import re
    m = re.fullmatch(r"([A-Z]{3})-([0-9]{4})-([0-9])", c)
    return bool(m) and sum(map(int, m.group(2))) % 10 == int(m.group(3))


def _v_shelf(s):
    r = Reader(s)
    t = r.int(1, 1000, "T")
    for _ in range(t):
        r.word(PW_CHARS, 1, 20, "code")
    r.end()


def _g_shelf(r, n):
    out = []
    for _ in range(n):
        d = [r.randint(0, 9) for _ in range(4)]
        c = "".join(r.choice(UPPER) for _ in range(3)) + "-" + "".join(map(str, d)) + "-" + str(sum(d) % 10)
        k = r.random()
        if k < 0.15:
            c = c[:9] + str((int(c[9]) + r.randint(1, 9)) % 10)
        elif k < 0.3:
            i = r.randrange(len(c))
            c = c[:i] + r.choice(LOWER + DIGITS + UPPER + "-_") + c[i + 1:]
        elif k < 0.4:
            c = c[:r.randint(1, 9)]
        out.append(c)
    return f"{n}\n" + "\n".join(out) + "\n"


add(Problem(
    slug="library-shelf-codes", title="Library Shelf Codes", difficulty="easy", topic="Strings", tags=["String"],
    statement="Every library book has a shelf code like `CSE-2041-7`. A code is VALID only if:\n- it is exactly 3 "
              "uppercase letters, a `-`, 4 digits, a `-`, and 1 check digit (10 characters), and\n- the check digit "
              "equals (sum of the 4 digits) mod 10.\n\nPrint `VALID` or `INVALID` for each code.",
    input_format="Line 1: T.\nNext T lines: one code (printable characters, no spaces).",
    output_format="T lines: VALID or INVALID.",
    constraints=["1 <= T <= 1000", "1 <= length <= 20"],
    examples=[
        Example("4\nCSE-2041-7\nCSE-2041-8\ncse-2041-7\nCSE2041-7\n", "VALID\nINVALID\nINVALID\nINVALID",
                "2+0+4+1 = 7. The second has the wrong check digit, the third uses lowercase, the fourth misses a dash."),
        Example("1\nABC-9999-6\n", "VALID", "9+9+9+9 = 36, 36 mod 10 = 6."),
    ],
    solve=lambda s: "\n".join("VALID" if _shelf_ok(c) else "INVALID" for c in s.split("\n")[1:-1]),
    brute=lambda s: "\n".join("VALID" if _shelf_brute(c) else "INVALID" for c in s.split("\n")[1:-1]),
    validate=_v_shelf, gen=_g_shelf, max_size=1000, brute_chars=10**6,
    edge=["1\nAAA-0000-0\n", "1\nAAA-0000-00\n", "1\n-\n"],
    hints=["Check the length first, then each position, then the check digit."],
    company="capgemini", **AI,
))


def _v_cricket(s):
    r = Reader(s)
    n = r.int(1, 600, "n")
    toks = r.line("balls").split(" ")
    check(len(toks) == n, f"Expected {n} tokens.")
    check(all(t in ("0", "1", "2", "3", "4", "5", "6", "W", "WD", "NB") for t in toks), "Unknown ball token.")
    r.end()


def _cricket(s):
    toks = s.split("\n")[1].split()
    runs = wk = balls = 0
    for t in toks:
        if wk == 10:
            break
        if t in ("WD", "NB"):
            runs += 1
        elif t == "W":
            wk += 1
            balls += 1
        else:
            runs += int(t)
            balls += 1
    return f"{runs}/{wk} {balls // 6}.{balls % 6}"


def _g_cricket(r, n):
    w = r.choice([0.02, 0.08, 0.3])
    toks = [r.choices(["0", "1", "2", "3", "4", "6", "W", "WD", "NB"], [30, 30, 10, 3, 12, 6, w * 100, 4, 2])[0]
            for _ in range(n)]
    return f"{n}\n{join(toks)}\n"


add(Problem(
    slug="cricket-scoreboard", title="Cricket Scoreboard", difficulty="easy", topic="Simulation",
    tags=["Simulation", "String"],
    statement="Ball-by-ball tokens of an innings are given:\n- `0` to `6`: runs off the bat (a legal ball).\n- `W`: a "
              "wicket (a legal ball, no runs).\n- `WD` (wide) and `NB` (no-ball): 1 extra run each, NOT a legal "
              "ball.\n\nThe innings ends immediately at the 10th wicket; ignore any tokens after it. Print the score as "
              "`runs/wickets overs.balls`, where an over is 6 legal balls.",
    input_format="Line 1: n.\nLine 2: n tokens separated by spaces.",
    output_format="runs/wickets overs.balls",
    constraints=["1 <= n <= 600"],
    examples=[
        Example("8\n4 1 WD 0 W 6 NB 2\n", "15/1 1.0",
                "Legal balls: 4, 1, 0, W, 6, 2 = 6 balls = 1 over. Runs: 4+1+1+0+6+1+2 = 15."),
        Example("3\n1 WD 3\n", "5/0 0.2"),
    ],
    solve=_cricket, validate=_v_cricket, gen=_g_cricket, max_size=600,
    edge=["1\nWD\n", "12\nW W W W W W W W W W 6 6\n", "6\n0 0 0 0 0 0\n"],
    hints=["Keep runs, wickets and LEGAL balls separately; stop at the 10th wicket."],
    company="tcs", **AI,
))


def _bright(s):
    v = ints(s)
    n, m = v[0], v[1]
    sums = [sum(v[2 + i * m: 2 + (i + 1) * m]) for i in range(n)]
    best = max(sums)
    return f"{sums.index(best) + 1} {best}"


add(Problem(
    slug="brightest-row", title="Brightest Row of Lamps", difficulty="easy", topic="Matrices", tags=["Matrix"],
    statement="A stage has r rows of c lamps, each with a brightness from 0 to 9. Print the number (1-based) of the "
              "row with the largest total brightness and that total. If several rows tie, print the smallest row "
              "number.",
    input_format="Line 1: r and c.\nNext r lines: c integers each.",
    output_format="Two integers: row number and total.",
    constraints=["1 <= r, c <= 100", "0 <= brightness <= 9"],
    examples=[
        Example("3 3\n1 2 3\n9 0 1\n3 3 0\n", "2 10", "Row totals: 6, 10, 6."),
        Example("2 2\n5 5\n9 1\n", "1 10", "Both rows total 10; the smaller row number wins."),
    ],
    solve=_bright, validate=lambda s: _v_matrix(s, 100, 0, 9),
    gen=lambda r, n: (lambda a, b: f"{a} {b}\n" + "".join(join(r.randint(0, 9) for _ in range(b)) + "\n" for _ in range(a)))(
        r.randint(1, n), r.randint(1, n)),
    max_size=100, edge=["1 1\n0\n", "2 1\n9\n9\n"],
    hints=["Compute each row's sum and keep the first maximum."],
    company="hcltech", **AI,
))


def _v_matrix(s, hi_dim, lo, hi):
    r = Reader(s)
    n, m = r.ints(2, 1, hi_dim, "rows and columns")
    for _ in range(n):
        r.ints(m, lo, hi, "row values")
    r.end()


NOTES = [2000, 500, 200, 100, 50, 20, 10, 5, 2, 1]


def _notes(x):
    c = 0
    for d in NOTES:
        c += x // d
        x %= d
    return c


@lru_cache(None)
def _notes_dp(x):
    return 0 if x == 0 else 1 + min(_notes_dp(x - d) for d in NOTES if d <= x)


add(Problem(
    slug="atm-minimum-notes", title="ATM Minimum Notes", difficulty="easy", topic="Greedy", tags=["Greedy", "Math"],
    statement="An ATM pays out using Indian currency of values 2000, 500, 200, 100, 50, 20, 10, 5, 2 and 1 "
              "(unlimited supply of each). For each requested amount print the MINIMUM number of notes and coins "
              "needed to pay it exactly.",
    input_format="Line 1: T.\nNext T lines: an amount.",
    output_format="T lines: the minimum count.",
    constraints=["1 <= T <= 10^4", "1 <= amount <= 10^9"],
    examples=[
        Example("3\n2768\n1\n4000\n", "8\n1\n2", "2768 = 2000 + 500 + 200 + 50 + 10 + 5 + 2 + 1."),
        Example("1\n99\n", "6", "50 + 20 + 20 + 5 + 2 + 2."),
    ],
    solve=lambda s: "\n".join(str(_notes(x)) for x in ints(s)[1:]),
    brute=lambda s: "\n".join(str(_notes_dp(x)) if x <= 3000 else str(_notes(x)) for x in ints(s)[1:]),
    validate=lambda s: (lambda r: (lambda t: ([r.int(1, 10**9, "amount") for _ in range(t)], r.end()))(r.int(1, 10**4, "T")))(Reader(s)),
    gen=lambda r, n: f"{n}\n" + "".join(f"{r.choice([r.randint(1, 3000), r.randint(1, 10**9)])}\n" for _ in range(n)),
    max_size=5000, brute_size=30, edge=["1\n1000000000\n", "2\n3\n7\n"],
    hints=["For this set of values, always taking the largest value that fits gives the minimum (greedy works)."],
    company="cognizant", **AI,
))


# ========================================================================================= MEDIUM

def _v_intervals(nhi, hi, closed=False):
    def v(s):
        r = Reader(s)
        n = r.int(1, nhi, "n")
        for _ in range(n):
            a, b = r.ints(2, 0, hi, "interval")
            check(a < b, "Each interval needs start < end.")
        r.end()
    return v


def _g_intervals(hi):
    def g(r, n):
        span = r.choice([30, 1000, hi])
        rows = []
        for _ in range(n):
            a = r.randint(0, span - 1)
            rows.append(f"{a} {min(hi, a + r.randint(1, max(1, span // 8)))}")
        return f"{n}\n" + "\n".join(rows) + "\n"
    return g


def _coverage(s):
    v = ints(s)[1:]
    iv = sorted(zip(v[::2], v[1::2]))
    total = longest = 0
    cs, ce = iv[0]
    for a, b in iv[1:] + [(10**18, 10**18)]:
        if a <= ce:
            ce = max(ce, b)
        else:
            total += ce - cs
            longest = max(longest, ce - cs)
            cs, ce = a, b
    return f"{total} {longest}"


def _coverage_brute(s):
    v = ints(s)[1:]
    cov = set()
    for a, b in zip(v[::2], v[1::2]):
        cov.update(range(a, b))
    best = run = 0
    prev = None
    for x in sorted(cov):
        run = run + 1 if prev == x - 1 else 1
        prev = x
        best = max(best, run)
    return f"{len(cov)} {best}"


add(Problem(
    slug="delivery-slot-coverage", title="Delivery Slot Coverage", difficulty="medium", topic="Sorting",
    tags=["Sorting", "Intervals"],
    statement="A delivery hub has n riders. Rider i is on duty during the half-open time slot [s, e) (from minute s "
              "up to, but not including, minute e). Print:\n1. the total number of minutes covered by AT LEAST one "
              "rider, and\n2. the longest continuous stretch of covered minutes.\n\nSlots like [1, 3) and [3, 5) touch, "
              "so together they form one continuous stretch of 4 minutes.",
    input_format="Line 1: n.\nNext n lines: s and e.",
    output_format="Two integers: total covered minutes and the longest stretch.",
    constraints=["1 <= n <= 2000", "0 <= s < e <= 10^6"],
    examples=[
        Example("4\n1 3\n2 5\n7 8\n5 6\n", "6 5", "Covered: [1,6) and [7,8). Total 5 + 1 = 6; longest 5."),
        Example("2\n0 10\n2 3\n", "10 10"),
    ],
    solve=_coverage, brute=_coverage_brute, validate=_v_intervals(2000, 10**6), gen=_g_intervals(10**6),
    max_size=2000, brute_size=8, brute_chars=60, edge=["1\n0 1\n", "2\n0 1\n1 2\n", "2\n0 1\n2 3\n"],
    hints=["Sort slots by start and merge overlapping/touching ones, like merging intervals.",
           "Each merged block adds its length to the total and is a candidate for the longest stretch."],
    company="accenture", **AI,
))


def _calm(s):
    v = ints(s)
    k, a = v[1], v[2:]
    mx, mn = deque(), deque()
    left = best = 0
    for i, x in enumerate(a):
        while mx and a[mx[-1]] <= x:
            mx.pop()
        mx.append(i)
        while mn and a[mn[-1]] >= x:
            mn.pop()
        mn.append(i)
        while a[mx[0]] - a[mn[0]] > k:
            left += 1
            if mx[0] < left:
                mx.popleft()
            if mn[0] < left:
                mn.popleft()
        best = max(best, i - left + 1)
    return str(best)


def _calm_brute(s):
    v = ints(s)
    k, a = v[1], v[2:]
    best = 0
    for i in range(len(a)):
        hi = lo = a[i]
        for j in range(i, len(a)):
            hi, lo = max(hi, a[j]), min(lo, a[j])
            if hi - lo <= k:
                best = max(best, j - i + 1)
    return str(best)


add(Problem(
    slug="calm-market-stretch", title="Calm Market Stretch", difficulty="medium", topic="Sliding Window",
    tags=["Sliding Window", "Monotonic Queue"],
    statement="A share's closing price is recorded for n days. A stretch of consecutive days is CALM if the highest "
              "and lowest price inside it differ by at most k. Print the length of the longest calm stretch.",
    input_format="Line 1: n and k.\nLine 2: n prices.",
    output_format="A single integer.",
    constraints=["1 <= n <= 10^4", "0 <= k <= 10^9", "0 <= price <= 10^9"],
    examples=[
        Example("6 2\n4 6 5 9 8 8\n", "3", "Days 1-3 (4 6 5) or days 4-6 (9 8 8)."),
        Example("4 0\n7 7 7 3\n", "3", "With k = 0 all prices in the stretch must be equal."),
    ],
    solve=_calm, brute=_calm_brute, validate=v_n_k(1, 10**4, 0, 10**9, 0, 10**9),
    gen=lambda r, n: (lambda a: f"{n} {r.choice([0, r.randint(0, 20), r.randint(0, 10**9)])}\n{join(a)}\n")(
        [r.randint(0, 30) for _ in range(n)] if r.random() < 0.6 else rand_arr(r, n, 0, 10**9)),
    max_size=10**4, brute_size=40, edge=["1 0\n5\n", "3 1000000000\n0 1000000000 5\n"],
    hints=["Use a sliding window. You need the window's max and min quickly as it moves.",
           "Two monotonic deques (one for max, one for min) give both in O(1) amortised."],
    company="deloitte", **AI,
))


def _v_counters(s):
    r = Reader(s)
    n, k = r.ints(2, 1, 10**4, "n and k")
    check(k <= 100, "1 <= k <= 100.")
    r.ints(n, 1, 1000, "service times")
    r.end()


def _counters(s):
    v = ints(s)
    n, k, t = v[0], v[1], v[2:]
    heap = [(0, i) for i in range(k)]
    served = [0] * k
    end = 0
    for x in t:
        free, i = heapq.heappop(heap)
        served[i] += 1
        end = max(end, free + x)
        heapq.heappush(heap, (free + x, i))
    return f"{end}\n{join(served)}"


def _counters_brute(s):
    v = ints(s)
    n, k, t = v[0], v[1], v[2:]
    free = [0] * k
    served = [0] * k
    for x in t:
        i = min(range(k), key=lambda j: (free[j], j))
        served[i] += 1
        free[i] += x
    return f"{max(free)}\n{join(served)}"


add(Problem(
    slug="supermarket-checkout-counters", title="Supermarket Checkout Counters", difficulty="medium",
    topic="Heaps", tags=["Heap", "Simulation"],
    statement="k checkout counters (numbered 1..k) open at time 0, all empty. n customers wait in one queue, all "
              "present at time 0; customer i needs `t[i]` minutes at a counter. Customers leave the queue in order. "
              "The next customer always goes to the counter that becomes free EARLIEST; if several are free at the "
              "same time, the one with the SMALLEST number.\n\nPrint the time when the last customer finishes, and "
              "how many customers each counter served.",
    input_format="Line 1: n and k.\nLine 2: n service times.",
    output_format="Line 1: finishing time.\nLine 2: k integers, customers served by counters 1..k.",
    constraints=["1 <= n <= 10^4", "1 <= k <= 100", "1 <= t[i] <= 1000"],
    examples=[
        Example("5 2\n4 2 3 1 5\n", "10\n3 2",
                "C1 takes 4 (free at 4), C2 takes 2 (free at 2). C2 takes 3 (free at 5). C1 takes 1 (free at 5). "
                "Both are free at 5, so the tie goes to C1, which takes 5 and finishes at 10."),
        Example("4 2\n3 1 1 1\n", "3\n1 3",
                "C1 takes 3 minutes. C2 serves the next three customers, finishing at 1, 2 and 3."),
        Example("3 3\n5 1 2\n", "5\n1 1 1"),
    ],
    solve=_counters, brute=_counters_brute, validate=_v_counters,
    gen=lambda r, n: f"{n} {r.randint(1, min(100, max(1, n)))}\n{join(r.randint(1, r.choice([3, 1000])) for _ in range(n))}\n",
    max_size=10**4, brute_size=30, edge=["1 1\n1\n", "1 100\n1000\n", "3 1\n1 2 3\n"],
    hints=["A min-heap of (free time, counter number) picks the right counter in O(log k)."],
    company="infosys", **AI,
))


def _v_budget(s):
    r = Reader(s)
    n, b = r.ints(2, 1, 10**9, "n and B")
    check(n <= 10**4, "n <= 10^4.")
    r.ints(n, 1, 10**4, "costs")
    r.end()


def _budget(s):
    v = ints(s)
    b, a = v[1], v[2:]
    left = total = 0
    best, start = 0, 0
    for i, x in enumerate(a):
        total += x
        while total > b:
            total -= a[left]
            left += 1
        if i - left + 1 > best:
            best, start = i - left + 1, left + 1
    return f"{best} {start}"


def _budget_brute(s):
    v = ints(s)
    b, a = v[1], v[2:]
    best, start = 0, 0
    for i in range(len(a)):
        for j in range(i, len(a)):
            if sum(a[i:j + 1]) <= b and j - i + 1 > best:
                best, start = j - i + 1, i + 1
    return f"{best} {start}"


add(Problem(
    slug="budget-road-trip", title="Budget Road Trip", difficulty="medium", topic="Sliding Window",
    tags=["Sliding Window", "Two Pointers"],
    statement="Cities along a highway are numbered 1..n and staying in city i costs `c[i]` (always positive). You "
              "want to visit as many CONSECUTIVE cities as possible with total cost at most B. Print the maximum "
              "number of cities and the first city of such a trip. If several trips have the maximum length, choose "
              "the one that starts EARLIEST. If no city is affordable, print `0 0`.",
    input_format="Line 1: n and B.\nLine 2: n costs.",
    output_format="Two integers: length and starting city.",
    constraints=["1 <= n <= 10^4", "1 <= B <= 10^9", "1 <= c[i] <= 10^4"],
    examples=[
        Example("6 10\n5 3 4 1 2 8\n", "4 2", "Cities 2-5 cost 3+4+1+2 = 10."),
        Example("2 3\n4 5\n", "0 0"),
    ],
    solve=_budget, brute=_budget_brute, validate=_v_budget,
    gen=lambda r, n: (lambda a: f"{n} {r.randint(1, max(1, sum(a) // r.choice([1, 3, 10])))}\n{join(a)}\n")(
        rand_arr(r, n, 1, r.choice([10, 10**4]))),
    max_size=10**4, brute_size=25, edge=["1 1\n1\n", "1 1\n2\n", "3 1000000000\n1 1 1\n"],
    hints=["All costs are positive, so a two-pointer window works: grow on the right, shrink on the left while "
           "over budget.", "Update the answer only on a STRICTLY longer window to keep the earliest start."],
    company="wipro", **AI,
))


def _bfs_grid(lines, n, m, sx, sy):
    dist = [[-1] * m for _ in range(n)]
    dist[sx][sy] = 0
    q = deque([(sx, sy)])
    while q:
        x, y = q.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < n and 0 <= ny < m and lines[nx][ny] != "#" and dist[nx][ny] < 0:
                dist[nx][ny] = dist[x][y] + 1
                q.append((nx, ny))
    return dist


def _find(lines, ch):
    for i, row in enumerate(lines):
        j = row.find(ch)
        if j >= 0:
            return i, j
    return None


def _v_maze(extra=False):
    def v(s):
        r = Reader(s)
        if extra:
            n, m, k = r.ints(3, 0, 100, "r, c and k")
            check(1 <= n <= 60 and 1 <= m <= 60 and k <= 5, "1 <= r, c <= 60 and 0 <= k <= 5.")
        else:
            n, m = r.ints(2, 1, 100, "rows and columns")
        rows = [r.word(".#SE", m, m, "grid row") for _ in range(n)]
        r.end()
        g = "".join(rows)
        check(g.count("S") == 1 and g.count("E") == 1, "The grid needs exactly one S and one E.")
    return v


def _g_maze(extra=False, cap=100):
    def g(r, n):
        n = min(n, cap)
        a, b = r.randint(1, n), r.randint(1, n)
        if a * b < 2:
            b = 2
        p = r.choice([0.1, 0.25, 0.35, 0.45])
        cells = ["#" if r.random() < p else "." for _ in range(a * b)]
        si, ei = r.sample(range(a * b), 2)
        cells[si], cells[ei] = "S", "E"
        rows = ["".join(cells[i * b:(i + 1) * b]) for i in range(a)]
        head = f"{a} {b} {r.randint(0, 5) if r.random() < 0.8 else 0}" if extra else f"{a} {b}"
        return head + "\n" + "\n".join(rows) + "\n"
    return g


def _maze(s):
    lines = s.split("\n")
    n, m = map(int, lines[0].split())
    g = lines[1:n + 1]
    sx, sy = _find(g, "S")
    ex, ey = _find(g, "E")
    return str(_bfs_grid(g, n, m, sx, sy)[ex][ey])


def _maze_brute(s):
    lines = s.split("\n")
    n, m = map(int, lines[0].split())
    g = lines[1:n + 1]
    sx, sy = _find(g, "S")
    ex, ey = _find(g, "E")
    inf = 10**9
    d = [[inf] * m for _ in range(n)]
    d[sx][sy] = 0
    for _ in range(n * m):  # Bellman-Ford style relaxation
        for x in range(n):
            for y in range(m):
                if g[x][y] == "#" or d[x][y] == inf:
                    continue
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= nx < n and 0 <= ny < m and g[nx][ny] != "#":
                        d[nx][ny] = min(d[nx][ny], d[x][y] + 1)
    return str(d[ex][ey] if d[ex][ey] < inf else -1)


add(Problem(
    slug="warehouse-robot-route", title="Warehouse Robot Route", difficulty="medium", topic="Graphs",
    tags=["BFS", "Matrix", "Shortest Path"],
    statement="A warehouse floor is a grid. `.` is free, `#` is a shelf (blocked), `S` is the robot's start and `E` "
              "is the packing desk. Each move goes one cell up, down, left or right onto a non-shelf cell. Print the "
              "minimum number of moves from S to E, or `-1` if E cannot be reached.",
    input_format="Line 1: r and c.\nNext r lines: the grid.",
    output_format="A single integer.",
    constraints=["1 <= r, c <= 100", "Exactly one S and one E."],
    examples=[
        Example("3 4\nS.#.\n..#E\n....\n", "6", "One shortest path: down, down, right, right, right, up."),
        Example("1 3\nS#E\n", "-1", "The shelf blocks the only way."),
    ],
    solve=_maze, brute=_maze_brute, validate=_v_maze(), gen=_g_maze(), max_size=100, brute_size=6, brute_chars=50,
    edge=["1 2\nSE\n", "2 2\nS#\n#E\n"],
    hints=["Breadth-first search from S finds the minimum number of moves on an unweighted grid."],
    company="cognizant", **AI,
))


def _lr(s):
    t = s.rstrip("\n")
    first = {0: -1}
    bal = best = 0
    for i, c in enumerate(t):
        bal += 1 if c == "L" else -1
        if bal in first:
            best = max(best, i - first[bal])
        else:
            first[bal] = i
    return str(best)


def _lr_brute(s):
    t = s.rstrip("\n")
    return str(max([0] + [j - i for i in range(len(t)) for j in range(i + 1, len(t) + 1)
                          if t[i:j].count("L") * 2 == j - i]))


add(Problem(
    slug="balanced-dance-line", title="Balanced Dance Line", difficulty="medium", topic="Hashing",
    tags=["Prefix Sum", "Hash Table"],
    statement="Dancers stand in a line; each faces left (`L`) or right (`R`). A choreographer wants the longest "
              "CONTIGUOUS group with exactly as many `L` dancers as `R` dancers. Print its length (0 if none).",
    input_format="A single line of L and R characters.", output_format="A single integer.",
    constraints=["1 <= length <= 10^4"],
    examples=[
        Example("LLRLRRR\n", "6", "LLRLRR (first six) has 3 L and 3 R."),
        Example("LLL\n", "0"),
    ],
    solve=_lr, brute=_lr_brute, validate=v_word("LR", 1, 10**4),
    gen=lambda r, n: "".join("L" if r.random() < p else "R" for p in [r.choice([0.5, 0.6, 0.3])] for _ in range(n)) + "\n",
    max_size=10**4, brute_size=40, edge=["L\n", "LR\n", "RRLL\n"],
    hints=["Count L as +1 and R as -1. A balanced group is a part where the running sum returns to an earlier value.",
           "Store the FIRST index of each running sum in a hash map."],
    company="tcs", **AI,
))


def _pairs_div(s):
    v = ints(s)
    k, a = v[1], v[2:]
    c = Counter()
    total = 0
    for x in a:
        total += c[(-x) % k]
        c[x % k] += 1
    return str(total)


add(Problem(
    slug="exam-hall-pairs", title="Exam Hall Pairs", difficulty="medium", topic="Hashing",
    tags=["Hash Table", "Math"],
    statement="An invigilator pairs students for a group task. Students i and j (i < j) make a GOOD pair if the sum "
              "of their roll numbers is divisible by k. Count the good pairs. The answer can exceed 32 bits.",
    input_format="Line 1: n and k.\nLine 2: n roll numbers.",
    output_format="A single integer.",
    constraints=["1 <= n <= 10^4", "1 <= k <= 100", "1 <= roll number <= 10^9"],
    examples=[
        Example("5 3\n1 2 3 4 5\n", "4", "(1,2), (1,5), (2,4), (4,5) - sums 3, 6, 6, 9."),
        Example("3 1\n7 8 9\n", "3", "Every sum is divisible by 1."),
    ],
    solve=_pairs_div,
    brute=lambda s: (lambda v: str(sum(1 for x, y in combinations(v[2:], 2) if (x + y) % v[1] == 0)))(ints(s)),
    validate=v_n_k(1, 10**4, 1, 100, 1, 10**9),
    gen=lambda r, n: f"{n} {r.randint(1, 100)}\n{join(rand_arr(r, n, 1, 10**9))}\n", max_size=10**4, brute_size=40,
    edge=["1 2\n2\n", "4 2\n2 4 6 8\n"],
    hints=["Only x mod k matters. A value with remainder r pairs with remainders (k - r) mod k.",
           "Count remainders as you scan so each pair is counted once."],
    company="infosys", **AI,
))


def _nearest_cheaper(s):
    a = ints(s)[1:]
    n = len(a)
    res = [None] * n
    st = []
    for i in range(n):
        while st and a[st[-1]] >= a[i]:
            st.pop()
        if st:
            res[i] = i - st[-1]
        st.append(i)
    st = []
    for i in range(n - 1, -1, -1):
        while st and a[st[-1]] >= a[i]:
            st.pop()
        if st:
            d = st[-1] - i
            res[i] = d if res[i] is None else min(res[i], d)
        st.append(i)
    return join(-1 if x is None else x for x in res)


def _nearest_cheaper_brute(s):
    a = ints(s)[1:]
    out = []
    for i in range(len(a)):
        ds = [abs(i - j) for j in range(len(a)) if a[j] < a[i]]
        out.append(min(ds) if ds else -1)
    return join(out)


add(Problem(
    slug="nearest-cheaper-shop", title="Nearest Cheaper Shop", difficulty="medium", topic="Stack",
    tags=["Monotonic Stack", "Array"],
    statement="n tea shops stand in a row and shop i sells tea for `p[i]`. For every shop, print the distance to the "
              "NEAREST shop (on either side) that sells STRICTLY cheaper tea. The distance between shops i and j is "
              "|i - j|. Print -1 if no shop is cheaper.",
    input_format=ARRAY_IN, output_format="n space-separated integers.",
    constraints=["1 <= n <= 10^4", "1 <= p[i] <= 10^9"],
    examples=[
        Example("5\n4 2 5 1 3\n", "1 2 1 -1 1", "Shop 2 (price 2): the nearest cheaper one is shop 4 (price 1), "
                "distance 2."),
        Example("3\n7 7 7\n", "-1 -1 -1", "Equal prices are not cheaper."),
    ],
    solve=_nearest_cheaper, brute=_nearest_cheaper_brute, validate=v_array(1, 10**4, 1, 10**9),
    gen=g_array(1, 10**9), max_size=10**4, brute_size=40, edge=["1\n5\n", "2\n1 2\n", "4\n1 5 5 1\n"],
    hints=["Find the nearest strictly smaller element on the left and on the right separately with a monotonic stack.",
           "The answer is the smaller of the two distances."],
    company="capgemini", **AI,
))


def _exact(s):
    v = ints(s)
    t, a = v[1], v[2:]
    left = total = cnt = 0
    for i, x in enumerate(a):
        total += x
        while total > t:
            total -= a[left]
            left += 1
        if total == t:
            cnt += 1
    return str(cnt)


add(Problem(
    slug="exact-length-playlists", title="Exact-Length Playlists", difficulty="medium", topic="Sliding Window",
    tags=["Two Pointers", "Sliding Window"],
    statement="A radio host has n songs in a fixed order; song i lasts `d[i]` seconds (always positive). A show must "
              "play a block of CONSECUTIVE songs whose total length is exactly T seconds. Count how many different "
              "blocks work.",
    input_format="Line 1: n and T.\nLine 2: n song lengths.",
    output_format="A single integer.",
    constraints=["1 <= n <= 10^4", "1 <= T <= 10^9", "1 <= d[i] <= 1000"],
    examples=[
        Example("6 7\n3 4 2 5 2 3\n", "3", "Songs 1-2 (3+4), songs 3-4 (2+5) and songs 4-5 (5+2)."),
        Example("3 2\n1 1 1\n", "2", "Songs 1-2 and songs 2-3."),
    ],
    solve=_exact,
    brute=lambda s: (lambda v: str(sum(1 for i in range(v[0]) for j in range(i + 1, v[0] + 1) if sum(v[2 + i:2 + j]) == v[1])))(ints(s)),
    validate=v_n_k(1, 10**4, 1, 10**9, 1, 1000, "T"),
    gen=lambda r, n: _g_exact(r, n),
    max_size=10**4, brute_size=30, edge=["1 5\n5\n", "1 5\n4\n", "4 2\n1 1 1 1\n"],
    hints=["All lengths are positive, so for each right end there is at most one window with sum exactly T.",
           "Move the left pointer while the sum is too big."],
    company="hcltech", **AI,
))


def _g_exact(r, n):
    a = rand_arr(r, n, 1, r.choice([3, 1000]))
    i = r.randrange(n)
    j = r.randint(i + 1, n)
    t = sum(a[i:j]) if r.random() < 0.85 else r.randint(1, 50)
    return f"{n} {t}\n{join(a)}\n"


def _v_ugraph(nhi, mhi):
    def v(s):
        r = Reader(s)
        n, m = r.ints(2, 0, max(nhi, mhi), "n and m")
        check(2 <= n <= nhi and 0 <= m <= mhi, f"2 <= n <= {nhi} and 0 <= m <= {mhi}.")
        seen = set()
        for _ in range(m):
            u, w = r.ints(2, 1, n, "edge")
            check(u != w, "No self loops.")
            key = (min(u, w), max(u, w))
            check(key not in seen, "No repeated roads.")
            seen.add(key)
        r.end()
    return v


def _g_ugraph(r, n, mmax, extra_cols=None):
    n = max(2, n)
    m = r.randint(0, min(mmax, n * (n - 1) // 2, n * r.choice([1, 2, 3])))
    edges = set()
    while len(edges) < m:
        u, w = r.randint(1, n), r.randint(1, n)
        if u != w:
            edges.add((min(u, w), max(u, w)))
    rows = []
    for u, w in edges:
        a, b = (u, w) if r.random() < 0.5 else (w, u)
        rows.append(f"{a} {b}" + (f" {extra_cols(r)}" if extra_cols else ""))
    r.shuffle(rows)
    return n, rows


def _routes(s):
    v = ints(s)
    n, m = v[0], v[1]
    adj = [[] for _ in range(n + 1)]
    for i in range(m):
        a, b = v[2 + 2 * i], v[3 + 2 * i]
        adj[a].append(b)
        adj[b].append(a)
    dist = [-1] * (n + 1)
    ways = [0] * (n + 1)
    dist[1], ways[1] = 0, 1
    q = deque([1])
    while q:
        x = q.popleft()
        for y in adj[x]:
            if dist[y] < 0:
                dist[y] = dist[x] + 1
                ways[y] = ways[x]
                q.append(y)
            elif dist[y] == dist[x] + 1:
                ways[y] = (ways[y] + ways[x]) % MOD
    return f"{dist[n]} {ways[n] % MOD}" if dist[n] >= 0 else "-1 0"


def _routes_brute(s):
    v = ints(s)
    n, m = v[0], v[1]
    adj = [[] for _ in range(n + 1)]
    for i in range(m):
        a, b = v[2 + 2 * i], v[3 + 2 * i]
        adj[a].append(b)
        adj[b].append(a)
    lens = Counter()

    def dfs(x, seen, d):
        if x == n:
            lens[d] += 1
            return
        for y in adj[x]:
            if y not in seen:
                seen.add(y)
                dfs(y, seen, d + 1)
                seen.discard(y)
    dfs(1, {1}, 0)
    if not lens:
        return "-1 0"
    d = min(lens)
    return f"{d} {lens[d] % MOD}"


add(Problem(
    slug="metro-shortest-routes", title="Metro Shortest Routes", difficulty="medium", topic="Graphs",
    tags=["BFS", "Graph", "Counting"],
    statement="A metro map has n stations (1..n) and m two-way tracks; each track takes one stop to travel. Print "
              "the minimum number of stops from station 1 to station n, and HOW MANY different shortest routes "
              "exist (modulo 10^9 + 7). If station n cannot be reached, print `-1 0`.",
    input_format="Line 1: n and m.\nNext m lines: u v (a track between u and v).",
    output_format="Two integers: the distance and the number of shortest routes.",
    constraints=["2 <= n <= 10^4", "0 <= m <= 2 * 10^4", "No self loops or repeated tracks."],
    examples=[
        Example("4 4\n1 2\n1 3\n2 4\n3 4\n", "2 2", "1-2-4 and 1-3-4."),
        Example("3 1\n1 2\n", "-1 0"),
    ],
    solve=_routes, brute=_routes_brute, validate=_v_ugraph(10**4, 2 * 10**4),
    gen=lambda r, n: (lambda nm: f"{nm[0]} {len(nm[1])}\n" + "".join(e + "\n" for e in nm[1]))(_g_ugraph(r, n, 2 * 10**4)),
    max_size=5000, brute_size=7, brute_chars=60, edge=["2 1\n1 2\n", "2 0\n"],
    hints=["BFS from station 1. When you reach y from x with dist[y] == dist[x] + 1, add ways[x] to ways[y]."],
    company="accenture", **AI,
))


def _ovens(s):
    t = ints(s)[1:]
    total = sum(t)
    bits = 1
    for x in t:
        bits |= bits << x
    best = total
    for a in range(total // 2, -1, -1):
        if bits >> a & 1:
            best = total - a
            break
    return str(best)


def _ovens_brute(s):
    t = ints(s)[1:]
    n = len(t)
    return str(min(max(sum(t[i] for i in range(n) if m >> i & 1), sum(t[i] for i in range(n) if not m >> i & 1))
                   for m in range(1 << n)))


add(Problem(
    slug="two-oven-bakery", title="Two-Oven Bakery", difficulty="medium", topic="Dynamic Programming",
    tags=["Dynamic Programming", "Subset Sum"],
    statement="A bakery has n trays; tray i needs `t[i]` minutes. It has two identical ovens. Each tray goes into one "
              "oven, and each oven bakes its trays one after another. Both ovens start at time 0. Print the minimum "
              "time at which ALL trays are done.",
    input_format=ARRAY_IN, output_format="A single integer.",
    constraints=["1 <= n <= 40", "1 <= t[i] <= 500"],
    examples=[
        Example("5\n3 1 4 2 2\n", "6", "Oven A: 4 + 2 = 6. Oven B: 3 + 1 + 2 = 6."),
        Example("2\n10 1\n", "10"),
    ],
    solve=_ovens, brute=_ovens_brute, validate=v_array(1, 40, 1, 500),
    gen=lambda r, n: arr([r.randint(1, r.choice([10, 500])) for _ in range(n)]), max_size=40, brute_size=12,
    brute_chars=50, edge=["1\n500\n", "3\n5 5 10\n"],
    hints=["You want one oven's total as close to half of the sum as possible.",
           "Subset-sum DP: which totals can one oven reach? (sum <= 20000)"],
    company="cognizant", **AI,
))


def _v_chain(s):
    r = Reader(s)
    n = r.int(1, 10**4, "n")
    w = r.line("words").split(" ")
    check(len(w) == n and all(1 <= len(x) <= 10 and all(c in LOWER for c in x) for x in w),
          f"Expected {n} lowercase words (1..10 letters) separated by single spaces.")
    r.end()


def _chain(s):
    w = s.split("\n")[1].split()
    best_end = [0] * 26
    for x in w:
        cur = best_end[ord(x[0]) - 97] + 1
        e = ord(x[-1]) - 97
        best_end[e] = max(best_end[e], cur)
    return str(max(best_end))


def _chain_brute(s):
    w = s.split("\n")[1].split()
    dp = []
    for i, x in enumerate(w):
        dp.append(1 + max([dp[j] for j in range(i) if w[j][-1] == x[0]], default=0))
    return str(max(dp))


add(Problem(
    slug="word-chain-game", title="Word Chain Game", difficulty="medium", topic="Dynamic Programming",
    tags=["Dynamic Programming", "String"],
    statement="Players called out n words in order. Pick some of them, KEEPING their order, so that each picked word "
              "starts with the last letter of the previously picked word. Print the largest number of words you can "
              "pick.",
    input_format="Line 1: n.\nLine 2: n lowercase words.",
    output_format="A single integer.",
    constraints=["1 <= n <= 10^4", "1 <= word length <= 10"],
    examples=[
        Example("5\napple egg tiger goat rat\n", "3", "apple -> egg -> goat."),
        Example("3\nab cd ef\n", "1"),
    ],
    solve=_chain, brute=_chain_brute, validate=_v_chain,
    gen=lambda r, n: f"{n}\n" + join("".join(r.choice("abcd" if r.random() < 0.7 else LOWER) for _ in range(r.randint(1, 6))) for _ in range(n)) + "\n",
    max_size=10**4, brute_size=40, edge=["1\na\n", "3\naa aa aa\n"],
    hints=["Only first and last letters matter. Keep, for each letter, the longest chain ending with that letter."],
    company="tcs", **AI,
))


def _groups(s):
    v = ints(s)
    n, m = v[0], v[1]
    parent = list(range(n + 1))
    size = [1] * (n + 1)

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for i in range(m):
        a, b = find(v[2 + 2 * i]), find(v[3 + 2 * i])
        if a != b:
            if size[a] < size[b]:
                a, b = b, a
            parent[b] = a
            size[a] += size[b]
    roots = {find(x) for x in range(1, n + 1)}
    return f"{len(roots)} {max(size[x] for x in roots)}"


def _groups_brute(s):
    v = ints(s)
    n, m = v[0], v[1]
    adj = {x: set() for x in range(1, n + 1)}
    for i in range(m):
        a, b = v[2 + 2 * i], v[3 + 2 * i]
        adj[a].add(b)
        adj[b].add(a)
    seen, comps = set(), []
    for x in adj:
        if x not in seen:
            stack, c = [x], 0
            seen.add(x)
            while stack:
                y = stack.pop()
                c += 1
                for z in adj[y] - seen:
                    seen.add(z)
                    stack.append(z)
            comps.append(c)
    return f"{len(comps)} {max(comps)}"


def _v_pairs_graph(s):
    r = Reader(s)
    n, m = r.ints(2, 0, 2 * 10**4, "n and m")
    check(1 <= n <= 10**4 and m <= 2 * 10**4, "1 <= n <= 10^4 and 0 <= m <= 2*10^4.")
    for _ in range(m):
        r.ints(2, 1, n, "pair")
    r.end()


add(Problem(
    slug="hostel-study-groups", title="Hostel Study Groups", difficulty="medium", topic="Graphs",
    tags=["Union Find", "Graph"],
    statement="n students (1..n) live in a hostel. Each line `a b` says a and b study together. Study partners of "
              "partners are in the same group (the relation is transitive). A pair may repeat, and `a a` is allowed "
              "(it changes nothing). Print the number of groups and the size of the largest group.",
    input_format="Line 1: n and m.\nNext m lines: a b.",
    output_format="Two integers: number of groups and largest group size.",
    constraints=["1 <= n <= 10^4", "0 <= m <= 2 * 10^4"],
    examples=[
        Example("6 4\n1 2\n2 3\n4 5\n3 1\n", "3 3", "Groups {1,2,3}, {4,5}, {6}."),
        Example("3 0\n", "3 1"),
    ],
    solve=_groups, brute=_groups_brute, validate=_v_pairs_graph,
    gen=lambda r, n: (lambda m: f"{n} {m}\n" + "".join(f"{r.randint(1, n)} {r.randint(1, n)}\n" for _ in range(m)))(
        r.randint(0, min(2 * 10**4, n * r.choice([0.5, 1, 2])).__int__())),
    max_size=10**4, edge=["1 0\n", "1 1\n1 1\n", "2 2\n1 2\n2 1\n"],
    hints=["Union-Find (disjoint set union) merges groups in almost O(1) each; track group sizes at the roots."],
    company="wipro", **AI,
))


def _calib(s):
    a = sorted(ints(s)[1:])
    x = a[(len(a) - 1) // 2]
    return f"{x} {sum(abs(v - x) for v in a)}"


def _calib_brute(s):
    a = ints(s)[1:]
    best = None
    # the cost is convex and piecewise linear with corners at the readings, so its smallest minimiser is a reading
    for x in sorted(set(a)):
        c = sum(abs(v - x) for v in a)
        if best is None or c < best[1]:
            best = (x, c)
    return f"{best[0]} {best[1]}"


add(Problem(
    slug="sensor-calibration", title="Sensor Calibration", difficulty="medium", topic="Sorting",
    tags=["Sorting", "Math", "Median"],
    statement="n sensors report readings `a[i]`. An engineer sets ONE integer reference value x and the calibration "
              "cost is the sum of |a[i] - x| over all sensors. Print the x with the minimum cost (if several x give "
              "the minimum, the SMALLEST such x) and that cost. The cost can exceed 32 bits.",
    input_format=ARRAY_IN, output_format="Two integers: x and the minimum cost.",
    constraints=["1 <= n <= 10^4", "-10^9 <= a[i] <= 10^9"],
    examples=[
        Example("3\n1 9 4\n", "4 8", "|1-4| + |9-4| + |4-4| = 8."),
        Example("4\n1 2 8 9\n", "2 14", "Any x from 2 to 8 costs 14; the smallest is 2."),
    ],
    solve=_calib, brute=_calib_brute, validate=v_array(1, 10**4, -10**9, 10**9),
    gen=lambda r, n: arr(rand_arr(r, n, -10**9, 10**9) if r.random() < 0.6 else [r.randint(-20, 20) for _ in range(n)]),
    max_size=10**4, brute_size=8, brute_chars=40, edge=["1\n-1000000000\n", "2\n5 5\n"],
    hints=["The sum of absolute differences is smallest at a median.",
           "For even n, every x between the two middle values is optimal; take the lower middle value."],
    company="deloitte", **AI,
))


def _v_rect(s):
    r = Reader(s)
    n, m = r.ints(2, 1, 200, "rows and columns")
    for _ in range(n):
        r.ints(m, -1000, 1000, "row values")
    q = r.int(1, 10**4, "q")
    for _ in range(q):
        a, b, c, d = r.ints(4, 1, 200, "query")
        check(a <= c <= n and b <= d <= m, "Each query needs 1 <= r1 <= r2 <= rows and 1 <= c1 <= c2 <= columns.")
    r.end()


def _rect(s):
    lines = s.split("\n")
    n, m = map(int, lines[0].split())
    P = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n):
        row = ints(lines[1 + i])
        for j in range(m):
            P[i + 1][j + 1] = row[j] + P[i][j + 1] + P[i + 1][j] - P[i][j]
    q = int(lines[1 + n])
    out = []
    for k in range(q):
        a, b, c, d = ints(lines[2 + n + k])
        out.append(P[c][d] - P[a - 1][d] - P[c][b - 1] + P[a - 1][b - 1])
    return "\n".join(map(str, out))


def _rect_brute(s):
    lines = s.split("\n")
    n, m = map(int, lines[0].split())
    g = [ints(lines[1 + i]) for i in range(n)]
    q = int(lines[1 + n])
    out = []
    for k in range(q):
        a, b, c, d = ints(lines[2 + n + k])
        out.append(sum(g[i][j] for i in range(a - 1, c) for j in range(b - 1, d)))
    return "\n".join(map(str, out))


def _g_rect(r, n):
    a, b = r.randint(1, min(n, 200)), r.randint(1, min(n, 200))
    q = r.randint(1, max(1, min(10**4, n * 5)))
    rows = "".join(join(r.randint(-1000, 1000) for _ in range(b)) + "\n" for _ in range(a))
    qs = []
    for _ in range(q):
        r1, r2 = sorted((r.randint(1, a), r.randint(1, a)))
        c1, c2 = sorted((r.randint(1, b), r.randint(1, b)))
        qs.append(f"{r1} {c1} {r2} {c2}")
    return f"{a} {b}\n{rows}{q}\n" + "\n".join(qs) + "\n"


add(Problem(
    slug="farm-plot-yield-queries", title="Farm Plot Yield Queries", difficulty="medium", topic="Prefix Sum",
    tags=["Prefix Sum", "Matrix"],
    statement="A farm is a grid of r x c plots; plot (i, j) has a yield (losses are negative). Answer q queries: "
              "each gives a rectangle by its top-left plot (r1, c1) and bottom-right plot (r2, c2), 1-based and "
              "inclusive. Print the total yield inside each rectangle. Answer every query in O(1).",
    input_format="Line 1: r and c.\nNext r lines: c integers.\nNext line: q.\nNext q lines: r1 c1 r2 c2.",
    output_format="q lines: the rectangle totals.",
    constraints=["1 <= r, c <= 200", "-1000 <= yield <= 1000", "1 <= q <= 10^4"],
    examples=[
        Example("3 3\n1 2 3\n4 5 6\n7 8 9\n2\n1 1 2 2\n2 2 3 3\n", "12\n28", "1+2+4+5 = 12. 5+6+8+9 = 28."),
        Example("1 1\n-7\n1\n1 1 1 1\n", "-7"),
    ],
    solve=_rect, brute=_rect_brute, validate=_v_rect, gen=_g_rect, max_size=200, brute_size=6,
    edge=["2 2\n1000 1000\n1000 1000\n1\n1 1 2 2\n"],
    hints=["Build a 2D prefix sum P where P[i][j] = sum of the rectangle (1,1)..(i,j).",
           "Inclusion-exclusion: P[r2][c2] - P[r1-1][c2] - P[r2][c1-1] + P[r1-1][c1-1]."],
    company="hcltech", **AI,
))


def _rotation(s):
    a, b = s.split("\n")[:2]
    if len(a) != len(b):
        return "-1"
    i = (a + a).find(b)
    return str(i if 0 <= i < len(a) else (0 if a == b else -1))


def _rotation_brute(s):
    a, b = s.split("\n")[:2]
    if len(a) != len(b):
        return "-1"
    return str(next((k for k in range(len(a)) if a[k:] + a[:k] == b), -1))


def _g_rotation(r, n):
    k = r.choice([1, 2, 26])
    a = "".join(r.choice(LOWER[:k]) for _ in range(n))
    if r.random() < 0.4 and n % 2 == 0 and n >= 2:
        a = a[:n // 2] * 2
    s = r.randrange(n)
    b = a[s:] + a[:s]
    if r.random() < 0.3:
        i = r.randrange(n)
        b = b[:i] + r.choice(LOWER[:k]) + b[i + 1:]
    return f"{a}\n{b}\n"


add(Problem(
    slug="rotating-name-board", title="Rotating Name Board", difficulty="medium", topic="Strings",
    tags=["String", "String Matching"],
    statement="An LED board shows the word s and keeps rotating it LEFT one letter at a time (`abcd` -> `bcda` -> "
              "`cdab` ...). Print the smallest number of rotations k >= 0 after which the board shows t, or `-1` if it "
              "never does.",
    input_format="Line 1: s.\nLine 2: t.\nBoth are lowercase letters.",
    output_format="A single integer.",
    constraints=["1 <= |s|, |t| <= 10^4"],
    examples=[
        Example("abcde\ncdeab\n", "2"),
        Example("abab\nbaba\n", "1"),
        Example("abc\nacb\n", "-1"),
    ],
    solve=_rotation, brute=_rotation_brute, validate=lambda s: _v_two_lower(s, 10**4), gen=_g_rotation,
    max_size=10**4, brute_size=30, edge=["a\na\n", "aaaa\naaaa\n", "ab\nabc\n"],
    hints=["t is a rotation of s exactly when |s| = |t| and t occurs inside s + s.",
           "The first position where it occurs is the answer (use KMP or a built-in find)."],
    company="infosys", **AI,
))


def _v_two_lower(s, hi):
    r = Reader(s)
    r.word(LOWER, 1, hi, "s")
    r.word(LOWER, 1, hi, "t")
    r.end()


def _tiles(s):
    c = ints(s)[1:]
    n = len(c)
    dp = [0] * n
    for i in range(n):
        dp[i] = c[i] + (0 if i == 0 else min(dp[j] for j in range(max(0, i - 3), i)))
    return str(dp[-1])


def _tiles_brute(s):
    c = ints(s)[1:]
    n = len(c)

    @lru_cache(None)
    def f(i):
        if i == n - 1:
            return c[i]
        return c[i] + min(f(j) for j in range(i + 1, min(n, i + 4)))
    return str(f(0))


add(Problem(
    slug="temple-stair-jumps", title="Temple Stair Jumps", difficulty="medium", topic="Dynamic Programming",
    tags=["Dynamic Programming"],
    statement="A temple path has n tiles in a row; stepping on tile i costs `c[i]` energy. You start ON tile 1 and must "
              "end ON tile n. Each jump moves forward 1, 2 or 3 tiles. Print the minimum total energy, counting every "
              "tile you step on (including the first and the last).",
    input_format=ARRAY_IN, output_format="A single integer.",
    constraints=["1 <= n <= 10^4", "0 <= c[i] <= 10^4"],
    examples=[
        Example("6\n1 100 100 1 100 1\n", "3", "1 -> tile 4 (cost 1) -> tile 6 (cost 1): 1 + 1 + 1."),
        Example("1\n7\n", "7", "Start and end on the same tile."),
    ],
    solve=_tiles, brute=_tiles_brute, validate=v_array(1, 10**4, 0, 10**4), gen=g_array(0, 10**4), max_size=10**4,
    brute_size=40, edge=["2\n0 0\n", "4\n5 9 9 5\n"],
    hints=["dp[i] = c[i] + min(dp[i-1], dp[i-2], dp[i-3])."],
    company="capgemini", **AI,
))


def _visitors(s):
    v = ints(s)[1:]
    ev = []
    for a, b in zip(v[::2], v[1::2]):
        ev.append((a, 1))
        ev.append((b, -1))
    ev.sort(key=lambda e: (e[0], e[1]))  # leaving (-1) before arriving (+1) at the same time
    cur = best = 0
    when = 0
    for t, d in ev:
        cur += d
        if cur > best:
            best, when = cur, t
    return f"{best} {when}"


def _visitors_brute(s):
    v = ints(s)[1:]
    iv = list(zip(v[::2], v[1::2]))
    best, when = 0, 0
    # the count only goes up at an arrival minute, so the earliest maximum is at one of them
    for t in sorted({a for a, _ in iv}):
        c = sum(1 for a, b in iv if a <= t < b)
        if c > best:
            best, when = c, t
    return f"{best} {when}"


add(Problem(
    slug="museum-peak-visitors", title="Museum Peak Visitors", difficulty="medium", topic="Sorting",
    tags=["Sorting", "Sweep Line"],
    statement="Visitor i is inside the museum during [in, out): present from minute `in` up to, but not including, "
              "minute `out`. So someone leaving at minute 10 and someone arriving at minute 10 are never inside "
              "together. Print the maximum number of visitors inside at the same time, and the EARLIEST minute when "
              "that maximum is reached.",
    input_format="Line 1: n.\nNext n lines: in and out.",
    output_format="Two integers: the maximum and the earliest minute.",
    constraints=["1 <= n <= 2000", "0 <= in < out <= 10^6"],
    examples=[
        Example("4\n1 5\n2 4\n4 8\n3 6\n", "3 3", "At minute 3, visitors 1, 2 and 4 are inside."),
        Example("2\n0 10\n10 20\n", "1 0", "They never overlap."),
    ],
    solve=_visitors, brute=_visitors_brute, validate=_v_intervals(2000, 10**6), gen=_g_intervals(10**6),
    max_size=2000, brute_size=8, brute_chars=60, edge=["1\n5 6\n", "3\n1 2\n1 2\n1 2\n"],
    hints=["Turn every visit into two events (+1 at in, -1 at out), sort by time, and process -1 before +1 at the "
           "same minute."],
    company="deloitte", **AI,
))


def _wild(s):
    t = s.rstrip("\n")
    dp = [1]
    for c in t:
        nd = [0] * (len(dp) + 1)
        for b, w in enumerate(dp):
            if not w:
                continue
            if c in "(?":
                nd[b + 1] = (nd[b + 1] + w) % MOD
            if c in ")?" and b > 0:
                nd[b - 1] = (nd[b - 1] + w) % MOD
        dp = nd
    return str(dp[0] % MOD)


def _wild_brute(s):
    t = s.rstrip("\n")
    q = [i for i, c in enumerate(t) if c == "?"]
    cnt = 0
    for mask in range(1 << len(q)):
        u = list(t)
        for k, i in enumerate(q):
            u[i] = "(" if mask >> k & 1 else ")"
        bal = 0
        ok = True
        for c in u:
            bal += 1 if c == "(" else -1
            if bal < 0:
                ok = False
                break
        cnt += ok and bal == 0
    return str(cnt % MOD)


add(Problem(
    slug="smudged-brackets", title="Smudged Brackets", difficulty="medium", topic="Dynamic Programming",
    tags=["Dynamic Programming", "String"],
    statement="An old notebook has a bracket sequence where some characters are smudged and shown as `?`. Each `?` "
              "was either `(` or `)`. Count how many ways to fill in the `?` give a BALANCED sequence (every prefix "
              "has at least as many `(` as `)`, and the totals are equal). Print the count modulo 10^9 + 7.",
    input_format="A single line of (, ) and ? characters.", output_format="A single integer.",
    constraints=["1 <= length <= 500"],
    examples=[
        Example("(??)\n", "2", "(()) and ()()."),
        Example("??\n", "1", "Only ()."),
        Example(")?\n", "0"),
    ],
    solve=_wild, brute=_wild_brute, validate=v_word("()?", 1, 500),
    gen=lambda r, n: "".join(r.choice("??()" if r.random() < 0.6 else "()?") for _ in range(n if n % 2 == 0 or r.random() < 0.3 else n + 1))[:500] + "\n",
    max_size=500, brute_size=14, brute_chars=18, edge=["?\n", "()\n", "????????\n"],
    hints=["dp[b] = number of ways to reach the current position with b more '(' than ')'.",
           "Never let b go below 0. The answer is dp[0] at the end."],
    company="tcs", **AI,
))


def _v_ledger(s):
    r = Reader(s)
    q = r.int(1, 10**4, "q")
    last = None
    for _ in range(q):
        parts = r.line("operation").split(" ")
        check(parts[0] in ("ADD", "SELL", "QUERY"), f"Line {r.i}: unknown operation.")
        need = 2 if parts[0] == "QUERY" else 3
        check(len(parts) == need, f"Line {r.i}: wrong number of fields.")
        check(1 <= len(parts[1]) <= 10 and all(c in LOWER for c in parts[1]), f"Line {r.i}: item names are lowercase.")
        if need == 3:
            check(parts[2].isdigit() and 1 <= int(parts[2]) <= 10**6, f"Line {r.i}: quantity must be 1..10^6.")
        last = parts[0]
    check(last == "QUERY", "The last operation must be a QUERY.")
    r.end()


def _ledger(s):
    stock = Counter()
    out = []
    for line in s.split("\n")[1:-1]:
        p = line.split()
        if p[0] == "ADD":
            stock[p[1]] += int(p[2])
        elif p[0] == "SELL":
            if stock[p[1]] >= int(p[2]):
                stock[p[1]] -= int(p[2])
            else:
                out.append(f"ERROR {p[1]}")
        else:
            out.append(str(stock[p[1]]))
    return "\n".join(out)


def _g_ledger(r, n):
    items = ["".join(r.choice(LOWER) for _ in range(r.randint(1, 6))) for _ in range(r.randint(1, 8))]
    ops = []
    for _ in range(n - 1):
        it = r.choice(items)
        k = r.random()
        if k < 0.4:
            ops.append(f"ADD {it} {r.randint(1, r.choice([10, 10**6]))}")
        elif k < 0.75:
            ops.append(f"SELL {it} {r.randint(1, r.choice([10, 10**6]))}")
        else:
            ops.append(f"QUERY {it}")
    ops.append(f"QUERY {r.choice(items)}")
    return f"{len(ops)}\n" + "\n".join(ops) + "\n"


add(Problem(
    slug="kirana-stock-ledger", title="Kirana Stock Ledger", difficulty="medium", topic="Hashing",
    tags=["Hash Table", "Simulation"],
    statement="A kirana store tracks stock with q operations:\n- `ADD item x`: x units arrive.\n- `SELL item x`: sell x "
              "units. If fewer than x are in stock, the sale is refused: print `ERROR item` and change nothing.\n- "
              "`QUERY item`: print the current stock (0 for an item never added).\n\nThe last operation is always a "
              "QUERY. Totals can exceed 32 bits.",
    input_format="Line 1: q.\nNext q lines: an operation.",
    output_format="One line per QUERY and per refused SELL, in order.",
    constraints=["1 <= q <= 10^4", "1 <= x <= 10^6", "Item names: 1 to 10 lowercase letters."],
    examples=[
        Example("6\nADD rice 10\nSELL rice 4\nSELL dal 1\nQUERY rice\nSELL rice 7\nQUERY dal\n",
                "ERROR dal\n6\nERROR rice\n0", "rice: 10 -> 6; selling 7 more is refused. dal was never added."),
        Example("1\nQUERY tea\n", "0"),
    ],
    solve=_ledger, validate=_v_ledger, gen=_g_ledger, max_size=6000,
    edge=["2\nADD a 1000000\nQUERY a\n", "3\nADD a 5\nSELL a 5\nQUERY a\n"],
    hints=["A hash map from item name to quantity is all you need. Selling exactly the stock is allowed."],
    company="accenture", **AI,
))


# =========================================================================================== HARD

def _breaker(s):
    lines = s.split("\n")
    n, m, k = map(int, lines[0].split())
    g = lines[1:n + 1]
    sx, sy = _find(g, "S")
    ex, ey = _find(g, "E")
    best = [[k + 1] * m for _ in range(n)]  # fewest walls used to reach a cell at a given distance layer
    best[sx][sy] = 0
    q = deque([(sx, sy, 0, 0)])
    seen = {(sx, sy, 0)}
    while q:
        x, y, used, d = q.popleft()
        if (x, y) == (ex, ey):
            return str(d)
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < n and 0 <= ny < m:
                nu = used + (g[nx][ny] == "#")
                if nu <= k and (nx, ny, nu) not in seen:
                    seen.add((nx, ny, nu))
                    q.append((nx, ny, nu, d + 1))
    return "-1"


def _breaker_brute(s):
    lines = s.split("\n")
    n, m, k = map(int, lines[0].split())
    g = [list(x) for x in lines[1:n + 1]]
    walls = [(i, j) for i in range(n) for j in range(m) if g[i][j] == "#"]
    best = -1
    for c in range(0, min(k, len(walls)) + 1):
        for sub in combinations(walls, c):
            h = [row[:] for row in g]
            for i, j in sub:
                h[i][j] = "."
            d = int(_maze(f"{n} {m}\n" + "\n".join("".join(row) for row in h) + "\n"))
            if d >= 0 and (best < 0 or d < best):
                best = d
    return str(best)


add(Problem(
    slug="warehouse-wall-breaker", title="Warehouse Wall Breaker", difficulty="hard", topic="Graphs",
    tags=["BFS", "Matrix", "State Space"],
    statement="A delivery robot moves in a warehouse grid (`.` free, `#` wall, `S` start, `E` target) one cell up, "
              "down, left or right per move. It carries a drill and may move INTO a wall cell (breaking it) at most k "
              "times in total. Print the minimum number of moves from S to E, or `-1` if impossible.",
    input_format="Line 1: r, c and k.\nNext r lines: the grid.",
    output_format="A single integer.",
    constraints=["1 <= r, c <= 60", "0 <= k <= 5", "Exactly one S and one E."],
    examples=[
        Example("3 3 1\nS#E\n.#.\n...\n", "2", "Break the wall between S and E: right, right."),
        Example("3 3 0\nS#E\n.#.\n...\n", "6", "Without breaking: down, down, right, right, up, up."),
        Example("1 3 0\nS#E\n", "-1"),
    ],
    solve=_breaker, brute=_breaker_brute, validate=_v_maze(extra=True), gen=_g_maze(extra=True, cap=60),
    max_size=60, brute_size=4, brute_chars=30, edge=["1 2 0\nSE\n", "1 5 2\nS###E\n", "1 5 3\nS###E\n"],
    hints=["A normal BFS state (row, col) is not enough: add 'walls broken so far' to the state.",
           "BFS over (row, col, used) with used <= k still finds the minimum number of moves."],
    company="nvidia", **AI,
))


def _v_coupons(s):
    r = Reader(s)
    n, m, c = r.ints(3, 0, 3000, "n, m and c")
    check(2 <= n <= 1000 and 0 <= m <= 3000 and c <= 3, "2 <= n <= 1000, 0 <= m <= 3000, 0 <= c <= 3.")
    for _ in range(m):
        u, v, w = r.ints(3, 1, 10**6, "road")
        check(u <= n and v <= n and u != v, "Roads join two different cities in 1..n.")
    r.end()


def _coupons(s):
    vals = ints(s)
    n, m, c = vals[:3]
    adj = [[] for _ in range(n + 1)]
    for i in range(m):
        u, v, w = vals[3 + 3 * i: 6 + 3 * i]
        adj[u].append((v, w))
        adj[v].append((u, w))
    dist = {}
    pq = [(0, 1, 0)]
    while pq:
        d, x, used = heapq.heappop(pq)
        if (x, used) in dist:
            continue
        dist[(x, used)] = d
        if x == n:
            return str(d)
        for y, w in adj[x]:
            if (y, used) not in dist:
                heapq.heappush(pq, (d + w, y, used))
            if used < c and (y, used + 1) not in dist:
                heapq.heappush(pq, (d, y, used + 1))
    return "-1"


def _coupons_brute(s):
    vals = ints(s)
    n, m, c = vals[:3]
    edges = [tuple(vals[3 + 3 * i: 6 + 3 * i]) for i in range(m)]
    inf = float("inf")
    d = [[inf] * (c + 1) for _ in range(n + 1)]
    d[1][0] = 0
    for _ in range(n * (c + 1) + 1):
        for u, v, w in edges:
            for a, b in ((u, v), (v, u)):
                for k in range(c + 1):
                    if d[a][k] < inf:
                        d[b][k] = min(d[b][k], d[a][k] + w)
                        if k < c:
                            d[b][k + 1] = min(d[b][k + 1], d[a][k])
    best = min(d[n])
    return str(-1 if best == inf else best)


def _g_coupons(r, n):
    nn, rows = _g_ugraph(r, n, 3000, extra_cols=lambda rr: rr.randint(1, rr.choice([10, 10**6])))
    return f"{nn} {len(rows)} {r.randint(0, 3)}\n" + "".join(x + "\n" for x in rows)


add(Problem(
    slug="toll-free-coupons", title="Toll-Free Coupons", difficulty="hard", topic="Graphs",
    tags=["Dijkstra", "Shortest Path", "State Space"],
    statement="n cities (1..n) are joined by m two-way roads; road `u v w` costs w in tolls. You hold c coupons; each "
              "coupon makes ONE road on your trip toll-free (one coupon per road). Print the minimum total toll to "
              "travel from city 1 to city n, or `-1` if city n cannot be reached.",
    input_format="Line 1: n, m and c.\nNext m lines: u v w.",
    output_format="A single integer.",
    constraints=["2 <= n <= 1000", "0 <= m <= 3000", "0 <= c <= 3", "1 <= w <= 10^6"],
    examples=[
        Example("4 4 1\n1 2 5\n2 4 5\n1 3 1\n3 4 20\n", "1", "Take 1-3 (toll 1) and use the coupon on 3-4."),
        Example("4 4 0\n1 2 5\n2 4 5\n1 3 1\n3 4 20\n", "10", "No coupon: 1-2-4 costs 10."),
        Example("3 1 2\n1 2 7\n", "-1"),
    ],
    solve=_coupons, brute=_coupons_brute, validate=_v_coupons, gen=_g_coupons, max_size=1000, brute_size=6,
    brute_chars=80, edge=["2 1 0\n1 2 1000000\n", "2 1 3\n1 2 9\n"],
    hints=["Run Dijkstra on states (city, coupons used). From each state you can pay for the road or use a coupon."],
    company="nvidia", **AI,
))


def _v_jobs(s):
    r = Reader(s)
    n = r.int(1, 2000, "n")
    for _ in range(n):
        a, b, p = r.ints(3, 0, 10**9, "booking")
        check(a < b and p >= 1, "Each booking needs start < end and profit >= 1.")
    r.end()


def _jobs(s):
    v = ints(s)[1:]
    jobs = sorted(zip(v[1::3], v[0::3], v[2::3]))  # by end
    ends = [e for e, _, _ in jobs]
    dp = [0] * (len(jobs) + 1)
    for i, (e, st, p) in enumerate(jobs):
        j = _last_end_leq(ends, st, i)
        dp[i + 1] = max(dp[i], dp[j] + p)
    return str(dp[-1])


def _last_end_leq(ends, st, i):
    lo, hi = 0, i
    while lo < hi:
        mid = (lo + hi) // 2
        if ends[mid] <= st:
            lo = mid + 1
        else:
            hi = mid
    return lo


def _jobs_brute(s):
    v = ints(s)[1:]
    jobs = list(zip(v[0::3], v[1::3], v[2::3]))
    best = 0
    for mask in range(1 << len(jobs)):
        pick = sorted(jobs[i] for i in range(len(jobs)) if mask >> i & 1)
        if all(pick[i][1] <= pick[i + 1][0] for i in range(len(pick) - 1)):
            best = max(best, sum(p for _, _, p in pick))
    return str(best)


def _g_jobs(r, n):
    span = r.choice([20, 1000, 10**9])
    rows = []
    for _ in range(n):
        a = r.randint(0, span - 1)
        rows.append(f"{a} {min(10**9, a + r.randint(1, max(1, span // 5)))} {r.randint(1, r.choice([10, 10**4]))}")
    return f"{n}\n" + "\n".join(rows) + "\n"


add(Problem(
    slug="studio-booking-profit", title="Studio Booking Profit", difficulty="hard", topic="Dynamic Programming",
    tags=["Dynamic Programming", "Binary Search", "Intervals"],
    statement="A recording studio receives n booking requests. Request i uses the studio during [start, end) and pays "
              "`profit`. Accepted bookings must not overlap, but one may start exactly when another ends. Print the "
              "maximum total profit. The answer can exceed 32 bits.",
    input_format="Line 1: n.\nNext n lines: start end profit.",
    output_format="A single integer.",
    constraints=["1 <= n <= 2000", "0 <= start < end <= 10^9", "1 <= profit <= 10^4"],
    examples=[
        Example("4\n1 3 50\n2 4 10\n3 5 40\n3 6 70\n", "120", "Bookings [1,3) and [3,6): 50 + 70."),
        Example("3\n1 2 5\n1 2 7\n1 2 6\n", "7", "They all overlap; take the best one."),
    ],
    solve=_jobs, brute=_jobs_brute, validate=_v_jobs, gen=_g_jobs, max_size=2000, brute_size=10, brute_chars=90,
    edge=["1\n0 1000000000 10000\n", "2\n0 5 1\n5 10 1\n"],
    hints=["Sort by end time. dp[i] = best profit using the first i bookings.",
           "For booking i, binary-search the last booking that ends at or before it starts."],
    company="deloitte", **AI,
))


def _min_insert(s):
    t = s.rstrip("\n")
    n = len(t)
    dp = [0] * n  # dp[j] = min insertions for t[i..j]
    for i in range(n - 2, -1, -1):
        prev_diag = 0  # dp_old[i+1][j-1]
        for j in range(i + 1, n):
            old = dp[j]
            dp[j] = prev_diag if t[i] == t[j] else 1 + min(dp[j], dp[j - 1])
            prev_diag = old
    return str(dp[n - 1] if n else 0)


def _min_insert_brute(s):
    t = s.rstrip("\n")
    u = t[::-1]
    n = len(t)
    L = [[0] * (n + 1) for _ in range(n + 1)]
    for i in range(n):
        for j in range(n):
            L[i + 1][j + 1] = L[i][j] + 1 if t[i] == u[j] else max(L[i][j + 1], L[i + 1][j])
    return str(n - L[n][n])


add(Problem(
    slug="festival-banner-palindrome", title="Festival Banner Palindrome", difficulty="hard",
    topic="Dynamic Programming", tags=["Dynamic Programming", "String"],
    statement="A festival banner shows a word. The organisers want it to read the same forwards and backwards. They "
              "can INSERT letters anywhere (never remove or change). Print the minimum number of insertions needed.",
    input_format="A single line: the word (lowercase letters).", output_format="A single integer.",
    constraints=["1 <= length <= 500"],
    examples=[
        Example("abcd\n", "3", "Insert c, b, a at the end: abcdcba."),
        Example("racecar\n", "0"),
        Example("ab\n", "1", "aba or bab."),
    ],
    solve=_min_insert, brute=_min_insert_brute, validate=v_word(LOWER, 1, 500),
    gen=lambda r, n: "".join(r.choice(LOWER[:r.choice([2, 3, 26])]) for _ in range(n)) + "\n",
    max_size=500, brute_size=30, edge=["a\n", "aa\n", "abcba\n"],
    hints=["dp[i][j] = minimum insertions for the part from i to j. Equal ends: dp[i+1][j-1]. "
           "Otherwise 1 + min(dp[i+1][j], dp[i][j-1]).",
           "Equivalent: length minus the longest palindromic subsequence."],
    company="infosys", **AI,
))


def _bridges(s):
    v = ints(s)
    n, m = v[0], v[1]
    adj = [[] for _ in range(n + 1)]
    for i in range(m):
        a, b = v[2 + 2 * i], v[3 + 2 * i]
        adj[a].append((b, i))
        adj[b].append((a, i))
    tin = [0] * (n + 1)
    low = [0] * (n + 1)
    timer = 1
    count = 0
    for root in range(1, n + 1):
        if tin[root]:
            continue
        tin[root] = low[root] = timer
        timer += 1
        stack = [(root, -1, 0)]
        while stack:
            x, pe, idx = stack.pop()
            if idx < len(adj[x]):
                stack.append((x, pe, idx + 1))
                y, e = adj[x][idx]
                if e == pe:
                    continue
                if tin[y]:
                    low[x] = min(low[x], tin[y])
                else:
                    tin[y] = low[y] = timer
                    timer += 1
                    stack.append((y, e, 0))
            else:
                if stack:
                    p = stack[-1][0]
                    low[p] = min(low[p], low[x])
                    if low[x] > tin[p]:
                        count += 1
    return str(count)


def _bridges_brute(s):
    v = ints(s)
    n, m = v[0], v[1]
    edges = [(v[2 + 2 * i], v[3 + 2 * i]) for i in range(m)]

    def comps(skip):
        parent = list(range(n + 1))

        def f(x):
            while parent[x] != x:
                x = parent[x]
            return x
        for i, (a, b) in enumerate(edges):
            if i != skip:
                parent[f(a)] = f(b)
        return len({f(x) for x in range(1, n + 1)})
    base = comps(-1)
    return str(sum(1 for i in range(m) if comps(i) > base))


add(Problem(
    slug="critical-village-roads", title="Critical Village Roads", difficulty="hard", topic="Graphs",
    tags=["Graph", "DFS", "Bridges"],
    statement="n villages (1..n) are joined by m two-way roads (no road joins a village to itself and no two roads "
              "join the same pair). A road is CRITICAL if closing it alone would split some group of villages that "
              "can currently reach each other. Print the number of critical roads.",
    input_format="Line 1: n and m.\nNext m lines: u v.",
    output_format="A single integer.",
    constraints=["2 <= n <= 5000", "0 <= m <= 10^4"],
    examples=[
        Example("5 5\n1 2\n2 3\n3 1\n3 4\n4 5\n", "2", "Roads 3-4 and 4-5. The triangle 1-2-3 has alternatives."),
        Example("3 3\n1 2\n2 3\n3 1\n", "0"),
    ],
    solve=_bridges, brute=_bridges_brute, validate=_v_ugraph(5000, 10**4),
    gen=lambda r, n: (lambda nm: f"{nm[0]} {len(nm[1])}\n" + "".join(e + "\n" for e in nm[1]))(_g_ugraph(r, n, 10**4)),
    max_size=5000, brute_size=10, edge=["2 0\n", "2 1\n1 2\n"],
    hints=["Tarjan's bridge algorithm: DFS entry times and low-links. Edge (p, x) is a bridge if low[x] > tin[p].",
           "Use an iterative DFS (or raise the recursion limit) - the graph can be a long path."],
    company="nvidia", **AI,
))


def _exactly_k(s):
    v = ints(s)
    k, a = v[1], v[2:]

    def at_most(kk):
        if kk < 0:
            return 0
        c = Counter()
        left = res = 0
        for i, x in enumerate(a):
            c[x] += 1
            while len(c) > kk:
                c[a[left]] -= 1
                if not c[a[left]]:
                    del c[a[left]]
                left += 1
            res += i - left + 1
        return res
    return str(at_most(k) - at_most(k - 1))


add(Problem(
    slug="ice-cream-flavour-mix", title="Ice-Cream Flavour Mix", difficulty="hard", topic="Sliding Window",
    tags=["Sliding Window", "Hash Table", "Counting"],
    statement="An ice-cream counter has n tubs in a row; tub i has flavour `f[i]`. A customer picks a block of "
              "CONSECUTIVE tubs. Count the blocks that contain EXACTLY k different flavours. The answer can exceed 32 "
              "bits.",
    input_format="Line 1: n and k.\nLine 2: n flavour ids.",
    output_format="A single integer.",
    constraints=["1 <= k <= n <= 10^4", "1 <= f[i] <= 10^9"],
    examples=[
        Example("5 2\n1 2 1 2 3\n", "7", "[1,2] [2,1] [1,2] [2,3] [1,2,1] [2,1,2] [1,2,1,2]."),
        Example("5 3\n1 2 1 3 4\n", "3", "[1,2,1,3] [2,1,3] [1,3,4]."),
    ],
    solve=_exactly_k,
    brute=lambda s: (lambda v: str(sum(1 for i in range(v[0]) for j in range(i + 1, v[0] + 1) if len(set(v[2 + i:2 + j])) == v[1])))(ints(s)),
    validate=lambda s: _v_k_le_n(s),
    gen=lambda r, n: (lambda a: f"{n} {r.randint(1, max(1, min(n, len(set(a)) + 1)))}\n{join(a)}\n")(
        [r.randint(1, r.choice([2, 4, 10])) if r.random() < 0.8 else r.randint(1, 10**9) for _ in range(n)]),
    max_size=10**4, brute_size=30, edge=["1 1\n5\n", "3 3\n1 1 1\n"],
    hints=["exactly(k) = atMost(k) - atMost(k - 1).",
           "atMost(k) with a sliding window: for each right end, add the number of valid left ends."],
    company="nvidia", **AI,
))


def _v_k_le_n(s):
    r = Reader(s)
    n, k = r.ints(2, 1, 10**4, "n and k")
    check(k <= n, "k must be at most n.")
    r.ints(n, 1, 10**9, "flavours")
    r.end()


def _v_tree(s):
    r = Reader(s)
    n = r.int(1, 10**4, "n")
    parent = list(range(n + 1))

    def f(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for _ in range(n - 1):
        u, v, w = r.ints(3, 1, 10**4, "edge")
        check(u <= n and v <= n, "Nodes are numbered 1..n.")
        check(f(u) != f(v), "The edges must form a tree (no cycles).")
        parent[f(u)] = f(v)
    r.end()


def _g_tree(r, n):
    rows = []
    for v in range(2, n + 1):
        u = r.randint(max(1, v - r.choice([1, 3, v])), v - 1)
        rows.append((u, v) if r.random() < 0.5 else (v, u))
    perm = list(range(1, n + 1))
    r.shuffle(perm)
    r.shuffle(rows)
    return f"{n}\n" + "".join(f"{perm[a - 1]} {perm[b - 1]} {r.randint(1, r.choice([10, 10**4]))}\n" for a, b in rows)


def _far(adj, n, src):
    dist = [-1] * (n + 1)
    dist[src] = 0
    st = [src]
    while st:
        x = st.pop()
        for y, w in adj[x]:
            if dist[y] < 0:
                dist[y] = dist[x] + w
                st.append(y)
    return dist


def _diameter(s):
    v = ints(s)
    n = v[0]
    adj = [[] for _ in range(n + 1)]
    for i in range(n - 1):
        a, b, w = v[1 + 3 * i: 4 + 3 * i]
        adj[a].append((b, w))
        adj[b].append((a, w))
    d = _far(adj, n, 1)
    far = max(range(1, n + 1), key=lambda x: d[x])
    return str(max(_far(adj, n, far)[1:]))


def _diameter_brute(s):
    v = ints(s)
    n = v[0]
    adj = [[] for _ in range(n + 1)]
    for i in range(n - 1):
        a, b, w = v[1 + 3 * i: 4 + 3 * i]
        adj[a].append((b, w))
        adj[b].append((a, w))
    return str(max(max(_far(adj, n, x)[1:]) for x in range(1, n + 1)))


add(Problem(
    slug="pipeline-longest-leak-path", title="Longest Pipeline Path", difficulty="hard", topic="Trees",
    tags=["Tree", "DFS", "Diameter"],
    statement="A town's water pipeline is a tree: n junctions (1..n) joined by n - 1 pipes, pipe `u v w` having length "
              "w. Engineers want the two junctions that are FARTHEST apart along the pipes. Print that distance.",
    input_format="Line 1: n.\nNext n - 1 lines: u v w.",
    output_format="A single integer.",
    constraints=["1 <= n <= 10^4", "1 <= w <= 10^4", "The pipes form a tree."],
    examples=[
        Example("5\n1 2 3\n2 3 4\n2 4 6\n4 5 2\n", "12", "Junction 3 to junction 5: 4 + 6 + 2 = 12."),
        Example("1\n", "0", "A single junction."),
    ],
    solve=_diameter, brute=_diameter_brute, validate=_v_tree, gen=_g_tree, max_size=8000, brute_size=20,
    edge=["2\n1 2 10000\n", "3\n1 2 1\n1 3 1\n"],
    hints=["Two passes: the farthest node from any start is one end of the longest path; the farthest node from IT "
           "gives the answer.", "Use an iterative DFS/BFS; a recursive one can overflow the stack on a long chain."],
    company="godrej", **AI,
))


def _lis_count(s):
    a = ints(s)[1:]
    n = len(a)
    ln = [1] * n
    cnt = [1] * n
    for i in range(n):
        for j in range(i):
            if a[j] < a[i]:
                if ln[j] + 1 > ln[i]:
                    ln[i], cnt[i] = ln[j] + 1, cnt[j]
                elif ln[j] + 1 == ln[i]:
                    cnt[i] = (cnt[i] + cnt[j]) % MOD
    best = max(ln)
    return f"{best} {sum(c for l, c in zip(ln, cnt) if l == best) % MOD}"


def _lis_count_brute(s):
    a = ints(s)[1:]
    n = len(a)
    c = Counter()
    for mask in range(1, 1 << n):
        seq = [a[i] for i in range(n) if mask >> i & 1]
        if all(seq[i] < seq[i + 1] for i in range(len(seq) - 1)):
            c[len(seq)] += 1
    best = max(c)
    return f"{best} {c[best] % MOD}"


add(Problem(
    slug="rising-rank-sequences", title="Rising Rank Sequences", difficulty="hard", topic="Dynamic Programming",
    tags=["Dynamic Programming", "Counting"],
    statement="A student's test ranks over n weeks are given (smaller is not important here - just the numbers). A "
              "RISING sequence picks some weeks in order whose numbers are STRICTLY increasing. Print the length of "
              "the longest rising sequence and how many different longest rising sequences exist (two sequences are "
              "different if they use a different set of weeks), modulo 10^9 + 7.",
    input_format=ARRAY_IN, output_format="Two integers: length and count.",
    constraints=["1 <= n <= 800", "-10^6 <= value <= 10^6"],
    examples=[
        Example("5\n1 3 5 4 7\n", "4 2", "1 3 5 7 and 1 3 4 7."),
        Example("5\n2 2 2 2 2\n", "1 5", "Each single week is a longest rising sequence."),
    ],
    solve=_lis_count, brute=_lis_count_brute, validate=v_array(1, 800, -10**6, 10**6),
    gen=lambda r, n: arr(rand_arr(r, n, -10**6, 10**6) if r.random() < 0.5 else [r.randint(1, 6) for _ in range(n)]),
    max_size=800, brute_size=13, brute_chars=30, edge=["1\n0\n", "3\n1 2 3\n"],
    hints=["For each i keep (length of the longest rising sequence ending at i, number of such sequences).",
           "When a[j] < a[i]: a longer length replaces the count; an equal length adds to it."],
    company="nvidia", **AI,
))


def _kth_dist(s):
    v = ints(s)
    k, a = v[1], sorted(v[2:])
    lo, hi = 0, a[-1] - a[0]
    while lo < hi:
        mid = (lo + hi) // 2
        cnt = 0
        j = 0
        for i in range(len(a)):
            while a[i] - a[j] > mid:
                j += 1
            cnt += i - j
        if cnt >= k:
            hi = mid
        else:
            lo = mid + 1
    return str(lo)


def _v_kth_dist(s):
    r = Reader(s)
    n, k = r.ints(2, 1, 5 * 10**7, "n and k")
    check(2 <= n <= 10**4 and k <= n * (n - 1) // 2, "2 <= n <= 10^4 and 1 <= k <= n(n-1)/2.")
    r.ints(n, 0, 10**9, "values")
    r.end()


add(Problem(
    slug="rival-players-kth-gap", title="Rival Players: K-th Smallest Gap", difficulty="hard",
    topic="Binary Search", tags=["Binary Search", "Two Pointers", "Sorting"],
    statement="n chess players have ratings `a[i]`. For every pair of different players (i < j) the GAP is |a[i] - "
              "a[j]|. Out of all n(n-1)/2 gaps, print the k-th smallest (counting repeated gaps separately).",
    input_format="Line 1: n and k.\nLine 2: n ratings.",
    output_format="A single integer.",
    constraints=["2 <= n <= 10^4", "1 <= k <= n(n-1)/2", "0 <= a[i] <= 10^9"],
    examples=[
        Example("3 1\n1 3 1\n", "0", "Gaps: 2, 0, 2. The smallest is 0."),
        Example("4 5\n1 6 1 4\n", "5", "Gaps sorted: 0 2 3 3 5 5."),
    ],
    solve=_kth_dist,
    brute=lambda s: (lambda v: str(sorted(abs(x - y) for x, y in combinations(v[2:], 2))[v[1] - 1]))(ints(s)),
    validate=_v_kth_dist,
    gen=lambda r, n: (lambda nn: f"{nn} {r.randint(1, nn * (nn - 1) // 2)}\n{join(rand_arr(r, nn, 0, r.choice([20, 10**9])))}\n")(max(2, n)),
    max_size=10**4, brute_size=40, edge=["2 1\n0 1000000000\n", "3 3\n5 5 5\n"],
    hints=["Binary-search the answer g: count pairs with gap <= g using two pointers on the sorted array.",
           "The smallest g with count >= k is the answer."],
    company="nvidia", **AI,
))


def _v_project(s):
    r = Reader(s)
    n, m = r.ints(2, 0, 5000, "n and m")
    check(1 <= n <= 2000 and m <= 5000, "1 <= n <= 2000 and 0 <= m <= 5000.")
    r.ints(n, 1, 1000, "durations")
    for _ in range(m):
        a, b = r.ints(2, 1, n, "dependency")
    r.end()


def _project(s):
    v = ints(s)
    n, m = v[0], v[1]
    dur = v[2:2 + n]
    adj = [[] for _ in range(n)]
    indeg = [0] * n
    for i in range(m):
        a, b = v[2 + n + 2 * i] - 1, v[3 + n + 2 * i] - 1
        adj[b].append(a)
        indeg[a] += 1
    finish = dur[:]
    q = deque(i for i in range(n) if indeg[i] == 0)
    done = 0
    start = [0] * n
    while q:
        x = q.popleft()
        done += 1
        finish[x] = start[x] + dur[x]
        for y in adj[x]:
            start[y] = max(start[y], finish[x])
            indeg[y] -= 1
            if indeg[y] == 0:
                q.append(y)
    return str(max(finish) if done == n else -1)


def _project_brute(s):
    v = ints(s)
    n, m = v[0], v[1]
    dur = v[2:2 + n]
    deps = [(v[2 + n + 2 * i] - 1, v[3 + n + 2 * i] - 1) for i in range(m)]
    if any(a == b for a, b in deps):
        return "-1"
    fin = dur[:]
    for _ in range(n + 1):
        changed = False
        for a, b in deps:
            if fin[b] + dur[a] > fin[a]:
                fin[a] = fin[b] + dur[a]
                changed = True
        if not changed:
            return str(max(fin))
    return "-1"  # still changing after n rounds -> cycle


def _g_project(r, n):
    m = r.randint(0, min(5000, n * 2))
    order = list(range(1, n + 1))
    r.shuffle(order)
    rank = {x: i for i, x in enumerate(order)}
    cyc = r.random() < 0.3
    rows = []
    for _ in range(m):
        a, b = r.randint(1, n), r.randint(1, n)
        if not cyc:
            if a == b:
                continue
            if rank[a] < rank[b]:
                a, b = b, a
        rows.append(f"{a} {b}")
    return f"{n} {len(rows)}\n{join(r.randint(1, r.choice([5, 1000])) for _ in range(n))}\n" + "".join(x + "\n" for x in rows)


add(Problem(
    slug="hackathon-project-plan", title="Hackathon Project Plan", difficulty="hard", topic="Graphs",
    tags=["Topological Sort", "DAG", "Dynamic Programming"],
    statement="A hackathon project has n tasks (1..n); task i takes `d[i]` hours. A line `a b` means task a can start "
              "only after task b has FINISHED. Any number of tasks can run at the same time. Print the minimum number "
              "of hours to finish every task, or `-1` if the dependencies contain a cycle (including a task that "
              "depends on itself).",
    input_format="Line 1: n and m.\nLine 2: n durations.\nNext m lines: a b.",
    output_format="A single integer.",
    constraints=["1 <= n <= 2000", "0 <= m <= 5000", "1 <= d[i] <= 1000"],
    examples=[
        Example("4 3\n3 2 4 1\n3 1\n3 2\n4 3\n", "8", "Task 3 starts at 3 (after tasks 1 and 2), ends at 7; task 4 "
                "ends at 8."),
        Example("2 2\n1 1\n1 2\n2 1\n", "-1"),
    ],
    solve=_project, brute=_project_brute, validate=_v_project, gen=_g_project, max_size=2000, brute_size=8,
    edge=["1 0\n1000\n", "1 1\n5\n1 1\n"],
    hints=["Process tasks in topological order; a task starts at the latest finish time of its prerequisites.",
           "If the topological order does not contain all tasks, there is a cycle."],
    company="godrej", **AI,
))
