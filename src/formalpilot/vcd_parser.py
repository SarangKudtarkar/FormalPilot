"""Extract bounded evidence from SymbiYosys VCD traces."""

from pathlib import Path
from vcdvcd import VCDVCD


def extract_vcd_evidence(
    vcd_file: str | Path,
    max_signals: int = 50,
    max_changes: int = 100,
) -> dict:
    path = Path(vcd_file)

    if not path.is_file():
        raise FileNotFoundError(f"VCD not found: {path}")

    trace = VCDVCD(str(path), store_tvs=True)

    evidence = []
    names = list(trace.signals)[:max_signals]

    for name in names:
        signal = trace[name]
        changes = []

        for timestamp, value in signal.tv[:max_changes]:
            changes.append({
                "time": str(timestamp),
                "value": str(value),
            })

        evidence.append({
            "signal": name,
            "changes": changes,
        })

    return {
        "vcd_file": str(path),
        "signal_count": len(trace.signals),
        "signals_included": len(evidence),
        "signals": evidence,
    }
