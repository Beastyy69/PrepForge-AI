# ===== Yeh file kya karti hai =====
# Backend ka main darwaza (entry point). Yahin FastAPI app banta hai.
# Saare routers (auth, questions, interviews...) yahin jode jaate hain.
# Run karne ke liye: uvicorn app.main:app

"""FastAPI application entry point (modular monolith)."""

import logging
from contextlib import asynccontextmanager
from fastapi import APIRouter, Response
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import (
    admin,
    admin_generators,
    analytics,
    assessments,
    auth,
    coding,
    companies,
    generation,
    health,
    interviews,
    practice,
    question_pool,
    questions,
    reports,
    resumes,
    retrieval,
)
from app.core.config import settings
from app.core.errors import register_error_handlers
from app.core.logging import add_request_logging, configure_logging

# Backwards compatibility: older tests import QuestionCreate from app.main.
from app.schemas.questions import QuestionCreate  # noqa: F401




# Logs ko JSON format me print karne ki setting.
configure_logging(settings.log_level)
logging.getLogger("prepforge").info("starting", extra={"environment": settings.environment})


# Server band hote waqt Qdrant (search index) ko properly close karo.
@asynccontextmanager
async def lifespan(_: FastAPI):
    # Search index khaali ho to background me banao (startup ko rokta nahi).
    from app.services.search.retrieval import ensure_index_in_background

    ensure_index_in_background()
    yield
    # Close the embedded Qdrant store cleanly on shutdown (releases its file lock).
    from app.services.search.retrieval import close_retriever

    close_retriever()


# Yahan asli FastAPI app object banta hai. /docs page bhi isi se banta hai.
app = FastAPI(
    lifespan=lifespan,
    title="PrepForge AI API",
    version="0.2.0",
    description=(
        "Placement and interview practice platform. AI feedback is practice feedback only and "
        "does not predict hiring outcomes."
    ),
)

# CORS: sirf allowed websites (frontend) hi browser se API call kar sakti hain.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "HEAD","POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
)
# Har request ka log (method, path, status, time) print hoga.
add_request_logging(app)
# Saari errors ek hi format me jayengi: {"error": {...}}
register_error_handlers(app)

# Har feature ka router app me jodo - tabhi uske URLs kaam karte hain.
for module in (auth, admin, admin_generators, companies, questions, practice, reports, assessments, interviews, resumes, coding, analytics, retrieval, generation, question_pool):
    app.include_router(module.router)


app.include_router(health.router)
