from app.ingestion.profile import load_profile
from app.ingestion.transcript import compare_numbers, read_transcript


def write(path, text):
    path.write_text(text, encoding="utf-8")


def test_pages_become_sections(tmp_path):
    write(tmp_path / "en-1.yaml", "- {page: 2, group: Sick child, title: Zebra fever, text: 'Give 2 cups.'}\n")
    write(tmp_path / "en-2.yaml", "- {page: 1, group: Sick child, title: Cough, text: Count breaths.}\n")
    book = read_transcript(tmp_path, load_profile("bd-imci-2019"))
    assert [s.label_start for s in book.sections] == ["1", "2"]
    assert book.sections[1].path == "Sick child \u203a Zebra fever" and book.sections[1].text == "Give 2 cups."
    assert len({s.key for s in book.sections}) == 2


def test_number_mismatch_reported():
    english = {5: "Give for 14 days, 2.5 ml.", 6: "3 days"}
    bangla = {5: "\u09e7\u09ea \u09a6\u09bf\u09a8, \u09e8.\u09eb ml", 6: "\u09eb \u09a6\u09bf\u09a8"}
    found = compare_numbers(english, bangla)
    assert [(m.page, m.only_english, m.only_bangla) for m in found] == [(6, ["3"], ["5"])]
