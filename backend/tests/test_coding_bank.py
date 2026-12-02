"""The verified coding bank: every problem's tests, examples and reference solution are checked (no database)."""

from collections import Counter

import pytest

from app.coding_bank import REGISTRY, BadInput, build_tests, expected_for, verify
from app.coding_bank.core import HIDDEN_TESTS, PUBLIC_EXTRA


def test_bank_is_half_authentic_half_ai_generated():
    mix = Counter((p.origin, p.difficulty) for p in REGISTRY.values())
    assert len(REGISTRY) == 100
    for origin in ("authentic", "ai_generated"):
        assert (mix[(origin, "easy")], mix[(origin, "medium")], mix[(origin, "hard")]) == (20, 20, 10)
    assert all(p.source_url and p.source_url.startswith("https://") for p in REGISTRY.values() if p.origin == "authentic")
    assert all(p.source_url is None for p in REGISTRY.values() if p.origin == "ai_generated")
    assert len({p.title.lower() for p in REGISTRY.values()}) == 100


@pytest.mark.parametrize("slug", sorted(REGISTRY))
def test_problem_verifies(slug):
    # validator accepts every test, hand-written example outputs match the reference solution, the reference
    # solution agrees with an independent brute-force solution, answers vary, and the test set is not too big
    assert verify(REGISTRY[slug], brute_rounds=60) == []


def test_tests_are_deterministic_and_distinct():
    p = REGISTRY["two-sum"]
    tests = build_tests(p)
    assert tests == build_tests(p)
    visible = len(p.examples) + PUBLIC_EXTRA  # examples + extra public testcases (LeetCode/GfG style)
    assert len(tests) == visible + HIDDEN_TESTS
    assert len({t[0] for t in tests}) == len(tests)
    assert [t[2] for t in tests[:visible]] == [False] * visible and all(t[2] for t in tests[visible:])
    assert all(len(t[0]) <= 300 for t in tests[len(p.examples):visible])  # small enough to read and edit


def test_custom_input_is_normalised_and_validated():
    p = REGISTRY["two-sum"]
    assert expected_for(p, "4 9\r\n2 7 11 15   \r\n\r\n") == ("4 9\n2 7 11 15\n", "0 1")
    with pytest.raises(BadInput, match="exactly one valid pair"):
        expected_for(p, "4 4\n2 2 2 2\n")
    with pytest.raises(BadInput, match="expected 3"):
        expected_for(p, "3 5\n1 4\n")
    with pytest.raises(BadInput, match="single spaces"):
        expected_for(REGISTRY["missing-number"], "2\n0  2\n")
