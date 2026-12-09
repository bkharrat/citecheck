from citecheck.extract import extract_citations

SAMPLE = (
    'The Court held that "the right of privacy is broad enough to encompass a woman\'s decision" '
    "in Roe v. Wade, 410 U.S. 113, 153 (1973). See also Brown v. Board of Education, 347 U.S. 483 (1954)."
)


def test_finds_full_case_citations():
    cites = extract_citations(SAMPLE)
    assert [c.text for c in cites] == ["410 U.S. 113", "347 U.S. 483"]


def test_claimed_names():
    cites = extract_citations(SAMPLE)
    assert cites[0].claimed_name == "Roe v. Wade"


def test_quote_attached_to_citation():
    cites = extract_citations(SAMPLE)
    assert len(cites[0].quotes) == 1
    assert cites[0].quotes[0].startswith("the right of privacy")


def test_curly_quotes():
    text = "He wrote “the right of privacy is broad enough to encompass a decision” in Roe v. Wade, 410 U.S. 113 (1973)."
    assert len(extract_citations(text)[0].quotes) == 1


def test_plain_prose_has_no_citations():
    assert extract_citations("This paragraph cites nothing at all, even with numbers like 410 and 113.") == []
