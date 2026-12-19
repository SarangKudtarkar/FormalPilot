"""FormalPilot command-line interface."""

import json
import os
from pathlib import Path
from formalpilot.formal import run_sby
import shutil

import typer
from dotenv import load_dotenv
from rich import print

from formalpilot.analyzer import analyze_failure

app = typer.Typer(
    help="Gemini-assisted RTL formal verification workflow"
)


@app.command()
def doctor():
    """Check local formal tools and Gemini configuration."""

    load_dotenv()

    tools = {
        "Yosys": "YOSYS_BIN",
        "SymbiYosys": "SBY_BIN",
        "Z3": "Z3_BIN",
        "Boolector": "BOOLECTOR_BIN",
    }

    for label, env_name in tools.items():
        executable = os.getenv(
            env_name,
            env_name.replace("_BIN", "").lower()
        )

        path = shutil.which(executable)

        if path:
            print(f"[green]FOUND[/green] {label}: {path}")
        else:
            print(f"[yellow]MISSING[/yellow] {label}: {executable}")

    if os.getenv("GEMINI_API_KEY"):
        print("[green]CONFIGURED[/green] GEMINI_API_KEY")
    else:
        print("[yellow]MISSING[/yellow] GEMINI_API_KEY")

    print(
        f"Gemini model: "
        f"{os.getenv('GEMINI_MODEL', 'gemini-3.8-flash')}"
    )


@app.command()
def version():
    """Show FormalPilot version."""
    print("FormalPilot 0.2.0")


@app.command()
def test_gemini():
    """Test Gemini API connectivity."""

    load_dotenv()

    api_key = os.getenv("GEMINI_API_KEY")
    model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

    if not api_key:
        print("[red]GEMINI_API_KEY is missing.[/red]")
        raise typer.Exit(code=1)

    from google import genai

    try:
        with genai.Client(api_key=api_key) as client:
            response = client.models.generate_content(
                model=model,
                contents=(
                    "Explain RTL formal equivalence checking "
                    "in two concise sentences."
                ),
            )

        if not response.text:
            raise RuntimeError("Gemini returned an empty response.")

        print("[green]Gemini API connection successful![/green]")
        print(response.text)

    except Exception as exc:
        print(f"[red]Gemini API test failed: {exc}[/red]")
        raise typer.Exit(code=1)


@app.command()
def analyze(
    report: str = typer.Argument(
        ...,
        help="Formal verification failure report to analyze."
    )
):
    """Analyze a formal verification failure with Gemini."""

    try:
        print("[cyan]Analyzing formal verification report...[/cyan]")

        result = analyze_failure(report)

        print("\n[bold green]Structured analysis successful[/bold green]\n")

        print(f"[bold]Failure type:[/bold] {result.failure_type}")
        print(f"[bold]Severity:[/bold] {result.severity}")
        print(f"[bold]Suspected signal:[/bold] {result.suspected_signal}")
        print(f"[bold]Confidence:[/bold] {result.confidence:.2f}")

        print("\n[bold]Analysis[/bold]")
        print(result.analysis)

        print("\n[bold]Recommended action[/bold]")
        print(result.recommended_action)

        print("\n[bold]Validated JSON[/bold]")
        print_json = result.model_dump_json(indent=2)
        print(print_json)

    except Exception as exc:
        print(f"\n[red]Analysis failed: {exc}[/red]")
        raise typer.Exit(code=1)




@app.command()
def verify(
    project: Path = typer.Argument(
        ...,
        exists=True,
        dir_okay=False,
        readable=True,
        help="Path to a SymbiYosys .sby project."
    ),
    timeout: int = typer.Option(
        300,
        min=1,
        max=3600,
        help="Maximum execution time in seconds."
    ),
):
    """Run a SymbiYosys formal verification project."""

    try:
        print(f"[cyan]Running formal project: {project}[/cyan]")

        result = run_sby(project, timeout=timeout)

        status = result["status"]
        log_file = result["log_file"]

        if status == "PASS":
            print("[bold green]FORMAL VERIFICATION: PASS[/bold green]")
        elif status == "FAIL":
            print("[bold red]FORMAL VERIFICATION: FAIL[/bold red]")
        elif status == "TIMEOUT":
            print("[bold yellow]FORMAL VERIFICATION: TIMEOUT[/bold yellow]")
        else:
            print("[bold yellow]FORMAL VERIFICATION: UNKNOWN[/bold yellow]")

        print(f"Work directory: {result['workdir']}")
        print(f"Log file: {log_file}")

        if status != "PASS":
            if result["output"]:
                print("\\n[bold]Tool output (last 4000 characters):[/bold]")
                print(result["output"][-4000:])

            raise typer.Exit(code=1)

    except typer.Exit:
        raise
    except Exception as exc:
        print(f"[red]Formal execution error: {exc}[/red]")
        raise typer.Exit(code=1)



