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
