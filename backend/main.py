"""
FastAPI application for the GigaCorp Customer Support RAG Agent.

Provides REST endpoints for chat interactions, session management,
and health checks. Loads environment variables from .env file.
"""

import logging
import os
import sys
import uuid

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Load .env before any other imports that might need env vars
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("gigacorp-api")

# Check for GROQ_API_KEY early
_api_key = os.environ.get("GROQ_API_KEY", "")
if not _api_key or _api_key == "your_groq_api_key_here":
    logger.warning(
        "GROQ_API_KEY is not set or is still the placeholder value. "
        "Set it in your .env file or environment. "
        "The /chat endpoint will fail without a valid key."
    )

# Import the agent after loading env vars
from agent.graph import run_agent  # noqa: E402


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------

class ChatRequest(BaseModel):
    """Request body for the /chat endpoint."""
    thread_id: str
    message: str


class SourceInfo(BaseModel):
    """A single citation source in the response."""
    text: str
    section: str
    lines: str


class ChatResponse(BaseModel):
    """Response body for the /chat endpoint."""
    answer: str
    sources: list[SourceInfo]
    thread_id: str


class NewSessionResponse(BaseModel):
    """Response body for the /new-session endpoint."""
    thread_id: str


class HealthResponse(BaseModel):
    """Response body for the /health endpoint."""
    status: str
    groq_key_set: bool


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------

app = FastAPI(
    title="GigaCorp Customer Support Agent",
    description="RAG-based customer support agent powered by LangGraph and Claude.",
    version="1.0.0",
)

# CORS configuration - allow all origins by default (configurable via env)
_allowed_origins = os.environ.get("CORS_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    """
    Process a user message and return the agent's response.

    The agent uses RAG to retrieve relevant FAQ context, generates an
    answer with Claude, and returns structured citations. Conversation
    state is persisted per thread_id for multi-turn support.
    """
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    if not request.thread_id.strip():
        raise HTTPException(status_code=400, detail="thread_id cannot be empty.")

    try:
        logger.info(
            "Processing chat request | thread_id=%s | message=%s",
            request.thread_id,
            request.message[:100],
        )
        result = run_agent(
            thread_id=request.thread_id,
            user_message=request.message,
        )
        logger.info("Chat response generated | thread_id=%s", request.thread_id)

        return ChatResponse(
            answer=result["answer"],
            sources=[SourceInfo(**s) for s in result["sources"]],
            thread_id=result["thread_id"],
        )

    except Exception as e:
        error_type = type(e).__name__
        logger.error(
            "Error processing chat request: %s: %s",
            error_type,
            str(e),
            exc_info=True,
        )

        # Provide friendly error messages for common failures
        if "groq" in error_type.lower() or "api" in error_type.lower():
            raise HTTPException(
                status_code=502,
                detail=(
                     "Unable to reach the Groq service. Please check your API key "
                     "configuration and try again."
                ),
            )
        if "authentication" in str(e).lower() or "api_key" in str(e).lower():
            raise HTTPException(
                status_code=502,
                detail="Groq service authentication failed. Please verify your GROQ_API_KEY.",
            )
        if "FileNotFoundError" in error_type or "RuntimeError" in error_type:
            raise HTTPException(
                status_code=503,
                detail=(
                    "Knowledge base not initialized. "
                    "Please run 'python -m backend.ingest' first."
                ),
            )

        raise HTTPException(
            status_code=500,
            detail=f"An unexpected error occurred: {error_type}. Please try again.",
        )


@app.post("/new-session", response_model=NewSessionResponse)
async def new_session() -> NewSessionResponse:
    """
    Create a new conversation session.

    Returns a unique thread_id (UUID4) that should be used for
    subsequent /chat requests in the same conversation.
    """
    thread_id = str(uuid.uuid4())
    logger.info("New session created | thread_id=%s", thread_id)
    return NewSessionResponse(thread_id=thread_id)


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """
    Health check endpoint.

    Returns the service status and whether the Gemini API key
    is configured.
    """
    key = os.environ.get("GROQ_API_KEY", "")
    key_set = bool(key and key != "your_groq_api_key_here")
    return HealthResponse(status="ok", groq_key_set=key_set)


# ---------------------------------------------------------------------------
# Main entry point for running with uvicorn directly
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
