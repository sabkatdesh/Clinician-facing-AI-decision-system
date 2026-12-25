"""Synthetic knowledge rows for the dev-database tests. No textbook text."""

from __future__ import annotations

from app.knowledge.store import NewChunk
from tests.knowledge.fake_embedder import FakeEmbedder

TOPICS = {
    "zebra fever": ["striped rash", "nocturnal whistle", "amber sputum", "salt craving", "cold toes"],
    "harbor cough": ["barking sound", "morning hoarseness", "dry throat", "noisy inhale", "mild chill"],
    "meadow colic": ["cramping belly", "green stool", "poor feeding", "pulling knees", "evening crying"],
    "lantern itch": ["flaky elbows", "red cheeks", "night scratching", "rough patches", "warm creases"],
}


def parents(store) -> dict:
    """One row in every table, linked together. Returns their ids by table name."""
    source = store.insert("sources", {"slug": "synthetic", "title": "Synthetic", "license": "own", "priority": 1})
    document = store.insert("documents", {"source_id": source, "file_name": "synthetic.pdf", "content_hash": "h"})
    disease = store.insert("diseases", {"name": "zebra fever", "synonyms": ["striped fever"]})
    section = store.insert(
        "sections",
        {"document_id": document, "path": "1", "title": "Synthetic", "level": 0, "ordinal": 0, "content_hash": "h"},
    )
    card = store.insert("cards", {"disease_id": disease, "version": 1})
    field = store.insert("card_fields", {"card_id": card, "field": "definition", "value": {"text": "synthetic"}})
    return {
        "sources": source, "documents": document, "diseases": disease, "sections": section,
        "cards": card, "card_fields": field,
    }  # fmt: skip


def twenty_chunks(store) -> dict:
    """4 diseases x 5 chunks. Returns {(disease name, position): chunk id} and the disease ids."""
    fake = FakeEmbedder()
    source = store.insert("sources", {"slug": "synthetic20", "title": "Synthetic", "license": "own", "priority": 1})
    document = store.insert("documents", {"source_id": source, "file_name": "s.pdf", "content_hash": "h20"})
    chunk_ids, disease_ids = {}, {}
    for number, (name, features) in enumerate(TOPICS.items()):
        disease_ids[name] = store.insert("diseases", {"name": f"synthetic {name}"})
        for position, feature in enumerate(features):
            section = store.insert(
                "sections",
                {
                    "document_id": document, "path": f"{number}.{position}", "title": feature, "level": 1,
                    "ordinal": position, "content_hash": "h", "disease_id": disease_ids[name],
                    "section_type": "clinical_features" if position < 3 else "treatment",
                    "page_start": position + 1, "page_end": position + 1,
                },
            )  # fmt: skip
            text = f"{name} shows {feature}"
            (chunk_ids[name, position],) = store.add_chunks(
                [NewChunk(section, 0, text, fake.embed_query(text), fake.model_id, contextual_header=name)]
            )
    return {"chunks": chunk_ids, "diseases": disease_ids}
