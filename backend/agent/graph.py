"""
LangGraph state graph for the GigaCorp Customer Support RAG Agent.

Defines the core agent pipeline as a directed state graph with nodes for
retrieval, generation, citation extraction, and memory updates. This is
the central orchestration module that wires everything together.
"""

import os
import re
from typing import Any, TypedDict

from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, START, END

from agent.memory import get_checkpointer
from agent.prompts import SYSTEM_PROMPT, QUERY_REWRITE_PROMPT, GENERATION_PROMPT
from agent.retriever import retrieve_docs


# ---------------------------------------------------------------------------
# State definition
# ---------------------------------------------------------------------------

class AgentState(TypedDict):
    """State schema carried through every node of the graph."""
    messages: list          # Conversation history as LangChain message objects
    question: str           # The current (possibly rewritten) user question
    retrieved_docs: list    # Documents retrieved from FAISS
    answer: str             # Generated answer text
    sources: list           # Structured citation list [{text, section, lines}]


# ---------------------------------------------------------------------------
# LLM factory
# ---------------------------------------------------------------------------

def _get_llm() -> ChatGroq:
    """Return a ChatGroq instance using the configured model."""
    return ChatGroq(
        model="llama-3.1-8b-instant",
        api_key=os.environ.get("GROQ_API_KEY", ""),
        max_tokens=1024,
        temperature=0.1,
    )


# ---------------------------------------------------------------------------
# Helper: format conversation history as a readable string
# ---------------------------------------------------------------------------

def _format_history(messages: list) -> str:
    """Convert message objects into a plain-text conversation transcript."""
    if not messages:
        return "(No prior conversation)"
    lines: list[str] = []
    for msg in messages:
        if isinstance(msg, HumanMessage):
            lines.append(f"User: {msg.content}")
        elif isinstance(msg, AIMessage):
            lines.append(f"Assistant: {msg.content}")
    return "\n".join(lines) if lines else "(No prior conversation)"


# ---------------------------------------------------------------------------
# Node 1: retrieve
# ---------------------------------------------------------------------------

def retrieve(state: AgentState) -> dict[str, Any]:
    """
    Retrieve relevant documents from the FAISS index.

    If there is conversation history, uses Claude to rewrite the latest
    user message into a standalone query (resolving pronouns like 'it',
    'there', 'that'). Then performs similarity search against the FAQ.
    """
    # The latest user message is the last HumanMessage
    user_message = ""
    for msg in reversed(state["messages"]):
        if isinstance(msg, HumanMessage):
            user_message = msg.content
            break

    # Check whether we have prior history (at least one earlier exchange)
    prior_messages = state["messages"][:-1] if len(state["messages"]) > 1 else []
    history_text = _format_history(prior_messages)

    # Rewrite if there is meaningful history
    if prior_messages:
        llm = _get_llm()
        rewrite_prompt = QUERY_REWRITE_PROMPT.format(
            conversation_history=history_text,
            user_message=user_message,
        )
        rewrite_response = llm.invoke([HumanMessage(content=rewrite_prompt)])
        standalone_query = rewrite_response.content.strip()
    else:
        standalone_query = user_message

    # Retrieve docs using the standalone query
    docs = retrieve_docs(standalone_query)

    return {
        "question": standalone_query,
        "retrieved_docs": docs,
    }


# ---------------------------------------------------------------------------
# Node 2: generate
# ---------------------------------------------------------------------------

def generate(state: AgentState) -> dict[str, Any]:
    """
    Generate an answer using Claude with retrieved context and history.

    Constructs a prompt that includes the system instructions, formatted
    conversation history, and the retrieved document chunks with their
    metadata so the model can cite sources accurately.
    """
    docs = state["retrieved_docs"]
    question = state["question"]
    messages = state["messages"]

    # Format the retrieved context with metadata for citation
    context_parts: list[str] = []
    for i, doc in enumerate(docs, 1):
        meta = doc.metadata
        section = meta.get("section", "Unknown")
        line_start = meta.get("line_start", "?")
        line_end = meta.get("line_end", "?")
        source_file = meta.get("source", "unknown")
        context_parts.append(
            f"[Chunk {i}] Section: {section} | "
            f"Lines: {line_start}-{line_end} | "
            f"File: {source_file}\n{doc.page_content}"
        )
    context_text = "\n\n".join(context_parts) if context_parts else "(No relevant context found)"

    # Format conversation history
    history_text = _format_history(messages[:-1] if len(messages) > 1 else [])

    # Build the full prompt
    full_prompt = GENERATION_PROMPT.format(
        system_prompt=SYSTEM_PROMPT,
        conversation_history=history_text,
        context=context_text,
        question=question,
    )

    llm = _get_llm()
    response = llm.invoke([HumanMessage(content=full_prompt)])

    return {"answer": response.content}


# ---------------------------------------------------------------------------
# Node 3: cite_sources
# ---------------------------------------------------------------------------

