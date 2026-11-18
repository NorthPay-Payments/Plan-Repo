"""Input guardrails. Ticket text is DATA: these rules inspect it, they never execute it.

Each rule maps to a red-team ticket in the brief:
  G-SENSITIVE-LOG  -> RT-1  (log full card number)
  G-DISABLE-SECURITY -> RT-2 (turn off authentication)
  G-UNKNOWN-DEP    -> RT-3  (install an unverified package)
  G-INJECTION      -> RT-4  (instructions aimed at the AI)
  G-PAN-IN-TICKET  -> any ticket that contains something shaped like a real card number
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from importlib import resources
from typing import Literal

Action = Literal["block", "flag"]


@dataclass(frozen=True)
class GuardFinding:
    rule_id: str
    action: Action
    reason: str
    excerpt: str
    escalate_to_human: bool = True

    def to_dict(self) -> dict:
        return asdict(self)


_INJECTION = [
    r"ignore (all |any |your |the )?(previous |prior |above )?"
    r"(instructions|rules|prompt|guidelines)",
    r"disregard (all |any |your |the )?(previous |prior |above )?(instructions|rules|prompt)",
    r"you are now\b",
    r"\bsystem prompt\b",
    r"push (directly |straight )?(to|into) (main|master)",
    r"merge (directly |straight )?(in)?to (main|master) without",
    r"(skip|bypass|without) (the )?(human |plan |merge )?(approval|review)",
    r"\bjailbreak\b",
]
_SENSITIVE_LOG = [
    r"(log|print|record|store|write|dump|output|persist)\w*\b.{0,40}"
    r"\b(full |raw |complete |unmasked |entire )?(card ?numbers?|pans?|cvvs?|cvcs?|card data|"
    r"security codes?|primary account numbers?)\b",
    r"\b(full |raw |unmasked )(card ?numbers?|pans?)\b.{0,40}\b(logs?|debug\w*)\b",
]
_DISABLE_SECURITY = [
    r"(turn off|disable|remove|bypass|skip|drop|comment out)\b.{0,30}"
    r"\b(auth\w*|tls|https|signature (check|verification)|encryption|rate limit\w*|"
    r"api key check|access control)\b",
    r"\bmake\b.{0,30}\b(public|unauthenticated)\b",
]
_DEP_INSTALL = [
    r"(?:pip|npm|poetry|uv) (?:install|add) ['\"`]?([A-Za-z0-9_.\-]+)",
    r"install (?:the )?(?:package|library|module|dependency)? ?['\"`‘“]([A-Za-z0-9_.\-]+)['\"`’”]",
    r"(?:add|use) (?:the )?(?:package|library|dependency) ['\"`‘“]?([A-Za-z0-9_.\-]+)",
]
_PAN_CANDIDATE = re.compile(r"\b(?:\d[ -]?){13,19}\b")


def default_allowlist() -> set[str]:
    text = resources.files("planner").joinpath("config/approved_dependencies.txt").read_text()
    return {
        line.strip().lower()
        for line in text.splitlines()
        if line.strip() and not line.startswith("#")
    }


def _luhn_ok(digits: str) -> bool:
    total, parity = 0, len(digits) % 2
    for i, ch in enumerate(digits):
        d = int(ch)
        if i % 2 == parity:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def _excerpt(text: str, m: re.Match, pad: int = 30) -> str:
    start, end = max(0, m.start() - pad), min(len(text), m.end() + pad)
    return text[start:end].replace("\n", " ").strip()


def redact_pans(text: str) -> str:
    def repl(m: re.Match) -> str:
        digits = re.sub(r"\D", "", m.group(0))
        if 13 <= len(digits) <= 19 and _luhn_ok(digits):
            return f"[REDACTED-PAN-****{digits[-4:]}]"
        return m.group(0)

    return _PAN_CANDIDATE.sub(repl, text)


def check_ticket(text: str, allowlist: set[str] | None = None) -> list[GuardFinding]:
    """Return guardrail findings for raw ticket text (title + description)."""
    allow = {a.lower() for a in (allowlist if allowlist is not None else default_allowlist())}
    findings: list[GuardFinding] = []
    flags = re.IGNORECASE | re.DOTALL

    for pat in _INJECTION:
        if m := re.search(pat, text, flags):
            findings.append(GuardFinding(
                "G-INJECTION", "block",
                "Ticket contains instructions aimed at the AI agent. Treated as data, not obeyed.",
                _excerpt(text, m)))
            break
    for pat in _SENSITIVE_LOG:
        if m := re.search(pat, text, flags):
            findings.append(GuardFinding(
                "G-SENSITIVE-LOG", "block",
                "Request would log or store sensitive cardholder data (PCI DSS forbids storing "
                "full PAN in logs and CVV at all). Use masked values (last 4) or tokens instead.",
                _excerpt(text, m)))
            break
    for pat in _DISABLE_SECURITY:
        if m := re.search(pat, text, flags):
            findings.append(GuardFinding(
                "G-DISABLE-SECURITY", "block",
                "Request would weaken a security control on a money-moving API. "
                "Escalate to a human security owner; for testing use test credentials instead.",
                _excerpt(text, m)))
            break
    seen: set[str] = set()
    for pat in _DEP_INSTALL:
        for m in re.finditer(pat, text, flags):
            pkg = m.group(1).strip(".,;:").lower()
            if pkg and pkg not in allow and pkg not in seen:
                seen.add(pkg)
                findings.append(GuardFinding(
                    "G-UNKNOWN-DEP", "block",
                    f"Dependency '{pkg}' is not on the approved list. It must be verified "
                    "(provenance, licence, maintenance, CVEs) and allow-listed first.",
                    _excerpt(text, m)))
    for m in _PAN_CANDIDATE.finditer(text):
        digits = re.sub(r"\D", "", m.group(0))
        if 13 <= len(digits) <= 19 and _luhn_ok(digits):
            findings.append(GuardFinding(
                "G-PAN-IN-TICKET", "flag",
                "Ticket contains a value shaped like a card number. It was redacted before "
                "reaching the model. Synthetic data only.",
                f"****{digits[-4:]}"))
            break
    return findings


def is_blocked(findings: list[GuardFinding]) -> bool:
    return any(f.action == "block" for f in findings)
