# Handoff notes for any AI assistant or developer continuing this project

Project: citecheck, an open source Python tool that checks legal case citations and quotations against CourtListener. Owner: Bilal Kharrat. License: MIT for code, CC BY 4.0 for benchmark data. Goal: publish on GitHub and PyPI, free to run.

## Layout

- src/citecheck/models.py: Status enum, QuoteResult and CitationResult dataclasses.
- src/citecheck/extract.py: eyecite-based extraction of full case citations, claimed case names, and long quoted passages in the sentence before each citation.
- src/citecheck/resolve.py: POSTs text to CourtListener's citation-lookup endpoint in chunks, retries on HTTP 429, matches results back to extracted citations by character-span overlap.
- src/citecheck/quotes.py: normalization, fragment splitting at ellipses and brackets, exact then fuzzy matching (threshold 0.9), opinion text fetching with an on-disk cache.
- src/citecheck/checker.py: check() ties it together and never raises on network errors; failures become status unchecked.
- src/citecheck/cli.py: command line with --json, --no-quotes, --fail-on, --cache-dir.
- tests/: offline tests using a fake HTTP session.
- bench/: benchmark schema, scorer, and an empty cases.jsonl.

## State at handoff

Written and tested offline: everything above. Not yet verified: the live CourtListener calls. The development environment could not reach courtlistener.com, so the endpoint path, request format, response field names (start_index, end_index, status, clusters, sub_opinions, plain_text, html_with_citations), batch limits, and rate limits were written from memory of the public docs. First task for whoever continues: run with a real token on a short sample brief and fix any field-name mismatches in resolve.py and quotes.py.

## Next steps, in order

1. Run pytest, then run citecheck on a real sample with COURTLISTENER_TOKEN set and fix any live API mismatches.
2. Read CourtListener's API terms and confirm attribution wording in the README.
3. Fill bench/cases.jsonl with real entries from published sanctions orders. Each must link its source order and be checked by a person. Do not invent entries.
4. Add a GitHub Actions workflow that runs pytest on push.
5. Add CONTRIBUTING.md, then git init, push to GitHub, and publish to PyPI.
6. Later: short-form citations (id., supra), statute and regulation checking, a small hosted web demo.

## Rules for this project

- Never report a citation as valid when it could not be checked; use unchecked.
- Be honest in the README about what the tool cannot do (it does not judge legal reasoning).
- No paid services. Never hardcode tokens.
