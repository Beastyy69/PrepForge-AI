# ===== Yeh file kya karti hai =====
# Chhote admin commands (terminal se):
#   python -m app.cli create-admin --email you@example.com
#   python -m app.cli reindex
#   python -m app.cli pool-report            (pool ka hisaab: company, topic, AI/authentic, batch)
#   python -m app.cli pool-rebalance         (active batch ko 70/30 karo; extra AI -> reserve)
#   python -m app.cli batch-status           (batches + utilization)
#   python -m app.cli next-batch [--force]   (threshold pe naya batch)
#   python -m app.cli import-authentic file.json
#   python -m app.cli sync-patterns          (naye pattern sources + har source ke documented topics DB me)
#   python -m app.cli sync-coding-bank [--force] (DB ke coding problems = verified bank: 50 authentic + 50 AI)

"""Small admin CLI.

  python -m app.cli create-admin --email you@example.com --name "Your Name"
  python -m app.cli reindex

The password is typed interactively (never passed on the command line).
"""

import argparse
import getpass
import sys

from app.core.security import hash_password
from app.db.connection import open_database
from app.repositories.users import get_user_by_email, insert_user


# Admin banao. Password terminal me type hota hai (command me nahi likhte).
def create_admin(email: str, name: str) -> None:
    password = getpass.getpass("Admin password (min 8 chars, letters + numbers): ")
    if len(password) < 8 or not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        sys.exit("Password too weak.")
    if getpass.getpass("Repeat password: ") != password:
        sys.exit("Passwords do not match.")
    with open_database() as db:
        user = get_user_by_email(db, email)
        if user is None:
            # Admin terminal se banta hai - email verification ki zaroorat nahi.
            insert_user(db, email.lower(), name, hash_password(password), "admin", email_verified=True)
        else:
            db.execute("UPDATE users SET role = 'admin', email_verified = true, password_hash = %(hash)s WHERE id = %(id)s",
                       {"hash": hash_password(password), "id": user.id})
        db.commit()
    print(f"Admin ready: {email.lower()}")


# Search index dobara banao.
def reindex() -> None:
    from app.services.search.retrieval import get_retriever

    retriever = get_retriever()
    try:
        with open_database() as db:
            print(retriever.reindex_all(db))
    finally:
        retriever.client.close()  # embedded Qdrant must be closed before exit


# Bulk generation: ek ya saari companies ke har topic ke liye N questions (checks ke saath).
#   python -m app.cli generate --company tcs --per-topic 3
#   python -m app.cli generate --all --per-topic 2 --only template
#   python -m app.cli generate --all --only ai --fill-to 50   (har company+topic AI pool ko 50 tak bharo)
#   python -m app.cli generate --track ui_ux_design --per-topic 3   (UI/UX role track: Google/Microsoft/Amazon)
def generate(company_slug: str | None, per_topic: int, only: str | None, difficulty: str, fill_to: int | None = None,
             workers: int = 1, track: str | None = None) -> None:
    """Har company+topic ke liye questions. --fill-to: pool ko N tak bharo (resumable: sirf kami poori karta hai).
    Kaam 10-10 ke chunks me commit hota hai, taaki beech me rukne pe bhi bana hua kaam bach jaaye."""
    import threading
    from concurrent.futures import ThreadPoolExecutor
    from datetime import datetime

    from app.db.records import Record
    from app.repositories.companies import COMPANY_COLUMNS, get_company
    from app.services.questions.question_generation import generate_for_topic, method_for, sections_for

    with open_database() as db:
        rows = db.fetch_all(
            f"""
            SELECT {COMPANY_COLUMNS} FROM companies
            WHERE topic_map IS NOT NULL
              AND (%(slug)s::text IS NULL OR slug = %(slug)s)
            ORDER BY slug
            """,
            {"slug": company_slug or None},
        )
        jobs = []
        for company in (Record(r) for r in rows):
            for section in sections_for(company):  # test pattern + role tracks (e.g. UI/UX design)
                if track and section.get("track") != track:
                    continue
                for topic in dict.fromkeys(section["topics"]):
                    if only and method_for(topic) != only:
                        continue
                    if (company.id, topic) not in {(c, t) for c, t, _ in jobs}:
                        jobs.append((company.id, topic, company.slug))
    # Ek hi topic ke jobs (alag companies) ek saath na chalein: topic ke hisaab se interleave.
    seen_topic: dict[str, int] = {}
    keyed = []
    for j in jobs:  # n-th company for this topic -> rounds, so one topic isn't run by many workers at once
        keyed.append((seen_topic.get(j[1], 0), j[2], j))
        seen_topic[j[1]] = seen_topic.get(j[1], 0) + 1
    jobs = [j for _, _, j in sorted(keyed, key=lambda k: (k[0], k[1]))]

    lock = threading.Lock()
    totals = {"saved": 0, "rejected": 0, "failed": 0}

    def log(msg: str) -> None:
        with lock:
            print(f"{datetime.now().strftime('%H:%M:%S')} {msg}", flush=True)

    def have(db, company_id: int, topic: str) -> int:
        return db.fetch_value(
            """
            SELECT count(*) FROM questions
            WHERE company_id = %(company_id)s AND lower(topic) = %(topic)s AND is_hidden = false
            """,
            {"company_id": company_id, "topic": topic.lower()},
        ) or 0

    def run(job) -> None:
        company_id, topic, slug = job
        with open_database() as db:
            company = get_company(db, company_id)
            target = fill_to if fill_to else None
            remaining = per_topic if not fill_to else max(0, fill_to - have(db, company_id, topic))
            mix = ["medium", "easy", "hard", "medium", "easy"]  # --difficulty mixed
            n = 0
            while remaining > 0:
                chunk = min(10, remaining)
                level = mix[n % len(mix)] if difficulty == "mixed" else difficulty
                n += 1
                try:
                    result = generate_for_topic(db, company, topic, level, chunk, progress=lambda m: None)
                    db.commit()
                except Exception as exc:  # noqa: BLE001
                    db.rollback()
                    totals["failed"] += 1
                    log(f"[{slug}] {topic}: FAILED {str(exc)[:200]}")
                    return
                with lock:
                    totals["saved"] += len(result.saved_ids)
                    totals["rejected"] += len(result.rejected)
                reasons = "; ".join(r["reason"][:70] for r in result.rejected[:2])
                now = have(db, company_id, topic)
                log(f"[{slug}] {topic} ({result.method}): +{len(result.saved_ids)} saved, {len(result.rejected)} rejected"
                    f" -> {now}{'/' + str(target) if target else ''}{' | ' + reasons if reasons else ''}")
                if not result.saved_ids:
                    log(f"[{slug}] {topic}: no progress in this chunk, moving on (run again later to retry)")
                    return
                remaining = (fill_to - now) if fill_to else remaining - len(result.saved_ids)

    log(f"{len(jobs)} company-topic jobs, {workers} worker(s)")
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        list(pool.map(run, jobs))
    log(f"TOTAL saved {totals['saved']}, rejected {totals['rejected']}, failed topics {totals['failed']}. "
        "Run 'reindex' (or Admin > Rebuild index) for search.")


