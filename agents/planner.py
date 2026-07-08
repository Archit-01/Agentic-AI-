"""
Planner Agent – analyses the user request and produces an execution plan.

Returns a structured dict containing document_type, assumptions, tasks,
and section definitions.
"""

import logging
from typing import Any

from prompts.planner_prompt import planner_prompt
from services.llm_service import invoke_chain

logger = logging.getLogger(__name__)


async def run_planner(request: str) -> dict[str, Any]:
    """
    Invoke the planner agent.

    Parameters
    ----------
    request : str
        The raw natural-language user request.

    Returns
    -------
    dict
        Structured plan with keys: document_type, assumptions, tasks, sections.

    Raises
    ------
    RuntimeError
        If the LLM fails to produce valid JSON after retries.
    ValueError
        If the returned JSON is missing required keys.
    """
    logger.info("Planner Agent started")

    plan: dict[str, Any] = await invoke_chain(
        prompt=planner_prompt,
        variables={"request": request},
        expect_json=True,
        retries=1,
    )

    # Validate required keys
    required_keys = {"document_type", "assumptions", "tasks", "sections"}
    missing = required_keys - plan.keys()
    if missing:
        raise ValueError(f"Planner output missing keys: {missing}")

    # Validate sections structure
    for idx, section in enumerate(plan["sections"]):
        if "title" not in section or "description" not in section:
            raise ValueError(
                f"Section at index {idx} missing 'title' or 'description'."
            )

    logger.info(
        "Planner completed – document_type=%s, sections=%d, assumptions=%d",
        plan["document_type"],
        len(plan["sections"]),
        len(plan["assumptions"]),
    )
    return plan
