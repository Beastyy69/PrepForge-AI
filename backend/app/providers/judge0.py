# ===== Yeh file kya karti hai =====
# Code execution entry point: Wandbox (free) ya Judge0. Candidate ka code is server pe KABHI nahi chalta (security).
# Judge0 configure na ho to 503 'unavailable' - jhoota success nahi dikhate.

"""Judge0 client. Candidate code runs ONLY inside Judge0's sandbox, never on the API server.

Two ways to reach Judge0:
- self-hosted: JUDGE0_URL (+ optional JUDGE0_AUTH_TOKEN)
- RapidAPI-hosted: JUDGE0_RAPIDAPI_KEY (JUDGE0_URL defaults to https://JUDGE0_RAPIDAPI_HOST)
If neither is set, execution is reported as unavailable (HTTP 503).
"""

import base64

import httpx

from app.core.config import settings
from app.core.errors import AppError

# Judge0 CE language ids
# Judge0 me har language ka id number.
LANGUAGE_IDS = {"python": 71, "c": 50, "cpp": 54, "java": 62}

# Judge0 status ids -> our status names
# Judge0 ke status numbers ko simple naam me badlo.
_STATUS = {
    3: "accepted",
    4: "wrong_answer",
    5: "time_limit_exceeded",
    6: "compilation_error",
    7: "runtime_error",
    8: "runtime_error",
    9: "runtime_error",
    10: "runtime_error",
    11: "runtime_error",
    12: "runtime_error",
    13: "internal_error",
    14: "exec_format_error",
}


# Judge0 ka base URL: self-hosted URL, warna RapidAPI host.
def _base_url() -> str:
    if settings.judge0_url:
        return settings.judge0_url.rstrip("/")
    if settings.judge0_rapidapi_key:
        return f"https://{settings.judge0_rapidapi_host}"
    return ""


def _use_wandbox() -> bool:
    return settings.code_runner == "wandbox"


# Koi code runner (Wandbox ya Judge0) configured hai ya nahi.
def available() -> bool:
    return _use_wandbox() or bool(_base_url())


def provider_name() -> str:
    if _use_wandbox():
        return "wandbox"
    return "judge0-rapidapi" if settings.judge0_rapidapi_key else "judge0"


def _headers() -> dict:
    headers = {}
    if settings.judge0_rapidapi_key:
        headers["X-RapidAPI-Key"] = settings.judge0_rapidapi_key
        headers["X-RapidAPI-Host"] = settings.judge0_rapidapi_host
    if settings.judge0_auth_token:
        headers["X-Auth-Token"] = settings.judge0_auth_token
    return headers


def _b64(s: str) -> str:
    return base64.b64encode(s.encode("utf-8")).decode("ascii")


def _unb64(s: str | None) -> str:
    return base64.b64decode(s).decode("utf-8", errors="replace") if s else ""


# Output compare karte waqt extra spaces/blank lines ignore karo.
def normalise_output(text: str) -> str:
    """Compare outputs ignoring trailing spaces and trailing blank lines."""
    return "\n".join(line.rstrip() for line in text.strip().splitlines())


# Program ka output expected se match karta hai? Lambe outputs (Wandbox) sirf hash ke roop me aate hain.
def output_matches(result: dict, expected: str) -> bool:
    if result.get("stdout_hash"):
        from app.providers.wandbox import output_hash

        return result["stdout_hash"] == output_hash(expected)
    return normalise_output(result["stdout"]) == normalise_output(expected)


