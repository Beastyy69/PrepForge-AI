# ===== Yeh file kya karti hai =====
# Coding problem bank: 50 authentic (LeetCode/GfG classics) + 50 AI-generated originals, sab solver-verified.
# REGISTRY[slug] -> Problem. Seed isi se coding_problems + coding_test_cases table bharta hai.

"""Verified coding problem bank (authentic classics + AI-generated originals)."""

from app.coding_bank import authentic, original  # noqa: F401  (registers problems)
from app.coding_bank.core import REGISTRY, BadInput, Problem, build_tests, expected_for, verify

__all__ = ["REGISTRY", "BadInput", "Problem", "build_tests", "expected_for", "verify"]
