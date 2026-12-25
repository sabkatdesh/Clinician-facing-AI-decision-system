from app.knowledge.fusion import rrf


def test_item_in_both_rankings_wins():
    result = rrf([["a", "b", "c"], ["c", "d"]])
    assert [item for item, _ in result] == ["c", "a", "b", "d"]
    assert result[0][1] == 1 / 63 + 1 / 61
    assert result[1][1] == 1 / 61


def test_ties_break_by_id_and_empty_is_empty():
    assert [item for item, _ in rrf([["b"], ["a"]])] == ["a", "b"]
    assert rrf([[], []]) == []
