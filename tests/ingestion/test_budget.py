import json

import pytest

from app.ingestion.budget import BudgetExceeded, CostMeter

NOVA = "us.amazon.nova-2-lite-v1:0"  # 0.33 / 2.75 USD per 1M tokens


def test_stops_before_call(tmp_path):
    meter = CostMeter(tmp_path / "ledger.jsonl", cap_usd=0.01)
    calls = []

    def call():
        ticket = meter.reserve(NOVA, 1000, 1000)  # 0.00308 at most
        calls.append(1)
        meter.record(ticket, 1000, 1000)

    for _ in range(3):
        call()
    with pytest.raises(BudgetExceeded):
        call()
    assert len(calls) == 3
    assert meter.spent() == pytest.approx(0.00924)


def test_ledger_survives_restart(tmp_path):
    path = tmp_path / "ledger.jsonl"
    first = CostMeter(path, cap_usd=1)
    first.record(first.reserve(NOVA, 5000, 1000), 2000, 100)
    first.reserve(NOVA, 1000, 1000)  # the process dies before the reply: counted in full
    again = CostMeter(path, cap_usd=1)
    assert again.spent() == pytest.approx((2000 * 0.33 + 100 * 2.75 + 1000 * 0.33 + 1000 * 2.75) / 1e6)
    assert set(json.loads(path.read_text(encoding="utf-8").splitlines()[0])) == {
        "id",
        "model",
        "in",
        "out",
        "usd",
        "ts",
    }


def test_refused_call_costs_nothing(tmp_path):
    meter = CostMeter(tmp_path / "ledger.jsonl", cap_usd=1)
    meter.cancel(meter.reserve(NOVA, 1000, 1000))
    assert meter.spent() == 0


def test_unknown_price(tmp_path):
    with pytest.raises(KeyError):
        CostMeter(tmp_path / "ledger.jsonl", cap_usd=1).reserve("some-other-model", 1, 1)
