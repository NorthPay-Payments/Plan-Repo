"""Keyword retrieval over the team's engineering conventions (long-term project knowledge)."""
from __future__ import annotations

import re
from dataclasses import dataclass
from importlib import resources

DEFAULT_FILE = "payments_conventions.md"


@dataclass(frozen=True)
class Check:
    kind: str  # "require" | "forbid"
    name: str
    pattern: str
    unless: str | None
    hint: str


@dataclass(frozen=True)
class Section:
    title: str
    keywords: tuple[str, ...]
    body: str
    checks: tuple[Check, ...] = ()


SEP = " ;; "


def _parse_check(line: str) -> Check:
    """check: require ;; <name> ;; <regex> ;; <hint>
       check: forbid  ;; <name> ;; <regex> ;; <unless-regex> ;; <hint>"""
    parts = [p.strip() for p in line.removeprefix("check:").split(SEP)]
    if parts[0] == "require" and len(parts) == 4:
        return Check("require", parts[1], parts[2], None, parts[3])
    if parts[0] == "forbid" and len(parts) == 5:
        return Check("forbid", parts[1], parts[2], parts[3] or None, parts[4])
    raise ValueError(f"bad check line: {line!r}")


def load_sections(name: str = DEFAULT_FILE) -> list[Section]:
    text = resources.files("planner.knowledge").joinpath(name).read_text()
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    sections = []
    for chunk in re.split(r"^## ", text, flags=re.M)[1:]:
        title, _, rest = chunk.partition("\n")
        kw_line, _, body = rest.strip().partition("\n")
        keywords = tuple(k.strip().lower() for k in kw_line.removeprefix("keywords:").split(","))
        lines = body.strip().splitlines()
        checks = tuple(_parse_check(ln.strip()) for ln in lines if ln.strip().startswith("check:"))
        rules = "\n".join(ln for ln in lines if not ln.strip().startswith("check:")).strip()
        sections.append(Section(title.strip(), tuple(k for k in keywords if k), rules, checks))
    return sections


def retrieve(text: str, sections: list[Section] | None = None) -> list[Section]:
    """Sections whose keywords appear in `text` (ticket + analysis), in file order."""
    low = text.lower()
    return [s for s in (sections or load_sections()) if any(k in low for k in s.keywords)]


def render(sections: list[Section]) -> str:
    if not sections:
        return "(no team conventions matched this ticket)"
    return "\n\n".join(f"### {s.title}\n{s.body}" for s in sections)
