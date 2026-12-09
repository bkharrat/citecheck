# citecheck benchmark

A dataset of citation failures drawn from published court orders sanctioning or admonishing filers for fabricated or inaccurate authority. The data is licensed CC BY 4.0.

## Format

cases.jsonl holds one JSON object per line:

- id: short unique id, for example sanc-0001
- source_order_url: link to the public order or opinion that identified the problem
- text_excerpt: the passage as it appeared in the filing, including the citation and any quote
- citation: the citation string being tested, for example 123 F.4th 456
- failure_type: one of nonexistent_case, wrong_case_name, fake_quote, unsupported_proposition
- notes: what the court said was wrong

## Contributing

Add entries only from public orders, and always link the source. Quote the minimum text needed to reproduce the failure. Do not include sealed material or personal information beyond what the public order itself states. Open a pull request with one entry per line and make sure each line parses as JSON.

## Scoring

Run python bench/score.py bench/cases.jsonl with COURTLISTENER_TOKEN set. It runs citecheck on each excerpt and prints how many entries of each failure type were flagged. unsupported_proposition entries are expected to be missed in this version, since citecheck does not evaluate legal reasoning; they are included so future checkers can be measured against them.

## Seed data

The seed file is empty on purpose. Every entry must be copied from a real, linked order and verified by a person, and none were added without that check.
