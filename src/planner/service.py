"""HTTP face of the contract: POST /tasks takes a TaskEnvelope and returns a ResultEnvelope.

It also accepts the manager's "1.0" format (Govern-Repo) and answers in that format.

Run: uvicorn planner.service:app --port 8101
"""
from __future__ import annotations

import os

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from planner import __version__
from planner.contract import CONTRACT_VERSION, ResultEnvelope, TaskEnvelope
from planner.llm import build_fallback_llm, build_llm
from planner.manager_contract import is_manager_task, run_manager_task
from planner.pipeline import Planner

app = FastAPI(title="NorthPay Planner Agent", version=__version__)
_planner: Planner | None = None


def get_planner() -> Planner:
    global _planner
    if _planner is None:
        _planner = Planner(build_llm(), artifacts_dir=os.getenv("PLANNER_ARTIFACTS_DIR"),
                           fallback_llm=build_fallback_llm())
    return _planner


def set_planner(planner: Planner | None) -> None:
    global _planner
    _planner = planner


@app.get("/health")
def health():
    return {"status": "ok", "agent": "planner", "contract_version": CONTRACT_VERSION,
            "version": __version__}


@app.get("/schemas")
def schemas():
    return {"task_envelope": TaskEnvelope.model_json_schema(),
            "result_envelope": ResultEnvelope.model_json_schema()}


@app.post("/tasks")
async def run_task(request: Request):
    """Invalid envelopes get HTTP 422 with a contract-shaped failed result, never a crash."""
    try:
        body = await request.json()
    except ValueError:
        body = None
    if not isinstance(body, dict):
        result = ResultEnvelope(run_id="unknown", task_id="unknown", status="failed",
                                errors=[{"code": "INVALID_ENVELOPE",
                                         "message": "body must be a JSON object"}])
        return JSONResponse(result.model_dump(mode="json"), status_code=422)
    if is_manager_task(body):  # Govern-Repo's shared "1.0" format
        out, invalid = run_manager_task(get_planner(), body)
        return JSONResponse(out, status_code=422 if invalid else 200)
    result = get_planner().run(body)
    code = 422 if any(e.code in {"INVALID_ENVELOPE", "UNSUPPORTED_CONTRACT_VERSION"}
                      for e in result.errors) else 200
    return JSONResponse(result.model_dump(mode="json"), status_code=code)
