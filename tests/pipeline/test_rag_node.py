"""M02: rag_node searches the knowledge store directly, with no chapter-matching model call."""

from types import SimpleNamespace

import app.pipeline.graph as graph
from app.retrieval import search as search_module
from tests.knowledge.fake_embedder import FakeEmbedder

DIAGNOSIS = SimpleNamespace(
    primary_diagnosis="zebra fever", alternative_diagnosis_1="harbor cough", alternative_diagnosis_2="meadow colic"
)


def test_rag_node_searches_once_per_diagnosis(monkeypatch):
    queries = []
    monkeypatch.setattr(graph, "rag_search", lambda query: queries.append(query) or [{"content": query}])
    result = graph.rag_node({"provisional_diagnosis": DIAGNOSIS})
    assert len(queries) == 3 and "zebra fever" in queries[0]
    assert set(result["rag_results"]) == {"primary_results", "alt1_results", "alt2_results"}
    assert not hasattr(graph, "get_chapter_matches")


def test_search_maps_hits_and_collapses_whitespace(monkeypatch):
    seen = {}
    hit = SimpleNamespace(
        text="synthetic", contextual_header="Synthetic > part", section_title="part", page_start=2, page_end=3,
        source_title="Synthetic",
    )  # fmt: skip

    class Store:
        def hybrid_search(self, query, vector, *, embedding_model):
            seen.update(query=query, model=embedding_model)
            return [hit]

    monkeypatch.setattr(search_module, "get_embedder", FakeEmbedder)
    monkeypatch.setattr(search_module, "get_store", Store)
    assert search_module.search("  a\n   b ") == [
        {
            "content": "synthetic", "chapter_title": "Synthetic > part", "subsection_title": "part",
            "page_start": 2, "page_end": 3, "source_title": "Synthetic",
        }
    ]  # fmt: skip
    assert seen == {"query": "a b", "model": "fake-bow-1024"}
    assert search_module.search("   ") == []
