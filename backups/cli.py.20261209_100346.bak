"""FormalPilot command-line entry point."""

import os
import shutil

import typer
from dotenv import load_dotenv
from rich import print

import typer
from dotenv import load_dotenv
from google import genai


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
        f"{os.getenv('GEMINI_MODEL', 'gemini-3.5-flash')}"
    )


@app.command()
def version():
    """Show the FormalPilot version."""
    print("FormalPilot 0.1.0")

@app.command()
def test_gemini():
    """Test connectivity to the Gemini API."""
    load_dotenv()

    api_key = os.getenv("GEMINI_API_KEY")
    model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

    if not api_key:
        print("[red]GEMINI_API_KEY is missing.[/red]")
        raise typer.Exit(code=1)

    prompt = """
    You are assisting with RTL formal verification.

    In one or two sentences, explain what formal equivalence
    checking means in digital hardware verification.
    """

    try:
        print(f"[cyan]Connecting to Gemini model: {model}...[/cyan]")

        with genai.Client(api_key=api_key) as client:
            response = client.models.generate_content(
                model=model,
                contents=prompt,
            )

        if not response.text:
            print("[yellow]Gemini returned an empty response.[/yellow]")
            raise typer.Exit(code=1)

        print("\n[green]Gemini API connection successful![/green]")
        print("\n[bold]Gemini response:[/bold]")
        print(response.text)

    except typer.Exit:
        raise
    except Exception as exc:
        print(f"\n[red]Gemini API test failed:[/red] {exc}")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
