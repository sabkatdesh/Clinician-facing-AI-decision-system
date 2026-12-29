"""The whole evaluation on a synthetic disease and a fake system (M05a)."""

from __future__ import annotations

from eval.retrieval import datasets as ds
from eval.retrieval.metrics import Item
from eval.retrieval.runner import evaluate
from eval.retrieval.systems import Found, TextSystem

REF = ("book-a", "Book A > Fooitis", 1)


class System(TextSystem):
    def run(self, query):
        item = Item(kind="section", slug=None, tokens=50, text="foomycin 5 mg/kg", sections={REF})
        return Found(ranked=["fooitis"], items=[item], timings_ms={"search": 10.0})


def test_evaluate_counts_hits_misses_and_abstention():
    source = [{"source": "book-a", "section_key": "s1", "page": "1"}]
    facts = ds.FactFile.model_validate(
        {"version": 1, "disease": "fooitis", "card_hash": "x", "facts": [
            {"id": "fooitis-F01", "category": "dose", "text": "dose", "values": ["5 mg/kg"], "source": source},
            {"id": "fooitis-F02", "category": "feature", "text": "rash",
             "source": [{"source": "book-a", "section_key": "s2", "page": "1"}]},
        ]}
    )  # fmt: skip
    queries = [ds.Query(id="q1", disease="fooitis", text="dose?", lang="en")]
    findings = ds.Findings(complaint="rash", positives=["blue rash"])
    vignettes = [
        ds.Vignette(id="v1", expected="fooitis", lang="en", findings=findings),
        ds.Vignette(id="v2", expected=None, lang="en", findings=findings),
    ]
    sections = {("book-a", "s1"): REF[1:], ("book-a", "s2"): ("Book A > Other", 1)}
    metrics, misses, sent = evaluate(System(), {"fooitis": facts}, queries, vignettes, sections, {"fooitis": "Fooitis"})
    assert metrics["candidate_recall_at_1"]["value"] == 1.0
    assert metrics["abstention_outside_kb"]["value"] == 0.0
    assert metrics["fact_recall"]["value"] == 0.5
    assert metrics["dose_recall"]["value"] == 1.0
    assert misses["fact_recall"] == ["fooitis-F02"]
    assert metrics["unlicensed_served"]["value"] == 4  # two vignettes, one query, the as-shipped query
    assert metrics["latency_p95_ms"]["value"] == 10.0
    assert sent > 0
