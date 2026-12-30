"""Read lab values from a photo or PDF of a report (M07b). Off unless LAB_PHOTO_ENABLED.

The model only copies what is printed: a known test, its value and unit. Ranges and flags come from code, and
nothing is used until the doctor confirms each value. The file is not stored, logged or traced.
"""

from __future__ import annotations

import base64
from typing import Any

from langchain_core.messages import HumanMessage
from langchain_core.prompt_values import ChatPromptValue
from langchain_core.runnables import RunnableLambda
from pydantic import BaseModel

from app.clinical import ranges
from app.config import lab_photo_model_id
from app.llm.clients import llm_for
from app.llm.structured import structured_chain

MAX_BYTES = 4 * 1024 * 1024
MAX_PAGES = 3  # of a PDF
MAX_PIXELS = 1600  # long side of a rendered page


class ReportFileError(ValueError):
    """Not a JPEG, PNG or PDF that can be opened."""


class _Value(BaseModel):
    test: str
    value: float | str
    unit: str | None = None


class _Reply(BaseModel):
    results: list[_Value]


def _tests() -> dict[str, dict]:
    """Lab tests only: vital signs are asked at intake."""
    vitals = ranges.vital_codes()
    return {code: test for code, test in ranges.catalog().items() if code not in vitals}


def _instructions() -> str:
    lines = []
    for code, test in _tests().items():
        kind = " or ".join(test["qualitative"]) if "qualitative" in test else "unit: " + ", ".join(test["units"])
        lines.append(f"- {code}: {test['name']} ({kind})")
    return (
        "These images are a laboratory report. Copy the results of the tests listed below, and nothing else.\n"
        "Use the value and unit exactly as printed; do not convert, calculate, judge or guess. Skip a test that "
        "is not clearly readable. If the printed unit is not in the list, write it as printed. Never copy names, "
        "numbers that identify a person, or any other text.\n\n" + "\n".join(lines) + "\n\n"
        'Reply with only JSON: {"results": [{"test": "<code>", "value": <number or "positive"/"negative">, '
        '"unit": "<unit or null>"}]}'
    )


def _images(data: bytes) -> list[tuple[str, bytes]]:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return [("image/png", data)]
    if data.startswith(b"\xff\xd8\xff"):
        return [("image/jpeg", data)]
    if not data.startswith(b"%PDF"):
        raise ReportFileError("send a JPEG, PNG or PDF")
    import pymupdf

    try:
        with pymupdf.open(stream=data, filetype="pdf") as document:
            pages = []
            for page in list(document)[:MAX_PAGES]:
                zoom = min(2.0, MAX_PIXELS / max(page.rect.width, page.rect.height, 1))
                pages.append(("image/png", page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom)).tobytes("png")))
    except Exception as exc:  # pymupdf raises its own types for a broken file
        raise ReportFileError("this PDF could not be opened") from exc
    if not pages:
        raise ReportFileError("this PDF has no pages")
    return pages


def _llm() -> Any:
    # temperature None: some newer models refuse any non-default value
    return llm_for(lab_photo_model_id(), temperature=None, max_tokens=4000)


def _prompt(inputs: dict) -> ChatPromptValue:
    content: list = [
        {"type": "image", "source": {"type": "base64", "media_type": kind, "data": base64.b64encode(raw).decode()}}
        for kind, raw in inputs["images"]
    ]
    content.append({"type": "text", "text": _instructions()})
    return ChatPromptValue(messages=[HumanMessage(content=content)])


def extract(data: bytes) -> dict:
    """`results` are usable (not yet confirmed); `unread` names tests seen but not usable, to type by hand."""
    chain = structured_chain(RunnableLambda(_prompt), _llm(), _Reply, stage="lab_photo")
    reply = chain.invoke({"images": _images(data)})
    known = _tests()
    results: dict[str, dict] = {}
    unread: dict[str, str] = {}
    for item in reply.results:
        if item.test not in known or item.test in results:
            continue
        value = item.value.strip().lower() if isinstance(item.value, str) else item.value
        unit = None if "qualitative" in known[item.test] else item.unit
        try:
            ranges.assess(item.test, value, unit, None)
        except ranges.LabError:
            unread[item.test] = known[item.test]["name"]
            continue
        if isinstance(value, float) and value.is_integer():
            value = int(value)
        results[item.test] = {"test": item.test, "value": value, **({"unit": unit} if unit else {})}
    return {"results": list(results.values()), "unread": [n for code, n in unread.items() if code not in results]}
