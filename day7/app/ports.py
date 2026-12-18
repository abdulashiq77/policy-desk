"""Ports (interfaces) that isolate business rules from external model vendors."""

from typing import Protocol

from app.domain import Completion


class ChatModel(Protocol):
    """Port for any chat completion provider (Gemini, OpenAI-compatible, or offline)."""

    name: str

    def complete(self, system: str, user: str) -> Completion: ...


class Embedder(Protocol):
    """Port for any text embedding provider used for vector similarity search."""

    name: str
    min_similarity: float

    def embed(self, texts: list[str], kind: str) -> list[list[float]]: ...
