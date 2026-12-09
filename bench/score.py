"""Score citecheck against bench/cases.jsonl. Usage: python bench/score.py bench/cases.jsonl"""
import json
import sys
from collections import defaultdict

from citecheck import Status, check

FLAGGED = {Status.NOT_FOUND, Status.QUOTE_MISMATCH}


def main(path):
    caught = defaultdict(int)
    total = defaultdict(int)
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        row = json.loads(line)
        results = check(row["text_excerpt"])
        hit = any(r.status in FLAGGED or r.name_mismatch for r in results)
        total[row["failure_type"]] += 1
        caught[row["failure_type"]] += int(hit)
    if not total:
        print("No entries in benchmark file.")
        return
    for ft in sorted(total):
        print(f"{ft}: flagged {caught[ft]}/{total[ft]}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "bench/cases.jsonl")
