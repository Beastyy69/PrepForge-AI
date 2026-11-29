# ===== Yeh file kya karti hai =====
# Health check URLs: server zinda hai? database chal raha hai?

from fastapi import APIRouter

from app.api.deps import DB

router = APIRouter(tags=["health"])


# Sirf batata hai ki server chal raha hai.
@router.get("/health")
def health_check() -> dict[str, str]:
    """Liveness: the process is up."""
    return {"status": "ok"}


# Database check.
@router.get("/health/ready")
def readiness(db: DB) -> dict:
    """Readiness: database reachable."""
    try:
        db.execute("SELECT 1")
        database = "ok"
    except Exception:  # noqa: BLE001
        database = "unavailable"
    return {"status": "ok" if database == "ok" else "degraded", "database": database}
