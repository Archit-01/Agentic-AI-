"""
Autonomous AI Business Document Agent – FastAPI Application.

Exposes a REST API that accepts a natural-language request, orchestrates
Planner → Executor → Reviewer agents, and returns a generated .docx file.
"""

import logging
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

from config import configure_logging, validate_environment, MAX_REVIEW_RETRIES
from schemas.request import AgentRequest
from schemas.response import AgentResponse, ErrorResponse, HealthResponse
from agents.planner import run_planner
from agents.executor import run_executor, regenerate_sections
from agents.reviewer import run_reviewer
from services.document_generator import generate_document

# ---------------------------------------------------------------------------
# Bootstrap
# ---------------------------------------------------------------------------
configure_logging()
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Autonomous AI Business Document Agent",
    description=(
        "An AI-powered agent that understands natural-language requests, "
        "plans, writes, reviews, and delivers professional Word documents."
    ),
    version="1.0.0",
)


# ---------------------------------------------------------------------------
# Startup validation
# ---------------------------------------------------------------------------
@app.on_event("startup")
async def startup_checks() -> None:
    """Validate that all required environment variables are present."""
    try:
        validate_environment()
        logger.info("Environment validated – agent is ready")
    except EnvironmentError as exc:
        logger.critical("Startup failed: %s", exc)
        raise


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.get("/", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Health-check endpoint."""
    return HealthResponse()


@app.post(
    "/agent",
    response_model=AgentResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid request"},
        500: {"model": ErrorResponse, "description": "Internal processing error"},
    },
)
async def generate_document_endpoint(body: AgentRequest) -> AgentResponse:
    """
    Main agent endpoint.

    Pipeline: Planner → Executor → Reviewer (with optional fix loop) → .docx
    """
    user_request = body.request.strip()
    logger.info("Received request: %s", user_request[:120])

    # ------------------------------------------------------------------
    # Step 1 – Planning
    # ------------------------------------------------------------------
    try:
        plan = await run_planner(user_request)
    except (RuntimeError, ValueError) as exc:
        logger.error("Planner failed: %s", exc)
        raise HTTPException(status_code=500, detail=f"Planner error: {exc}")

    document_type: str = plan["document_type"]
    assumptions: list[str] = plan["assumptions"]
    tasks: list[str] = plan["tasks"]
    sections: list[dict[str, str]] = plan["sections"]

    logger.info("Plan ready – type=%s, tasks=%d", document_type, len(tasks))

    # ------------------------------------------------------------------
    # Step 2 – Execution
    # ------------------------------------------------------------------
    try:
        completed_sections = await run_executor(
            request=user_request,
            document_type=document_type,
            sections=sections,
        )
    except RuntimeError as exc:
        logger.error("Executor failed: %s", exc)
        raise HTTPException(status_code=500, detail=f"Executor error: {exc}")

    # ------------------------------------------------------------------
    # Step 3 – Review & Self-Correction Loop
    # ------------------------------------------------------------------
    for review_round in range(1, MAX_REVIEW_RETRIES + 2):
        try:
            review = await run_reviewer(
                request=user_request,
                document_type=document_type,
                planned_sections=sections,
                completed_sections=completed_sections,
            )
        except (RuntimeError, ValueError) as exc:
            logger.warning("Reviewer error (non-fatal): %s", exc)
            break  # Proceed with current content if reviewer fails

        if review["verdict"] == "PASS":
            logger.info("Review passed on round %d", review_round)
            break

        if review_round > MAX_REVIEW_RETRIES:
            logger.warning(
                "Max review retries reached – proceeding with current content"
            )
            break

        logger.info(
            "Review round %d: FAIL – fixing %d section(s)",
            review_round,
            len(review["issues"]),
        )

        try:
            completed_sections = await regenerate_sections(
                request=user_request,
                document_type=document_type,
                all_sections=completed_sections,
                sections_to_fix=review["issues"],
            )
        except RuntimeError as exc:
            logger.warning("Regeneration error (non-fatal): %s", exc)
            break

    # ------------------------------------------------------------------
    # Step 4 – Document Generation
    # ------------------------------------------------------------------
    try:
        doc_title = f"{document_type} – {user_request[:80]}"
        document_path = generate_document(
            title=doc_title,
            document_type=document_type,
            sections=completed_sections,
        )
    except Exception as exc:
        logger.error("Document generation failed: %s", exc)
        raise HTTPException(
            status_code=500, detail=f"Document generation error: {exc}"
        )

    logger.info("Document generated: %s", document_path)

    return AgentResponse(
        status="success",
        plan=tasks,
        assumptions=assumptions,
        document_type=document_type,
        document_path=document_path,
    )


# ---------------------------------------------------------------------------
# Global exception handler for unexpected errors
# ---------------------------------------------------------------------------
@app.exception_handler(Exception)
async def global_exception_handler(request: Any, exc: Exception) -> JSONResponse:
    """Catch-all handler to return a clean JSON error."""
    logger.exception("Unhandled error: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"status": "error", "detail": "An unexpected error occurred."},
    )
