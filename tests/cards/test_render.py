from app.cards.render import LABEL, to_markdown
from app.cards.schema import Card


def test_label_sources_and_doses_are_shown(card):
    text = to_markdown(Card.model_validate(card))
    assert LABEL in text and "10 mg/kg" in text and "book-a p.13" in text and "not in sources" in text
