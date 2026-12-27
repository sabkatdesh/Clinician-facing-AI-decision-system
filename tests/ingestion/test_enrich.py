"""From a parsed book to a bundle, with a fake model and a fake embedder."""

import json

import pytest

from app.ingestion.budget import CostMeter
from app.ingestion.enrich import Enricher
from app.ingestion.loader import expected_stats
from app.ingestion.run import Ingestion, TargetRefused, database_url
from tests.knowledge.fake_embedder import FakeEmbedder


class Titan(FakeEmbedder):
    model_id = "amazon.titan-embed-text-v2:0"


class WordTokenizer:
    def encode(self, text, **_):
        return text.split()


@pytest.fixture
def enricher(pdf, profile, tmp_path, monkeypatch):
    monkeypatch.setattr("app.ingestion.chunker._encoding", WordTokenizer)  # tiktoken downloads its table on first use
    run = Ingestion(profile, pdf, tmp_path)
    run.parse(workers=1)
    run.qa()

    def converse(model, system, text, max_tokens=0):
        return json.dumps({"1": "treatment"})

    return Enricher(run, CostMeter(tmp_path / "ledger", 1), converse)


def test_bundle_twice_is_the_same(enricher):
    first = enricher.bundle(Titan(), progress=lambda _: None)
    assert first == enricher.bundle(Titan(), progress=lambda _: None)
    stats = expected_stats(first)
    assert stats["sections"] == len(enricher.book.sections)
    assert stats["tables"] == len(enricher.book.tables) and stats["table_chunks"] and stats["figure_chunks"]


def test_every_section_text_is_in_its_chunks(enricher):
    bundle = enricher.bundle(Titan(), progress=lambda _: None)
    for s in bundle.sections:
        mine = [c for c in bundle.chunks if c["section_key"] == s["key"] and not c["table_key"] and not c["figure_key"]]
        assert " ".join(c["text"] for c in mine).split() == s["text"].split()


def test_figure_notes_reach_the_bundle(enricher):
    number = enricher.book.figures[0].number
    enricher.notes_dir.mkdir()
    value = {number: {"kind": "flowchart", "purpose": "Decides about tea.", "steps": ["Salty -> Drink"]}}
    (enricher.notes_dir / "f.yaml").write_text(json.dumps(value), encoding="utf-8")
    bundle = enricher.bundle(Titan(), progress=lambda _: None)
    (figure,) = [f for f in bundle.figures if f["number"] == number]
    assert "Salty -> Drink" in figure["description"] and figure["needs_review"]
    mine = " ".join(c["text"] for c in bundle.chunks if c["figure_key"] == number)
    assert "Decides about tea." in mine and "Salty" not in " ".join(c["text"] for c in bundle.chunks)
    assert mine


def test_render_leaves_caption_only_figures_out(enricher, tmp_path):
    first, *others = [f.number for f in enricher.book.figures]
    rules = enricher.profile.describe.model_copy(update={"caption_only": [first]})
    enricher.profile = enricher.profile.model_copy(update={"describe": rules})
    assert enricher.render_figures(tmp_path / "out") == len(others)
    assert {p.stem for p in (tmp_path / "out").iterdir()} == {n.replace(" ", "_") for n in others}


def test_an_unbuilt_book_is_refused(pdf, profile, tmp_path):
    with pytest.raises(FileNotFoundError):
        Enricher(Ingestion(profile, pdf, tmp_path), CostMeter(tmp_path / "ledger", 1))


def test_database_target():
    dev, main = "postgresql://dev-host/db", "postgresql://user.futzvzrxmupbnpkymfbf@host/db"
    environ = {"DEV_SUPABASE_DB_URL": dev, "SUPABASE_DB_URL": main}
    assert database_url("dev", environ) == dev
    assert database_url("main", environ, yes_main=True) == main
    for target, values in (("main", environ), ("dev", {}), ("dev", {"DEV_SUPABASE_DB_URL": main})):
        with pytest.raises(TargetRefused):
            database_url(target, values)
