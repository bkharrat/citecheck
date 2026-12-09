from citecheck.quotes import check_quote, fragments

OPINION = (
    "This right of privacy, whether it be founded in the Fourteenth Amendment's concept of personal "
    "liberty and restrictions upon state action, as we feel it is, or, as the District Court determined, "
    "in the Ninth Amendment's reservation of rights to the people, is broad enough to encompass a "
    "woman's decision whether or not to terminate her pregnancy."
)


def test_exact_quote():
    q = "is broad enough to encompass a woman's decision whether or not to terminate her pregnancy"
    assert check_quote(q, OPINION).found


def test_punctuation_and_curly_apostrophe():
    q = "is broad enough to encompass a woman’s decision, whether or not to terminate her pregnancy"
    assert check_quote(q, OPINION).found


def test_ellipsis_and_brackets():
    q = "This right of privacy . . . is broad enough to encompass a [person's] decision whether or not to terminate"
    assert check_quote(q, OPINION).found


def test_invented_sentence_fails():
    q = "the Constitution guarantees every citizen an absolute right to decline any government regulation"
    assert not check_quote(q, OPINION).found


def test_fragments_split_on_ellipsis():
    assert len(fragments("one two three four five . . . six seven eight nine ten")) == 2
