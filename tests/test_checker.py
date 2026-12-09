"""Offline tests of the checker using a fake HTTP session."""
from citecheck import Status, check

TEXT = (
    'The Court wrote that "the right of privacy is broad enough to encompass a decision" '
    "in Roe v. Wade, 410 U.S. 113 (1973). Compare Smith v. Jones, 999 U.S. 999 (2099)."
)


class FakeResp:
    def __init__(self, data, status=200):
        self._d, self.status_code, self.headers = data, status, {}

    def json(self):
        return self._d

    def raise_for_status(self):
        pass


class FakeSession:
    def __init__(self, opinion="the right of privacy is broad enough to encompass a decision"):
        self.opinion = opinion

    def post(self, url, data=None, headers=None, timeout=None):
        t = data["text"]
        i, j = t.index("410 U.S. 113"), t.index("999 U.S. 999")
        return FakeResp([
            {"citation": "410 U.S. 113", "start_index": i, "end_index": i + 12, "status": 200,
             "clusters": [{"id": 1, "case_name": "Roe v. Wade", "absolute_url": "/opinion/1/roe/"}]},
            {"citation": "999 U.S. 999", "start_index": j, "end_index": j + 12, "status": 404,
             "error_message": "Citation not found.", "clusters": []},
        ])

    def get(self, url, headers=None, timeout=None):
        if url.endswith("/clusters/1/"):
            return FakeResp({"sub_opinions": ["https://example.test/op/1"]})
        return FakeResp({"plain_text": self.opinion})


def test_no_token_is_unchecked(monkeypatch):
    monkeypatch.delenv("COURTLISTENER_TOKEN", raising=False)
    res = check(TEXT)
    assert res and all(r.status == Status.UNCHECKED for r in res)


def test_verified_and_not_found():
    res = check(TEXT, token="x", session=FakeSession())
    by = {r.citation: r for r in res}
    assert by["410 U.S. 113"].status == Status.VERIFIED
    assert by["999 U.S. 999"].status == Status.NOT_FOUND


def test_fake_quote_flagged():
    res = check(TEXT, token="x", session=FakeSession(opinion="Entirely different opinion text about contracts and nothing else here."))
    by = {r.citation: r for r in res}
    assert by["410 U.S. 113"].status == Status.QUOTE_MISMATCH


def test_no_quotes_flag_skips_fetch():
    res = check(TEXT, token="x", check_quotes=False, session=FakeSession(opinion="unrelated"))
    assert {r.citation: r for r in res}["410 U.S. 113"].status == Status.VERIFIED
