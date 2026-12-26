import pymupdf


def test_shape(pdf):
    doc = pymupdf.open(pdf)
    assert [page.get_label() for page in doc] == ["i", "1", "2", "2.e1", "3", "4"]
    assert len(doc.get_toc()) == 12
    directions = {line["dir"] for block in doc[3].get_text("dict")["blocks"] for line in block.get("lines", [])}
    assert any(abs(dy) > 0.9 for _, dy in directions)
    assert doc[4].get_images() and not doc[2].get_images()
