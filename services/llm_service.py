"""
LLM Service – single reusable ChatGroq instance.

This module instantiates the Groq LLM exactly once and exposes a helper
function for invoking a LangChain prompt chain with automatic retry logic.
"""

import json
import logging
import re
from typing import Any

from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq

from config import GROQ_API_KEY, MODEL_NAME, LLM_TEMPERATURE

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Singleton LLM instance
# ---------------------------------------------------------------------------
_llm_instance: ChatGroq | None = None


def get_llm() -> ChatGroq:
    """Return the shared ChatGroq instance, creating it on first call."""
    global _llm_instance
    if _llm_instance is None:
        logger.info("Initialising ChatGroq (model=%s)", MODEL_NAME)
        _llm_instance = ChatGroq(
            api_key=GROQ_API_KEY,
            model_name=MODEL_NAME,
            temperature=LLM_TEMPERATURE,
        )
    return _llm_instance


# ---------------------------------------------------------------------------
# Generic invocation helper
# ---------------------------------------------------------------------------

def _extract_json(text: str) -> dict[str, Any]:
    """
    Extract a JSON object from LLM output that may contain markdown
    fences or surrounding prose.
    """
    # Try to find JSON inside ```json ... ``` blocks first
    fence_match = re.search(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", text)
    if fence_match:
        return json.loads(fence_match.group(1))

    # Fall back to finding the first { ... } block
    brace_match = re.search(r"\{[\s\S]*\}", text)
    if brace_match:
        return json.loads(brace_match.group(0))

    raise ValueError("LLM response does not contain valid JSON.")


async def invoke_chain(
    prompt: ChatPromptTemplate,
    variables: dict[str, Any],
    *,
    expect_json: bool = False,
    retries: int = 1,
) -> str | dict[str, Any]:
    """
    Invoke a LangChain prompt → LLM chain.

    Parameters
    ----------
    prompt : ChatPromptTemplate
        The prompt template to use.
    variables : dict
        Template variables to fill.
    expect_json : bool
        If True, parse the response as JSON and return a dict.
    retries : int
        Number of retry attempts on failure (default 1).

    Returns
    -------
    str | dict
        Raw text or parsed JSON dict.
    """
    llm = get_llm()
    chain = prompt | llm
    last_error: Exception | None = None

    for attempt in range(1, retries + 2):  # retries + initial attempt
        try:
            logger.info("LLM call attempt %d", attempt)
            result = await chain.ainvoke(variables)
            text: str = result.content

            if expect_json:
                return _extract_json(text)
            return text

        except json.JSONDecodeError as exc:
            last_error = exc
            logger.warning("JSON parse error on attempt %d: %s", attempt, exc)
        except Exception as exc:
            last_error = exc
            logger.warning("LLM call failed on attempt %d: %s", attempt, exc)

    raise RuntimeError(
        f"LLM invocation failed after {retries + 1} attempts: {last_error}"
    )
