"""Resolve citations against CourtListener's citation-lookup API.

Endpoint details (path, field names, size limits) are written from the public docs
and should be re-verified against https://www.courtlistener.com/help/api/rest/citation-lookup/
before a release.
"""
import os
import time
from dataclasses import dataclass
from typing import Dict, List, Optional

import requests

BASE = "https://www.courtlistener.com"
LOOKUP_URL = BASE + "/api/rest/v4/citation-lookup/"
MAX_CHARS = 60_000  # stay under the per-request text limit


@dataclass
class Resolution:
    start: int
    end: int
    http_status: int          # 200 found, 300 ambiguous, 404 not found, other = error
    clusters: List[dict]
    error: str = ""


class ResolverError(Exception):
    pass


def get_token(token: Optional[str] = None) -> Optional[str]:
    return token or os.environ.get("COURTLISTENER_TOKEN")


def headers(token: str) -> Dict[str, str]:
    return {"Authorization": f"Token {token}", "User-Agent": "citecheck/0.1"}


def _chunks(text: str):
    """Yield (offset, chunk) pieces no longer than MAX_CHARS, split at paragraph breaks."""
    pos = 0
    while pos < len(text):
        end = min(pos + MAX_CHARS, len(text))
        if end < len(text):
            cut = text.rfind("\n\n", pos, end)
            if cut > pos:
                end = cut + 2
        yield pos, text[pos:end]
        pos = end


def _post(session, token: str, chunk: str, retries: int = 3) -> list:
    for attempt in range(retries + 1):
        r = session.post(LOOKUP_URL, data={"text": chunk}, headers=headers(token), timeout=60)
        if r.status_code == 429 and attempt < retries:
            wait = float(r.headers.get("Retry-After", 2 ** attempt * 5))
            time.sleep(min(wait, 120))
            continue
        if r.status_code in (401, 403):
            raise ResolverError("CourtListener rejected the API token (check COURTLISTENER_TOKEN).")
        r.raise_for_status()
        return r.json()
    raise ResolverError("CourtListener rate limit not clearing; try again later.")


def lookup(text: str, token: str, session: Optional[requests.Session] = None) -> List[Resolution]:
    """Return one Resolution per citation CourtListener recognized in `text`."""
    session = session or requests.Session()
    out: List[Resolution] = []
    for offset, chunk in _chunks(text):
        for item in _post(session, token, chunk):
            out.append(
                Resolution(
                    start=offset + int(item.get("start_index", 0)),
                    end=offset + int(item.get("end_index", 0)),
                    http_status=int(item.get("status", 0)),
                    clusters=item.get("clusters") or [],
                    error=item.get("error_message") or "",
                )
            )
    return out


def match(resolutions: List[Resolution], start: int, end: int) -> Optional[Resolution]:
    """Find the resolution whose span overlaps the extracted citation span most."""
    best, best_overlap = None, 0
    for r in resolutions:
        overlap = min(end, r.end) - max(start, r.start)
        if overlap > best_overlap:
            best, best_overlap = r, overlap
    return best