# ---------------- question pool / batches ----------------

def _print_json(data) -> None:
    import json

    print(json.dumps(data, indent=2, default=str))


def pool_report(as_json: bool) -> None:
    from app.services.questions import batches

    with open_database() as db:
        r = batches.report(db)
    if as_json:
        _print_json(r)
        return
    print(f"Active questions: {r['total_active']}  (AI {r['ai_generated']} / authentic {r['authentic']}, "
          f"AI ratio {r['ai_ratio']}, target {r['target_ai_ratio']})")
    print(f"Blank-company active questions: {r['blank_company_active']}   Reserve: {r['reserve']}")
    b = r["active_batch"]
    if b:
        print(f"Active batch #{b['batch_number']}: {b['served']}/{b['size']} objective questions served "
              f"({b['utilization']:.1%}), threshold {b['threshold']:.0%}")
    print()
    print(f"{'company':<12}{'total':>7}{'AI':>6}{'auth':>6}{'AI%':>7}{'topics':>8}")
    for c in r["by_company"]:
        pct = f"{c['ai_ratio']:.0%}" if c["ai_ratio"] is not None else "-"
        print(f"{c['slug']:<12}{c['total']:>7}{c['ai']:>6}{c['authentic']:>6}{pct:>7}{c['topics']:>8}")
    print()
    print("Difficulty: " + ", ".join(f"{d['difficulty']} {d['n']}" for d in r["by_difficulty"]))
    print("Types: " + ", ".join(f"{d['question_type']} {d['n']}" for d in r["by_type"]))
    print("Verification (all rows): " + ", ".join(f"{d['verification_status']} {d['n']}" for d in r["verification_status"]))
    print(f"Topics: {len(r['by_topic'])} (use --json for the full list)")


def pool_rebalance() -> None:
    from app.services.questions import batches

    with open_database() as db:
        result = batches.rebalance(db)
        db.commit()
    print(f"Batch {result.batch_id}: activated {result.activated}, moved to reserve {result.moved_to_reserve}")


def batch_status() -> None:
    from app.services.questions import batches

    with open_database() as db:
        ok, info = batches.should_generate(db)
        _print_json({"next_batch_due": ok, "current": info, "batches": batches.list_batches(db),
                     "recent_audit": batches.recent_audit(db, 10)})


def next_batch(force: bool, no_ai: bool) -> None:
    from app.services.questions import batches

    with open_database() as db:
        result = batches.next_batch(db, force=force, generate_ai=False if no_ai else None)
    print(f"{result.status}: {result.message}")
    if result.details:
        _print_json(result.details)


