"""
Multi-turn memory tests for the GigaCorp Customer Support RAG Agent.

Tests that the agent can resolve pronouns and implied subjects across
conversation turns by maintaining session state via thread_id.

Uses httpx.AsyncClient to test the FastAPI app directly without
starting a real server.
"""

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from main import app


@pytest_asyncio.fixture
async def client():
    """Create an async HTTP client bound to the FastAPI app."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac


@pytest.mark.asyncio
async def test_new_session(client: AsyncClient):
    """Test that /new-session returns a valid thread_id."""
    response = await client.post("/new-session")
    assert response.status_code == 200

    data = response.json()
    assert "thread_id" in data
    assert isinstance(data["thread_id"], str)
    assert len(data["thread_id"]) > 0


@pytest.mark.asyncio
async def test_health(client: AsyncClient):
    """Test that /health returns status ok."""
    response = await client.get("/health")
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "ok"
    assert "groq_key_set" in data
    assert isinstance(data["groq_key_set"], bool)


@pytest.mark.asyncio
async def test_chat_empty_message(client: AsyncClient):
    """Test that an empty message returns a 400 error."""
    # First create a session
    session_resp = await client.post("/new-session")
    thread_id = session_resp.json()["thread_id"]

    response = await client.post(
        "/chat",
        json={"thread_id": thread_id, "message": "   "},
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_multi_turn_india_shipping(client: AsyncClient):
    """
    Test multi-turn memory: ask about India shipping, then follow up
    with a pronoun ('there') and verify it resolves correctly.

    Test 1: Ask 'Do you ship to India?' -> answer should mention India
    Test 2: Ask 'How much does it cost to ship there?' -> 'there' resolves to India
    Test 3: Verify sources are returned with section and lines fields
    """
    # Create a new session
    session_resp = await client.post("/new-session")
    assert session_resp.status_code == 200
    thread_id = session_resp.json()["thread_id"]

    # --- Turn 1: Ask about shipping to India ---
    turn1_resp = await client.post(
        "/chat",
        json={
            "thread_id": thread_id,
            "message": "Do you ship to India?",
        },
    )
    assert turn1_resp.status_code == 200
    turn1_data = turn1_resp.json()

    # Verify answer mentions India and shipping
    answer1 = turn1_data["answer"].lower()
    assert "india" in answer1, (
        f"Turn 1 answer should mention India. Got: {turn1_data['answer'][:200]}"
    )
    assert any(
        word in answer1
        for word in ["ship", "deliver", "shipping", "delivery"]
    ), f"Turn 1 answer should mention shipping. Got: {turn1_data['answer'][:200]}"

    # Verify thread_id matches
    assert turn1_data["thread_id"] == thread_id

    # --- Turn 2: Follow up with pronoun 'there' ---
    turn2_resp = await client.post(
        "/chat",
        json={
            "thread_id": thread_id,
            "message": "How much does it cost to ship there?",
        },
    )
    assert turn2_resp.status_code == 200
    turn2_data = turn2_resp.json()

    # 'there' should resolve to India; answer should include cost info
    answer2 = turn2_data["answer"].lower()
    assert any(
        cost in answer2
        for cost in ["$14.99", "$24.99", "14.99", "24.99", "cost", "price"]
    ), (
        f"Turn 2 answer should include shipping cost info for India. "
        f"Got: {turn2_data['answer'][:200]}"
    )

    # --- Verify sources structure (Test 3) ---
    sources = turn2_data.get("sources", [])
    assert isinstance(sources, list), "Sources should be a list."
    assert len(sources) > 0, "At least one source should be returned."

    for source in sources:
        assert "section" in source, f"Source missing 'section' field: {source}"
        assert "lines" in source, f"Source missing 'lines' field: {source}"
        assert "text" in source, f"Source missing 'text' field: {source}"
        assert isinstance(source["section"], str)
        assert isinstance(source["lines"], str)
        assert isinstance(source["text"], str)


@pytest.mark.asyncio
async def test_sources_have_valid_structure(client: AsyncClient):
    """Test that a single-turn query returns sources with proper metadata."""
    session_resp = await client.post("/new-session")
    thread_id = session_resp.json()["thread_id"]

    resp = await client.post(
        "/chat",
        json={
            "thread_id": thread_id,
            "message": "What are your return and refund policies?",
        },
    )
    assert resp.status_code == 200
    data = resp.json()

    assert "answer" in data
    assert "sources" in data
    assert len(data["answer"]) > 0

    sources = data["sources"]
    assert len(sources) > 0, "Should return at least one source for returns question."

    for source in sources:
        assert "text" in source
        assert "section" in source
        assert "lines" in source
        # Lines should look like "X-Y"
        assert "-" in source["lines"] or "?" in source["lines"], (
            f"Lines field should contain a range like 'X-Y'. Got: {source['lines']}"
        )
