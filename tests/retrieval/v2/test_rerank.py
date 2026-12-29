"""The rerank call can reorder or abstain, never invent (M05b)."""

from app.retrieval.v2.models import Candidate, Findings
from app.retrieval.v2.rerank import rerank

F = Findings(complaint="cough")
CANDIDATES = [Candidate("a", "A", 3), Candidate("b", "B", 2), Candidate("c", "C", 1)]


def reply(text):
    return lambda system, prompt: text


def slugs(found):
    return [c.slug for c in found]


def test_invented_name_dropped():
    found = rerank(F, CANDIDATES, reply('{"order": ["zzz", "c", "c", "a"]}'))
    assert slugs(found) == ["c", "a", "b"]


def test_bad_reply_keeps_order():
    for text in ("sorry", '{"order": "a"}', "{not json}", '{"order": ["zzz"]}'):
        assert slugs(rerank(F, CANDIDATES, reply(text))) == ["a", "b", "c"]


def test_none_abstains():
    assert rerank(F, CANDIDATES, reply('{"order": []}')) == []
