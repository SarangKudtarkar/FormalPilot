"""Structured counterexample diagnosis schema."""

from typing import Literal
from pydantic import BaseModel, Field


class CounterexampleDiagnosis(BaseModel):
    failure_type: Literal[
        "functional_mismatch",
        "assertion_failure",
        "reset_mismatch",
        "protocol_violation",
        "unknown",
    ]

    severity: Literal["low", "medium", "high", "critical"]

    root_cause: str = Field(
        description="Likely technical cause supported by the evidence."
    )

    affected_signals: list[str]

    counterexample_explanation: str

    recommended_action: str

    confidence: float = Field(ge=0.0, le=1.0)

    evidence_limitations: list[str] = Field(default_factory=list)