@app.command()
def diagnose(
    project: Path = typer.Argument(
        ...,
        exists=True,
        dir_okay=False,
        readable=True,
        help="SymbiYosys project to execute and diagnose."
    ),
    timeout: int = typer.Option(
        300,
        min=1,
        max=3600,
        help="Formal execution timeout in seconds."
    ),
):
    """Run formal verification and diagnose its counterexample."""

    import json

    from formalpilot.vcd_parser import extract_vcd_evidence
    from formalpilot.diagnoser import diagnose_counterexample

    try:
        print(f"[cyan]Running formal verification: {project}[/cyan]")

        result = run_sby(project, timeout=timeout)
        status = result["status"]

        print(f"[bold]Formal status: {status}[/bold]")

        if status == "PASS":
            print("[green]Proof passed. No failure diagnosis needed.[/green]")
            raise typer.Exit(code=0)

        if status == "TIMEOUT":
            print("[yellow]Formal run timed out. No definitive diagnosis.[/yellow]")
            raise typer.Exit(code=1)

        if status != "FAIL":
            print("[yellow]Formal result is inconclusive.[/yellow]")
            raise typer.Exit(code=1)

        workdir = Path(result["workdir"])
        vcd_files = sorted(workdir.rglob("trace.vcd"))

        evidence = None

        if vcd_files:
            print(f"[cyan]Parsing counterexample: {vcd_files[0]}[/cyan]")
            evidence = extract_vcd_evidence(vcd_files[0])
        else:
            print("[yellow]No VCD trace found.[/yellow]")

        print("[cyan]Sending formal evidence to Gemini...[/cyan]")

        diagnosis = diagnose_counterexample(
            formal_log=result["output"],
            vcd_evidence=evidence,
        )

        report = {
            "formal_status": status,
            "formal_log": result["log_file"],
            "vcd_evidence": evidence,
            "diagnosis": diagnosis.model_dump(),
        }

        output_file = Path(result["workdir"]) / "diagnosis.json"
        output_file.write_text(
            json.dumps(report, indent=2),
            encoding="utf-8"
        )

        print("\n[bold green]AI diagnosis completed[/bold green]")
        print(f"Failure type: {diagnosis.failure_type}")
        print(f"Severity: {diagnosis.severity}")
        print(f"Root cause: {diagnosis.root_cause}")
        print(f"Affected signals: {diagnosis.affected_signals}")
        print(f"Confidence: {diagnosis.confidence:.2f}")
        print(f"Recommended action: {diagnosis.recommended_action}")
        print(f"Evidence limitations: {diagnosis.evidence_limitations}")
        print(f"\nSaved report: {output_file}")

    except typer.Exit:
        raise
    except Exception as exc:
        print(f"[red]Diagnosis failed: {exc}[/red]")
        raise typer.Exit(code=1)



@app.command()
def repair(
    project: Path = typer.Argument(
        ...,
        exists=True,
        dir_okay=False,
        readable=True,
        help="SymbiYosys .sby project."
    ),
    rtl_file: Path = typer.Argument(
        ...,
        exists=True,
        dir_okay=False,
        readable=True,
        help="RTL source file to repair."
    ),
    timeout: int = typer.Option(
        300,
        min=1,
        max=3600,
        help="Timeout per formal execution in seconds."
    ),
):
    """Generate an RTL repair candidate and formally validate it."""

    from formalpilot.repair import repair_project

    try:
        print("[cyan]Starting FormalPilot RTL repair workflow...[/cyan]")

        result = repair_project(
            project_file=project,
            rtl_file=rtl_file,
            timeout=timeout,
        )

        if result["status"] == "NOT_REPAIRED":
            print(f"[yellow]{result['reason']}[/yellow]")
            raise typer.Exit(code=1)

        report = result["report"]

        print("\n[bold]Repair summary[/bold]")
        print(report["change_summary"])
        print(f"Baseline: {report['baseline_status']}")
        print(f"Candidate: {report['candidate_status']}")
        print(f"Confidence: {report['confidence']:.2f}")

        if result["status"] == "PASS":
            print("\n[bold green]CANDIDATE PASSED FORMAL VERIFICATION[/bold green]")
        else:
            print("\n[bold red]CANDIDATE NOT PROVEN[/bold red]")

        print(f"Candidate RTL: {report['candidate_rtl']}")
        print(f"Diff: {report['diff_file']}")
        print(f"Report: {result['report_file']}")

        if result["diff"]:
            print("\n[bold]Proposed RTL diff[/bold]")
            print(result["diff"])

        if result["status"] != "PASS":
            raise typer.Exit(code=1)

    except typer.Exit:
        raise
    except Exception as exc:
        print(f"[red]Repair workflow failed: {exc}[/red]")
        raise typer.Exit(code=1)

if __name__ == "__main__":
    app()
