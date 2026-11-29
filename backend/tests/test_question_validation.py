# ===== Yeh file kya karti hai =====
# Question input validation (Pydantic) ke chhote tests.

import pytest
from pydantic import ValidationError

from app.main import QuestionCreate


def test_valid_question_removes_extra_spaces():
    question = QuestionCreate(
        question_text="  What is a set?  ",
        topic="  Python  ",
        difficulty="easy",
        source_type="original_practice",
        company_id=1,
    )

    assert question.question_text == "What is a set?"
    assert question.topic == "Python"


def test_spaces_only_question_is_rejected():
    with pytest.raises(ValidationError):
        QuestionCreate(
            question_text="   ",
            topic="Python",
            difficulty="easy",
            source_type="original_practice",
        )


def test_invalid_difficulty_is_rejected():
    with pytest.raises(ValidationError):
        QuestionCreate(
            question_text="What is a set?",
            topic="Python",
            difficulty="expert",
            source_type="original_practice",
        )
        
def test_official_sample_requires_source_url():
    with pytest.raises(ValidationError):
        QuestionCreate(
            question_text="Example question",
            topic="Python",
            difficulty="easy",
            source_type="official_sample",
        )


def test_official_sample_with_source_url_is_accepted():
    question = QuestionCreate(
        question_text="Example question",
        topic="Python",
        difficulty="easy",
        source_type="official_sample",
        source_url="https://example.com/sample",
        company_id=1,
    )

    assert str(question.source_url) == "https://example.com/sample"
    # legacy name maps to the new source type, and a source name is filled in from the URL
    assert question.source_type == "authentic" and question.source_name == "example.com"


def test_company_is_required():
    with pytest.raises(ValidationError):
        QuestionCreate(question_text="Q", topic="T", difficulty="easy", source_type="ai_generated")


def test_legacy_original_practice_maps_to_ai_generated():
    q = QuestionCreate(question_text="Q", topic="T", difficulty="easy", source_type="original_practice", company_id=1)
    assert q.source_type == "ai_generated"
    
    
def test_invalid_source_url_is_rejected():
    with pytest.raises(ValidationError):
        question = QuestionCreate(
            question_text="Example question",
            topic="Python",
            difficulty="easy",
            source_type="original_practice",
            source_url="hello",
        )
        assert str(question.source_url) == "https://example.com/sample"