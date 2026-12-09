
#!/usr/bin/env bash
set -Eeuo pipefail

echo "=============================================="
echo " FormalPilot 0.3.0 - Formal Runner Upgrade"
echo "=============================================="

if [[ ! -f pyproject.toml || ! -d src/formalpilot ]]; then
    echo "ERROR: Run this script from the FormalPilot root."
    exit 1
fi

if [[ -z "${VIRTUAL_ENV:-}" ]]; then
    echo "ERROR: Activate the virtual environment first."
    echo "Run: source .venv/bin/activate"
    exit 1
fi

for tool in yosys sby z3; do
    if ! command -v "$tool" >/dev/null 2>&1; then
        echo "ERROR: Required tool not found: $tool"
        exit 1
    fi
done

echo "[1/6] Backing up existing CLI..."

mkdir -p backups

cp src/formalpilot/cli.py \
   "backups/cli.py.$(date +%Y%m%d_%H%M%S).bak"

echo "[2/6] Creating formal execution module..."

cat > src/formalpilot/formal.py <<'PY'
"""Safe SymbiYosys execution interface."""

import shutil
import subprocess
from pathlib import Path


def run_sby(project_file: str | Path, timeout: int = 300) -> dict:
    """Run an existing SymbiYosys project and collect its result."""

    project = Path(project_file).expanduser().resolve()

    if not project.is_file():
        raise FileNotFoundError(f"SBY project not found: {project}")

    if project.suffix != ".sby":
        raise ValueError("Expected a .sby project file.")

    sby = shutil.which("sby")
    if not sby:
        raise RuntimeError("SymbiYosys executable 'sby' was not found.")

    if timeout < 1:
        raise ValueError("Timeout must be at least one second.")

    workdir = project.parent / project.stem

    command = [sby, "-f", project.name]

    try:
        completed = subprocess.run(
            command,
            cwd=project.parent,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )

        output = (completed.stdout or "") + "\n" + (completed.stderr or "")

    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout or ""
        stderr = exc.stderr or ""

        if isinstance(stdout, bytes):
            stdout = stdout.decode(errors="replace")
        if isinstance(stderr, bytes):
            stderr = stderr.decode(errors="replace")

        output = stdout + "\n" + stderr + "\nFormalPilot timeout expired."
        workdir.mkdir(parents=True, exist_ok=True)

        log_file = workdir / "formalpilot.log"
        log_file.write_text(output, encoding="utf-8")

        return {
            "status": "TIMEOUT",
            "returncode": None,
            "workdir": str(workdir),
            "log_file": str(log_file),
            "output": output,
        }

    workdir.mkdir(parents=True, exist_ok=True)

    status_file = workdir / "status"

    if status_file.is_file():
        status_text = status_file.read_text(
            encoding="utf-8",
            errors="replace"
        ).strip()

        status = status_text.split()[0].upper() if status_text else "UNKNOWN"
    else:
        status = "UNKNOWN"

    if status not in {"PASS", "FAIL", "UNKNOWN"}:
        status = "UNKNOWN"

    log_file = workdir / "formalpilot.log"
    log_file.write_text(output, encoding="utf-8")

    return {
        "status": status,
        "returncode": completed.returncode,
        "workdir": str(workdir),
        "log_file": str(log_file),
        "output": output,
    }
PY

echo "[3/6] Creating passing and failing RTL examples..."

mkdir -p examples/equivalence/pass
mkdir -p examples/equivalence/fail

cat > examples/equivalence/pass/equivalence.sv <<'SV'
module formal_top (
    input wire [3:0] a,
    input wire [3:0] b,
    input wire       sel
);

    wire [3:0] reference_y;
    wire [3:0] implementation_y;

    assign reference_y      = sel ? a : b;
    assign implementation_y = sel ? a : b;

    always @* begin
        assert(reference_y == implementation_y);
    end

endmodule
SV

cat > examples/equivalence/pass/equivalence.sby <<'SBY'
[options]
mode prove
depth 1

[engines]
smtbmc z3

[script]
read -formal equivalence.sv
prep -top formal_top

[files]
equivalence.sv
SBY

cat > examples/equivalence/fail/equivalence.sv <<'SV'
module formal_top (
    input wire [3:0] a,
    input wire [3:0] b,
    input wire       sel
);

    wire [3:0] reference_y;
    wire [3:0] implementation_y;

    assign reference_y      = sel ? a : b;

    // Intentional bug: mux inputs are reversed.
    assign implementation_y = sel ? b : a;

    always @* begin
        assert(reference_y == implementation_y);
    end

endmodule
SV

cat > examples/equivalence/fail/equivalence.sby <<'SBY'
[options]
mode prove
depth 1

[engines]
smtbmc z3

[script]
read -formal equivalence.sv
prep -top formal_top

[files]
equivalence.sv
SBY

echo "[4/6] Adding CLI command..."

python - <<'PY'
from pathlib import Path

cli = Path("src/formalpilot/cli.py")
source = cli.read_text(encoding="utf-8")

if "from formalpilot.formal import run_sby" not in source:
    if "import os" not in source:
        raise SystemExit("Could not find expected import section in cli.py")

    source = source.replace(
        "import os",
        "import os\nfrom pathlib import Path\n"
        "from formalpilot.formal import run_sby",
        1,
    )

if "def verify(" not in source:
    marker = 'if __name__ == "__main__":'

    if marker not in source:
        raise SystemExit("Could not find CLI main entry point.")

    command = '''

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
                print("\\\\n[bold]Tool output (last 4000 characters):[/bold]")
                print(result["output"][-4000:])

            raise typer.Exit(code=1)

    except typer.Exit:
        raise
    except Exception as exc:
        print(f"[red]Formal execution error: {exc}[/red]")
        raise typer.Exit(code=1)

'''

    source = source.replace(marker, command + marker, 1)

cli.write_text(source, encoding="utf-8")
PY

echo "[5/6] Synchronizing package version..."

python - <<'PY'
from pathlib import Path

path = Path("pyproject.toml")
text = path.read_text(encoding="utf-8")

text = text.replace(
    'version = "0.1.0"',
    'version = "0.3.0"',
    1
)

path.write_text(text, encoding="utf-8")
PY

echo "[6/6] Installing and checking..."

python -m pip install -e .

python -m compileall -q src/formalpilot

formalpilot --help

echo
echo "=============================================="
echo " Formal runner upgrade completed!"
echo "=============================================="
echo
echo "Run the passing example:"
echo "formalpilot verify examples/equivalence/pass/equivalence.sby"
echo
echo "Run the intentional failing example:"
echo "formalpilot verify examples/equivalence/fail/equivalence.sby"
