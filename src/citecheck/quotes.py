"""Quote normalization and matching against opinion text."""
import hashlib
import html
import re
import json
from difflib import SequenceMatcher
from pathlib import Path
from typing import List, Optional

import requests

from .models import QuoteResult
from .resolve import BASE, headers

FOUND_THRESHOLD = 0.9
MIN_FRAGMENT_WORDS = 4

_TAG = re.compile(r"<[^>]+>")
_BRACKET = re.compile(r"\[[^\]]*\]")
_NONWORD = re.compile(r"[^a-z0-9 ]+")


def normalize(s: str) -> str:
    s = html.unescape(s).lower()
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = s.replace("—", " ").replace("–", " ").replace("-", " ")
    s = _NONWORD.sub(" ", s)
    return re.sub(r"\s+", " ", s).strip()


def fragments(quote: str) -> List[str]:
    """Split a quote at ellipses and bracketed alterations into checkable pieces."""
    parts = re.split(r"\.\s*\.\s*\.|…|\[[^\]]*\]", quote)
    frags = [normalize(p) for p in parts]
    return [f for f in frags if len(f.split()) >= MIN_FRAGMENT_WORDS]


def _best_ratio(fragment: str, haystack: str) -> float:
    if fragment in haystack:
        return 1.0
    words = haystack.split()
    n = len(fragment.split())
    if n == 0 or len(words) < n:
        return 0.0
    best = 0.0
    step = max(1, n // 4)
    frag_len = len(fragment)
    for i in range(0, len(words) - n + 1, step):
        window = " ".join(words[i : i + n + 2])
        if abs(len(window) - frag_len) > frag_len * 0.5:
            continue
        sm = SequenceMatcher(None, fragment, window, autojunk=False)
        if sm.real_quick_ratio() < best or sm.quick_ratio() < best:
            continue
        best = max(best, sm.ratio())
        if best >= 0.99:
            break
    return best


def check_quote(quote: str, opinion_text: str) -> QuoteResult:
    hay = normalize(opinion_text)
    frags = fragments(quote)
    if not frags:
        return QuoteResult(quote=quote, found=False, score=0.0)
    score = min(_best_ratio(f, hay) for f in frags)
    return QuoteResult(quote=quote, found=score >= FOUND_THRESHOLD, score=round(score, 3))


def _strip_html(s: str) -> str:
    return html.unescape(_TAG.sub(" ", s))


def _cache_path(cache_dir: Path, key: str) -> Path:
    return cache_dir / (hashlib.sha256(key.encode()).hexdigest()[:24] + ".txt")


def fetch_opinion_text(
    cluster_id: int, token: str, session: Optional[requests.Session] = None,
    cache_dir: Optional[Path] = None,
) -> str:
    """Download all opinion text for a cluster. Field names follow CourtListener's v4 API."""
    if cache_dir:
        p = _cache_path(cache_dir, f"cluster:{cluster_id}")
        if p.exists():
            return p.read_text(encoding="utf-8")
    session = session or requests.Session()
    r = session.get(f"{BASE}/api/rest/v4/clusters/{cluster_id}/", headers=headers(token), timeout=60)
    r.raise_for_status()
    texts = []
    for url in r.json().get("sub_opinions", []):
        o = session.get(url, headers=headers(token), timeout=60)
        o.raise_for_status()
        d = o.json()
        body = d.get("plain_text") or ""
        if not body.strip():
            body = _strip_html(d.get("html_with_citations") or d.get("html") or "")
        texts.append(body)
    text = "\n\n".join(texts)
    if cache_dir and text:
        cache_dir.mkdir(parents=True, exist_ok=True)
        _cache_path(cache_dir, f"cluster:{cluster_id}").write_text(text, encoding="utf-8")
    return text
