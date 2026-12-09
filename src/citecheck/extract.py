"""Citation and quotation extraction. Uses eyecite for citations."""
import re
from dataclasses import dataclass
from typing import List, Optional

from eyecite import get_citations
from eyecite.models import FullCaseCitation


@dataclass
class ExtractedCitation:
    text: str                    # e.g. "410 U.S. 113"
    start: int
    end: int
    claimed_name: Optional[str]  # "Roe v. Wade" as written in the document
    quotes: List[str]            # quoted passages attributed to this citation


_QUOTE_RE = re.compile(r'[“"]([^”"]{40,}?)[”"]')


def _quote_window(text: str, start: int, prev_end: int) -> str:
    """Text between the previous citation (or paragraph break) and this citation.
    Searching back to the previous citation avoids mistaking the period in
    "v." for a sentence boundary."""
    lo = max(prev_end, start - 600)
    para = text.rfind("\n\n", lo, start)
    if para >= 0:
        lo = para
    return text[lo:start]


def extract_citations(text: str) -> List[ExtractedCitation]:
    out: List[ExtractedCitation] = []
    prev_end = 0
    for cite in get_citations(text):
        if not isinstance(cite, FullCaseCitation):
            continue
        start, end = cite.span()
        name = None
        if cite.metadata.plaintiff and cite.metadata.defendant:
            name = f"{cite.metadata.plaintiff} v. {cite.metadata.defendant}"
        window = _quote_window(text, start, prev_end)
        prev_end = end
        quotes = [m.group(1).strip() for m in _QUOTE_RE.finditer(window)]
        out.append(
            ExtractedCitation(
                text=cite.matched_text(), start=start, end=end,
                claimed_name=name, quotes=quotes,
            )
        )
    return out