# Code + input Judge0 ko bhejo aur result lao.
def run(language: str, source: str, stdin: str, time_limit: float, memory_limit_kb: int) -> dict:
    if _use_wandbox():
        from app.providers import wandbox

        return wandbox.run(language, source, stdin, time_limit, memory_limit_kb)
    if not available():
        raise AppError(503, "code_execution_unavailable", "Code execution service (Judge0) is not configured")
    payload = {
        "language_id": LANGUAGE_IDS[language],
        "source_code": _b64(source),
        "stdin": _b64(stdin),
        "cpu_time_limit": time_limit,
        "wall_time_limit": time_limit * 3,
        "memory_limit": memory_limit_kb,
        "enable_network": False,
    }
    try:
        response = httpx.post(
            f"{_base_url()}/submissions",
            params={"base64_encoded": "true", "wait": "true"},
            json=payload,
            headers=_headers(),
            timeout=60,
        )
    except httpx.HTTPError as exc:
        raise AppError(503, "code_execution_unavailable", "Judge0 is unreachable") from exc
    if response.status_code in (401, 403):
        raise AppError(503, "code_execution_unavailable",
                       "Judge0 rejected the API key. Check JUDGE0_RAPIDAPI_KEY (and that you subscribed to Judge0 CE).")
    if response.status_code == 429:
        raise AppError(503, "code_execution_quota", "Code execution limit reached for today. Please try again later.")
    if response.status_code >= 400:
        raise AppError(502, "code_execution_failed", f"Judge0 returned HTTP {response.status_code}")
    data = response.json()
    status_id = (data.get("status") or {}).get("id", 13)
    return {
        "status_id": status_id,
        "status": _STATUS.get(status_id, "processing" if status_id in (1, 2) else "internal_error"),
        "stdout": _unb64(data.get("stdout")),
        "stderr": _unb64(data.get("stderr"))[:4000],
        "compile_output": _unb64(data.get("compile_output"))[:4000],
        "time": data.get("time"),
        "memory": data.get("memory"),
    }


WANDBOX_CHUNK = 26  # max tests per Wandbox request


# Tests ko Wandbox requests me baanto: max 26 tests, aur expected outputs ka size reply-cap (~128 KB) me fit ho.
def _wandbox_chunks(inputs: list[str], expected: list[str] | None) -> list[list[str]]:
    from app.providers.wandbox import REQUEST_BUDGET, RESPONSE_BUDGET, batch_cost

    chunks: list[list[str]] = [[]]
    used = sent = 0
    for i, text in enumerate(inputs):
        cost = batch_cost(expected[i]) if expected else 0
        size = len(text.encode("utf-8"))
        # limits: tests per request, reply size (outputs) and request size (inputs)
        if chunks[-1] and (len(chunks[-1]) >= WANDBOX_CHUNK or used + cost > RESPONSE_BUDGET
                           or sent + size > REQUEST_BUDGET):
            chunks.append([])
            used = sent = 0
        chunks[-1].append(text)
        used += cost
        sent += size
    return chunks


def _any_failed(results: list[dict | None], expected: list[str]) -> bool:
    return any(
        r is not None and (r["status"] != "accepted"
                           or (i < len(expected) and not output_matches(r, expected[i])))
        for i, r in enumerate(results)
    )


# Kai test inputs ek saath chalao. Wandbox: sab ek hi request me (batch harness).
# Judge0: 3-3 tests parallel; stop=True pe pehle fail (error ya galat output, `expected` se) wale batch ke baad ruk jao.
# Result list me None = woh test chala hi nahi.
def run_many(language: str, source: str, inputs: list[str], time_limit: float, memory_limit_kb: int,
             stop: bool, expected: list[str] | None = None) -> list[dict | None]:
    if _use_wandbox():
        from app.providers import wandbox

        chunks = _wandbox_chunks(inputs, expected)
        first = wandbox.run_batch(language, source, chunks[0], time_limit, stop)
        if len(chunks) == 1:
            return first
        # A wrong/slow solution usually fails early: after the first chunk fails, don't spend more requests.
        first_expected = (expected or [])[:len(chunks[0])]
        if any(r is None or r["status"] == "compilation_error" for r in first) or (stop and _any_failed(first, first_expected)):
            return first + [None] * (len(inputs) - len(first))
        # The rest in parallel: one request for all 100+ tests would hit Wandbox's own run-time cap (Java starts a
        # JVM per test). Few workers, because many parallel requests make Wandbox answer "busy".
        from concurrent.futures import ThreadPoolExecutor

        with ThreadPoolExecutor(max_workers=3) as pool:
            parts = list(pool.map(lambda c: wandbox.run_batch(language, source, c, time_limit, stop), chunks[1:]))
        return first + [r for part in parts for r in part]

    from concurrent.futures import ThreadPoolExecutor

    results: list[dict | None] = []
    with ThreadPoolExecutor(max_workers=3) as pool:
        for start in range(0, len(inputs), 3):
            chunk = inputs[start:start + 3]
            results.extend(pool.map(lambda text: run(language, source, text, time_limit, memory_limit_kb), chunk))
            failed = any(
                r["status"] != "accepted"
                or (expected is not None and not output_matches(r, expected[i]))
                for i, r in enumerate(results)
            )
            if failed and (stop or any(r["status"] == "compilation_error" for r in results if r)):
                break
    return results + [None] * (len(inputs) - len(results))