def import_authentic(path: str) -> None:
    """JSON list: [{company, topic, category, difficulty, question_text, options, correct_option_index,
    explanation, source_url, source_name, source_reference?}]. Validated; duplicates skipped; lands in reserve
    (is_active=false) so the next batch can use it - run pool-rebalance to activate now."""
    import json

    from app.repositories.companies import get_company_by_slug
    from app.repositories.questions import insert_question
    from app.schemas.questions import QuestionCreate
    from app.services.questions.batches import NearDuplicateIndex

    items = json.load(open(path, encoding="utf-8"))
    added = skipped = 0
    with open_database() as db:
        index = NearDuplicateIndex([r["question_text"] for r in db.fetch_all("SELECT question_text FROM questions")])
        for item in items:
            company = get_company_by_slug(db, item["company"])
            if company is None:
                sys.exit(f"Unknown company slug: {item['company']}")
            body = QuestionCreate(**{k: v for k, v in item.items() if k != "company"}, company_id=company.id,
                                  source_type="authentic", question_type=item.get("question_type", "mcq"),
                                  verification_status=item.get("verification_status", "unverified"))
            if index.contains(body.question_text):
                skipped += 1
                continue
            values = body.model_dump()
            values["source_url"] = str(body.source_url)
            values.update(is_active=False, tags=list(body.tags) + ["authentic", "imported"])
            insert_question(db, values)
            index.add(body.question_text)
            added += 1
        db.commit()
    print(f"Imported {added} authentic questions into the reserve, skipped {skipped} duplicates.")


def sync_patterns() -> None:
    """Add new pattern sources and refresh each source's documented topics from pattern_sources_data.py.
    Idempotent; topic maps edited by an admin are left alone (same research version)."""
    from sqlalchemy.orm import Session

    from app.db.session import engine
    from app.seed.patterns import seed_patterns
    from app.seed.pattern_sources_data import PATTERNS, documented_topics

    with Session(engine) as s:
        result = seed_patterns(s)
        s.commit()
    print(f"Pattern sources: {result['pattern_sources']} added, {result['pattern_sources_updated']} updated "
          f"(companies added: {result['companies']}, practice templates added: {result['templates']}).")
    for slug in PATTERNS:
        print(f"  {slug:<10} {len(documented_topics(slug)):>2} topics documented by official / multiple-report sources")


def sync_coding_bank(force: bool) -> None:
    """Make the database's coding problems match app/coding_bank (runs on every deploy; fast when unchanged)."""
    from sqlalchemy.orm import Session

    from app.db.session import engine
    from app.seed.seed import sync_coding_bank as sync

    with Session(engine) as s:
        result = sync(s, force=force)
    print(f"Coding bank: {result}")


# Command padho aur sahi function chalao.
def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    sub = parser.add_subparsers(dest="command", required=True)
    admin = sub.add_parser("create-admin")
    admin.add_argument("--email", required=True)
    admin.add_argument("--name", default="Administrator")
    sub.add_parser("reindex")
    gen = sub.add_parser("generate")
    gen.add_argument("--company", help="company slug (omit with --all)")
    gen.add_argument("--all", action="store_true")
    gen.add_argument("--per-topic", type=int, default=3)
    gen.add_argument("--only", choices=["template", "ai", "code"])
    gen.add_argument("--fill-to", type=int, help="top each company+topic pool up to this many questions (e.g. 50)")
    gen.add_argument("--workers", type=int, default=1, help="company-topic jobs to run in parallel")
    gen.add_argument("--difficulty", default="medium", choices=["easy", "medium", "hard", "mixed"])
    gen.add_argument("--track", choices=["ui_ux_design"], help="only this role track's topics (e.g. ui_ux_design)")
    rep = sub.add_parser("pool-report")
    rep.add_argument("--json", action="store_true")
    sub.add_parser("pool-rebalance")
    sub.add_parser("batch-status")
    nb = sub.add_parser("next-batch")
    nb.add_argument("--force", action="store_true", help="build even if utilization is below the threshold")
    nb.add_argument("--no-ai", action="store_true", help="reuse unused/reserve questions only, no AI generation")
    imp = sub.add_parser("import-authentic")
    imp.add_argument("path")
    sub.add_parser("sync-patterns")
    scb = sub.add_parser("sync-coding-bank")
    scb.add_argument("--force", action="store_true", help="rebuild tests even if the bank did not change")
    args = parser.parse_args()
    if args.command == "create-admin":
        create_admin(args.email, args.name)
    elif args.command == "reindex":
        reindex()
    elif args.command == "pool-report":
        pool_report(args.json)
    elif args.command == "pool-rebalance":
        pool_rebalance()
    elif args.command == "batch-status":
        batch_status()
    elif args.command == "next-batch":
        next_batch(args.force, args.no_ai)
    elif args.command == "import-authentic":
        import_authentic(args.path)
    elif args.command == "sync-patterns":
        sync_patterns()
    elif args.command == "sync-coding-bank":
        sync_coding_bank(args.force)
    elif args.command == "generate":
        if not args.company and not args.all and not args.track:
            sys.exit("Use --company <slug>, --all or --track ui_ux_design")
        generate(None if (args.all or not args.company) else args.company, args.per_topic, args.only, args.difficulty, args.fill_to, args.workers,
                 args.track)


if __name__ == "__main__":
    main()
