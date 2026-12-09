import argparse
import json
import sys
from pathlib import Path

from .checker import check
from .models import Status

MARK = {
    Status.VERIFIED: "OK  ",
    Status.QUOTE_MISMATCH: "QUOT",
    Status.NOT_FOUND: "FAIL",
    Status.AMBIGUOUS: "AMBG",
    Status.UNCHECKED: "????",
}

FAIL_SETS = {
    "not_found": {Status.NOT_FOUND},
    "quote_mismatch": {Status.NOT_FOUND, Status.QUOTE_MISMATCH},
    "any": {Status.NOT_FOUND, Status.QUOTE_MISMATCH, Status.AMBIGUOUS, Status.UNCHECKED},
}


def build_parser():
    p = argparse.ArgumentParser(prog="citecheck", description="Verify legal citations and quotes against CourtListener.")
    p.add_argument("file", help="Text file to check, or - for stdin")
    p.add_argument("--json", action="store_true", help="Print results as JSON")
    p.add_argument("--no-quotes", action="store_true", help="Skip quote checking (faster)")
    p.add_argument("--fail-on", choices=sorted(FAIL_SETS), default="quote_mismatch",
                   help="Exit nonzero when any citation has this status or worse (default: quote_mismatch)")
    p.add_argument("--cache-dir", default=str(Path.home() / ".cache" / "citecheck"))
    return p


def render(results):
    if not results:
        return "No case citations found."
    lines = []
    for r in results:
        label = r.case_name or r.claimed_case_name or ""
        lines.append(f"[{MARK[r.status]}] {r.citation}  {label}".rstrip())
        if r.url:
            lines.append(f"       {r.url}")
        if r.note:
            lines.append(f"       {r.note}")
        for q in r.quotes:
            if not q.found:
                lines.append(f"       quote not found (best match {q.score:.2f}): “{q.quote[:100]}...”")
    counts = {}
    for r in results:
        counts[r.status.value] = counts.get(r.status.value, 0) + 1
    lines.append("")
    lines.append("Summary: " + ", ".join(f"{v} {k}" for k, v in sorted(counts.items())))
    return "\n".join(lines)


def main(argv=None):
    args = build_parser().parse_args(argv)
    text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
    results = check(text, check_quotes=not args.no_quotes, cache_dir=Path(args.cache_dir))
    if args.json:
        print(json.dumps([r.to_dict() for r in results], indent=2))
    else:
        print(render(results))
    return 1 if any(r.status in FAIL_SETS[args.fail_on] for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
