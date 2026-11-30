# ===== Yeh file kya karti hai =====
# Smart search (RAG retrieval) - bina kisi framework ke, step by step:
# 1) keyword search (PostgreSQL)  2) meaning search (Qdrant vectors)
# 3) dono lists milao (RRF)  4) database se asli rows lao  5) rerank  6) source ke saath result.
# Qdrant fail ho to sirf keyword search chalta hai (degraded).

"""Hybrid retrieval over the question bank - written explicitly, no framework.

Pipeline:
 1. keyword search  : PostgreSQL full-text (tsvector + ts_rank), metadata filters in SQL
 2. semantic search : embed query -> Qdrant vector search with payload filters
 3. fuse            : Reciprocal Rank Fusion (RRF) of both ranked lists
 4. hydrate         : load rows from PostgreSQL (source of truth; stale index ids dropped)
 5. rerank          : reranker reorders the top candidates
 6. attribute       : every result carries provenance (id, source_type, source_url, ...)

If Qdrant or the embedding provider fails, we fall back to keyword-only and set
`degraded=True` instead of failing the request.
"""

import logging
import threading
from dataclasses import dataclass, field

from qdrant_client import QdrantClient
from qdrant_client.http import models as qm

from app.core.config import settings
from app.db.connection import Database
from app.db.records import QuestionRecord
from app.repositories.questions import QUESTION_COLUMNS, fetch_questions
from prepforge_ai.providers.embeddings import Embedder, get_embedder
from prepforge_ai.providers.rerank import Reranker, get_reranker
from prepforge_ai.providers.text import content_words

logger = logging.getLogger("prepforge.retrieval")
# RRF formula ka constant: score = 1 / (60 + rank).
RRF_K = 60


class IndexMissingError(RuntimeError):
    """The Qdrant collection for the current embedder has not been built yet."""


# Search ke filters: category, type, difficulty, company.
@dataclass
class SearchFilters:
    categories: list[str] | None = None
    question_types: list[str] | None = None
    difficulty: str | None = None
    company_id: int | None = None
    exclude_ids: set[int] = field(default_factory=set)


# Question ka kaunsa text vector me badla jaayega.
def question_document(q: QuestionRecord) -> str:
    """Text that gets embedded for a question."""
    return f"{q.topic}. {q.question_text}"


