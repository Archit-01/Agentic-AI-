"""
Executor Agent – generates document sections one at a time.

Maintains a running context of previously written sections so each new
section stays consistent with earlier content.
"""

import logging
from typing import Any

from prompts.executor_prompt import executor_prompt
from services.llm_service import invoke_chain

logger = logging.getLogger(__name__)


async def run_executor(
    request: str,
    document_type: str,
    sections: list[dict[str, str]],
) -> list[dict[str, str]]:
    """
    Generate content for every planned section sequentially.

    Parameters
    ----------
    request : str
        The original user request.
    document_type : str
        Type of document being generated.
    sections : list[dict]
        Each dict has 'title' and 'description' from the planner.

    Returns
    -------
    list[dict]
        Each dict has 'title' and 'content' (the generated body text).
    """
    logger.info("Executor Agent started – %d sections to generate", len(sections))
    completed_sections: list[dict[str, str]] = []

    for idx, section in enumerate(sections, start=1):
        title = section["title"]
        description = section["description"]

        # Build context of previously written sections
        previous_text = _format_previous_sections(completed_sections)

        logger.info("Generating section %d/%d: %s", idx, len(sections), title)

        content: str = await invoke_chain(
            prompt=executor_prompt,
            variables={
                "document_type": document_type,
                "request": request,
                "previous_sections": previous_text,
                "section_title": title,
                "section_description": description,
            },
            expect_json=False,
            retries=1,
        )

        completed_sections.append({"title": title, "content": content.strip()})

    logger.info("Executor Agent completed all sections")
    return completed_sections


async def regenerate_sections(
    request: str,
    document_type: str,
    all_sections: list[dict[str, str]],
    sections_to_fix: list[dict[str, str]],
) -> list[dict[str, str]]:
    """
    Regenerate only the sections that failed review.

    Parameters
    ----------
    request : str
        The original user request.
    document_type : str
        Type of document being generated.
    all_sections : list[dict]
        The complete list of sections (title + content).
    sections_to_fix : list[dict]
        Each dict has 'section_title' and 'feedback' from the reviewer.

    Returns
    -------
    list[dict]
        Updated list with fixed sections replaced in-place.
    """
    titles_to_fix = {item["section_title"] for item in sections_to_fix}
    feedback_map = {item["section_title"]: item["feedback"] for item in sections_to_fix}

    logger.info("Regenerating %d section(s): %s", len(titles_to_fix), titles_to_fix)

    for idx, section in enumerate(all_sections):
        if section["title"] not in titles_to_fix:
            continue

        feedback = feedback_map[section["title"]]
        enriched_description = (
            f"Rewrite this section. Reviewer feedback: {feedback}"
        )
        previous_text = _format_previous_sections(
            [s for s in all_sections if s["title"] != section["title"]]
        )

        logger.info("Re-generating section: %s", section["title"])

        content: str = await invoke_chain(
            prompt=executor_prompt,
            variables={
                "document_type": document_type,
                "request": request,
                "previous_sections": previous_text,
                "section_title": section["title"],
                "section_description": enriched_description,
            },
            expect_json=False,
            retries=1,
        )

        all_sections[idx] = {"title": section["title"], "content": content.strip()}

    logger.info("Regeneration complete")
    return all_sections


def _format_previous_sections(sections: list[dict[str, str]]) -> str:
    """Format completed sections as context for the executor prompt."""
    if not sections:
        return "(none yet)"
    parts: list[str] = []
    for s in sections:
        parts.append(f"### {s['title']}\n{s['content']}")
    return "\n\n".join(parts)
