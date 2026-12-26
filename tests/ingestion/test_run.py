import pytest

from app.ingestion.parsers.pymupdf_parser import PyMuPDFParser
from app.ingestion.run import Ingestion, page_range


def test_crash_then_resume(pdf, profile, tmp_path, monkeypatch):
    real, seen = PyMuPDFParser.parse_page, []

    def crashing(self, path, page, used):
        if page == 4 and seen.count(4) == 0:
            seen.append(page)
            raise RuntimeError("power cut")
        seen.append(page)
        return real(self, path, page, used)

    monkeypatch.setattr(PyMuPDFParser, "parse_page", crashing)
    run = Ingestion(profile, pdf, tmp_path)
    with pytest.raises(RuntimeError):
        run.parse(workers=1)
    with pytest.raises(FileNotFoundError, match="page 4"):
        run.build()
    assert run.parse(workers=1) == 2
    assert seen == [2, 3, 4, 4, 5]  # finished pages are not parsed again
    assert run.parse(workers=1) == 0


def test_same_hashes_twice(pdf, profile, tmp_path):
    prints = []
    for folder in ("a", "b"):
        run = Ingestion(profile, pdf, tmp_path / folder)
        run.parse(workers=1)
        prints.append(run.qa()["fingerprint"])
    assert prints[0] == prints[1]


def test_part_of_a_book(pdf, profile, tmp_path):
    run = Ingestion(profile, pdf, tmp_path)
    run.parse("5-5", workers=1)
    result = run.qa("5-5")
    assert (result["outline_nodes"], result["outline_covered"], result["words_missing"]) == (3, 3, 0)


def test_changed_profile_is_parsed_again(pdf, profile, tmp_path):
    Ingestion(profile, pdf, tmp_path).parse(workers=1)
    layout = profile.layout.model_copy(update={"columns": 1})
    assert Ingestion(profile.model_copy(update={"layout": layout}), pdf, tmp_path).parse(workers=1) == 4


@pytest.mark.parametrize("text", ["0-3", "5-9", "4-2"])
def test_bad_range(text):
    with pytest.raises(ValueError):
        page_range(text, 6)
