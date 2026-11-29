# ===== Yeh file kya karti hai =====
# Database level tests: constraints, search column, test DB check. (Seedha SQL, psycopg.)

"""Database-level checks (test database only, rolled back)."""

import psycopg
import pytest

INSERT = """
    INSERT INTO questions (question_text, topic, difficulty, source_type, year, recruitment_round, company_id)
    VALUES (%(text)s, %(topic)s, %(difficulty)s, %(source_type)s, %(year)s, %(round)s,
            (SELECT id FROM companies WHERE slug = 'tcs'))
    RETURNING id
"""


def _insert(db, text="Test question", topic="Python", difficulty="easy", source_type="ai_generated",
            year=None, round=None):
    return db.fetch_value(INSERT, {"text": text, "topic": topic, "difficulty": difficulty,
                                   "source_type": source_type, "year": year, "round": round})


def test_insert_question(db):
    qid = _insert(db)
    assert db.fetch_value("SELECT question_text FROM questions WHERE id = %(id)s", {"id": qid}) == "Test question"


def test_db_rejects_invalid_difficulty(db):
    with pytest.raises(psycopg.errors.IntegrityError):  # CHECK constraint
        _insert(db, text="x", topic="t", difficulty="expert")


def test_db_blocks_past_paper_claims_on_original_questions(db):
    with pytest.raises(psycopg.errors.IntegrityError):
        _insert(db, text="Generated question", topic="t", source_type="ai_generated", year=2024, round="Round 1")


def test_db_only_allows_two_source_types(db):
    with pytest.raises(psycopg.errors.CheckViolation):
        _insert(db, text="Legacy", topic="t", source_type="original_practice")


def test_search_vector_is_generated(db):
    qid = _insert(db, text="Explain binary search trees", topic="Trees")
    hit = db.fetch_one(
        "SELECT id FROM questions WHERE id = %(id)s AND search_vector @@ to_tsquery('english', 'tree')", {"id": qid}
    )
    assert hit is not None


def test_tests_use_the_test_database(db):
    name = db.fetch_value("SELECT current_database()")
    assert name.endswith("_test")
