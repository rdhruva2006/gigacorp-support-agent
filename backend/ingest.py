"""
Ingestion script for the GigaCorp Customer Support RAG Agent.

Loads the FAQ text file, splits it into chunks with metadata (section name,
line numbers, source file), embeds with HuggingFace sentence-transformers,
and persists the FAISS index to disk.

Usage:
    python -m backend.ingest
    # or from the backend directory:
    python ingest.py
"""

import os
import re
import sys

from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter


# Resolve paths
_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
_FAQ_PATH = os.path.join(_SCRIPT_DIR, "data", "gigacorp_faq.txt")
_VECTORSTORE_DIR = os.path.join(_SCRIPT_DIR, "vectorstore")
_EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


def _detect_section(line: str) -> str | None:
    """
    Detect if a line is a section header (e.g., '=== SHIPPING POLICY ===').

    Returns the section name if found, otherwise None.
    """
    match = re.match(r"^\d+\.\s*===\s*(.+?)\s*===\s*$", line.strip())
    if match:
        section = match.group(1).strip()
        # Skip the top-level FAQ title and end marker
        if section in ("GIGACORP CUSTOMER SUPPORT FAQ", "END OF FAQ"):
            return section
        return section
    return None


def _parse_line_number(line: str) -> int | None:
    """Extract the line number prefix from a numbered line."""
    match = re.match(r"^(\d+)\.", line.strip())
    if match:
        return int(match.group(1))
    return None


def load_and_chunk_faq() -> list[Document]:
    """
    Load the FAQ file, split into chunks, and tag each with metadata.

    Each chunk gets metadata containing:
        - source: the FAQ filename
        - section: detected section name (e.g., 'SHIPPING POLICY')
        - line_start: first line number in the chunk
        - line_end: last line number in the chunk

    Returns:
        List of Document objects ready for embedding.
    """
    print(f"[ingest] Loading FAQ from: {_FAQ_PATH}")

    with open(_FAQ_PATH, "r", encoding="utf-8") as f:
        raw_lines = f.readlines()

    print(f"[ingest] Loaded {len(raw_lines)} lines from FAQ file.")

    # Build a mapping of line number -> section name
    current_section = "GENERAL"
    line_sections: dict[int, str] = {}

    for raw_line in raw_lines:
        line = raw_line.strip()
        if not line:
            continue

        line_num = _parse_line_number(line)
        detected = _detect_section(line)
        if detected and detected not in ("GIGACORP CUSTOMER SUPPORT FAQ", "END OF FAQ"):
            current_section = detected
        if line_num is not None:
            line_sections[line_num] = current_section

    # Join the full text for splitting
    full_text = "".join(raw_lines)

    # Split into chunks
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=400,
        chunk_overlap=50,
        separators=["\n\n", "\n", ". ", " ", ""],
        length_function=len,
    )
    raw_chunks = splitter.split_text(full_text)
    print(f"[ingest] Split into {len(raw_chunks)} raw chunks.")

    # Tag each chunk with metadata
    documents: list[Document] = []
    for chunk in raw_chunks:
        # Find all line numbers referenced in this chunk
        chunk_line_numbers = [int(m) for m in re.findall(r"^(\d+)\.", chunk, re.MULTILINE)]

        if chunk_line_numbers:
            line_start = min(chunk_line_numbers)
            line_end = max(chunk_line_numbers)
            # Determine section from the first line number in the chunk
            section = line_sections.get(line_start, "GENERAL")
        else:
            line_start = 0
            line_end = 0
            section = "GENERAL"

        doc = Document(
            page_content=chunk,
            metadata={
                "source": "gigacorp_faq.txt",
                "section": section,
                "line_start": line_start,
                "line_end": line_end,
            },
        )
        documents.append(doc)

    print(f"[ingest] Created {len(documents)} documents with metadata.")
    return documents


def build_vectorstore(documents: list[Document]) -> FAISS:
    """
    Embed documents and build a FAISS vector store.

    Args:
        documents: List of Document objects to embed.

    Returns:
        The constructed FAISS vector store.
    """
    print(f"[ingest] Loading embedding model: {_EMBEDDING_MODEL}")
    embeddings = HuggingFaceEmbeddings(
        model_name=_EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )

    print("[ingest] Building FAISS index from document embeddings...")
    vectorstore = FAISS.from_documents(documents, embeddings)
    print("[ingest] FAISS index built successfully.")
    return vectorstore


def persist_vectorstore(vectorstore: FAISS) -> None:
    """
    Save the FAISS vector store to disk.

    Args:
        vectorstore: The FAISS vector store to persist.
    """
    os.makedirs(_VECTORSTORE_DIR, exist_ok=True)
    vectorstore.save_local(_VECTORSTORE_DIR)
    print(f"[ingest] FAISS index persisted to: {_VECTORSTORE_DIR}")


def main() -> None:
    """Run the full ingestion pipeline."""
    print("=" * 60)
    print("GigaCorp FAQ Ingestion Pipeline")
    print("=" * 60)

    if not os.path.exists(_FAQ_PATH):
        print(f"[ERROR] FAQ file not found at: {_FAQ_PATH}")
        sys.exit(1)

    documents = load_and_chunk_faq()
    vectorstore = build_vectorstore(documents)
    persist_vectorstore(vectorstore)

    print("=" * 60)
    print("[ingest] Ingestion complete!")
    print(f"[ingest] Total documents indexed: {len(documents)}")
    print(f"[ingest] Vector store location: {_VECTORSTORE_DIR}")
    print("=" * 60)


if __name__ == "__main__":
    main()
