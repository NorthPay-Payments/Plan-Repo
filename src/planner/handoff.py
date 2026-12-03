"""Builder hand-off: the plan's tasks in the exact shape Team 2's Builder takes.

Build-Repo `schemas/task-envelope-v0.1.json` wants `inputs.task_spec = {id, title, acceptance}`
and rejects any other key, so `task_spec` is exactly those three fields and the manager can
forward it as is. The other keys help the manager schedule: `depends_on` already includes the
tasks of every story this task's story depends on, and the list is in a valid build order.
"""
from __future__ import annotations

from planner.plan_models import Plan


def builder_tasks(plan: Plan) -> list[dict]:
    story_tasks = {s.id: [t.id for t in s.tasks] for s in plan.stories()}
    items: dict[str, dict] = {}
    for story in plan.stories():
        inherited = [tid for dep in story.depends_on for tid in story_tasks.get(dep, [])]
        for task in story.tasks:
            items[task.id] = {
                "task_spec": {"id": task.id, "title": task.title,
                              "acceptance": list(story.acceptance)},
                "ticket_id": plan.ticket_id,
                "story_id": story.id,
                "depends_on": list(dict.fromkeys(inherited + task.depends_on)),
                "paths": list(task.paths),
                "test": task.test,
            }
    return _build_order(items)


def _build_order(items: dict[str, dict]) -> list[dict]:
    """Stable topological order: plan order, except a task never precedes what it needs.
    The validator already rejects cycles; any leftover (shouldn't happen) is appended as is."""
    done: set[str] = set()
    ordered: list[dict] = []
    pending = list(items)
    while pending:
        ready = next((tid for tid in pending
                      if all(d in done or d not in items for d in items[tid]["depends_on"])),
                     None)
        if ready is None:
            ordered += [items[tid] for tid in pending]
            break
        pending.remove(ready)
        done.add(ready)
        ordered.append(items[ready])
    return ordered
