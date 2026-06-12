"""
windchill_mcp — Windchill MCP Knowledge Server.

Provides MCP tools for Windchill API lookup, code validation, and
knowledge base management.
"""

from .server import main, mcp
from .knowledge_base import KnowledgeBase
from .code_validator import (
    validate_java_code,
    annotate_java_code,
    validate_java_code_with_annotations,
)

__all__ = [
    "main", "mcp", "KnowledgeBase",
    "validate_java_code", "annotate_java_code",
    "validate_java_code_with_annotations",
]
