from difflib import SequenceMatcher
from pathlib import Path
from typing import List, Optional

import requests

from . import resolve
from .extract import extract_citations
from .models import CitationResult, Status
from .quotes import check_quote, fetch_opinion_text

NAME_MATCH_THRESHOLD = 0.5


def _name_key(name: str) -> str:
    return " ".join(name.lower().replace(" v. ", " v ").replace(".", "").split())


def names_differ(claimed: Optional[str], actual: Optional[str]) -> bool:
    if not claimed or not actual:
        return False
    return SequenceMatcher(None, _name_key(claimed), _name_key(actual)).ratio() < NAME_MATCH_THRESHOLD


def check(
    text: str,
    token: Optional[str] = None,
    check_quotes: bool = True,
    cache_dir: Optional[Path] = None,
    session: Optional[requests.Session] = None,
) -> List[CitationResult]:
    """Check every full case citation in `text`. Never raises on network problems;
    those citations come back as Status.UNCHECKED with a note."""
    extracted = extract_citations(text)
    token = resolve.get_token(token)

    def unchecked(c, note):
        return CitationResult(
            citation=c.text, status=Status.UNCHECKED, start=c.start, end=c.end,
            claimed_case_name=c.claimed_name, note=note,
        )

    if not token:
        return [unchecked(c, "No CourtListener token (set COURTLISTENER_TOKEN).") for c in extracted]
    if not extracted:
        return []

    session = session or requests.Session()
    try:
        resolutions = resolve.lookup(text, token, session)
    except (resolve.ResolverError, requests.RequestException) as e:
        return [unchecked(c, f"Lookup failed: {e}") for c in extracted]

    results: List[CitationResult] = []
    for c in extracted:
        r = resolve.match(resolutions, c.start, c.end)
        if r is None:
            results.append(unchecked(c, "CourtListener did not return a result for this citation."))
            continue
        if r.http_status == 404:
            results.append(CitationResult(
                citation=c.text, status=Status.NOT_FOUND, start=c.start, end=c.end,
                claimed_case_name=c.claimed_name, note=r.error or "No matching opinion found.",
            ))
            continue
        if r.http_status == 300 or len(r.clusters) > 1:
            results.append(CitationResult(
                citation=c.text, status=Status.AMBIGUOUS, start=c.start, end=c.end,
                claimed_case_name=c.claimed_name,
                note="Citation matches more than one case: " + "; ".join(
                    cl.get("case_name", "?") for cl in r.clusters[:5]),
            ))
            continue
        if r.http_status != 200 or not r.clusters:
            results.append(unchecked(c, f"Unexpected lookup status {r.http_status}. {r.error}"))
            continue

        cluster = r.clusters[0]
        url = cluster.get("absolute_url")
        res = CitationResult(
            citation=c.text, status=Status.VERIFIED, start=c.start, end=c.end,
            case_name=cluster.get("case_name"),
            url=(resolve.BASE + url) if url and url.startswith("/") else url,
            claimed_case_name=c.claimed_name,
        )
        res.name_mismatch = names_differ(c.claimed_name, res.case_name)
        if res.name_mismatch:
            res.note = "Citation exists, but belongs to a differently named case."

        if check_quotes and c.quotes and cluster.get("id"):
            try:
                opinion = fetch_opinion_text(int(cluster["id"]), token, session, cache_dir)
            except requests.RequestException as e:
                res.note = (res.note + " " if res.note else "") + f"Could not fetch opinion text: {e}"
                results.append(res)
                continue
            res.quotes = [check_quote(q, opinion) for q in c.quotes]
            if any(not q.found for q in res.quotes):
                res.status = Status.QUOTE_MISMATCH
        results.append(res)
    return results
