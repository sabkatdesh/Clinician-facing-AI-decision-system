import pytest
from pydantic import ValidationError

from app.cards.registry import DEFAULT_PATH, load_registry

ROW = "- {slug: zorblax-fever, name: Zorblax fever, group: invented, batch: 0}\n"


def test_load(tmp_path):
    path = tmp_path / "d.yaml"
    path.write_text(ROW, encoding="utf-8")
    assert load_registry(path)[0].synonyms == []


def test_duplicate_slug_refused(tmp_path):
    path = tmp_path / "d.yaml"
    path.write_text(ROW + ROW, encoding="utf-8")
    with pytest.raises((ValueError, ValidationError)):
        load_registry(path)


def test_the_real_list_has_120_diseases_in_batches():
    diseases = load_registry(DEFAULT_PATH)
    assert len(diseases) == 120
    sizes = {b: sum(d.batch == b for d in diseases) for b in {d.batch for d in diseases}}
    assert sizes[0] == 2 and all(size <= 10 for batch, size in sizes.items() if batch)
