# ===== Yeh file kya karti hai =====
# Allowed values aur labels. Models (Alembic) aur API dono yahin se lete hain.
# (Pehle app/models/core.py me the; API ko SQLAlchemy models import na karne pade isliye yahan.)

"""Allowed values and labels shared by the API and the SQLAlchemy models."""

# Allowed values (also enforced by DB CHECK constraints in migrations).
# Allowed values. Database me bhi CHECK rule se yahi enforce hote hain.
ROLES = ("candidate", "admin")
DIFFICULTIES = ("easy", "medium", "hard")
# original_practice: written for this platform. official_sample: published by the company
# (needs source_url). ai_generated: produced by an AI model. unverified: reported by users,
# not checked. Generated/original questions are NEVER labelled as past recruitment questions.
# Question kahan se aaya (provenance). AI/original question ko kabhi 'asli paper' nahi bolte.
#
# Migration 0005: only two source types remain.
#   ai_generated - written by an AI model or a code template (all old original_practice rows).
#   authentic    - an interview-level question tied to a credible public source (source_name +
#                  source_url required). Usually an original paraphrase "inspired by publicly
#                  documented interview themes"; never copied paid/private/leaked content.
SOURCE_TYPES = ("ai_generated", "authentic")
# Old API values still accepted on input and mapped to the new ones.
LEGACY_SOURCE_TYPES = {"original_practice": "ai_generated", "official_sample": "authentic"}
# unverified: auto-checked only. reviewed: a human looked at it. verified: answer confirmed. rejected: hidden.
VERIFICATION_STATUSES = ("unverified", "reviewed", "verified", "rejected")
# Question batches (migration 0005): building -> active -> completed.
BATCH_STATUSES = ("building", "active", "completed", "failed")
AUTHENTIC_LABEL = "Inspired by publicly documented interview themes"
QUESTION_TYPES = ("mcq", "numeric", "subjective", "coding")
CATEGORIES = (
    "numerical_ability",
    "quantitative_aptitude",
    "logical_reasoning",
    "verbal_ability",
    "data_interpretation",
    "programming_logic",
    "cs_fundamentals",
    "technical",
    "hr",
    "behavioural",
    "managerial",
    "ui_ux_design",  # UI/UX designer role: usability, accessibility, research, visual & interaction design
    "general",
)
OBJECTIVE_TYPES = ("mcq", "numeric")
# Answer kaise check hua (student ko label dikhta hai). Migration 0004.
ANSWER_CHECKS = ("code_computed", "code_executed", "published_source", "ai_checked", "admin_verified")
ANSWER_CHECK_LABELS = {
    "code_computed": "Calculated by code",
    "code_executed": "Verified by running code",
    "published_source": "Matches published source",
    "ai_checked": "Checked by AI",
    "admin_verified": "Verified by admin",
}
