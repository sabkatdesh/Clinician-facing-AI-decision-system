"""The section tree: PDF outline entries, each tied to its heading on the page."""

from __future__ import annotations

import difflib
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from app.ingestion.models import Line, content_hash, squash
from app.ingestion.parsers.pymupdf_parser import open_pdf
from app.ingestion.profile import BookProfile, page_role

SEPARATOR = " \u203a "


@dataclass(frozen=True)
class Node:
    key: str
    parent_key: str | None
    path: str
    title: str
    level: int
    occurrence: int
    page: int


@dataclass(frozen=True)
class Anchor:
    node: Node
    page: int
    index: int  # position in the page's reading order where the section starts
    line_ids: tuple[str, ...] = field(default=())
    method: str = (
        "heading"  # heading | text | out_of_order | run_in | similar | page (not found: starts at the top of its page)
    )


def build_nodes(entries: list[tuple[int, str, int]]) -> list[Node]:
    """(level, title, page) in document order -> nodes with parents and unique keys."""
    nodes: list[Node] = []
    stack: list[Node] = []
    seen: dict[str, int] = defaultdict(int)
    for level, title, page in entries:
        title = " ".join(title.split())
        while stack and stack[-1].level >= level:
            stack.pop()
        parent = stack[-1] if stack else None
        path = f"{parent.path}{SEPARATOR}{title}" if parent else title
        occurrence = seen[path]
        seen[path] += 1
        key = content_hash(path, str(occurrence))[:16]
        node = Node(key, parent.key if parent else None, path, title, level, occurrence, page)
        nodes.append(node)
        stack.append(node)
    return nodes


def nodes_from_headings(flows: dict[int, list[Line]], profile: BookProfile) -> list[Node]:
    """For a book without bookmarks: the lines printed in a heading style, joined when they are one title."""
    styles = profile.outline.heading_levels
    entries: list[tuple[int, str, int]] = []
    for page in sorted(flows):
        run: list[Line] = []
        kind = None  # the styles the lines of `run` fit
        for line in [*flows[page], None]:
            found = ()
            if line is not None:
                found = tuple(i for i, s in enumerate(styles) if s.matches(line.lead_font, line.lead_size))
            joins = bool(run) and found == kind and line.bbox[1] - run[-1].bbox[3] < 0.6 * (line.bbox[3] - line.bbox[1])
            if run and not joins:
                title = " ".join(x.text for x in run)
                rules = (styles[i] for i in kind if not styles[i].match or re.search(styles[i].match, title))
                rule = next(rules, None)
                if rule and sum(c.isalpha() for c in title) >= 3:  # not a chapter or list number on its own
                    entries.append((rule.level, title, page))
                run = []
            if found:
                run.append(line)
                kind = found
    return build_nodes(entries)


def read_outline(pdf: Path, profile: BookProfile, flows: dict[int, list[Line]] | None = None) -> list[Node]:
    """`flows` (each body page's lines in reading order) is needed when the tree comes from the headings."""
    if profile.outline.source == "headings":
        if flows is None:
            raise ValueError("this book's outline is read from its headings: pass the parsed pages' lines")
        return nodes_from_headings(flows, profile)
    entries = [(level, title, page) for level, title, page in open_pdf(pdf).get_toc() if page > 0]
    return build_nodes([entry for entry in entries if page_role(profile, entry[2]) == "body"])


def is_heading(line: Line, profile: BookProfile) -> bool:
    return any(s.matches(line.lead_font, line.lead_size) for s in profile.headings.styles)


def _find(title: str, flow: list[str], allowed: list[bool], start: int) -> tuple[int, int] | None:
    """The first run of allowed lines from `start` on whose text is exactly the title."""
    for first in range(start, len(flow)):
        text = ""
        for last in range(first, min(first + 8, len(flow))):
            if not allowed[last]:
                break
            text += flow[last]
            if text == title:
                return first, last
            if not title.startswith(text):
                break
    return None


def _find_loosely(node: Node, flow: list[Line], printed: list[str], free: list[bool], styled: list[bool]):
    """Two leftovers: a heading spelled slightly differently, and one printed inside its paragraph ("Etiology. ...")."""
    if node.title.endswith("."):
        for i, line in enumerate(flow):
            if free[i] and " ".join(line.text.split()).startswith(node.title):
                return "run_in", (i, i - 1)
    title, best = squash(node.title), (0.9, None)
    for first in range(len(flow)):
        text = ""
        for last in range(first, min(first + 4, len(flow))):
            if not (free[last] and styled[last]):
                break
            text += printed[last]
            score = difflib.SequenceMatcher(None, title, text, autojunk=False).ratio()
            if score > best[0]:
                best = (score, (first, last))
    return "similar", best[1]


def anchor(nodes: list[Node], flows: dict[int, list[Line]], profile: BookProfile) -> list[Anchor]:
    """One anchor per node, in document order. Repeated titles on a page are matched in outline order."""
    anchors = []
    page, cursor, used = None, 0, set()
    flow, printed, styled = [], [], []
    for node in nodes:
        if node.page != page:
            page, cursor, used = node.page, 0, set()
            flow = flows.get(page, [])
            printed = [squash(line.text) for line in flow]
            styled = [is_heading(line, profile) for line in flow]
        prefix = profile.outline.optional_prefix
        shorter = [re.sub(prefix, "", node.title)] if prefix else []
        titles = [t for t in dict.fromkeys(squash(t) for t in [node.title, *shorter]) if t]
        free = [i not in used for i in range(len(flow))]
        heading = [a and b for a, b in zip(free, styled, strict=True)]
        method, found = "page", None
        for name, allowed, start in (("heading", heading, cursor), ("text", free, cursor), ("out_of_order", free, 0)):
            found = next((hit for t in titles if (hit := _find(t, printed, allowed, start))), None)
            if found:
                method = name
                break
        if not found:
            name, found = _find_loosely(node, flow, printed, free, styled)
            method = name if found else "page"
        if found:
            first, last = found
            used.update(range(first, last + 1))
            cursor = last + 1
            anchors.append(Anchor(node, page, first, tuple(x.id for x in flow[first : last + 1]), method))
        else:
            anchors.append(Anchor(node, page, cursor, (), "page"))
    return anchors


def fallback_headings(nodes: list[Node], flows: dict[int, list[Line]], anchors: list[Anchor], profile: BookProfile):
    """Heading-styled runs the outline does not have: (page, line ids, text). Reported by QA, never dropped."""
    taken = {line_id for a in anchors for line_id in a.line_ids}
    runs = []
    for page, flow in flows.items():
        run: list[Line] = []
        for line in [*flow, None]:
            free = line is not None and line.id not in taken and is_heading(line, profile)
            if run and (not free or line.lead_font != run[0].lead_font or line.lead_size != run[0].lead_size):
                runs.append((page, tuple(x.id for x in run), " ".join(x.text for x in run)))
                run = []
            if free:
                run.append(line)
    return runs
