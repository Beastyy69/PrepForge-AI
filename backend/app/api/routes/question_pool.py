# ===== Yeh file kya karti hai =====
# Admin: question pool ka report aur batch lifecycle.
#   GET  /admin/question-pool/report         (company/topic/difficulty, AI vs authentic, blank company, batch)
#   GET  /admin/question-pool/batches        (saare batches + utilization + audit log)
#   POST /admin/question-pool/rebalance      (active batch ko 70/30 karo)
#   POST /admin/question-pool/next-batch     (threshold pe naya batch; background me; force=true se pehle bhi)

"""Admin endpoints for the question pool report and batch lifecycle."""

import threading

from fastapi import APIRouter

from app.api.deps import DB, AdminUser
from app.db.connection import open_database
from app.services.questions import batches

router = APIRouter(prefix="/admin/question-pool", tags=["question-pool"])


@router.get("/report")
def pool_report(db: DB, _: AdminUser):
    return batches.report(db)


@router.get("/batches")
def pool_batches(db: DB, _: AdminUser):
    due, info = batches.should_generate(db)
    return {"next_batch_due": due, "current": info, "batches": batches.list_batches(db),
            "audit": batches.recent_audit(db, 30)}


@router.post("/rebalance")
def pool_rebalance(db: DB, _: AdminUser):
    result = batches.rebalance(db)
    db.commit()
    return {"batch_id": result.batch_id, "activated": result.activated, "moved_to_reserve": result.moved_to_reserve}


@router.post("/next-batch", status_code=202)
def pool_next_batch(db: DB, _: AdminUser, force: bool = False):
    due, info = batches.should_generate(db)
    if not due and not force:
        return {"status": "skipped", "message": "Utilization is below the threshold", "current": info}

    def work() -> None:
        with open_database() as own:
            batches.next_batch(own, force=force, progress=lambda m: None)

    # AI generation can take a long time, so it runs in the background (advisory lock = one at a time).
    threading.Thread(target=work, name="next-batch-admin", daemon=True).start()
    return {"status": "started", "current": info}
