"""Validated data models for FormalPilot."""

from typing import Literal
from pydantic import BaseModel, Field


class FailureAnalysis(BaseModel):
    """Structured analysis of an RTL formal verification failure."""

    analysis: str = Field(
        description="Concise technical explanation of the suspected issue."
    )

    failure_type: Literal[
        "functional_mismatch",
        "assertion_failure",
        "counterexample",
        "timeout",
        "inconclusive",
        "unknown",
    ]

    severity: Literal["low", "medium", "high", "critical"]

    suspected_signal: str = Field(
        description="Likely affected RTL signal, or unknown if unavailable."
    )

    recommended_action: str = Field(
        description="Suggested next debugging or verification step."
    )

    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Model confidence between 0 and 1."
    )
