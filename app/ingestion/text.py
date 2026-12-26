"""Joining printed lines back into text. The QA script uses the same rules on the raw page."""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from collections.abc import Iterable

_WORD = re.compile(r"[^\W\d_]+")
_HYPHENS = "-\u2010\u00ad"


_RAISED = str.maketrans("0123456789-\u2212", "\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079\u207b\u207b")


def raised(digits: str) -> str:
    return digits.translate(_RAISED)


def fold(text: str) -> str:
    """NFKC, but an exponent stays apart from its base: 10 to the 9th becomes 10^9, never 109."""
    text = re.sub("(?<=\\d)(?=[\u2070\u00b9\u00b2\u00b3\u2074-\u2079\u207b])", "^", text)
    return unicodedata.normalize("NFKC", text)


def vocabulary(texts: Iterable[str]) -> Counter[str]:
    """Words of the book, without the pieces next to a line break."""
    words: Counter[str] = Counter()
    for text in texts:
        text = text.strip()
        if text and text[-1] in _HYPHENS:
            text = " ".join(text.split()[:-1])
        words.update(w.lower() for w in _WORD.findall(text))
    return words


def join_pair(left: str, right: str, vocab: Counter[str]) -> str:
    """Join two lines. A hyphen at the break is dropped only when the book knows the joined word better."""
    left, right = left.rstrip(), right.lstrip()
    if not left or not right:
        return left + right
    if left[-1] not in _HYPHENS or not left[:-1] or left[-2].isspace():
        return f"{left} {right}"
    head, tail = re.search(r"([^\W\d_]*)$", left[:-1])[1], re.match(r"[^\W\d_]*", right)[0]
    if left[-1] == "\u00ad":
        return left[:-1] + right
    if not head or not tail or not tail[0].islower():
        return left + right  # "1-" + "2 weeks", "IgA-" + "Mediated"
    joined = vocab[(head + tail).lower()]
    apart = min(vocab[head.lower()], vocab[tail.lower()])
    if joined or apart == 0:
        return left[:-1] + right
    return left + right


def join_lines(lines: Iterable[str], vocab: Counter[str]) -> str:
    text = ""
    for line in lines:
        text = join_pair(text, line, vocab)
    return " ".join(text.split())


def tokens(text: str) -> Counter[str]:
    """Words and numbers for comparing texts, blind to hyphens at line breaks."""
    text = re.sub("[\u2013\u2014/]", " ", fold(text))
    return Counter(t for part in text.split() if (t := re.sub(r"[\W_]", "", part).lower()))


def numbers(text: str) -> Counter[str]:
    return Counter(re.findall(r"\d+(?:[.,]\d+)*(?:\^[-\u2212]?\d+)?", fold(text)))
