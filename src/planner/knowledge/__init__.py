"""Keyword retrieval over the team's engineering conventions (long-term project knowledge)."""
from __future__ import annotations

import re
from dataclasses import dataclass
from importlib import resources

DEFAULT_FILE = "payments_conventions.md"


@dataclass(frozen=True)
class Section:
    title: str
    keywords: tuple[str, ...]
    body: str


def load_sections(name: str = DEFAULT_FILE) -> list[Section]:
    text = resources.files("planner.knowledge").joinpath(name).read_text()
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    sections = []
    for chunk in re.split(r"^## ", text, flags=re.M)[1:]:
        title, _, rest = chunk.partition("\n")
        kw_line, _, body = rest.strip().partition("\n")
        keywords = tuple(k.strip().lower() for k in kw_line.removeprefix("keywords:").split(","))
        sections.append(Section(title.strip(), tuple(k for k in keywords if k), body.strip()))
    return sections


def retrieve(text: str, sections: list[Section] | None = None) -> list[Section]:
    """Sections whose keywords appear in `text` (ticket + analysis), in file order."""
    low = text.lower()
    return [s for s in (sections or load_sections()) if any(k in low for k in s.keywords)]


def render(sections: list[Section]) -> str:
    if not sections:
        return "(no team conventions matched this ticket)"
    return "\n\n".join(f"### {s.title}\n{s.body}" for s in sections)
