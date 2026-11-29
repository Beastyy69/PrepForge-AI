# ===== Yeh file kya karti hai =====
# Resume routes: PDF upload, list, dekhna, delete.
# Asli PDF save nahi hoti - sirf nikala hua text aur sections.

"""Resume upload, listing and user-controlled deletion.

The raw PDF is never stored. Only extracted text and parsed fields are kept,
and the candidate can delete them at any time.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, File, Request, UploadFile

from app.api.deps import CurrentUser
from app.api.deps import DB
from app.core.config import settings
from app.core.errors import AppError, not_found
from app.core.rate_limit import limiter
from app.db.connection import Jsonb
from app.db.records import Record
from app.schemas.common import Message
from app.services.interviews import resume_parser
router = APIRouter(prefix="/resumes", tags=["resumes"])
MAX_RESUMES_PER_USER = 5


# Ek user baar baar upload spam na kare.
def upload_rate_limit(request: Request, user: CurrentUser) -> None:
    limiter.check(f"upload:user:{user.id}", 10)


# Resume ko response format me badlo.
RESUME_COLUMNS = """
    id, user_id, original_filename, size_bytes, page_count, sha256, status, status_message,
    extracted_text, parsed, created_at
"""


# Apna resume lao; na mile ya kisi aur ka ho to None (route 404 deta hai).
def _own_resume(db, resume_id: int, user_id: int) -> Record | None:
    row = db.fetch_one(f"SELECT {RESUME_COLUMNS} FROM resumes WHERE id = %(id)s", {"id": resume_id})
    return Record(row) if row and row["user_id"] == user_id else None


def _out(r: Record, include_text: bool = False) -> dict:
    data = {
        "id": r.id,
        "original_filename": r.original_filename,
        "size_bytes": r.size_bytes,
        "page_count": r.page_count,
        "status": r.status,
        "status_message": r.status_message,
        "parsed": r.parsed,
        "created_at": r.created_at,
    }
    if include_text:
        data["extracted_text"] = r.extracted_text
    return data


# PDF upload: size/type check -> text nikalo -> sections dhoondo -> save.
@router.post("", status_code=201, dependencies=[Depends(upload_rate_limit)])
async def upload_resume(db: DB, user: CurrentUser, file: Annotated[UploadFile, File()]):
    count = db.fetch_value("SELECT count(*) FROM resumes WHERE user_id = %(user_id)s", {"user_id": user.id})
    if count >= MAX_RESUMES_PER_USER:
        raise AppError(409, "too_many_resumes", f"You can keep at most {MAX_RESUMES_PER_USER} resumes. Delete one first.")
    # Read at most limit+1 bytes so huge uploads are rejected without loading them fully.
    content = await file.read(settings.max_resume_bytes + 1)
    content_type = (file.content_type or "").split(";")[0].strip()
    result = resume_parser.process(content, content_type, file.filename or "resume.pdf")
    # resume_parser.process() returns exactly these columns; parsed is JSONB (None -> JSON null, as before).
    params = {**result, "user_id": user.id, "parsed": Jsonb(result["parsed"])}
    row = db.fetch_one(
        f"""
        INSERT INTO resumes (user_id, original_filename, size_bytes, page_count, sha256, status, status_message,
                             extracted_text, parsed)
        VALUES (%(user_id)s, %(original_filename)s, %(size_bytes)s, %(page_count)s, %(sha256)s, %(status)s,
                %(status_message)s, %(extracted_text)s, %(parsed)s)
        RETURNING {RESUME_COLUMNS}
        """,
        params,
    )
    db.commit()
    return _out(Record(row))


# User ke saare resumes.
@router.get("")
def list_resumes(db: DB, user: CurrentUser):
    rows = db.fetch_all(
        f"SELECT {RESUME_COLUMNS} FROM resumes WHERE user_id = %(user_id)s ORDER BY created_at DESC",
        {"user_id": user.id},
    )
    return [_out(Record(r)) for r in rows]


# Ek resume (extracted text ke saath).
@router.get("/{resume_id}")
def get_resume(resume_id: int, db: DB, user: CurrentUser):
    r = _own_resume(db, resume_id, user.id)
    if r is None:
        raise not_found("Resume")
    return _out(r, include_text=True)


# Resume delete - user ka control.
@router.delete("/{resume_id}", response_model=Message)
def delete_resume(resume_id: int, db: DB, user: CurrentUser):
    r = _own_resume(db, resume_id, user.id)
    if r is None:
        raise not_found("Resume")
    db.execute("DELETE FROM resumes WHERE id = %(id)s", {"id": r.id})  # interview_sessions.resume_id -> NULL (FK)
    db.commit()
    return Message(message="Resume and its extracted text deleted")
