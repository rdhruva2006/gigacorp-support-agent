"""
Memory module for the GigaCorp Customer Support RAG Agent.

Provides a SqliteSaver checkpointer for persisting conversation state
across turns and sessions using LangGraph's checkpoint mechanism.
"""

import os
import sqlite3
from langgraph.checkpoint.sqlite import SqliteSaver

# Resolve the database path relative to the backend directory
_DB_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_DB_PATH = os.path.join(_DB_DIR, "checkpoints.db")


def get_checkpointer() -> SqliteSaver:
    """
    Create and return a SqliteSaver checkpointer instance.

    The checkpointer persists conversation state to a SQLite database
    at 'backend/checkpoints.db'.

    Returns:
        SqliteSaver: A configured SQLite-backed checkpointer.
    """
    # Create a persistent SQLite connection
    # check_same_thread=False allows multi-threaded/async access in FastAPI
    conn = sqlite3.connect(_DB_PATH, check_same_thread=False)
    
    # Instantiate the SqliteSaver directly
    checkpointer = SqliteSaver(conn)
    
    # Ensure schemas are initialized
    checkpointer.setup()
    
    return checkpointer
