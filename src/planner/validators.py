"""Rule-based plan checks: EARS acceptance criteria, INVEST heuristics, structural integrity.

These run after schema validation. Errors trigger a repair pass; warnings are reported.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from planner.plan_models import FIBONACCI_POINTS, Plan

_SHALL = r",?\s*THE SYSTEM SHALL\s+\S+"
EARS_PATTERNS = {
    "event": re.compile(rf"^WHEN\s+.+?{_SHALL}", re.I | re.S),
    "state": re.compile(rf"^WHILE\s+.+?{_SHALL}", re.I | re.S),
    "unwanted": re.compile(rf"^IF\s+.+?,?\s*THEN{_SHALL}", re.I | re.S),
    "optional": re.compile(rf"^WHERE\s+.+?{_SHALL}", re.I | re.S),
    "ubiquitous": re.compile(r"^THE SYSTEM SHALL\s+\S+", re.I),
}
STORY_FORMAT = re.compile(r"^As an? .+?, I want .+? so that .+", re.I | re.S)
MAX_STORY_POINTS = 8  # INVEST "Small": anything bigger must be split
# A testable criterion names something a test can check: a number or status code, a path, a
# quoted value, a code identifier (snake_case / camelCase), or an HTTP header (Idempotency-Key).
CONCRETE_ANCHOR = re.compile(
    r"\d|/\w|[\"'`]|\b[a-z]+_[a-z0-9_]+\b|\b[a-z]+[A-Z]\w*\b|\b[A-Z][a-z]+-[A-Z][a-z]+\b")
VAGUE_WORDS = re.compile(r"\b(fast|quickly|user[- ]friendly|robust|appropriate|etc\.?|properly)\b",
                         re.I)


@dataclass(frozen=True)
class Issue:
    severity: Literal["error", "warning"]
    where: str
    message: str

    def __str__(self) -> str:
        return f"[{self.severity}] {self.where}: {self.message}"


_IF_WITHOUT_THEN = re.compile(r"^(IF\s+.+?),\s*(THE SYSTEM SHALL\b.*)$", re.I | re.S)


def normalize_ears(plan: Plan) -> list[str]:
    """Insert the missing THEN in 'IF <cond>, THE SYSTEM SHALL ...' (EARS unwanted form).

    Real gemini-3.1-flash-lite slip on NP-103: the meaning is unambiguous, only the keyword is
    missing, so fixing it in code beats spending a repair round on punctuation.
    """
    notes = []
    for epic in plan.epics:
        for story in epic.stories:
            for i, ac in enumerate(story.acceptance):
                m = _IF_WITHOUT_THEN.match(ac.strip())
                if m and not re.search(r"\bTHEN\b", m.group(1), re.I):
                    story.acceptance[i] = f"{m.group(1)}, THEN {m.group(2)}"
                    notes.append(f"{story.id}.AC{i + 1}: added missing THEN to IF criterion")
    return notes


_HINT_STOP = set("""the a an of to and or for in on with is are be must should not no do does any
all its it as by at from that this when which shall system ensure each every then than into
only can will has have was were their there these those return returns""".split())


def _content_words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z][a-z0-9_]+", text.lower())
            if w not in _HINT_STOP and len(w) > 3}


def likely_covering_story(requirement: str, plan: Plan,
                          min_shared: int = 2) -> tuple[str, list[str]] | None:
    """The story whose text and criteria share the most content words with a requirement.

    Only a hint for the repair prompt; coverage is never granted in code. Real
    gemini-3.1-flash-lite slip on NP-101: the analysis stated the same rule as G3 and C1, and
    story S1.3 implemented it but listed only C1, so a generic "add criteria" repair kept failing.
    """
    want = _content_words(requirement)
    best: tuple[int, str, list[str]] | None = None
    for story in plan.stories():
        have = _content_words(" ".join([story.text, *story.acceptance]))
        shared = sorted(want & have)
        if len(shared) >= min_shared and (best is None or len(shared) > best[0]):
            best = (len(shared), story.id, shared[:4])
    return (best[1], best[2]) if best else None


def merge_tasks_per_story(plan: Plan) -> list[str]:
    """One build step per story: merge a story's tasks into its first task.

    Team 4 hands every task its story's full acceptance list, so with two tasks the first is
    tested against criteria only the second builds, and the second often has nothing left to do
    (empty diff). Seen in the four-agent runs on Target_Repo, Dec 11. Merging in code keeps the
    work and its order; run after normalize_dependencies so task ids are clean.
    """
    notes: list[str] = []
    merged_into: dict[str, str] = {}
    for story in plan.stories():
        if len(story.tasks) <= 1:
            continue
        first, rest = story.tasks[0], story.tasks[1:]
        steps = [f"{i}) {t.title}" + (f": {t.description}" if t.description else "")
                 for i, t in enumerate(story.tasks, 1)]
        first.description = "Steps: " + " ".join(steps)
        first.test = "; ".join(dict.fromkeys(t.test for t in story.tasks))
        first.paths = list(dict.fromkeys(p for t in story.tasks for p in t.paths))[:6]
        if len(rest) == 1:
            first.title = f"{first.title} and {rest[0].title[0].lower()}{rest[0].title[1:]}"
        else:
            first.title = story.title
        for t in rest:
            merged_into[t.id] = first.id
        first.depends_on = [d for t in story.tasks for d in t.depends_on]
        story.tasks = [first]
        notes.append(f"{story.id}: merged {len(rest) + 1} tasks into {first.id} (one build "
                     f"step per story)")
    for task in plan.tasks():
        deps = [merged_into.get(d, d) for d in task.depends_on]
        task.depends_on = [d for d in dict.fromkeys(deps) if d != task.id][:5]
    return notes


def normalize_dependencies(plan: Plan) -> list[str]:
    """Clean dependency ids in place and return notes for the reviewer.

    Small models often put task ids or invented ids (S1.1.1) in depends_on. Intent is clear
    enough to fix in code: a task id in a story's depends_on means that task's story; ids that
    match nothing are dropped; self-references are dropped.
    """
    story_ids = {s.id for s in plan.stories()}
    owner = {t.id: s.id for s in plan.stories() for t in s.tasks}
    notes: list[str] = []
    for s in plan.stories():
        fixed: list[str] = []
        for dep in s.depends_on:
            target = owner.get(dep, dep)
            if target not in story_ids:
                notes.append(f"{s.id}: dropped unknown dependency {dep!r}")
                continue
            if target != dep:
                notes.append(f"{s.id}: depends_on {dep} (a task) normalised to its story {target}")
            if target != s.id and target not in fixed:
                fixed.append(target)
        s.depends_on = fixed
        for t in s.tasks:
            kept = [d for d in t.depends_on if d in owner and d != t.id]
            for d in set(t.depends_on) - set(kept):
                notes.append(f"{t.id}: dropped unknown task dependency {d!r}")
            t.depends_on = list(dict.fromkeys(kept))
    return notes


def ears_kind(criterion: str) -> str | None:
    text = criterion.strip()
    for kind, pat in EARS_PATTERNS.items():
        if pat.search(text):
            return kind
    return None


def validate_plan(plan: Plan, ticket_id: str,
                  requirements: dict[str, str] | None = None) -> list[Issue]:
    """`requirements` (id -> text, from the ticket analysis) must each be covered by a story."""
    issues: list[Issue] = []
    if plan.ticket_id != ticket_id:
        issues.append(Issue("error", "plan", f"ticket_id {plan.ticket_id!r} != {ticket_id!r}"))

    ids: dict[str, str] = {}
    def claim(kind: str, id_: str):
        if id_ in ids:
            issues.append(Issue("error", id_, f"duplicate id (also a {ids[id_]})"))
        ids[id_] = kind

    for epic in plan.epics:
        claim("epic", epic.id)
        for story in epic.stories:
            claim("story", story.id)
            for task in story.tasks:
                claim("task", task.id)

    for story in plan.stories():
        where = story.id
        if not STORY_FORMAT.match(story.text.strip()):
            issues.append(Issue("error", where,
                                'story text must read "As a <role>, I want <capability> '
                                'so that <benefit>"'))
        if story.points not in FIBONACCI_POINTS:
            issues.append(Issue("error", where,
                                f"points {story.points} not in {list(FIBONACCI_POINTS)}"))
        elif story.points > MAX_STORY_POINTS:
            issues.append(Issue("error", where,
                                f"{story.points} points is too large (INVEST: Small); split it"))
        for i, ac in enumerate(story.acceptance, 1):
            if ears_kind(ac) is None:
                issues.append(Issue("error", f"{where}.AC{i}",
                                    f"not EARS-style (WHEN/WHILE/IF..THEN/WHERE ... "
                                    f"THE SYSTEM SHALL ...): {ac[:80]!r}"))
            elif not CONCRETE_ANCHOR.search(ac):
                # Warning, not error: measured on qwen2.5:7b, repairs could not fix vague
                # criteria and whole plans were lost. The gate-1 reviewer sees these, and the
                # rubric still scores them down (ADR 0007).
                issues.append(Issue("warning", f"{where}.AC{i}",
                                    "not testable: name a status code, amount, field, path or "
                                    f"header a test can check: {ac[:80]!r}"))
            elif VAGUE_WORDS.search(ac):
                issues.append(Issue("warning", f"{where}.AC{i}",
                                    f"vague, hard-to-test wording: {ac[:80]!r}"))
        for dep in story.depends_on:
            if ids.get(dep) != "story":
                issues.append(Issue("error", where, f"depends_on {dep!r} is not a story id"))
            if dep == story.id:
                issues.append(Issue("error", where, "story depends on itself"))
        for task in story.tasks:
            for dep in task.depends_on:
                if ids.get(dep) != "task":
                    issues.append(Issue("error", task.id, f"depends_on {dep!r} is not a task id"))

    if requirements:
        covered = {c for s in plan.stories() for c in s.covers}
        for story in plan.stories():
            for c in story.covers:
                if c not in requirements:
                    issues.append(Issue("error", story.id, f"covers unknown requirement {c!r}"))
        for rid, text in requirements.items():
            if rid not in covered:
                msg = (f"requirement not covered by any story: {text!r}. Add acceptance "
                       f"criteria for it and list {rid} in that story's covers")
                hint = likely_covering_story(text, plan)
                if hint:
                    sid, words = hint
                    msg += (f". Story {sid} may already handle it (its criteria mention "
                            f"{', '.join(words)}); if so, just add {rid} to {sid}.covers")
                issues.append(Issue("error", rid, msg))

    if _has_cycle(plan):
        issues.append(Issue("error", "plan", "dependency cycle between stories or tasks"))
    if not plan.risks:
        issues.append(Issue("warning", "plan", "no risks identified"))
    return issues


def _has_cycle(plan: Plan) -> bool:
    graph: dict[str, list[str]] = {}
    for s in plan.stories():
        graph[s.id] = list(s.depends_on)
        for t in s.tasks:
            graph[t.id] = list(t.depends_on)
    state: dict[str, int] = {}

    def visit(n: str) -> bool:
        if state.get(n) == 1:
            return True
        if state.get(n) == 2:
            return False
        state[n] = 1
        if any(visit(m) for m in graph.get(n, []) if m in graph):
            return True
        state[n] = 2
        return False

    return any(visit(n) for n in graph)


def logic_check_passes(kind: str, pattern: str, criteria: list[str],
                       unless: str | None = None) -> bool:
    """require: some criterion matches `pattern`. forbid: no criterion matches `pattern`
    unless it also matches `unless` (typically a negation such as 'never')."""
    pat = re.compile(pattern, re.I)
    if kind == "require":
        return any(pat.search(ac) for ac in criteria)
    unl = re.compile(unless, re.I) if unless else None
    return not any(pat.search(ac) and not (unl and unl.search(ac)) for ac in criteria)


def check_conventions(plan: Plan, sections) -> list[Issue]:
    """Executable team conventions (knowledge/*.md 'check:' lines) as plan errors.
    Code 'convention' lets the pipeline keep a plan whose violation survives the last repair."""
    criteria = [ac for s in plan.stories() for ac in s.acceptance]
    issues = []
    for sec in sections:
        for chk in sec.checks:
            if not logic_check_passes(chk.kind, chk.pattern, criteria, chk.unless):
                verb = "must specify" if chk.kind == "require" else "must not specify"
                issues.append(Issue("error", f"convention:{sec.title}",
                                    f"plan {verb}: {chk.name}. Team rule: {chk.hint}"))
    return issues


def check_paths(plan: Plan, repo_files: list[str]) -> list[Issue]:
    """Task paths must be files the repository has, or new files in folders it has.

    Real gemini-3.1-flash-lite slip on Target_Repo (one app.py, in-memory store): plans named
    app/api.py, app/webhooks.py and alembic/versions/, a layout and a database the app does not
    have. The Builder would be sent to build the wrong thing. Skipped when the repository could
    not be read. Code 'paths' lets the pipeline keep a plan whose bad path survives the last
    repair, flagged for the gate-1 reviewer (Team 4 never lets paths widen allowed_paths).
    """
    if not repo_files:
        return []
    existing = set(repo_files)
    folders = {""} | {f.rsplit("/", 1)[0] for f in repo_files if "/" in f}
    for folder in list(folders):  # parents of nested folders exist too
        while "/" in folder:
            folder = folder.rsplit("/", 1)[0]
            folders.add(folder)
    issues = []
    for task in plan.tasks():
        for path in task.paths:
            clean = path.strip().strip("/")
            parent = clean.rsplit("/", 1)[0] if "/" in clean else ""
            if clean in existing or clean in folders or (parent in folders and "." in clean):
                continue
            issues.append(Issue("error", f"paths:{task.id}",
                                f"path {path!r} is not in the repository and its folder does not "
                                f"exist. Use the files listed in the repository context "
                                f"({', '.join(repo_files[:12])}), or a new file in one of those "
                                f"folders; do not invent a new layout or framework"))
    return issues


# Criteria the Tester (Team 3) cannot check by sending one HTTP request at a time to the running
# app. Seen in the full four-agent run on Dec 11: "use a lock so concurrent refunds do not exceed
# the captured amount" (NP-101), "keys expire after 24 hours" (NP-102) and "IF the audit write
# fails, THEN return 500" (NP-103) each stopped the ticket as untestable_criterion.
NOT_HTTP_TESTABLE = (
    ("locking, races or requests at the same moment",
     re.compile(r"\b(lock|locks|locking|locked|mutex|thread[- ]safe|atomic(ally)?"
                r"|race condition|concurrent(ly)?|simultaneous(ly)?|in[- ]flight"
                r"|in parallel|in progress|still (being )?process\w*)\b",
                re.I)),
    ("an internal detail (hashing) a response does not show",
     re.compile(r"^(?!.*\bheader\b).*\b(sha-?\d+|hash(ed|es|ing)?)\b", re.I | re.S)),
    ("time passing (hours, expiry, TTL)",
     re.compile(r"\b\d+\s*(hours?|hrs?|days?|minutes?|mins?)\b|\bexpir\w*|\bttl\b", re.I)),
    # An audit entry is internal state unless the criterion names the endpoint (or status code)
    # that shows it (NP-101/NP-103, Dec 11: "maintain an audit log of all refunds").
    ("an audit log the API does not return; check it through GET /audit-log",
     re.compile(r"^(?!.*(/\w|\b[1-5]\d\d\b)).*\b(audit|trail)\b",
                re.I | re.S)),
    ("a failure inside the server's own storage",
     re.compile(r"\b(write|writes|writing|storage|persist\w*|database|disk)\b\W+(\w+\W+){0,3}"
                r"(fail\w*|unavailable|errors?)\b|\bfail\w*\W+(\w+\W+){0,3}(to )?"
                r"(write|persist|store|save)\b", re.I)),
)


def check_http_testable(plan: Plan) -> list[Issue]:
    """Acceptance criteria must be checkable by one HTTP request at a time to the running app.

    Code 'http' lets the pipeline keep a plan whose criterion survives the last repair, flagged for
    the gate-1 reviewer. The rule itself stays in the plan as a risk or assumption.
    """
    issues = []
    for story in plan.stories():
        for i, ac in enumerate(story.acceptance, 1):
            for what, pat in NOT_HTTP_TESTABLE:
                if pat.search(ac):
                    issues.append(Issue(
                        "error", f"http:{story.id}.AC{i}",
                        f"not testable over HTTP (it needs {what}; the Tester sends one request "
                        f"at a time, cannot wait or make storage fail): {ac[:100]!r}. Move it "
                        f"to risks or assumptions, or rewrite it as a status code, field or "
                        f"header a single request can check"))
                    break
    return issues


def is_convention_issue(issue: Issue) -> bool:
    return issue.where.startswith("convention:")


def is_soft_issue(issue: Issue) -> bool:
    """Issues a plan may keep (as warnings) when the last repair could not fix them."""
    return is_convention_issue(issue) or issue.where.startswith(("paths:", "http:"))


def errors_only(issues: list[Issue]) -> list[Issue]:
    return [i for i in issues if i.severity == "error"]
