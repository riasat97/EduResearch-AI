"""Prototype 2.b — persistent ChromaDB for naïve RAG and source attribution."""
from __future__ import annotations

import hashlib
from functools import lru_cache
from dataclasses import dataclass
from pathlib import Path

from config import COLLECTION_NAME, DATABASE_PATH, EMBEDDING_MODEL, SOURCE_URL
from knowledge.source_loader import fetch_curriculum


@dataclass(frozen=True)
class Evidence:
    reference: str
    text: str
    source_url: str
    chunk_index: int
    distance: float | None


@lru_cache(maxsize=1)
def _embedding_function():
    """Load the embedding model once per Python process (Week 8 reuse pattern)."""
    from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
    return SentenceTransformerEmbeddingFunction(model_name=EMBEDDING_MODEL)


def open_collection(path: Path = DATABASE_PATH, name: str = COLLECTION_NAME):
    """Task 2.b.1 — open one shared persistent Chroma collection and MiniLM embedder."""
    import chromadb

    embedding = _embedding_function()
    client = chromadb.PersistentClient(path=str(path))
    collection = client.get_or_create_collection(name=name, embedding_function=embedding)
    return client, collection


def rebuild_index(*, path: Path = DATABASE_PATH) -> int:
    """Task 2.b.2 — download, chunk and index the official curriculum source."""
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    text = fetch_curriculum(snapshot=path.parent / "data" / "curriculum_snapshot.txt")
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150)
    chunks = splitter.split_text(text)
    if not chunks:
        raise RuntimeError("No curriculum chunks were created.")

    client, _ = open_collection(path=path)
    try:
        client.delete_collection(name=COLLECTION_NAME)
    except ValueError:
        pass
    _, store = open_collection(path=path)
    ids = [hashlib.sha256(f"{SOURCE_URL}|{i}|{chunk}".encode()).hexdigest() for i, chunk in enumerate(chunks)]
    store.upsert(
        ids=ids,
        documents=chunks,
        metadatas=[{"source_url": SOURCE_URL, "grade": "6", "subject": "Mathematics", "chunk_index": i} for i in range(len(chunks))],
    )
    print("[Prototype 2.b] Official source:", SOURCE_URL)
    print("[Prototype 2.b] Created curriculum chunks:", len(chunks))
    print("[Prototype 2.b] ChromaDB indexed document count:", store.count())
    return len(chunks)


def retrieve(question: str, *, k: int = 3) -> list[Evidence]:
    """Task 2.b.3 — semantic search for at most three referenced chunks."""
    _, store = open_collection()
    count = store.count()
    if not count:
        raise RuntimeError("Empty knowledge base. Run: python main.py --index")
    matches = store.query(
        query_texts=[question],
        n_results=min(k, count),
        include=["documents", "metadatas", "distances"],
    )
    docs = matches.get("documents", [[]])[0]
    metas = matches.get("metadatas", [[]])[0]
    dists = matches.get("distances", [[]])[0]
    return [
        Evidence(
            reference=f"S{index + 1}",
            text=doc or "",
            source_url=(meta or {}).get("source_url", SOURCE_URL),
            chunk_index=int((meta or {}).get("chunk_index", -1)),
            distance=float(dists[index]) if index < len(dists) and dists[index] is not None else None,
        )
        for index, (doc, meta) in enumerate(zip(docs, metas))
    ]
