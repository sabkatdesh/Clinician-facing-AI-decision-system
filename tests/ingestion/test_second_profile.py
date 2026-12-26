def test_yaml_only(second):
    sections = {s.title: s for s in second.sections}
    assert sections["Meadow Colic"].text == "Kilo spans the only column of this page. Tab. 1 lists the signs."
    assert sections["Care"].text == "Lima ends the book."
    assert sections["Care"].label_start == "102"
    (table,) = second.tables
    assert table.rows == [["Sign", "Days"], ["Green stool", "3"], ["Crying", "14"]]
    assert table.section_key == sections["Meadow Colic"].key and not table.needs_review
