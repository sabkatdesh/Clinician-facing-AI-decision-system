import re

import pytest

from app.ingestion.chunker import chunk_figure, chunk_section, chunk_table, header
from app.ingestion.models import Section, Table
from app.ingestion.profile import Chunking

SIZES = Chunking(target=30, max=45)


def count(text):
    return len(text.split())


def section(text, key="k", path="Part › Zebra Fever › Treatment"):
    return Section(key, None, path, "Treatment", 3, 0, 0, 1, 1, "1", "1", text, [], "h")


def table(rows, notes="", header_rows=1):
    return Table("1.1", "k", "Doses of Tea", header_rows, rows, notes, [1], ["1"], True, False, [], "h")


def sentences(n, words=9):
    return " ".join(" ".join(f"w{i}x{j}" for j in range(words)) + "." for i in range(n))


HEAD = header(section(""), "Tea Book")


def test_header():
    assert HEAD == "Tea Book › Part › Zebra Fever › Treatment"


@pytest.mark.parametrize(
    "text", [sentences(1), sentences(40), "\n\n".join(sentences(3) for _ in range(9)), "word " * 400, "x"]
)
def test_max_size(text):
    chunks = chunk_section(section(text), HEAD, SIZES, count)
    assert all(count(HEAD) + count(c.text) <= SIZES.max for c in chunks)
    if count(text) > 100:
        assert sum(count(c.text) for c in chunks) / len(chunks) > 12  # not a pile of crumbs


def test_rebuilds_section():
    text = "\n\n".join([sentences(7), "Short one.", sentences(2), "word " * 90])
    chunks = chunk_section(section(text), HEAD, SIZES, count)
    assert " ".join(c.text for c in chunks).split() == text.split()
    assert [c.ordinal for c in chunks] == list(range(len(chunks)))


def test_never_crosses_section():
    chunks = [c for key in "ab" for c in chunk_section(section(f"{key} only", key=key), HEAD, SIZES, count)]
    assert [(c.section_key, c.text) for c in chunks] == [("a", "a only"), ("b", "b only")]
    assert chunk_section(section("  "), HEAD, SIZES, count) == []


def test_table_header_repeated():
    rows = [["DRUG", "DOSE"], *([f"Tea {i}", f"{i} mg/kg every day"] for i in range(20))]
    chunks = chunk_table(table(rows, notes="mg, Milligram."), HEAD, SIZES, count)
    assert len(chunks) > 1
    for chunk in chunks:
        assert chunk.text.startswith("Table 1.1 Doses of Tea\nDRUG | DOSE\n")
        assert count(HEAD) + count(chunk.text) <= SIZES.max
        assert chunk.table_number == "1.1"
    body = [line for c in chunks for line in c.text.splitlines()[2:]]
    assert body == [f"Tea {i} | {i} mg/kg every day" for i in range(20)] + ["Note: mg, Milligram."]


def test_long_row_keeps_its_drug_and_column():
    """A dose cut away from its drug would be dangerous."""
    rows = [["DRUG", "DOSE", "NOTE"], ["Amber tea", "5 mg/kg", sentences(12)]]
    chunks = chunk_table(table(rows), HEAD, SIZES, count)
    lines = [line for c in chunks for line in c.text.splitlines()[2:]]
    assert len(lines) > 1 and all(line.startswith("Amber tea | ") for line in lines)
    assert any("DOSE: 5 mg/kg" in line for line in lines) and any("NOTE: " in line for line in lines)
    said = " ".join(re.sub(r"^Amber tea \| (?:DOSE|NOTE): ", "", line) for line in lines)
    assert said.split() == ("5 mg/kg " + sentences(12)).split()
    assert all(count(HEAD) + count(c.text) <= SIZES.max for c in chunks)


def test_very_long_table_header_still_fits():
    rows = [["word " * 60, "DOSE"], ["Tea", "5 mg/kg"]]
    chunks = chunk_table(table(rows), HEAD, SIZES, count)
    assert all(count(HEAD) + count(c.text) <= SIZES.max for c in chunks)
    assert any("Tea" in c.text and "5 mg/kg" in c.text for c in chunks)


def test_figure():
    chunks = chunk_figure("k", "2.1", "A chart.", "Shows tea.\n- If salty: stop", HEAD, SIZES, count)
    assert [c.text for c in chunks] == ["Figure 2.1 A chart.\nShows tea.\n- If salty: stop"]
    assert chunks[0].figure_number == "2.1"
    same = chunk_figure("k", "2.1", "A chart.", "A chart.", HEAD, SIZES, count)
    assert same[0].text == "Figure 2.1 A chart."  # caption only: said once
