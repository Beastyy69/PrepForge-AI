# ===== Yeh file kya karti hai =====
# Question generation ko background me chalana (AI checks me har question ~30-60 sec lagte hain,
# isliye web request ko wait nahi karwate). Job ki progress memory me rehti hai.
# Note: memory me hai - server restart pe purane jobs ki list mit jaati hai (saved questions nahi).

"""Background generation jobs (in-process, single server)."""

import logging
import threading
import uuid
from datetime import UTC, datetime

from app.db.connection import Database, open_database
from app.db.records import Record
from app.repositories.companies import get_company
from app.repositories.questions import get_question
from app.services.questions.question_generation import generate_for_topic

logger = logging.getLogger("prepforge.generation")

_jobs: dict[str, dict] = {}
_lock = threading.Lock()
run_inline = False  # tests: job request ke andar hi chalao (same session, rollback ho jaata hai)


def _update(job_id: str, **changes) -> None:
    with _lock:
        _jobs[job_id].update(changes)


def _log(job_id: str, message: str) -> None:
    with _lock:
        _jobs[job_id]["log"].append(f"{datetime.now(UTC).strftime('%H:%M:%S')} {message}")
        _jobs[job_id]["log"] = _jobs[job_id]["log"][-50:]


def _run(job_id: str, company_id: int, topic: str, difficulty: str, count: int, db: Database | None) -> None:
    if db is None:
        # Background thread: its own pooled connection (own transaction), returned at the end.
        with open_database() as own_db:
            _run_with(job_id, company_id, topic, difficulty, count, own_db)
    else:
        _run_with(job_id, company_id, topic, difficulty, count, db)


def _run_with(job_id: str, company_id: int, topic: str, difficulty: str, count: int, db: Database) -> None:
    _update(job_id, status="running")
    try:
        company = get_company(db, company_id)
        result = generate_for_topic(db, company, topic, difficulty, count, progress=lambda m: _log(job_id, m))
        db.commit()
        _update(job_id, status="finished", method=result.method, saved_ids=result.saved_ids, rejected=result.rejected)
        _log(job_id, f"done: {len(result.saved_ids)} saved, {len(result.rejected)} rejected")
        try:  # search index (best effort)
            from app.services.search.retrieval import get_retriever

            get_retriever().index_questions([get_question(db, i) for i in result.saved_ids])
        except Exception:  # noqa: BLE001
            logger.warning("index_after_generation_failed")
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        logger.exception("generation_job_failed")
        _update(job_id, status="failed", error=str(exc)[:500])
    finally:
        _update(job_id, finished_at=datetime.now(UTC).isoformat())


def start_job(company: Record, topic: str, difficulty: str, count: int, db: Database) -> dict:
    job_id = uuid.uuid4().hex[:10]
    with _lock:
        _jobs[job_id] = {
            "id": job_id,
            "company": company.slug,
            "topic": topic,
            "difficulty": difficulty,
            "requested": count,
            "status": "queued",
            "method": None,
            "saved_ids": [],
            "rejected": [],
            "log": [],
            "error": None,
            "started_at": datetime.now(UTC).isoformat(),
            "finished_at": None,
        }
    if run_inline:
        _run(job_id, company.id, topic, difficulty, count, db)
    else:
        threading.Thread(target=_run, args=(job_id, company.id, topic, difficulty, count, None), daemon=True).start()
    return get_job(job_id)


def get_job(job_id: str) -> dict | None:
    with _lock:
        job = _jobs.get(job_id)
        return dict(job) if job else None


def list_jobs() -> list[dict]:
    with _lock:
        return sorted((dict(j) for j in _jobs.values()), key=lambda j: j["started_at"], reverse=True)[:30]
