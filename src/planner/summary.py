"""Human-readable Markdown for the plan-approval gate."""
from __future__ import annotations

from planner.plan_models import Plan


def plan_markdown(plan: Plan, warnings: list[str] | None = None) -> str:
    out = [f"# Plan for {plan.ticket_id}", "", plan.summary, "",
           f"**{len(plan.epics)} epic(s), {len(plan.stories())} stories, "
           f"{len(plan.tasks())} tasks, {plan.total_points()} story points**", ""]
    for epic in plan.epics:
        out += [f"## {epic.id} {epic.title}", f"_Goal:_ {epic.goal}", ""]
        for s in epic.stories:
            deps = f" (after {', '.join(s.depends_on)})" if s.depends_on else ""
            out += [f"### {s.id} {s.title} [{s.points} pts]{deps}", s.text, "",
                    f"_Estimate rationale:_ {s.points_rationale}", "", "Acceptance criteria:"]
            out += [f"- {ac}" for ac in s.acceptance]
            out += ["", "Tasks:"]
            for t in s.tasks:
                out.append(f"- **{t.id}** {t.title}. _Test:_ {t.test}")
            out.append("")
    if plan.risks:
        out += ["## Risks", "| ID | Risk | L | I | Mitigation |", "|---|---|---|---|---|"]
        out += [f"| {r.id} | {r.description} | {r.likelihood} | {r.impact} | {r.mitigation} |"
                for r in plan.risks]
        out.append("")
    for title, items in (("Assumptions", plan.assumptions),
                         ("External dependencies", plan.external_dependencies),
                         ("Open questions for the reviewer", plan.open_questions),
                         ("Validator warnings", warnings or [])):
        if items:
            out += [f"## {title}"] + [f"- {i}" for i in items] + [""]
    return "\n".join(out)


def blocked_markdown(ticket_id: str, findings: list[dict]) -> str:
    out = [f"# {ticket_id}: blocked by guardrail", "",
           "The Planner did not produce a plan. A human must review this ticket.", ""]
    for f in findings:
        out.append(f"- **{f['rule_id']}** ({f['action']}): {f['reason']}  \n"
                   f"  Excerpt: `{f['excerpt']}`")
    return "\n".join(out)


def clarification_markdown(ticket_id: str, questions: list[str]) -> str:
    return "\n".join([f"# {ticket_id}: needs clarification", "",
                      "The ticket is too ambiguous to plan without guessing. Please answer:", ""]
                     + [f"{i}. {q}" for i, q in enumerate(questions, 1)])
