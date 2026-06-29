"""RAG embedding helper functions."""

import os
from http import HTTPStatus

import httpx


def embed(text: str) -> list[float]:
    """Embed a block of content."""
    base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    res = httpx.post(
        f"{base_url}/api/embeddings",
        json={"model": "nomic-embed-text", "prompt": text},
        timeout=100,
    )
    if res.status_code != HTTPStatus.OK:
        res.raise_for_status()
    return res.json()["embedding"]  # list[float], len=768
