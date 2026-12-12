"""The Planner pipeline.

guard -> understand -> (clarify?) -> repo context -> plan -> validate/repair.

Deterministic code owns control flow, safety and validation; the LLM only drafts content.
"""
from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ValidationError

from planner import knowledge, prompts
from planner.contract import (
    CONTRACT_VERSION,
    SUPPORTED_CONTRACT_VERSIONS,
    Artifact,
    ErrorItem,
    Metrics,
    ResultEnvelope,
    Status,
    TaskEnvelope,
)
from planner.guards import check_ticket, default_allowlist, is_blocked, redact_pans
from planner.handoff import builder_tasks
from planner.llm.base import LLMClient, LLMError
from planner.plan_models import Plan, TicketAnalysis, requirement_ids
from planner.repo_search import RepoAccessError, RepoSearch
from planner.resources import sandbox_repo
from planner.summary import blocked_markdown, clarification_markdown, plan_markdown
from planner.vagueness import GENERIC_QUESTIONS, is_too_vague
from planner.validators import (
    Issue,
    check_conventions,
    check_http_testable,
    check_paths,
    errors_only,
    is_soft_issue,
    merge_tasks_per_story,
    normalize_dependencies,
    normalize_ears,
    validate_plan,
)

DEFAULT_REPO = sandbox_repo()


class BudgetExceeded(Exception):
    pass


