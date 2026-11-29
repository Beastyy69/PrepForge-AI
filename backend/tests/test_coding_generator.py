"""Generated coding problems: 100+ solver-checked tests, per-user 50-problem sets (no database needed)."""

from collections import Counter

from app.services.coding.generator import FAMILIES, build_tests, problem_meta
from app.services.coding.problem_sets import MIX, SET_SIZE, plan_set


def test_every_family_builds_102_tests_deterministically():
    for family in FAMILIES:
        tests = build_tests(family, 4242)
        assert len(tests) == 102
        assert sum(1 for _, _, hidden in tests if hidden) == 100
        assert sum(1 for _, _, hidden in tests if not hidden) == 2
        assert all(out.strip() != "" for _, out, _ in tests)
        assert problem_meta(family, 4242)["title"]
        build_tests.cache_clear()
        assert build_tests(family, 4242) == tests


def test_set_has_50_mixed_problems_and_differs_per_user():
    a = plan_set(1, 1)
    assert len(a) == SET_SIZE == 50
    assert Counter(FAMILIES[f][0] for f, _ in a) == Counter(MIX)
    assert a == plan_set(1, 1)  # stable
    assert a != plan_set(2, 1) and a != plan_set(1, 2)
    assert len({seed for _, seed in a} & {seed for _, seed in plan_set(2, 1)}) == 0