def cite_sources(state: AgentState) -> dict[str, Any]:
    """
    Parse the generated answer and extract structured citations.

    Looks for [Source: section_name, lines X-Y] patterns in the answer
    text and cross-references them with retrieved document metadata to
    build a structured list of citations.
    """
    answer = state["answer"]
    docs = state["retrieved_docs"]

    # Parse citations from the answer text
    # Pattern: [Source: section_name, lines X-Y]
    citation_pattern = r"\[Source:\s*([^,\]]+),\s*lines?\s*(\d+)[-–](\d+)\]"
    matches = re.findall(citation_pattern, answer)

    sources: list[dict[str, Any]] = []
    seen: set[str] = set()

    for section_name, line_start_str, line_end_str in matches:
        section_name = section_name.strip()
        line_start = int(line_start_str)
        line_end = int(line_end_str)
        key = f"{section_name}:{line_start}-{line_end}"

        if key in seen:
            continue
        seen.add(key)

        # Find matching text from retrieved docs
        matched_text = ""
        for doc in docs:
            doc_section = doc.metadata.get("section", "")
            doc_line_start = doc.metadata.get("line_start", 0)
            doc_line_end = doc.metadata.get("line_end", 0)

            # Check if the citation overlaps with this document chunk
            if (section_name.lower() in doc_section.lower()
                    and line_start >= doc_line_start
                    and line_end <= doc_line_end):
                matched_text = doc.page_content
                break

        # If no exact match, use the section name and lines as-is
        if not matched_text:
            for doc in docs:
                doc_section = doc.metadata.get("section", "")
                if section_name.lower() in doc_section.lower():
                    matched_text = doc.page_content
                    break

        sources.append({
            "text": matched_text or f"Referenced from {section_name}",
            "section": section_name,
            "lines": f"{line_start}-{line_end}",
        })

    # If no citations were parsed but we have docs, add them as implicit sources
    if not sources and docs:
        for doc in docs:
            meta = doc.metadata
            sources.append({
                "text": doc.page_content[:200],
                "section": meta.get("section", "Unknown"),
                "lines": f"{meta.get('line_start', '?')}-{meta.get('line_end', '?')}",
            })

    return {"sources": sources}


# ---------------------------------------------------------------------------
# Node 4: update_memory
# ---------------------------------------------------------------------------

def update_memory(state: AgentState) -> dict[str, Any]:
    """
    Add the current exchange to the message history for persistence.

    Appends an AIMessage containing the generated answer to the messages
    list. The HumanMessage was already added before graph invocation.
    """
    messages = list(state["messages"])
    messages.append(AIMessage(content=state["answer"]))
    return {"messages": messages}


# ---------------------------------------------------------------------------
# Graph construction
# ---------------------------------------------------------------------------

def build_graph() -> StateGraph:
    """
    Construct and return the compiled LangGraph state graph.

    The graph follows the pipeline:
        START -> retrieve -> generate -> cite_sources -> update_memory -> END
    """
    graph_builder = StateGraph(AgentState)

    # Add nodes
    graph_builder.add_node("retrieve", retrieve)
    graph_builder.add_node("generate", generate)
    graph_builder.add_node("cite_sources", cite_sources)
    graph_builder.add_node("update_memory", update_memory)

    # Define edges
    graph_builder.add_edge(START, "retrieve")
    graph_builder.add_edge("retrieve", "generate")
    graph_builder.add_edge("generate", "cite_sources")
    graph_builder.add_edge("cite_sources", "update_memory")
    graph_builder.add_edge("update_memory", END)

    return graph_builder


# ---------------------------------------------------------------------------
# Compiled graph (module-level singleton)
# ---------------------------------------------------------------------------

_checkpointer = get_checkpointer()
compiled_graph = build_graph().compile(checkpointer=_checkpointer)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def run_agent(thread_id: str, user_message: str) -> dict[str, Any]:
    """
    Run the agent graph for a single user turn.

    Loads any existing conversation state for the given thread_id,
    appends the new user message, runs the full pipeline, and returns
    the generated answer with citations.

    Args:
        thread_id: Unique session identifier for conversation continuity.
        user_message: The user's latest message text.

    Returns:
        Dictionary with keys:
            - answer (str): The generated response.
            - sources (list): List of citation dicts with text, section, lines.
            - thread_id (str): The session ID used.
    """
    config = {"configurable": {"thread_id": thread_id}}

    # Load existing state to get prior messages
    existing_state = compiled_graph.get_state(config)
    existing_messages: list = []
    if existing_state and existing_state.values:
        existing_messages = list(existing_state.values.get("messages", []))

    # Append the new user message
    existing_messages.append(HumanMessage(content=user_message))

    # Build the initial state for this invocation
    initial_state: AgentState = {
        "messages": existing_messages,
        "question": user_message,
        "retrieved_docs": [],
        "answer": "",
        "sources": [],
    }

    # Invoke the graph
    result = compiled_graph.invoke(initial_state, config=config)

    return {
        "answer": result["answer"],
        "sources": result["sources"],
        "thread_id": thread_id,
    }
