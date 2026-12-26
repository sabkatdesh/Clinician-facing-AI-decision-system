"""Exponents and built-up fractions keep their value: 10 to the 9th is not 109, one half is not 12."""

import pymupdf
import pytest

from app.ingestion.parsers.pymupdf_parser import read_page
from app.ingestion.text import numbers
from eval.ingestion_tables import normal, score_table


@pytest.fixture(scope="module", params=[0, 90], ids=["upright", "sideways"])
def page(request, tmp_path_factory, profile):
    """Each line is a run of (text, size, rise) pieces, the way typesetting programs write them."""
    runs = [
        [("Give 5 \u00d7 10", 8, 0), ("9", 4.8, 3), (" cells now", 8, 0)],
        [("Use D5 ", 8, 0), ("1", 4.8, 2.3), ("2", 4.8, -1.3), (" saline", 8, 0)],
        [("Take 1", 8, 0), ("1", 4.8, 2.3), ("4", 4.8, -1.3), (" cups", 8, 0)],
        [("Area 9", 8, 0), ("1", 4.8, 2.3), (" 2", 4.8, 0), (" head", 8, 0)],
        [("Area 6", 8, 0), ("3", 4.8, 2.3), (" ", 6, 0), ("4", 4.8, 0), (" thigh", 8, 0)],
        [("Under 40/mm", 8, 0), ("3", 4.8, 3), (" and B", 8, 0), ("12", 4.8, -1.3), (" low", 8, 0)],
    ]
    document = pymupdf.open()
    sheet = document.new_page(width=300, height=300)
    for index, run in enumerate(runs):
        along, across = 40.0, 60.0 + 30 * index
        for text, size, rise in run:
            if request.param:
                point = (across - rise, 260 - along)
            else:
                point = (along, across - rise)
            sheet.insert_text(point, text, fontsize=size, rotate=request.param, encoding=pymupdf.TEXT_ENCODING_LATIN)
            along += pymupdf.get_text_length(text, fontsize=size)
    path = tmp_path_factory.mktemp("small") / f"small{request.param}.pdf"
    document.save(path)
    return read_page(path, 1, profile)


def test_values_survive(page):
    text = "\n".join(x.text for x in page.lines)
    for part in ("10\u2079 cells", "D5 1/2 saline", "1 1/4 cups", "9 1/2 head", "6 3/4 thigh", "mm3", "B12"):
        assert part in text


def test_words_agree_with_the_line(page):
    for line in page.lines:
        assert " ".join(w.text for w in line.words) == " ".join(line.text.split())


def test_an_exponent_is_a_different_number():
    assert numbers("3 \u00d7 10\u00b9\u00b9") != numbers("3 \u00d7 1011")
    assert normal("10\u00b9\u00b9") != normal("1011") and normal("mm\u00b3") == normal("mm3")
    assert score_table([["10\u00b9\u00b9 a"]], [["1011 a"]])["wrong_numbers"] > 0
