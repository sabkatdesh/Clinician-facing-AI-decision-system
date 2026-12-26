import pytest
import yaml
from pydantic import ValidationError

from app.ingestion.profile import BookProfile, load_profile, page_role
from tests.ingestion.conftest import HERE


def test_nelson_loads():
    profile = load_profile("nelson-essentials")
    assert profile.source.license == "all-rights-reserved" and not profile.source.commercial_use
    assert [page_role(profile, n) for n in (16, 17, 790, 791)] == ["skip", "body", "body", "skip"]


def test_unknown_key_rejected():
    data = yaml.safe_load((HERE / "book.yaml").read_text(encoding="utf-8"))
    data["layout"]["colums"] = 2
    with pytest.raises(ValidationError, match="colums"):
        BookProfile.model_validate(data)


@pytest.mark.parametrize("skip", [[[0, 3]], [[9, 4]]])
def test_skip_ranges(skip):
    data = yaml.safe_load((HERE / "book.yaml").read_text(encoding="utf-8"))
    data["pages"]["skip"] = skip
    with pytest.raises(ValidationError):
        BookProfile.model_validate(data)


def test_parse_hash_ignores_the_source():
    data = yaml.safe_load((HERE / "book.yaml").read_text(encoding="utf-8"))
    before = BookProfile.model_validate(data).parse_hash()
    data["source"]["priority"] = 1
    assert BookProfile.model_validate(data).parse_hash() == before
    data["layout"]["columns"] = 1
    assert BookProfile.model_validate(data).parse_hash() != before


def test_nelson_italic_heading_lines():
    """A species name in a heading is set in the oblique cut of the same font (PDF page 467)."""
    styles = load_profile("nelson-essentials").headings.styles
    assert any(s.matches("Avenir-HeavyOblique", 11.0) for s in styles)
    assert not any(s.matches("Avenir-Roman", 10.0) for s in styles)
