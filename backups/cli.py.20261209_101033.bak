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

if __name__ == "__main__":
    app()
