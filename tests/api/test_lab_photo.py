"""Lab report photo reading (M07b): off by default, known tests only, nothing used before the doctor confirms."""

import base64
import json

import pytest
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda

from app.llm import lab_photo

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 32  # only the signature is looked at before the (fake) model


def _body(data: bytes) -> dict:
    return {"file": base64.b64encode(data).decode()}


def _model(monkeypatch, reply: str) -> list:
    seen: list = []

    def answer(prompt):
        seen.append(prompt.to_messages())
        return AIMessage(content=reply)

    monkeypatch.setattr(lab_photo, "_llm", lambda: RunnableLambda(answer))
    return seen


@pytest.fixture
def photo_on(monkeypatch):
    monkeypatch.setenv("LAB_PHOTO_ENABLED", "true")


def test_off_by_default_is_404(client, monkeypatch):
    monkeypatch.delenv("LAB_PHOTO_ENABLED", raising=False)
    seen = _model(monkeypatch, "{}")

    assert client.post("/lab-reports/extract", json=_body(PNG)).status_code == 404
    assert seen == []
    assert client.get("/reference-ranges").json()["photo"] is False


def test_known_tests_only_and_the_rest_named(client, monkeypatch, photo_on):
    seen = _model(
        monkeypatch,
        json.dumps(
            {
                "results": [
                    {"test": "hb", "value": 82, "unit": "g/L"},
                    {"test": "platelets", "value": 90000, "unit": "furlongs"},
                    {"test": "heart_rate", "value": 120, "unit": "/min"},
                    {"test": "made_up", "value": 1, "unit": None},
                    {"test": "hb", "value": 9, "unit": "g/dL"},
                ]
            }
        ),
    )

    response = client.post("/lab-reports/extract", json=_body(PNG))

    assert response.status_code == 200
    assert response.json() == {
        "results": [{"test": "hb", "value": 82, "unit": "g/L"}],
        "unread": ["Platelet count"],
    }
    image = seen[0][0].content[0]
    assert image["type"] == "image" and image["source"]["media_type"] == "image/png"
    assert client.get("/reference-ranges").json()["photo"] is True


def test_not_an_image_is_refused(client, monkeypatch, photo_on):
    seen = _model(monkeypatch, "{}")

    assert client.post("/lab-reports/extract", json=_body(b"hello")).status_code == 422
    assert client.post("/lab-reports/extract", json={"file": "not base64 !!"}).status_code == 422
    assert seen == []


def test_over_the_size_limit_is_refused(client, monkeypatch, photo_on):
    seen = _model(monkeypatch, "{}")

    response = client.post("/lab-reports/extract", json=_body(PNG + b"0" * lab_photo.MAX_BYTES))

    assert response.status_code == 413
    assert seen == []


def test_pdf_pages_become_images(client, monkeypatch, photo_on):
    import pymupdf

    seen = _model(monkeypatch, '{"results": []}')
    document = pymupdf.open()
    for _ in range(5):
        document.new_page(width=200, height=200)

    response = client.post("/lab-reports/extract", json=_body(document.tobytes()))

    assert response.status_code == 200
    images = [block for block in seen[0][0].content if block["type"] == "image"]
    assert len(images) == lab_photo.MAX_PAGES


def test_unreadable_reply_is_502_without_its_text(client, monkeypatch, photo_on):
    _model(monkeypatch, "patient name is somebody")

    response = client.post("/lab-reports/extract", json=_body(PNG))

    assert response.status_code == 502
    assert "somebody" not in response.text
