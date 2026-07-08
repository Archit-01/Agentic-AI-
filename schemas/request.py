"""
Request schemas for the Autonomous AI Business Document Agent.
"""

from pydantic import BaseModel, Field


class AgentRequest(BaseModel):
    """Incoming user request to generate a business document."""

    request: str = Field(
        ...,
        min_length=1,
        description="Natural language description of the document to generate.",
        examples=["Create a business proposal for a SaaS analytics platform"],
    )
