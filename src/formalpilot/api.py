"""Web API for the FormalPilot public demonstration.

Only predefined examples are executable. User-supplied SBY projects
are deliberately not accepted by this public demo.
"""

import os
import shutil
import tempfile
import threading
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from formalpilot.formal import run_sby
from formalpilot.vcd_parser import extract_vcd_evidence

load_dotenv()

APP_DIR = Path(__file__).resolve().parent
WEB_DIR = Path(os.getenv("FORMALPILOT_WEB_DIR", APP_DIR.parent.parent / "web"))

app = FastAPI(
    title="FormalPilot API",
    description="AI-assisted RTL formal verification demonstration.",
    version="0.1.0",
)

# Keep formal jobs sequential on a small public demo instance.
formal_job_lock = threading.Lock()

EXAMPLES = {
    "mux_pass": {
        "name": "MUX equivalence - PASS",
        "description": "Reference and implementation use the same mux logic.",
        "rtl": r"""
module mux_equiv (
    input wire a,
    input wire b,
    input wire sel
);
    wire reference_y;
    wire implementation_y;

    assign reference_y = sel ? a : b;
    assign implementation_y = sel ? a : b;

    always @* begin
        assert(reference_y == implementation_y);
    end
endmodule
""",
    },
    "mux_fail": {
        "name": "MUX equivalence - FAIL",
        "description": "Implementation selects the inputs in the wrong order.",
        "rtl": r"""
module mux_equiv (
    input wire a,
    input wire b,
    input wire sel
);
    wire reference_y;
    wire implementation_y;

    assign reference_y = sel ? a : b;
    assign implementation_y = sel ? b : a;

    always @* begin
        assert(reference_y == implementation_y);
    end
endmodule
""",
    },
}


class VerifyRequest(BaseModel):
    example: Literal["mux_pass", "mux_fail"]
    timeout: int = Field(default=30, ge=1, le=90)


@app.get("/")
def index():
    return FileResponse(WEB_DIR / "index.html")


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "tools": {
            "yosys": shutil.which("yosys") is not None,
            "sby": shutil.which("sby") is not None,
            "z3": shutil.which("z3") is not None,
        },
        "gemini_configured": bool(os.getenv("GEMINI_API_KEY")),
    }


@app.get("/api/examples")
def examples():
    return {
        "examples": [
            {
                "id": example_id,
                "name": details["name"],
                "description": details["description"],
            }
            for example_id, details in EXAMPLES.items()
        ]
    }


@app.post("/api/verify")
def verify(request: VerifyRequest):
    if not all(shutil.which(tool) for tool in ("yosys", "sby", "z3")):
        raise HTTPException(
            status_code=503,
            detail="Formal tools are unavailable. Check the server installation.",
        )

    example = EXAMPLES[request.example]

    # Each request gets its own temporary project and work directory.
    with tempfile.TemporaryDirectory(prefix="formalpilot-demo-") as temp:
        project_dir = Path(temp)
        rtl_file = project_dir / "mux_equiv.v"
        sby_file = project_dir / "demo.sby"

        rtl_file.write_text(example["rtl"], encoding="utf-8")

        sby_file.write_text(
            """[options]
mode bmc
depth 1

[engines]
smtbmc z3

[script]
read -formal mux_equiv.v
prep -top mux_equiv

[files]
mux_equiv.v
""",
            encoding="utf-8",
        )

        try:
            with formal_job_lock:
                result = run_sby(sby_file, timeout=request.timeout)

                status = result.get("status", "UNKNOWN")
                response = {
                    "example": request.example,
                    "example_name": example["name"],
                    "formal_status": status,
                    "formal_log": str(result.get("output", ""))[-12000:],
                    "diagnosis": None,
                    "diagnosis_error": None,
                    "vcd_evidence": None,
                }

                if status == "FAIL":
                    workdir = Path(result["workdir"])
                    vcd_files = sorted(workdir.rglob("trace.vcd"))

                    evidence = None
                    if vcd_files:
                        evidence = extract_vcd_evidence(
                            vcd_files[0],
                            max_signals=30,
                            max_changes=30,
                        )
                        response["vcd_evidence"] = evidence

                    if not os.getenv("GEMINI_API_KEY"):
                        response["diagnosis_error"] = (
                            "GEMINI_API_KEY is not configured on the server."
                        )
                    else:
                        try:
                            from formalpilot.diagnoser import (
                                diagnose_counterexample,
                            )

                            diagnosis = diagnose_counterexample(
                                formal_log=str(result.get("output", "")),
                                vcd_evidence=evidence,
                            )
                            response["diagnosis"] = diagnosis.model_dump()

                        except Exception as exc:
                            # Keep the formal result even if the AI service
                            # is temporarily unavailable.
                            response["diagnosis_error"] = str(exc)[:700]

                return response

        except Exception as exc:
            raise HTTPException(
                status_code=500,
                detail=f"Formal verification failed: {str(exc)[:500]}",
            ) from exc


app.mount(
    "/assets",
    StaticFiles(directory=WEB_DIR),
    name="assets",
)
