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


def test_shuffle_seed_reshuffles_but_stays_stable_for_paging():
    from app.services.questions.question_pool import user_order

    a, b = bank_selection(ROWS, 1, shuffle=111), bank_selection(ROWS, 1, shuffle=222)
    assert a != b  # a new visit / "Shuffle" click gives a different set and order
    assert a == bank_selection(list(reversed(ROWS)), 1, shuffle=111)  # same seed -> same order (paging)
    assert bank_selection(ROWS, 1) == bank_selection(ROWS, 1, shuffle=None)  # old behaviour kept without a seed
    orders = {tuple(user_order(1, 42, 4, s)) for s in range(20)}
    assert len(orders) > 1 and user_order(1, 42, 4, 7) == user_order(1, 42, 4, 7)


def test_seen_questions_go_to_the_back():
    seen = {i for i in range(1, 301) if i % 2 == 0}
    ids = bank_selection(ROWS, 3, shuffle=9, seen=seen)
    assert len(ids) == 50 and not any(i in seen for i in ids)  # 150 unseen available -> no seen ones shown
    rows = ROWS[:20]  # 20 rows: 10 unseen, 10 seen
    ids = bank_selection(rows, 3, shuffle=9, seen=seen)
    assert len(ids) == 20 and all(i not in seen for i in ids[:10]) and all(i in seen for i in ids[10:])
