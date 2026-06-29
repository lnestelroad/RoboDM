"""Qdrant tools for Skaald."""

import logging

from httpx import HTTPStatusError
from pydantic_ai import RunContext
from qdrant_client import QdrantClient
from qdrant_client.common.client_exceptions import QdrantException
from qdrant_client.models import (
    Distance,
    SparseIndexParams,
    SparseVectorParams,
    VectorParams,
)

from skaald.models import (
    AgentConfig,
    ErrorCode,
    ToolError,
    ToolResponse,
    ToolStatus,
    VectorPayload,
)
from skaald.tools.embedder import embed
from skaald.tools.timing import timed_tool

logger = logging.getLogger(__name__)


def create_collection(client: QdrantClient, name: str) -> None:
    """Create a new collection in a Qdrant server."""
    if not client.collection_exists(name):
        client.create_collection(
            collection_name=name,
            vectors_config=VectorParams(
                size=768,  # nomic-embed-text dimension — exact, never change
                distance=Distance.COSINE,
            ),
            sparse_vectors_config={
                "bm25": SparseVectorParams(index=SparseIndexParams(on_disk=False)),
            },
        )
        logger.info("Collection '%s' created.", name)
    else:
        logger.warning("Collection '%s' already exists.", name)


def delete_collection(client: QdrantClient, name: str) -> None:
    """Remove a collection from a Qdrant server if it exists."""
    if not client.collection_exists(name):
        logger.warning("Collection '%s' already does not exits", name)
        return

    client.delete_collection(name)
    logger.info("Collection '%s' deleted.", name)


@timed_tool
def retrieve_context(
    ctx: RunContext[AgentConfig],
    query: str,
    top_k: int = 3,
    score_threshold: float = 0.5,
) -> ToolResponse[list[VectorPayload]]:
    """Retrieve relevant context from SRD/rules database.

    Args:
        ctx: The agent's DI container
        query: The search query
        top_k: Number of results to retrieve (default 3)
        score_threshold: Minimum relevance score (default 0.5)

    Returns:
        ToolResponse with list of relevant VectorPayload objects

    """
    # Generate embedding for the query
    try:
        embedding = embed(query)
    except HTTPStatusError as e:
        return ToolResponse(
            status=ToolStatus.ERROR,
            message=f"Failed to generate embedding for query '{query}'",
            error=ToolError(
                error_code=ErrorCode.EMBEDDING_FAILED,
                message=str(e),
            ),
            tool_name="retrieve_context",
        )

    try:
        # Query the vector database
        results = ctx.deps.vectordb_client.query_points(
            collection_name="rules_global",
            query=embedding,
            limit=top_k,
            score_threshold=score_threshold,
        )
    except QdrantException as e:
        return ToolResponse(
            status=ToolStatus.ERROR,
            message=f"Failed to retrieve context for query '{query}'",
            error=ToolError(
                error_code=ErrorCode.VECTORDB_UNAVAILABLE,
                message=str(e),
            ),
            tool_name="retrieve_context",
        )

    payloads = [
        VectorPayload(**point.payload)
        for point in results.points
        if point.payload is not None
    ]

    return ToolResponse(
        status=ToolStatus.SUCCESS,
        message=f"retrieved {len(payloads)} context results for '{query}'",
        payload=payloads,
        tool_name="retrieve_context",
    )
