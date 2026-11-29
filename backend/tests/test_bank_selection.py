"""Question bank: per-user scrambled set, max 50, authentic + AI mixed (no database needed)."""

from app.services.questions.question_pool import BANK_SIZE, bank_selection

ROWS = [{"id": i, "source_type": "authentic" if i % 5 == 0 else "ai_generated"} for i in range(1, 301)]


def test_capped_and_mixed():
    ids = bank_selection(ROWS, user_id=1)
    assert len(ids) == BANK_SIZE == 50 and len(set(ids)) == 50
    authentic = sum(1 for i in ids if i % 5 == 0)
    assert authentic == 25  # half authentic, half AI while both kinds have enough


def test_different_users_get_different_sets_but_stable_order():
    a, b = bank_selection(ROWS, 1), bank_selection(ROWS, 2)
    assert a != b and len(set(a) & set(b)) < 40
    assert a == bank_selection(list(reversed(ROWS)), 1)  # DB row order does not matter


def test_one_kind_short_other_fills():
    rows = [{"id": i, "source_type": "ai_generated"} for i in range(60)] + [{"id": 100, "source_type": "authentic"}]
    ids = bank_selection(rows, 7)
    assert len(ids) == 50 and 100 in ids
    assert len(bank_selection(rows[:10], 7)) == 10