# Search ka poora system ek class me.
class Retriever:
    def __init__(self, client: QdrantClient, embedder: Embedder, reranker: Reranker) -> None:
        self.client = client
        self.embedder = embedder
        self.reranker = reranker
        self.collection = f"questions_{embedder.name}_{embedder.dimensions}".replace("-", "_").lower()

    # ---------- indexing ----------

    # Qdrant me collection (table jaisa) na ho to banao.
    def _ensure_collection(self) -> None:
        if not self.client.collection_exists(self.collection):
            self.client.create_collection(
                self.collection,
                vectors_config=qm.VectorParams(size=self.embedder.dimensions, distance=qm.Distance.COSINE),
            )

    # Questions ko vectors me badal ke Qdrant me daalo.
    def index_questions(self, questions: list[QuestionRecord]) -> int:
        questions = [q for q in questions if q.verification_status != "rejected"]
        if not questions:
            return 0
        self._ensure_collection()
        vectors = self.embedder.embed([question_document(q) for q in questions], input_type="passage")
        points = [
            qm.PointStruct(
                id=q.id,
                vector=vec,
                payload={
                    "question_id": q.id,
                    "category": q.category,
                    "question_type": q.question_type,
                    "difficulty": q.difficulty,
                    "company_id": q.company_id if q.company_id is not None else -1,
                    "source_type": q.source_type,
                },
            )
            for q, vec in zip(questions, vectors, strict=True)
        ]
        self.client.upsert(self.collection, points=points)
        return len(points)

    # Index se ek question hatao.
    def delete_question(self, question_id: int) -> None:
        if self.client.collection_exists(self.collection):
            self.client.delete(self.collection, points_selector=qm.PointIdsList(points=[question_id]))

    # Poora index mita ke dobara banao.
    def reindex_all(self, db: Database) -> dict:
        if self.client.collection_exists(self.collection):
            self.client.delete_collection(self.collection)
        self._ensure_collection()
        questions = fetch_questions(
            db,
            f"SELECT {QUESTION_COLUMNS} FROM questions AS q WHERE q.verification_status <> 'rejected'",
        )
        indexed = 0
        for start in range(0, len(questions), 64):
            indexed += self.index_questions(list(questions[start : start + 64]))
        return {"collection": self.collection, "indexed": indexed, "embedder": self.embedder.name}

    def status(self) -> dict:
        try:
            exists = self.client.collection_exists(self.collection)
            count = self.client.count(self.collection).count if exists else 0
            return {"collection": self.collection, "exists": exists, "points": count, "available": True}
        except Exception:  # noqa: BLE001
            return {"collection": self.collection, "available": False}

    # ---------- search ----------

    # Filters as SQL. Each one switches off when its parameter is NULL (or an empty list for exclude_ids).
    FILTER_WHERE = """
        q.verification_status <> 'rejected'
        AND q.is_active  -- only the active batch (migration 0005)
        AND (%(categories)s::text[] IS NULL OR q.category = ANY(%(categories)s))
        AND (%(question_types)s::text[] IS NULL OR q.question_type = ANY(%(question_types)s))
        AND (%(difficulty)s::text IS NULL OR q.difficulty = %(difficulty)s)
        -- a company filter keeps that company's questions AND general (no company) questions
        AND (%(company_id)s::int IS NULL OR q.company_id = %(company_id)s OR q.company_id IS NULL)
        AND NOT (q.id = ANY(%(exclude_ids)s::int[]))
    """

    @staticmethod
    def _filter_params(f: SearchFilters) -> dict:
        return {
            "categories": list(f.categories) if f.categories else None,
            "question_types": list(f.question_types) if f.question_types else None,
            "difficulty": f.difficulty or None,
            "company_id": f.company_id,
            "exclude_ids": sorted(f.exclude_ids or []),
        }

    # PostgreSQL full-text search se matching question ids.
    def keyword_search(self, db: Database, query: str, f: SearchFilters, limit: int) -> list[int]:
        words = sorted(content_words(query))[:30]
        # Only [a-z0-9] tokens reach to_tsquery, so user input can't break the query syntax.
        safe = ["".join(ch for ch in w if ch.isalnum()) for w in words]
        safe = [w for w in safe if w]
        if not safe:
            return []
        # "word1 | word2" = match any of the words; ts_rank scores how well each question matches.
        rows = db.fetch_all(
            f"""
            SELECT q.id
            FROM questions AS q
            WHERE q.search_vector @@ to_tsquery('english', %(tsquery)s)
              AND {self.FILTER_WHERE}
            ORDER BY ts_rank(q.search_vector, to_tsquery('english', %(tsquery)s)) DESC, q.id
            LIMIT %(limit)s
            """,
            {**self._filter_params(f), "tsquery": " | ".join(safe), "limit": limit},
        )
        return [row["id"] for row in rows]

    # Meaning se milte questions (Qdrant vector search).
    def semantic_search(self, query: str, f: SearchFilters, limit: int) -> list[int]:
        if not self.client.collection_exists(self.collection):
            # Pehle yahan chupchaap [] aata tha aur degraded=False dikhta tha - index na hone ka pata hi nahi chalta.
            raise IndexMissingError(f"Vector index '{self.collection}' does not exist; run `python -m app.cli reindex`")
        must: list = []
        if f.categories:
            must.append(qm.FieldCondition(key="category", match=qm.MatchAny(any=f.categories)))
        if f.question_types:
            must.append(qm.FieldCondition(key="question_type", match=qm.MatchAny(any=f.question_types)))
        if f.difficulty:
            must.append(qm.FieldCondition(key="difficulty", match=qm.MatchValue(value=f.difficulty)))
        if f.company_id is not None:
            must.append(qm.FieldCondition(key="company_id", match=qm.MatchAny(any=[f.company_id, -1])))
        must_not = [qm.HasIdCondition(has_id=list(f.exclude_ids))] if f.exclude_ids else []
        vector = self.embedder.embed([query], input_type="query")[0]
        result = self.client.query_points(
            self.collection,
            query=vector,
            query_filter=qm.Filter(must=must or None, must_not=must_not or None),
            limit=limit,
        )
        return [int(p.id) for p in result.points]

    # Poora hybrid search pipeline.
    def search(self, db: Database, query: str, filters: SearchFilters | None = None, limit: int = 10) -> dict:
        db = db
        f = filters or SearchFilters()
        pool = max(limit * 3, 20)
        degraded = False
        keyword_ids = self.keyword_search(db, query, f, pool)
        try:
            semantic_ids = self.semantic_search(query, f, pool)
        except Exception as exc:  # noqa: BLE001
            logger.warning("semantic_search_failed", extra={"error_type": type(exc).__name__, "reason": str(exc)[:200]})
            semantic_ids, degraded = [], True

        # Dono lists ko mila ke ek ranking banao.
        # Reciprocal Rank Fusion: score = sum 1/(k + rank)
        fused: dict[int, float] = {}
        origin: dict[int, set[str]] = {}
        for name, ids in (("keyword", keyword_ids), ("semantic", semantic_ids)):
            for rank, qid in enumerate(ids):
                fused[qid] = fused.get(qid, 0.0) + 1.0 / (RRF_K + rank + 1)
                origin.setdefault(qid, set()).add(name)
        ranked_ids = sorted(fused, key=lambda i: (-fused[i], i))[:pool]

        # Hydrate from PostgreSQL and re-apply filters (index may be stale).
        rows = {
            q.id: q
            for q in fetch_questions(
                db,
                f"SELECT {QUESTION_COLUMNS} FROM questions AS q WHERE q.id = ANY(%(ids)s) AND {self.FILTER_WHERE}",
                {**self._filter_params(f), "ids": ranked_ids},
            )
        }
        candidates = [rows[i] for i in ranked_ids if i in rows]

        reranker_name = self.reranker.name
        if candidates:
            try:
                order = self.reranker.rerank(query, [question_document(q) for q in candidates])
                candidates = [candidates[i] for i, _ in order]
            except Exception as exc:  # noqa: BLE001
                logger.warning("rerank_failed", extra={"error_type": type(exc).__name__})
                reranker_name, degraded = "none (rerank failed)", True

        results = [
            {
                "question_id": q.id,
                "question_text": q.question_text,
                "topic": q.topic,
                "category": q.category,
                "difficulty": q.difficulty,
                "question_type": q.question_type,
                "matched_by": sorted(origin.get(q.id, [])),
                "rrf_score": round(fused[q.id], 6),
                "source": {
                    "source_type": q.source_type,
                    "source_url": q.source_url,
                    "verification_status": q.verification_status,
                    "company": q.company.name if q.company else None,
                    "license_note": q.license_note,
                },
            }
            for q in candidates[:limit]
        ]
        return {
            "results": results,
            "meta": {
                "embedder": self.embedder.name,
                "embedder_is_mock": self.embedder.is_mock,
                "reranker": reranker_name,
                "degraded": degraded,
                "keyword_hits": len(keyword_ids),
                "semantic_hits": len(semantic_ids),
            },
        }


