"""M02: Weaviate and the Azure embedding setup are gone from the code and the requirements (ADR 0009, 0014)."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GONE = ("weaviate", "azure_embedding", "langchain_openai", "langchain-openai")


def test_no_mention_left():
    files = [*(ROOT / "app").rglob("*.py"), *(ROOT / "scripts").glob("*.py"), ROOT / "requirements.txt"]
    found = [
        f"{path.relative_to(ROOT)}: {word}"
        for path in files
        for word in GONE
        if word in path.read_text(encoding="utf-8").lower()
    ]
    assert found == []
    assert not (ROOT / "app" / "indexing").exists() or not list((ROOT / "app" / "indexing").glob("*.py"))
