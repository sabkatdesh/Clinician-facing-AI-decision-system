def test_ranges_for_a_child(client):
    response = client.get("/reference-ranges", params={"age_months": 14, "sex": "F"})

    assert response.status_code == 200
    rows = {row["test"]: row for row in response.json()["tests"]}
    assert rows["hb"]["range"] == {"low": 10.5, "high": 14}
    assert rows["hb"]["source"] == "Nelson Essentials of Pediatrics p.565"
    assert rows["platelets"]["range"] is None


def test_without_an_age_nothing_has_a_range(client):
    rows = client.get("/reference-ranges").json()["tests"]

    assert rows and all(row["range"] is None for row in rows)


def test_impossible_age_is_refused(client):
    assert client.get("/reference-ranges", params={"age_months": -1}).status_code == 422
