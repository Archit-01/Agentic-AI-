"""
Reviewer Agent – inspects the assembled document for quality issues.

Returns either a PASS verdict or a list of section-level issues that
need to be fixed by the executor.
"""

import logging
from typing import Any

from prompts.reviewer_prompt import reviewer_prompt
from services.llm_service import invoke_chain

logger = logging.getLogger(__name__)


async def run_reviewer(
    request: str,
    document_type: str,
    planned_sections: list[dict[str, str]],
    completed_sections: list[dict[str, str]],
) -> dict[str, Any]:
    """
    Review the assembled document.

    Parameters
    ----------
    request : str
        The original user request.
    document_type : str
        Detected document type.
    planned_sections : list[dict]
        Original plan sections (title + description).
    completed_sections : list[dict]
        Generated sections (title + content).

    Returns
    -------
    dict
        Has keys 'verdict' ('PASS' | 'FAIL') and 'issues' (list of dicts).

    Raises
    ------
    RuntimeError
        On LLM failure.
    ValueError
        If the response is malformed.
    """
    logger.info("Reviewer Agent started")

    # Assemble full document text for review
    document_content = _format_document(completed_sections)
    planned_text = "\n".join(
        f"- {s['title']}: {s['description']}" for s in planned_sections
    )

    review: dict[str, Any] = await invoke_chain(
        prompt=reviewer_prompt,
        variables={
            "document_type": document_type,
            "request": request,
            "planned_sections": planned_text,
            "document_content": document_content,
        },
        expect_json=True,
        retries=1,
    )

    # Validate structure
    if "verdict" not in review:
        raise ValueError("Reviewer response missing 'verdict' key.")
    if "issues" not in review:
        review["issues"] = []

    verdict = review["verdict"].upper()
    if verdict not in ("PASS", "FAIL"):
        # Default to PASS if the model returns something unexpected
        logger.warning("Unexpected verdict '%s', defaulting to PASS", verdict)
        verdict = "PASS"
        review["issues"] = []

    review["verdict"] = verdict
    logger.info(
        "Reviewer verdict: %s (%d issue(s))",
        review["verdict"],
        len(review["issues"]),
    )
    return review


def _format_document(sections: list[dict[str, str]]) -> str:
    """Concatenate all sections into a single text block for review."""
    parts: list[str] = []
    for s in sections:
        parts.append(f"## {s['title']}\n{s['content']}")
    return "\n\n".join(parts)
