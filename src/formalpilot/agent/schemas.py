"""Pydantic contracts for structured, validated agent output."""

from pydantic import BaseModel, Field


class FormalResult(BaseModel):
    status: str = Field(description="PASS, FAIL, UNKNOWN, or ERROR")
    summary: str
    property_name: str | None = None
    counterexample_path: str | None = None
    tool_log_path: str | None = None
    limitations: list[str] = Field(default_factory=list)
