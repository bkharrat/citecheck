from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import List, Optional


class Status(str, Enum):
    VERIFIED = "verified"            # citation resolves to a real opinion
    QUOTE_MISMATCH = "quote_mismatch"  # case exists but a quoted passage is not in it
    NOT_FOUND = "not_found"          # citation does not resolve: likely fabricated
    AMBIGUOUS = "ambiguous"          # citation matches more than one case
    UNCHECKED = "unchecked"          # could not be checked (no API token, network error, unsupported type)


@dataclass
class QuoteResult:
    quote: str
    found: bool
    score: float  # 0..1 similarity of best match in the opinion text


@dataclass
class CitationResult:
    citation: str
    status: Status
    start: int
    end: int
    case_name: Optional[str] = None
    url: Optional[str] = None
    claimed_case_name: Optional[str] = None
    name_mismatch: bool = False
    quotes: List[QuoteResult] = field(default_factory=list)
    note: str = ""

    def to_dict(self):
        d = asdict(self)
        d["status"] = self.status.value
        return d
