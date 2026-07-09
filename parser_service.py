import time
from typing import Optional

from fastapi import FastAPI
from pydantic import BaseModel

from config import SOLAR_MODEL
from hub_client import record_invocation
from invoke_common import InvokeRequest, run_invoke
from job_state import finish_job, health_payload, start_job
from parser_agent import parse_report

app = FastAPI(title="bug-report-parser")

PROMPT_VERSION = "parser-v1"
AGENT_NAME = "parser"


class ParseRequest(BaseModel):
    job_id: Optional[str] = None
    report_id: Optional[str] = None
    raw_report_txt: str


@app.get("/health")
def health():
    return health_payload()


@app.post("/invoke")
def invoke_endpoint(req: InvokeRequest):
    return run_invoke(
        req, AGENT_NAME, SOLAR_MODEL, PROMPT_VERSION, parse_report, "parser completed"
    )


@app.post("/parse")
def parse_endpoint(req: ParseRequest):
    start_job(req.job_id)
    start_time = time.monotonic()
    try:
        parser_result = parse_report(req.raw_report_txt)
        duration_ms = int((time.monotonic() - start_time) * 1000)

        record_invocation(
            report_id=req.report_id,
            agent_name=AGENT_NAME,
            status="SUCCEEDED",
            output=parser_result,
            model=SOLAR_MODEL,
            prompt_version=PROMPT_VERSION,
            duration_ms=duration_ms,
        )
        return {
            "job_id": req.job_id,
            "report_id": req.report_id,
            "parser": parser_result,
            "model": SOLAR_MODEL,
            "prompt_version": PROMPT_VERSION,
        }
    finally:
        finish_job()
