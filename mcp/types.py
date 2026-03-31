"""Minimal MCP type shims used by tests.

This keeps the prototype testable in environments where the official `mcp`
package is not installed.
"""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class TextContent:
    type: str
    text: str


@dataclass
class ImageContent:
    type: str
    data: str = ""
    mimeType: str = ""


@dataclass
class EmbeddedResource:
    type: str = "resource"
    resource: dict[str, Any] = field(default_factory=dict)


@dataclass
class PromptArgument:
    name: str
    description: str
    required: bool = False


@dataclass
class Prompt:
    name: str
    description: str
    arguments: list[PromptArgument] = field(default_factory=list)


@dataclass
class PromptMessage:
    role: str
    content: TextContent


@dataclass
class GetPromptResult:
    description: str
    messages: list[PromptMessage]


@dataclass
class Resource:
    uri: str
    name: str
    description: str
    mimeType: str


@dataclass
class Tool:
    name: str
    description: str
    inputSchema: dict[str, Any]
