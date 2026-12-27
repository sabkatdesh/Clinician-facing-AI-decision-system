import pytest
from botocore.exceptions import ClientError

from app.ingestion.budget import BudgetExceeded, CostMeter
from app.ingestion.embed import embed_all
from tests.knowledge.fake_embedder import FakeEmbedder

TITAN = "amazon.titan-embed-text-v2:0"


class Counting(FakeEmbedder):
    model_id = TITAN

    def __init__(self, fail_at=None):
        self.seen, self.fail_at = [], fail_at

    def embed_query(self, text):
        if len(self.seen) == self.fail_at:
            raise RuntimeError("network")
        self.seen.append(text)
        return super().embed_query(text)


@pytest.fixture
def meter(tmp_path):
    return CostMeter(tmp_path / "ledger.jsonl", 1)


TEXTS = [f"tea number {'abcdefghij'[i]}" for i in range(10)]


def test_order_kept(tmp_path, meter):
    vectors = embed_all(TEXTS, Counting(), tmp_path / "v.db", meter, workers=4, count=len)
    for text, vector in zip(TEXTS, vectors, strict=True):
        assert vector == pytest.approx(FakeEmbedder().embed_query(text), abs=1e-6)


def test_resume_uses_cache(tmp_path, meter):
    with pytest.raises(RuntimeError):
        embed_all(TEXTS, Counting(fail_at=6), tmp_path / "v.db", meter, workers=1, count=len)
    second = Counting()
    vectors = embed_all(TEXTS, second, tmp_path / "v.db", meter, workers=1, count=len)
    assert len(vectors) == 10 and len(second.seen) == 4
    third = Counting()
    assert embed_all(TEXTS, third, tmp_path / "v.db", meter, workers=1, count=len) == vectors
    assert third.seen == []


def test_same_text_is_paid_once(tmp_path, meter):
    embedder = Counting()
    first, second = embed_all(["tea", "tea"], embedder, tmp_path / "v.db", meter, workers=2, count=len)
    assert first == second and len(embedder.seen) == 1


def test_other_model_is_embedded_again(tmp_path, meter):
    embed_all(["tea"], Counting(), tmp_path / "v.db", meter, count=len)
    other = Counting()
    other.model_id = "us.amazon.nova-2-lite-v1:0"
    embed_all(["tea"], other, tmp_path / "v.db", meter, count=len)
    assert other.seen == ["tea"]


def test_cap_holds(tmp_path):
    embedder = Counting()
    with pytest.raises(BudgetExceeded):
        embed_all(TEXTS, embedder, tmp_path / "v.db", CostMeter(tmp_path / "l", 0), workers=1, count=len)
    assert embedder.seen == []


class Refusing(Counting):
    """Refuses the first calls the way Bedrock does."""

    def __init__(self, code, times):
        super().__init__()
        self.code, self.left = code, times

    def embed_query(self, text):
        if self.left:
            self.left -= 1
            raise ClientError({"Error": {"Code": self.code, "Message": "no"}}, "InvokeModel")
        return super().embed_query(text)


def test_throttling_waits_longer_each_time_and_costs_nothing(tmp_path, meter):
    waits, embedder = [], Refusing("ThrottlingException", 3)
    embed_all(["tea"], embedder, tmp_path / "v.db", meter, workers=1, count=len, sleep=waits.append)
    assert embedder.seen == ["tea"]
    assert len(waits) == 3 and waits[0] < waits[1] < waits[2]
    assert meter.by_model()[TITAN]["in"] == int(3 * 1.2) + 1  # the refused calls are not counted


def test_throttling_without_end_stops(tmp_path, meter):
    waits = []
    with pytest.raises(ClientError):
        embed_all(["tea"], Refusing("ThrottlingException", 10**6), tmp_path / "v.db", meter, count=len,
                  sleep=waits.append)  # fmt: skip
    assert 15 <= len(waits) <= 25 and meter.spent() == 0


def test_other_refusals_are_not_repeated(tmp_path, meter):
    waits = []
    with pytest.raises(ClientError):
        embed_all(
            ["tea"], Refusing("AccessDeniedException", 1), tmp_path / "v.db", meter, count=len, sleep=waits.append
        )
    assert waits == []
