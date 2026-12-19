"""Schema for AI-generated RTL repair proposals."""

from pydantic import BaseModel, Field


class RTLRepairProposal(BaseModel):
    change_summary: str
    proposed_source: str = Field(
        description="Complete replacement contents of the requested RTL file."
    )
    assumptions: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)
