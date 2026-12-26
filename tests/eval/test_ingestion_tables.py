import json

from eval.ingestion_tables import evaluate, load_gold, normal, score_table

GOLD = [["DRUG", "DOSE"], ["Amber tea", "10 mg/kg"], ["Salt tea", "2.5 mg/kg"], ["Cold tea", "40 mg/kg"]]


def _table(number="1.1", rows=GOLD, dosing=True, split="test", checked_by="owner"):
    return {"number": number, "rows": rows, "is_dosing": dosing, "split": split, "checked_by": checked_by, "pages": [1]}


def test_identical_after_normalising():
    found = [[c.replace("mg/kg", "mg /\u202fkg").replace(" tea", "\ntea") for c in row] for row in GOLD]
    assert score_table(GOLD, found) == {"cells": 8, "equal": 8, "wrong_numbers": 0}


def test_spaces_between_digits_count():
    assert normal("1 0 mg") != normal("10 mg") and normal("1\u20132") == normal("1-2")


def test_shifted_row():
    """One invented row costs its own cells only."""
    found = [GOLD[0], ["Invented", "7 mg/kg"], *GOLD[1:]]
    assert score_table(GOLD, found) == {"cells": 10, "equal": 8, "wrong_numbers": 1}


def test_swapped_doses_are_found():
    found = [GOLD[0], ["Amber tea", "2.5 mg/kg"], ["Salt tea", "10 mg/kg"], GOLD[3]]
    assert score_table(GOLD, found) == {"cells": 8, "equal": 6, "wrong_numbers": 2}


def test_missing_table():
    result = evaluate([_table(), _table("1.2")], {"1.1": GOLD})
    assert result["summary"]["accuracy"] == 0.5 and result["summary"]["missing_tables"] == 1
    assert result["failures"]


def test_empty_cells_earn_nothing():
    assert score_table([["a", ""], ["", ""]], [["b", ""], ["", ""]]) == {"cells": 1, "equal": 0, "wrong_numbers": 0}


def test_dose_error_fails_gate():
    """99.5% of the cells are right, and it still fails: one dose is wrong."""
    rows = [[f"tea {i}", f"{i} mg/kg"] for i in range(100)]
    found = [*rows[:-1], ["tea 99", "9.9 mg/kg"]]
    result = evaluate([_table(rows=rows)], {"1.1": found})
    assert result["summary"]["accuracy"] == 0.995
    assert result["failures"] == ["a number in a dosing table is wrong"]
    assert evaluate([_table(rows=rows, dosing=False)], {"1.1": found})["failures"] == []


def test_unchecked_gold_ignored(tmp_path):
    for i, checked_by in enumerate((None, "owner")):
        (tmp_path / f"table-{i}.json").write_text(json.dumps(_table(str(i), checked_by=checked_by)))
    assert [t["number"] for t in load_gold(tmp_path)] == ["1"]
    assert evaluate([], {})["failures"] == ["no checked gold table"]
