"""Small PDFs made here, with invented text only. Layout: two columns, coloured table captions, drawn cell rules."""

from __future__ import annotations

from pathlib import Path

import pymupdf

GREEN, CREAM, WHITE, BLACK = (0, 0.45, 0.2), (0.98, 0.96, 0.9), (1, 1, 1), (0.1, 0.1, 0.1)
LEFT, RIGHT = 42, 306
TOC = [
    [1, "Part One", 2],
    [2, "Zebra Fever", 2],
    [3, "Etiology", 2],
    [3, "Treatment", 2],
    [2, "Harbor Cough", 3],
    [3, "Etiology", 3],
    [3, "Treatment", 3],
    [4, "Long Heading That Wraps Over Two Lines", 3],
    [2, "3 Lantern Itch", 5],
    [3, "Clinical Features", 5],
    [2, "Key Points", 5],
    [1, "Index", 6],
]


def text(page, x, y, content, font="tiro", size=10, **more):
    page.insert_text((x, y), content, fontname=font, fontsize=size, **more)


def body(page, x, y, lines):
    for i, line in enumerate(lines):
        text(page, x, y + 12 * i, line)


def heading(page, x, y, content, size=11):
    text(page, x, y, content, font="hebo", size=size)


def table(page, x, y, width, number, caption, rows, header=True, spans=()):
    """`spans` = (row, column) cells that continue the cell above: no rule is drawn over them."""
    page.draw_rect((x, y, x + width, y + 18), color=None, fill=GREEN)
    text(page, x + 4, y + 12, f"TABLE {number} {caption}", font="helv", size=8, color=WHITE)
    top, height, columns = y + 19, 16, len(rows[0])
    step = width / columns
    page.draw_rect((x, top, x + width, top + height * len(rows)), color=None, fill=CREAM)
    for r, row in enumerate(rows):
        for c, cell in enumerate(row):
            left = x + step * c
            if r and (r, c) not in spans:
                page.draw_line((left, top + height * r), (left + step, top + height * r), color=WHITE, width=0.5)
            font = "hebo" if header and r == 0 else "helv"
            text(page, left + 4, top + height * r + 11, cell, font=font, size=8)
    bottom = top + height * len(rows)
    for c in range(columns):
        page.draw_line((x + step * c, bottom), (x + step * (c + 1), bottom), color=BLACK, width=1)
    return bottom


