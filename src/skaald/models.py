"""Dataclass models for Skaald."""

import hashlib
from datetime import UTC, datetime
from enum import Enum
from typing import Any, TypeVar

from obsidian_cli_wrapper import ObsidianClient
from pydantic import BaseModel, ConfigDict, Field
from qdrant_client import QdrantClient

from skaald.configs import CampaignConfigs


class ToolStatus(str, Enum):  # noqa: UP042
    """Status codes enum for tool return results."""

    SUCCESS = "success"
    ERROR = "error"
    PARTIAL = "partial"
    NOT_FOUND = "not_found"


class ErrorCode(str, Enum):  # noqa: UP042
    """Error codes enum for tool return results."""

    # Generic
    INTERNAL_ERROR = "internal_error"
    NOT_FOUND = "not_found"
    PERMISSION_DENIED = "permission_denied"
    TIMEOUT = "timeout"

    # Obsidian-specific
    VAULT_NOT_FOUND = "vault_not_found"
    CLI_NOT_INSTALLED = "cli_not_installed"
    FILE_NOT_FOUND = "file_not_found"

    # RAG-specific
    SEARCH_FAILED = "search_failed"
    EMBEDDING_FAILED = "embedding_failed"
    VECTORDB_UNAVAILABLE = "vectordb_unavailable"


# Models with Generics

T = TypeVar("T")


class ToolError(BaseModel):
    """Error context for tool results."""

    message: str
    error_code: ErrorCode | str
    details: dict[str, Any] | None = None


class ToolResponse[T](BaseModel):
    """Response context for tool results."""

    status: ToolStatus
    message: str
    payload: T | None = None
    error: ToolError | None = None

    # Tracing
    tool_name: str | None = None
    execution_time_ms: float | None = None
    attempt_count: int = 1


class AgentConfig(BaseModel):
    """Base DI container for all agents.

    Contains shared dependencies injected into agent context.
    """

    vectordb_client: QdrantClient
    obsidian_client: ObsidianClient
    campaign_config: CampaignConfigs

    model_config = ConfigDict(arbitrary_types_allowed=True)


class Payload(BaseModel):
    """Base payload model for vector database results."""

    content_type: str
    chunk_text: str

    def hash_chunk(self) -> str:
        """Return the md5 hash value of the payloads chunk text."""
        return hashlib.md5(self.chunk_text.encode("UTF-8")).hexdigest()  # noqa: S324


class VectorPayload(Payload):
    """Payload model for SRD/reference vector points."""

    source_title: str
    chapter: str
    section: str
    subsection: str
    tier: int

    def __str__(self) -> str:
        """Return custom string representation of this class."""
        title = f"{self.chapter} - {self.section}"
        if self.subsection != "":
            title += f" - {self.subsection}"

        return title


class CampaignNotePayload(Payload):
    """Payload model for campaign vault notes."""

    source_path: str = Field(
        description="Relative path to note in vault (e.g., '1. The Party/The A-Men')",
    )
    source_title: str = Field(
        description="Display name of the note (e.g., 'The A-Men')",
    )
    folder: str = Field(
        description="Folder category (e.g., 'party', 'mechanics', 'world', 'sessions')",
    )
    campaign_id: str = Field(description="Campaign ID for collection scoping")
    chunk_index: int = Field(default=0, description="Chunk sequence number within note")
    last_modified: str = Field(
        default_factory=lambda: datetime.now(tz=UTC).isoformat(),
        description="ISO timestamp when note was last modified",
    )

    def __str__(self) -> str:
        """Return custom string representation."""
        return f"{self.source_title} ({self.folder})"
