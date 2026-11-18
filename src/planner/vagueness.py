"""Deterministic backstop for 'ask instead of guess'.

Small local models tend to mark every question non-blocking and plan anyway ("Assuming the issues
are known..."). This check forces needs_clarification when a ticket asks for a vague improvement
and names nothing concrete to build. It is deliberately conservative: one concrete anchor is
enough to let the ticket through to the model.
"""
from __future__ import annotations

import re

VAGUE_REQUEST = re.compile(
    r"\b(improve|better|enhance|optimi[sz]e|clean ?up|revamp|rework|unhappy|complain\w*|"
    r"issues? with|problems? with|not great|make .{0,20} (nicer|easier|faster))\b", re.I)

# Anything that names a concrete thing to change.
CONCRETE = [
    re.compile(r"/\w"),                                   # endpoint path
    re.compile(r"\b(GET|POST|PUT|PATCH|DELETE)\b"),        # HTTP method
    re.compile(r"[$€£]\s?\d|\b\d+(\.\d+)?\s?(%|ms|s|seconds?|minutes?|hours?|days?|cents?)?\b"),
    re.compile(r"\b[a-z]+_[a-z_]+\b|\b[a-z]+[A-Z]\w+\b"),  # snake_case / camelCase identifiers
    re.compile(r"[\"'`‘“][^\"'`’”]{2,}[\"'`’”]"),         # quoted names
    re.compile(r"\b(idempoten\w*|webhooks?|audit\w*|approv\w*|partial|signature|signed|retr(y|ies)|"
               r"currency|threshold|limit|timeout|endpoint|field|header|status code|"
               r"database|schema|migration|report|export|notification|email|dashboard)\b", re.I),
]
GENERIC_QUESTIONS = [
    "What specific problem or behaviour should change? Please give an example request or a "
    "complaint.",
    "What does 'done' look like: a measurable outcome we can write acceptance criteria for?",
]


def is_too_vague(text: str) -> bool:
    if not VAGUE_REQUEST.search(text):
        return False
    return not any(p.search(text) for p in CONCRETE)
