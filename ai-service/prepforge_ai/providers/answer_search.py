# ===== Yeh file kya karti hai =====
# Published answer dhoondhna: reputable public sources (Wikipedia, official docs, GfG...) search karke
# unka text lana. Text sirf memory me rehta hai (compare/judge ke liye) - database me kabhi save nahi hota.
#   none      -> kuch nahi (AI-only check)
#   wikipedia -> free Wikipedia API (key nahi chahiye)
#   brave     -> Brave Search API (BRAVE_SEARCH_API_KEY), sirf allowlisted domains

"""Search providers for published answers (reputable domains only)."""

import html
import re
from dataclasses import dataclass
from urllib.parse import urlparse

import httpx

from prepforge_ai.config import settings

USER_AGENT = "PrepForgeAnswerCheck/1.0 (educational question verification)"

# Sirf yeh domains "reputable" maane jaate hain.
REPUTABLE_DOMAINS = (
    "wikipedia.org", "geeksforgeeks.org", "docs.python.org", "cppreference.com",
    "learn.microsoft.com", "docs.oracle.com", "postgresql.org", "dev.mysql.com", "developer.mozilla.org",
    "britannica.com", "merriam-webster.com", "dictionary.cambridge.org", "ietf.org", "rfc-editor.org",
    "kernel.org", "w3.org", "nist.gov", "khanacademy.org", "openstax.org", "mit.edu", "stanford.edu",
    "indiabix.com", "gnu.org", "isocpp.org",
)


@dataclass
class SourceDoc:
    url: str
    title: str
    text: str  # plain text excerpt, kept in memory only


class SearchError(Exception):
    pass


def is_reputable(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in REPUTABLE_DOMAINS)


def _strip_html(raw: str) -> str:
    raw = re.sub(r"(?is)<(script|style|nav|footer|header)[^>]*>.*?</\1>", " ", raw)
    text = re.sub(r"(?s)<[^>]+>", " ", raw)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def _wikipedia(query: str, limit: int) -> list[SourceDoc]:
    api = "https://en.wikipedia.org/w/api.php"
    headers = {"User-Agent": USER_AGENT}
    try:
        r = httpx.get(api, params={"action": "query", "list": "search", "srsearch": query, "srlimit": limit,
                                   "format": "json"}, headers=headers, timeout=20)
        r.raise_for_status()
        hits = r.json().get("query", {}).get("search", [])
        if not hits:
            return []
        ids = "|".join(str(h["pageid"]) for h in hits)
        r = httpx.get(api, params={"action": "query", "prop": "extracts|info", "explaintext": 1, "exchars": 6000,
                                   "pageids": ids, "inprop": "url", "format": "json"}, headers=headers, timeout=20)
        r.raise_for_status()
    except httpx.HTTPError as exc:
        raise SearchError(f"Wikipedia request failed: {type(exc).__name__}") from exc
    pages = r.json().get("query", {}).get("pages", {})
    docs = [SourceDoc(p.get("fullurl", ""), f"{p['title']} (Wikipedia)", p.get("extract", "")) for p in pages.values()]
    return [d for d in docs if d.text]


def _brave(query: str, limit: int) -> list[SourceDoc]:
    if not settings.brave_search_api_key:
        raise SearchError("BRAVE_SEARCH_API_KEY is not configured")
    try:
        r = httpx.get("https://api.search.brave.com/res/v1/web/search", params={"q": query, "count": 10},
                      headers={"X-Subscription-Token": settings.brave_search_api_key, "Accept": "application/json"},
                      timeout=20)
        r.raise_for_status()
    except httpx.HTTPError as exc:
        raise SearchError(f"Brave search failed: {type(exc).__name__}") from exc
    docs = []
    for res in r.json().get("web", {}).get("results", []):
        url = res.get("url", "")
        if not is_reputable(url):
            continue
        try:
            page = httpx.get(url, headers={"User-Agent": USER_AGENT}, timeout=20, follow_redirects=True)
            text = _strip_html(page.text)[:8000] if page.status_code == 200 else ""
        except httpx.HTTPError:
            text = ""
        text = text or _strip_html(res.get("description", ""))
        if text:
            docs.append(SourceDoc(url, _strip_html(res.get("title", url)), text))
        if len(docs) >= limit:
            break
    return docs


def search(query: str, limit: int | None = None) -> list[SourceDoc]:
    provider = settings.answer_source_provider
    limit = limit or settings.answer_source_max_docs
    if provider == "wikipedia":
        return [d for d in _wikipedia(query, limit) if is_reputable(d.url)]
    if provider == "brave":
        return _brave(query, limit)
    return []


def enabled() -> bool:
    return settings.answer_source_provider in ("wikipedia", "brave")