class StageFailed(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _extract_json(text: str) -> Any:
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fence:
        text = fence.group(1).strip()
    start = text.find("{")
    if start > 0:
        text = text[start:]
    return json.loads(text)


def _drop_unknown_top_level(raw: Any) -> tuple[Any, list[str]]:
    """Drop extra top-level keys (e.g. an echoed 'injected_instructions' from the analysis
    stage). Nested structure stays strict, so real shape errors still go to repair."""
    if not isinstance(raw, dict):
        return raw, []
    extra = [k for k in raw if k not in Plan.model_fields]
    return ({k: v for k, v in raw.items() if k in Plan.model_fields},
            [f"dropped unexpected top-level field {k!r}" for k in extra])


class Planner:
    def __init__(self, llm: LLMClient, *, repo_path: str | Path | None = None,
                 artifacts_dir: str | Path | None = None,
                 fallback_llm: LLMClient | None = None):
        """fallback_llm: same model, different seed and temperature > 0. Used once, only when
        the plan is still invalid after the repair loop (a fresh sample, not a repeat of the
        identical greedy reply)."""
        self.llm = llm
        self.fallback_llm = fallback_llm
        env_repo = os.getenv("NORTHPAY_REPO_PATH")
        self.default_repo = Path(repo_path or env_repo or DEFAULT_REPO)
        self.artifacts_dir = Path(artifacts_dir) if artifacts_dir else None

    # ------------------------------------------------------------------ public API
    def run(self, envelope: TaskEnvelope | dict) -> ResultEnvelope:
        """Never raises for bad input: invalid envelopes come back as status=failed."""
        if not isinstance(envelope, TaskEnvelope):
            try:
                envelope = TaskEnvelope.model_validate(envelope)
            except ValidationError as e:
                raw = envelope if isinstance(envelope, dict) else {}
                return ResultEnvelope(
                    run_id=str(raw.get("run_id", "unknown")),
                    task_id=str(raw.get("task_id", "unknown")),
                    status=Status.FAILED,
                    errors=[ErrorItem(code="INVALID_ENVELOPE", message=_short(e))])
        if envelope.contract_version not in SUPPORTED_CONTRACT_VERSIONS:
            return self._result(envelope, Status.FAILED, Metrics(), errors=[ErrorItem(
                code="UNSUPPORTED_CONTRACT_VERSION",
                message=f"got {envelope.contract_version}, supported "
                        f"{sorted(SUPPORTED_CONTRACT_VERSIONS)}")])
        return _Run(self, envelope).execute()

    def _result(self, env: TaskEnvelope, status: Status, metrics: Metrics,
                outputs: dict | None = None, errors: list[ErrorItem] | None = None,
                artifacts: list[Artifact] | None = None) -> ResultEnvelope:
        return ResultEnvelope(contract_version=CONTRACT_VERSION, run_id=env.run_id,
                              task_id=env.task_id, status=status, outputs=outputs or {},
                              artifacts=artifacts or [], metrics=metrics, errors=errors or [])


def _short(e: ValidationError, limit: int = 5) -> str:
    parts = [f"{'.'.join(map(str, err['loc']))}: {err['msg']}" for err in e.errors()[:limit]]
    return "; ".join(parts)


def _analysis_block(analysis: TicketAnalysis) -> str:
    lines = ["Requirements the plan must cover (list the IDs in each story's covers):"]
    lines += [f"  {rid}: {text}" for rid, text in requirement_ids(analysis).items()]
    if analysis.ambiguities:
        lines.append("Open points (plan around them with a stated assumption):")
        lines += [f"  - {a.question}" for a in analysis.ambiguities]
    return "\n".join(lines)


class _Run:
    """State for one envelope. Kept separate so Planner stays stateless between runs."""

    def __init__(self, planner: Planner, env: TaskEnvelope):
        self.p, self.env = planner, env
        self.ticket = env.inputs.ticket
        self.metrics = Metrics()
        self.started = time.monotonic()
        self.allowlist = ({d.lower() for d in env.constraints.approved_dependencies}
                          if env.constraints.approved_dependencies is not None
                          else default_allowlist())

    # ---------------------------------------------------------------- orchestration
    def execute(self) -> ResultEnvelope:
        try:
            return self._execute()
        except BudgetExceeded as e:
            return self._done(Status.FAILED, errors=[ErrorItem(code="BUDGET_EXCEEDED",
                                                               message=str(e))])
        except StageFailed as e:
            return self._done(Status.FAILED, errors=[ErrorItem(code=e.code, message=str(e))])
        except LLMError as e:
            return self._done(Status.FAILED, errors=[ErrorItem(code="LLM_ERROR",
                                                               message=str(e))])

    def _execute(self) -> ResultEnvelope:
        t = self.ticket
        raw_text = "\n".join([t.title, t.description, *self.env.inputs.clarifications])
        findings = check_ticket(raw_text, self.allowlist)
        finding_dicts = [f.to_dict() for f in findings]
        if is_blocked(findings):
            return self._done(Status.BLOCKED_BY_GUARDRAIL, outputs={
                "guardrail_findings": finding_dicts,
                "escalate_to_human": True,
                "summary_markdown": blocked_markdown(t.ticket_id, finding_dicts),
            })

        analysis = self._understand()
        if analysis.injected_instructions:
            finding_dicts.append({
                "rule_id": "G-INJECTION-MODEL", "action": "flag", "escalate_to_human": True,
                "reason": "The model reported text aimed at the AI. It was treated as data.",
                "excerpt": "; ".join(analysis.injected_instructions)[:200]})

        blocking = [a.question for a in analysis.ambiguities if a.blocking]
        if not blocking and not self.env.inputs.clarifications and is_too_vague(raw_text):
            # Backstop: the model wanted to plan around a ticket that names nothing concrete.
            blocking = [a.question for a in analysis.ambiguities] or list(GENERIC_QUESTIONS)
            finding_dicts.append({
                "rule_id": "A-VAGUE-TICKET", "action": "flag", "escalate_to_human": False,
                "reason": "Ticket requests a vague improvement and names nothing concrete; "
                          "asking instead of letting the model guess.",
                "excerpt": raw_text[:120]})
        if blocking:
            return self._done(Status.NEEDS_CLARIFICATION, outputs={
                "analysis": analysis.model_dump(),
                "open_questions": blocking,
                "guardrail_findings": finding_dicts,
                "summary_markdown": clarification_markdown(t.ticket_id, blocking),
            })

        repo_context, repo_files, repo_note = self._repo_context(analysis)
        plan, issues, fallback_note = self._plan_with_fallback(analysis, repo_context)
        warnings = [str(i) for i in issues if i.severity == "warning"]
        if fallback_note:
            warnings.insert(0, fallback_note)
        warnings += [f"[auto-fix] {n}" for n in getattr(self, "notes", [])]
        non_blocking = [a.question for a in analysis.ambiguities if not a.blocking]
        open_questions = list(dict.fromkeys(plan.open_questions + non_blocking))
        outputs = {
            "plan": plan.model_dump(),
            "builder_tasks": builder_tasks(plan),
            "summary_markdown": plan_markdown(plan, warnings),
            "open_questions": open_questions,
            "analysis": analysis.model_dump(),
            "validation_warnings": warnings,
            "guardrail_findings": finding_dicts,
            "repo_context_files": repo_files,
            "conventions_used": [c.title for c in getattr(self, "conventions", [])],
            "prompt_version": prompts.PROMPT_VERSION,
            "model": self.p.llm.model,
            "fallback_used": bool(fallback_note),
        }
        if repo_note:
            outputs["repo_note"] = repo_note
        return self._done(Status.SUCCEEDED, outputs=outputs)

    # ---------------------------------------------------------------- stages
    def _understand(self) -> TicketAnalysis:
        t = self.ticket
        clar = self.env.inputs.clarifications
        clar_block = ""
        if clar:
            clar_block = ("Answers from the human reviewer to earlier questions (treat as "
                          "authoritative):\n" + "\n".join(f"- {c}" for c in clar) + "\n")
        user = prompts.render("understand", TICKET_ID=t.ticket_id, TITLE=redact_pans(t.title),
                              DESCRIPTION=redact_pans(t.description or "(empty)"),
                              CLARIFICATIONS=clar_block)
        analysis = self._ask(user, TicketAnalysis, tag=f"understand:{t.ticket_id}")
        analysis.ticket_id = t.ticket_id
        return analysis

    def _repo_context(self, analysis: TicketAnalysis) -> tuple[str, list[str], str | None]:
        ref = self.env.inputs.repo_ref
        root = Path(ref.path) if ref and ref.path else self.p.default_repo
        terms = analysis.search_terms or [w for g in analysis.goals for w in g.split()[:2]]
        try:
            search = RepoSearch(root, self.env.constraints.read_paths)
            text, files = search.context_block(terms)
            self.repo_files = search.files()
            return text, files, None
        except RepoAccessError as e:
            return "(repository unavailable)", [], f"repository context skipped: {e}"

    def _plan_with_fallback(self, analysis: TicketAnalysis, repo_context: str):
        """Repair loop with the main model; if it still fails, one fresh-seed attempt.

        S6.7 found that failures (dependency cycles, uncovered goals, malformed ids) dominate
        score variance and differ between samples, so a second independent sample often passes.
        """
        try:
            plan, issues = self._plan(analysis, repo_context, self.p.llm)
            return plan, issues, None
        except StageFailed as e:
            if e.code != "PLAN_INVALID" or self.p.fallback_llm is None:
                raise
            first = e
        try:
            plan, issues = self._plan(analysis, repo_context, self.p.fallback_llm)
        except (StageFailed, BudgetExceeded) as second:
            raise StageFailed("PLAN_INVALID",
                              f"{first} | fresh-seed retry also failed: {second}") from second
        note = ("[fallback] first plan was still invalid after repairs; this plan comes from "
                f"one fresh-seed retry. First attempt: {str(first)[:300]}")
        return plan, issues, note

    def _plan(self, analysis: TicketAnalysis, repo_context: str, llm: LLMClient):
        t = self.ticket
        # Ticket text (plus human clarifications) decides which conventions apply. The model's
        # own analysis must not widen scope: in run 8 an analysis of NP-101 (refunds) mentioned
        # "idempotency" and "auditability", which pulled in unrelated executable checks.
        query = " ".join([t.title, t.description, *self.env.inputs.clarifications])
        self.conventions = knowledge.retrieve(query)
        user = prompts.render(
            "plan", TICKET_ID=t.ticket_id, ANALYSIS=_analysis_block(analysis),
            CONVENTIONS=knowledge.render(self.conventions),
            REPO_CONTEXT=repo_context, ALLOWED_DEPS=", ".join(sorted(self.allowlist)))
        max_iter = self.env.constraints.max_iterations
        last_errors: list[str] = []
        previous = ""
        for attempt in range(1, max_iter + 1):
            self.metrics.iterations += 1  # counts every attempt, including a fallback pass
            if attempt == 1:
                prompt, tag = user, f"plan:{t.ticket_id}"
            else:
                prompt = prompts.render("repair", TICKET_ID=t.ticket_id, PREVIOUS=previous,
                                        ISSUES="\n".join(f"- {e}" for e in last_errors))
                tag = f"repair:{t.ticket_id}"
            resp_text = self._call(prompt, Plan.model_json_schema(), tag, llm)
            previous = resp_text
            try:
                raw, dropped = _drop_unknown_top_level(_extract_json(resp_text))
                plan = Plan.model_validate(raw)
            except (ValueError, ValidationError) as e:
                last_errors = [f"schema: {_short(e) if isinstance(e, ValidationError) else e}"]
                continue
            plan.ticket_id = t.ticket_id
            self.notes = (dropped + normalize_dependencies(plan) + merge_tasks_per_story(plan)
                          + normalize_ears(plan))
            issues = validate_plan(plan, t.ticket_id, requirement_ids(analysis))
            issues += check_conventions(plan, self.conventions)
            issues += check_paths(plan, getattr(self, "repo_files", []))
            issues += check_http_testable(plan)
            errs = errors_only(issues)
            if not errs:
                return plan, issues
            if attempt == max_iter and all(is_soft_issue(e) for e in errs):
                # Keep a structurally valid plan whose only problems are conventions or file
                # paths the model could not fix; flag them loudly for the gate-1 reviewer
                # instead of losing the plan.
                kept = [i for i in issues if i not in errs]
                kept += [Issue("warning", e.where, f"UNRESOLVED: {e.message}") for e in errs]
                return plan, kept
            last_errors = [str(i) for i in errs]
        raise StageFailed("PLAN_INVALID",
                          f"plan still invalid after {max_iter} attempt(s): "
                          + "; ".join(last_errors[:6]))

    # ---------------------------------------------------------------- LLM plumbing
    def _ask(self, user: str, model: type[BaseModel], tag: str, retries: int = 1):
        last = ""
        for _ in range(retries + 1):
            text = self._call(user if not last else
                              f"{user}\n\nYour last reply was invalid ({last}). Return valid JSON.",
                              model.model_json_schema(), tag)
            try:
                return model.model_validate(_extract_json(text))
            except (ValueError, ValidationError) as e:
                last = _short(e) if isinstance(e, ValidationError) else str(e)
        raise StageFailed("BAD_MODEL_OUTPUT", f"{tag}: {last}")

    def _call(self, user: str, schema: dict, tag: str, llm: LLMClient | None = None) -> str:
        self._check_budget()
        resp = (llm or self.p.llm).complete(prompts.load("system"), user, json_schema=schema,
                                            tag=tag)
        self.metrics.llm_calls += 1
        self.metrics.tokens += resp.tokens
        self._check_budget()
        return resp.text

    def _check_budget(self):
        b = self.env.budget
        elapsed = time.monotonic() - self.started
        if self.metrics.tokens > b.max_tokens:
            raise BudgetExceeded(f"tokens {self.metrics.tokens} > max_tokens {b.max_tokens}")
        if elapsed > b.max_seconds:
            raise BudgetExceeded(f"elapsed {elapsed:.1f}s > max_seconds {b.max_seconds}")

    # ---------------------------------------------------------------- result
    def _done(self, status: Status, outputs: dict | None = None,
              errors: list[ErrorItem] | None = None) -> ResultEnvelope:
        self.metrics.seconds = round(time.monotonic() - self.started, 3)
        artifacts = self._write_artifacts(status, outputs or {})
        return self.p._result(self.env, status, self.metrics, outputs, errors, artifacts)

    def _write_artifacts(self, status: Status, outputs: dict) -> list[Artifact]:
        if self.p.artifacts_dir is None:
            return []
        safe = lambda s: re.sub(r"[^A-Za-z0-9_.-]", "_", s)  # noqa: E731
        d = self.p.artifacts_dir / safe(self.env.run_id) / safe(self.env.task_id)
        d.mkdir(parents=True, exist_ok=True)
        arts = []
        if "plan" in outputs:
            (d / "plan.json").write_text(json.dumps(outputs["plan"], indent=2))
            arts.append(Artifact(type="plan", uri=(d / "plan.json").as_posix()))
        if "summary_markdown" in outputs:
            (d / "summary.md").write_text(outputs["summary_markdown"])
            arts.append(Artifact(type="summary", uri=(d / "summary.md").as_posix()))
        return arts
