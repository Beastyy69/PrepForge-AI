# ===== Yeh file kya karti hai =====
# Company-style coding problems (coding_problems.json) load karta hai.
# JSON ko haath se edit mat karo: backend/scripts/build_coding_problems.py se banta hai.

"""Original company-style practice problems; expected outputs are computed by reference solutions."""

import json
from pathlib import Path

_FILE = Path(__file__).with_name("coding_problems.json")

# tests are [input, expected_output, is_hidden] lists in the JSON; seed expects tuples
COMPANY_CODING_PROBLEMS = [
    {**p, "tests": [tuple(t) for t in p["tests"]]} for p in json.loads(_FILE.read_text(encoding="utf-8"))
]
