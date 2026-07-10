"""
FAISS retriever module for the GigaCorp Customer Support RAG Agent.

Loads a persisted FAISS vector store and provides retrieval functions
for finding relevant FAQ chunks given a user query.
"""

import os
from typing import List

from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.documents import Document

# Resolve paths relative to the backend directory
_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_VECTORSTORE_DIR = os.path.join(_BACKEND_DIR, "vectorstore")
_EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

# Module-level cache so we only load once
_retriever_cache: dict = {}


def _get_embeddings() -> HuggingFaceEmbeddings:
    """
    Get the HuggingFace embedding model instance.

    Returns:
        HuggingFaceEmbeddings: Configured embedding model using all-MiniLM-L6-v2.
    """
    return HuggingFaceEmbeddings(
        model_name=_EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )


def get_retriever(k: int = 4) -> FAISS:
    """
    Load the persisted FAISS index and return it as a retriever.

    Uses a module-level cache to avoid reloading on every call.
    The retriever returns the top-k most relevant document chunks.

    Args:
        k: Number of top results to retrieve. Defaults to 4.

    Returns:
        A FAISS retriever configured for similarity search with top-k results.

    Raises:
        FileNotFoundError: If the FAISS index directory does not exist.
    """
    cache_key = f"retriever_k{k}"
    if cache_key not in _retriever_cache:
        if not os.path.exists(_VECTORSTORE_DIR):
            raise FileNotFoundError(
                f"FAISS index not found at '{_VECTORSTORE_DIR}'. "
                "Run 'python ingest.py' first to build the vector store."
            )
        embeddings = _get_embeddings()
        vectorstore = FAISS.load_local(
            _VECTORSTORE_DIR,
            embeddings,
            allow_dangerous_deserialization=True,
        )
        _retriever_cache[cache_key] = vectorstore.as_retriever(
            search_type="similarity",
            search_kwargs={"k": k},
        )
    return _retriever_cache[cache_key]


def retrieve_docs(query: str, k: int = 4) -> List[Document]:
    """
    Retrieve the most relevant document chunks for a given query.

    Args:
        query: The user's search query (or rewritten standalone query).
        k: Number of top results to retrieve. Defaults to 4.

    Returns:
        List of Document objects, each containing page_content and metadata
        with keys: source, section, line_start, line_end.
    """
    retriever = get_retriever(k=k)
    docs = retriever.invoke(query)
    return docs
