from pathlib import Path

import pytest

from app.ingestion.assemble import assemble
from app.ingestion.outline import read_outline
from app.ingestion.parsers import get_parser
from app.ingestion.profile import load_profile, page_role
from tests.ingestion.synthetic_pdf import make_book, make_second_book

HERE = Path(__file__).parent


def build(pdf: Path, profile):
    parser = get_parser(profile.parser)
    count = 6 if "synthetic" in pdf.name else 2
    pages = [parser.parse_page(pdf, n, profile) for n in range(1, count + 1) if page_role(profile, n) == "body"]
    return pages, read_outline(pdf, profile)


@pytest.fixture(scope="session")
def profile():
    return load_profile(HERE / "book.yaml")


@pytest.fixture(scope="session")
def pdf(tmp_path_factory):
    return make_book(tmp_path_factory.mktemp("book") / "synthetic.pdf")


@pytest.fixture(scope="session")
def parsed(pdf, profile):
    return build(pdf, profile)


@pytest.fixture(scope="session")
def book(parsed, profile):
    return assemble(*parsed, profile)


@pytest.fixture(scope="session")
def second(tmp_path_factory):
    second_profile = load_profile(HERE / "second.yaml")
    path = make_second_book(tmp_path_factory.mktemp("second") / "second.pdf")
    return assemble(*build(path, second_profile), second_profile)
