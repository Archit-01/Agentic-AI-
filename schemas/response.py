"""
Response schemas for the Autonomous AI Business Document Agent.
"""

from pydantic import BaseModel, Field


class AgentResponse(BaseModel):
    """Successful response returned after document generation."""

    status: str = Field(default="success", description="Result status.")
    plan: list[str] = Field(description="Execution plan tasks.")
    assumptions: list[str] = Field(description="Assumptions made by the planner.")
    document_type: str = Field(description="Detected document type.")
    document_path: str = Field(description="Relative path to the generated .docx file.")


class ErrorResponse(BaseModel):
    """Standard error response."""

    status: str = Field(default="error")
    detail: str = Field(description="Human-readable error message.")


class HealthResponse(BaseModel):
    """Health-check response."""

    message: str = Field(default="Autonomous AI Agent Running")
