# citecheck

citecheck reads legal text (a brief, a memo, or output from a language model) and reports which case citations and quotations hold up. It flags citations that do not resolve to a real opinion, real citations attached to the wrong case name, and quoted passages that do not appear in the cited opinion.

It runs on free sources only: [eyecite](https://github.com/freelawproject/eyecite) for parsing and [CourtListener](https://www.courtlistener.com) for case law. You supply your own free CourtListener API token.

## Install

    pip install -e .

## Setup

Create a free CourtListener account, copy your API token from your profile, and export it:

    export COURTLISTENER_TOKEN=your-token-here

## Use

    citecheck brief.txt
    citecheck brief.txt --json
    citecheck brief.txt --no-quotes
    cat memo.txt | citecheck - --fail-on not_found

Exit code is 0 when nothing at or above the --fail-on level is found, so the tool can sit in a pre-filing script or CI job.

## Statuses

- verified: the citation resolves to a real opinion and any quoted passages were found in it.
- quote_mismatch: the case exists but a quoted passage was not found in the opinion text.
- not_found: the citation does not resolve to any opinion. This is the strongest sign of a fabricated case.
- ambiguous: the citation matches more than one case.
- unchecked: citecheck could not check it (missing token, network error). It never reports a citation as valid when it could not check it.

A verified citation can still carry a note when the case name in your text differs from the name of the case the citation points to.

## Limits

citecheck checks that cases exist and that quotes are accurate. A quote is matched to the citation that follows it in the same passage, so a quote placed after its citation is not checked. It does not judge whether a case supports the legal proposition it is cited for, whether it is still good law, or whether a pin cite is on the right page. Statutes, regulations, and short-form citations (id., supra) are not checked in this version. Treat the output as a screen that catches obvious errors, and read the cases.

## Benchmark

The bench/ folder holds a growing dataset of citation failures taken from published sanctions orders, labeled by failure type, plus a script to score any checker against it. See bench/README.md to contribute.

## Development

    pip install -e ".[dev]"
    pytest

Tests run offline with a fake HTTP session. The resolver follows CourtListener's v4 API as documented; verify the endpoint and response fields against their current docs before a release, since the live API has not been exercised from the development environment.

## Credit

Case law and the citation-lookup API are provided by the Free Law Project through CourtListener. Citation parsing is by eyecite.

## License

Code: MIT. Benchmark data: CC BY 4.0.
