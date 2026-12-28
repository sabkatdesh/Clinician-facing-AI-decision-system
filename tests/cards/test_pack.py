from app.cards.pack import CHARS_PER_SOURCE, Part, Source, page_refs, select_sections, write_pack
from app.cards.registry import Disease
from app.ingestion.models import Figure, Section, Table

ZORBLAX = Disease(slug="zorblax-fever", name="Zorblax fever", synonyms=["blue palm illness"], group="x", batch=0)


def section(key, path, text="", page=1):
    return Section(key, None, path, path.rsplit(" \u203a ", 1)[-1], 2, 0, 0, page, page, str(page), str(page), text,
                   [], "h")  # fmt: skip


def source(*sections, tables=(), figures=()):
    parts = {s.key: [Part(s.label_start, s.text)] for s in sections}
    return Source("book-a", 50, list(sections), parts, list(tables), list(figures), {}, {})


def test_heading_and_subsections_are_picked():
    book = source(section("a", "Zorblax Fever"), section("b", "Zorblax Fever \u203a Treatment"), section("c", "Cough"))
    picks, left_out = select_sections(ZORBLAX, book)
    assert [p.section.key for p in picks] == ["a", "b"] and left_out == []


def test_wrong_label_still_found():
    text = "Blue palm illness starts early. Zorblax fever lasts. Treat zorblax fever."
    picks, _ = select_sections(ZORBLAX, source(section("m", "Rashes \u203a Prognosis", text)))
    assert [(p.section.key, p.why) for p in picks] == [("m", "text")]


def test_left_out_headings_listed():
    book = source(section("n", "Fever in children", "It may be zorblax fever."), section("z", "Zorblaxoma"))
    picks, left_out = select_sections(ZORBLAX, book)
    assert picks == [] and [s.key for s in left_out] == ["n"]


def test_unchecked_flowchart_excluded(tmp_path):
    figure = Figure("9.1", "a", "Flowchart of zorblax care", 1, "1", "vector", [], ["1:1:1"], "h")
    table = Table("9.2", "a", "Doses", 1, [["DRUG", "DOSE"], ["testocillin", "10 mg/kg"]], "", [1], ["1"], True, True,
                  [], "h")  # fmt: skip
    book = source(section("a", "Zorblax fever", "Body text."), tables=[table], figures=[figure])
    folder = write_pack(ZORBLAX, [book], tmp_path)
    text = (folder / "book-a.md").read_text(encoding="utf-8")
    assert "Body text." in text and "section_key: a" in text and "testocillin | 10 mg/kg" in text
    assert "check this table on the page" in text
    assert "Flowchart of zorblax care" in text and "not checked: do not take steps from it" in text
    assert "priority 50" in (folder / "index.md").read_text(encoding="utf-8")


def test_a_table_on_a_later_page_can_be_cited():
    table = Table("9.3", "a", "Causes", 1, [["x"]], "", [4], ["4"], False, False, [], "h")
    assert page_refs({"a": frozenset({"1", "2"})}, [table], []) == {"a": frozenset({"1", "2", "4"})}


def test_a_general_section_is_in_every_pack():
    book = source(section("d", "Sick child \u203a Check for general danger signs", "Convulsions."))
    picks, _ = select_sections(ZORBLAX, book, always=("general danger signs",))
    assert [(p.section.key, p.why) for p in picks] == [("d", "always")]


def test_size_limit_never_drops_a_heading_match():
    long = "Zorblax management. " * (CHARS_PER_SOURCE // 20 + 1)
    book = source(section("a", "Zorblax Fever › Adults", long), section("b", "Zorblax Fever › Children", "Fluids."))
    picks, left_out = select_sections(ZORBLAX, book)
    assert [p.section.key for p in picks] == ["a", "b"] and not left_out


def test_extra_pages_are_picked():
    book = source(section("a", "Antibiotic doses", "Drugs.", page=53), section("b", "Cough", page=9))
    disease = ZORBLAX.model_copy(update={"extra_pages": {"book-a": ["53"]}})
    picks, _ = select_sections(disease, book)
    assert [(p.section.key, p.why) for p in picks] == [("a", "page")]


def test_heading_broken_by_a_large_first_letter_is_picked():
    book = source(section("a", "Z orblax Fever › Care", "Care."), section("b", "Vitamin D orblax", page=9))
    picks, _ = select_sections(ZORBLAX, book)
    assert [(p.section.key, p.why) for p in picks] == [("a", "heading")]