_retriever: Retriever | None = None
_owned = False  # True when get_retriever() built the client (so shutdown should close it)
_lock = threading.Lock()


# Qdrant server URL ho to server, warna local folder / memory.
def build_client() -> QdrantClient:
    if settings.qdrant_url:
        return QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key or None, timeout=10)
    if settings.qdrant_path == ":memory:":
        return QdrantClient(location=":memory:")
    return QdrantClient(path=settings.qdrant_path)  # embedded local mode (single process)


# Ek hi retriever banao aur reuse karo.
def get_retriever() -> Retriever:
    global _retriever, _owned
    with _lock:
        if _retriever is None:
            _retriever = Retriever(build_client(), get_embedder(), get_reranker())
            _owned = True
        return _retriever


# Server start pe: index khaali ho to background me bana do (seed ke baad kabhi reindex nahi hota tha).
def ensure_index_in_background() -> threading.Thread | None:
    if not settings.search_auto_index or settings.environment == "test":
        return None

    def _run() -> None:
        from app.db.connection import open_database

        try:
            retriever = get_retriever()
            if retriever.status().get("points"):
                return
            logger.warning("search_index_empty_building", extra={"collection": retriever.collection})
            with open_database() as db:
                result = retriever.reindex_all(db)
            logger.warning("search_index_built", extra=result)
        except Exception as exc:  # noqa: BLE001
            logger.error("search_index_build_failed", extra={"error_type": type(exc).__name__, "reason": str(exc)[:200]})

    thread = threading.Thread(target=_run, name="search-index-bootstrap", daemon=True)
    thread.start()
    return thread


# Tests apna in-memory retriever yahan se lagate hain.
def set_retriever(retriever: Retriever | None) -> None:
    """Used by tests to inject an in-memory retriever (not closed on app shutdown)."""
    global _retriever, _owned
    _retriever, _owned = retriever, False


# Server band hote waqt Qdrant close karo.
def close_retriever() -> None:
    """Close the client on shutdown, but only if this module created it."""
    global _retriever, _owned
    if _retriever is not None and _owned:
        _retriever.client.close()
        _retriever, _owned = None, False