def make_book(path: Path) -> Path:
    doc = pymupdf.open()
    for _ in range(6):
        doc.new_page(width=612, height=783)
    p1, p2, p3, p4, p5, p6 = doc
    for number, page in enumerate(doc, start=1):
        text(page, LEFT, 25, f"{number}  RUNNING HEADER", font="helv", size=8)
    text(p1, LEFT, 100, "Front matter that must be skipped")

    heading(p2, LEFT, 60, "Part One", size=16)
    heading(p2, LEFT, 90, "Zebra Fever", size=12)
    body(
        p2, LEFT, 110, ["Alpha opens the left column and", "ends with a hyphen in stri-", "ped rash. A striped animal."]
    )
    heading(p2, LEFT, 160, "Etiology")
    body(p2, LEFT, 176, ["Bravo is due to stripes, see", "Table 1.1 for doses."])
    heading(p2, RIGHT, 60, "Treatment")
    body(p2, RIGHT, 76, ["Charlie opens the right column.", "Give amber-", "coated amber tea and coated oats."])
    table(
        p2,
        RIGHT,
        640,
        246,
        "1.1",
        "Doses of Tea",
        [["DRUG", "DOSE"], ["Amber tea", "10 mg/kg"], ["Salt tea", "2.5 mg/kg"]],
    )

    table(p3, LEFT, 60, 246, "1.1", "Doses of Tea - cont'd", [["DRUG", "DOSE"], ["Cold tea", "40 mg/kg"]])
    text(p3, LEFT, 122, "mg, Milligram.", font="heit", size=7)
    body(p3, LEFT, 160, ["Delta continues the treatment."])
    heading(p3, LEFT, 190, "Harbor Cough", size=12)
    heading(p3, LEFT, 210, "Etiology")
    body(p3, LEFT, 226, ["Echo is about salt."])
    heading(p3, RIGHT, 60, "Treatment")
    body(p3, RIGHT, 76, ["Foxtrot follows Fig. 1.1 closely."])
    heading(p3, RIGHT, 110, "Long Heading That Wraps")
    heading(p3, RIGHT, 123, "Over Two Lines")
    body(p3, RIGHT, 140, ["Golf is short."])
    heading(p3, RIGHT, 170, "Heading Without Outline")
    body(p3, RIGHT, 186, ["Hotel is under a missing heading."])
    p3.draw_rect((RIGHT, 300, RIGHT + 100, 330), color=BLACK)
    text(p3, RIGHT + 6, 318, "Is it salty?", font="helv", size=8)
    text(p3, RIGHT, 350, "Figure 1.1 A small decision chart.", font="hebo", size=9)
    p3.draw_rect((RIGHT, 700, RIGHT + 246, 735), color=None, fill=(0.9, 1, 1))
    text(p3, RIGHT + 4, 715, "Buy Our Website", font="hebo", size=9)
    text(p3, RIGHT + 4, 728, "Topic of the advert", font="helv", size=9)

    # A page printed sideways: drawn upright on a landscape page, then placed turned.
    side = pymupdf.open()
    wide = side.new_page(width=783, height=612)
    rows = [["AGE", "SIGN", "TEST"], ["1 mo", "Cold toes", "Look"], ["or 2 mo", "Warm toes", "Touch"]]
    table(wide, 60, 60, 600, "1.2", "Signs by Age", rows, spans={(2, 0)})
    p4.show_pdf_page(p4.rect, side, 0, rotate=90)

    heading(p5, LEFT, 60, "Lantern Itch", size=12)
    body(p5, LEFT, 80, ["India cites Table 1.2 here."])
    heading(p5, LEFT, 110, "Clinical Features")
    body(p5, LEFT, 126, ["Juliet itches at night, see Fig. 1.2."])
    pixels = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 40, 40))
    pixels.set_rect(pixels.irect, (200, 60, 60))
    p5.insert_image((RIGHT, 60, RIGHT + 200, 260), pixmap=pixels)
    text(p5, RIGHT, 275, "Figure 1.2 A red square.", font="hebo", size=9)
    p5.draw_rect((36, 400, 576, 520), color=None, fill=(0.9, 0.95, 1))  # a box across both columns
    body(p5, RIGHT, 300, ["Right column text above the box."])
    heading(p5, LEFT, 420, "Key Points", size=16)
    body(p5, LEFT, 440, ["Kilo is left in the box."])
    body(p5, RIGHT, 440, ["Lima is right in the box."])
    text(p6, LEFT, 100, "Index words to skip")

    doc.set_toc(TOC)
    doc.set_page_labels([
        {"startpage": 0, "prefix": "", "style": "r", "firstpagenum": 1},
        {"startpage": 1, "prefix": "", "style": "D", "firstpagenum": 1},
        {"startpage": 3, "prefix": "2.e", "style": "D", "firstpagenum": 1},
        {"startpage": 4, "prefix": "", "style": "D", "firstpagenum": 3},
    ])  # fmt: skip
    doc.save(path, no_new_id=True)
    return path


def make_second_book(path: Path) -> Path:
    """Another publisher: one column, other fonts, no coloured captions, no page labels."""
    doc = pymupdf.open()
    for _ in range(2):
        doc.new_page(width=420, height=595)
    first, second = doc
    text(first, 50, 60, "Meadow Colic", font="tibo", size=14)
    body(first, 50, 80, ["Kilo spans the only column of this page.", "Tab. 1 lists the signs."])
    text(second, 50, 60, "Care", font="tibo", size=12)
    body(second, 50, 80, ["Lima ends the book."])
    text(second, 50, 130, "Tab. 1 Signs", font="cobo", size=9)
    for r, row in enumerate([["Sign", "Days"], ["Green stool", "3"], ["Crying", "14"]]):
        for c, cell in enumerate(row):
            box = (50 + 120 * c, 140 + 20 * r, 170 + 120 * c, 160 + 20 * r)
            second.draw_rect(box, color=(0, 0, 0), width=0.7)
            text(second, box[0] + 5, box[1] + 14, cell, font="cour", size=9)
    doc.set_toc([[1, "Meadow Colic", 1], [2, "Care", 2]])
    doc.save(path, no_new_id=True)
    return path
