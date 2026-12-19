"""Generate and formally validate isolated RTL repair candidates."""

import difflib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

from formalpilot.formal import run_sby
from formalpilot.vcd_parser import extract_vcd_evidence
from formalpilot.repair_engine import generate_rtl_repair


RTL_SUFFIXES = {".v", ".sv", ".vh", ".vhd", ".vhdl"}


def repair_project(
    project_file: str | Path,
    rtl_file: str | Path,
    timeout: int = 300,
) -> dict:
    project = Path(project_file).expanduser().resolve()
    source = Path(rtl_file).expanduser().resolve()

    if not project.is_file() or project.suffix != ".sby":
        raise ValueError("A valid .sby project file is required.")

    if not source.is_file() or source.suffix.lower() not in RTL_SUFFIXES:
        raise ValueError("A valid RTL source file is required.")

    project_root = project.parent.resolve()

    try:
        relative_source = source.relative_to(project_root)
    except ValueError:
        raise ValueError(
            "RTL file must be inside the SBY project directory."
        )

    sby_text = project.read_text(encoding="utf-8", errors="replace")

    if relative_source.as_posix() not in sby_text and source.name not in sby_text:
        raise ValueError(
            "The selected RTL file does not appear in the SBY project."
        )

    print("Running baseline formal verification...")

    baseline = run_sby(project, timeout=timeout)

    if baseline["status"] != "FAIL":
        return {
            "status": "NOT_REPAIRED",
            "reason": (
                f"Baseline result is {baseline['status']}; "
                "repair generation requires a confirmed FAIL."
            ),
            "baseline": baseline["status"],
        }

    workdir = Path(baseline["workdir"])
    vcd_files = sorted(workdir.rglob("trace.vcd"))

    evidence = None
    if vcd_files:
        evidence = extract_vcd_evidence(vcd_files[0])

    source_text = source.read_text(encoding="utf-8")

    print("Generating RTL repair proposal with Gemini...")

    proposal = generate_rtl_repair(
        source_file=relative_source.as_posix(),
        source_text=source_text,
        formal_log=baseline["output"],
        vcd_evidence=evidence,
    )

    if proposal.proposed_source.strip() == source_text.strip():
        raise RuntimeError(
            "Gemini returned unchanged RTL. No candidate was created."
        )

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    candidate_dir = (
        project_root / ".formalpilot_repair" /
        f"{project.stem}_{stamp}"
    )

    candidate_dir.parent.mkdir(parents=True, exist_ok=True)

    def ignore_generated(directory, names):
        ignored = {
            project.stem,
            ".formalpilot_repair",
            ".git",
            ".venv",
            "__pycache__",
        }
        return [name for name in names if name in ignored]

    shutil.copytree(
        project_root,
        candidate_dir,
        ignore=ignore_generated,
    )

    candidate_source = candidate_dir / relative_source
    candidate_source.parent.mkdir(parents=True, exist_ok=True)
    candidate_source.write_text(
        proposal.proposed_source,
        encoding="utf-8",
    )

    candidate_project = candidate_dir / project.name

    if not candidate_project.is_file():
        raise RuntimeError("Candidate SBY project was not copied.")

    diff = difflib.unified_diff(
        source_text.splitlines(keepends=True),
        proposal.proposed_source.splitlines(keepends=True),
        fromfile=f"original/{relative_source.as_posix()}",
        tofile=f"candidate/{relative_source.as_posix()}",
    )

    diff_text = "".join(diff)

    (candidate_dir / "repair.diff").write_text(
        diff_text,
        encoding="utf-8",
    )

    (candidate_dir / "proposal.json").write_text(
        proposal.model_dump_json(indent=2),
        encoding="utf-8",
    )

    print("Running formal verification on isolated candidate...")

    candidate_result = run_sby(
        candidate_project,
        timeout=timeout,
    )

    passed = candidate_result["status"] == "PASS"

    report = {
        "baseline_status": baseline["status"],
        "candidate_status": candidate_result["status"],
        "repair_formally_validated": passed,
        "target_rtl": str(relative_source),
        "candidate_rtl": str(candidate_source),
        "candidate_sby_project": str(candidate_project),
        "candidate_workdir": candidate_result["workdir"],
        "formal_log": candidate_result["log_file"],
        "change_summary": proposal.change_summary,
        "assumptions": proposal.assumptions,
        "confidence": proposal.confidence,
        "diff_file": str(candidate_dir / "repair.diff"),
        "warning": (
            "PASS applies only to the configured formal properties. "
            "It does not establish correctness against an independent "
            "specification unless that specification is encoded."
        ),
    }

    report_file = candidate_dir / "repair_report.json"
    report_file.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    return {
        "status": "PASS" if passed else candidate_result["status"],
        "report": report,
        "report_file": str(report_file),
        "diff": diff_text,
    }
