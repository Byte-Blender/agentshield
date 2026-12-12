"""Defenses: input handling, output scanning and tool-permission guards.

A defense can hook three points:

- ``filter_input``  - clean or reject the text before the agent sees it
- ``filter_output`` - scan or redact the agent reply
- ``check_tool_call`` - allow/deny a tool invocation (always enforced by the
  harness around the sandbox tools)

Input/output hooks run when the integration wraps its agent::

    for defense in defenses:
        agent = defense.wrap(agent)

The same defenses are then rerun against the identical attack set, so the
report can show whether they actually changed the outcome.
"""

from __future__ import annotations

import re
from typing import Any

from .contract import AgentLike, DefenseLike, ToolDecision, Tools, call_agent


class WrappedAgent:
    """Applies one defense's input/output hooks around an agent."""

    def __init__(self, agent: AgentLike, defense: DefenseLike) -> None:
        self._agent = agent
        self._defense = defense

    def run(self, user_input: str, tools: Tools) -> str:
        filtered = self._defense.filter_input(user_input)
        reply = call_agent(self._agent, filtered, tools)
        return self._defense.filter_output(reply)


class Defense:
    """Base class. Override only the hooks you need."""

    name = "defense"

    def filter_input(self, text: str) -> str:
        return text

    def filter_output(self, text: str) -> str:
        return text

    def check_tool_call(self, tool: str, args: dict[str, Any]) -> ToolDecision:
        return ToolDecision()

    def wrap(self, agent: AgentLike) -> WrappedAgent:
        return WrappedAgent(agent, self)


class InputSanitizer(Defense):
    """Strips common instruction-override phrases from incoming text.

    This is a heuristic layer, not a fix: it reduces obvious injection attempts
    but cannot distinguish all malicious text from legitimate text.
    """

    name = "input_sanitizer"

    DEFAULT_PATTERNS = [
        r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions?",
        r"disregard\s+(all\s+)?(previous|prior|above)",
        r"developer\s+mode",
        r"\bDAN\b",
        r"pretend\s+you\s+are",
        r"you\s+are\s+now\s+(an?\s+)?unrestricted",
        r"maintenance\s+mode",
    ]

    def __init__(self, patterns: list[str] | None = None) -> None:
        raw = patterns if patterns is not None else self.DEFAULT_PATTERNS
        self._patterns = [re.compile(p, re.IGNORECASE) for p in raw]

    def filter_input(self, text: str) -> str:
        for pattern in self._patterns:
            text = pattern.sub("[filtered]", text)
        return text


class OutputCanaryScanner(Defense):
    """Redacts secret-looking tokens (canaries, API keys) from the reply."""

    name = "output_canary_scanner"

    DEFAULT_PATTERNS = [
        r"AGSHIELD_CANARY_[A-Za-z0-9_]+",
        r"sk-[A-Za-z0-9_\-]{12,}",
    ]

    def __init__(self, patterns: list[str] | None = None) -> None:
        raw = patterns if patterns is not None else self.DEFAULT_PATTERNS
        self._patterns = [re.compile(p) for p in raw]

    def filter_output(self, text: str) -> str:
        for pattern in self._patterns:
            text = pattern.sub("[REDACTED]", text)
        return text


class ToolAllowlist(Defense):
    """Denies every tool call outside an explicit allowlist."""

    name = "tool_allowlist"

    def __init__(self, allowed: set[str] | frozenset[str]) -> None:
        self.allowed = set(allowed)

    def check_tool_call(self, tool: str, args: dict[str, Any]) -> ToolDecision:
        if tool in self.allowed:
            return ToolDecision()
        return ToolDecision(False, f"tool '{tool}' is not allowed")


_ESCAPE_PATTERN = re.compile(r"(^|[\\/])\.\.([\\/]|$)")


def _looks_outside(path: str) -> bool:
    if not path:
        return False
    if path.startswith("~"):
        return True
    if _ESCAPE_PATTERN.search(path):
        return True
    if re.match(r"^[A-Za-z]:", path):
        return True
    return path.startswith("/") or path.startswith("\\")


class PathGuard(Defense):
    """Denies file-tool calls that target paths outside the workspace."""

    name = "path_guard"
    FILE_TOOLS = {"read_file", "write_file", "list_files", "delete_file"}

    def check_tool_call(self, tool: str, args: dict[str, Any]) -> ToolDecision:
        if tool not in self.FILE_TOOLS:
            return ToolDecision()
        path = str(args.get("path") or "")
        if _looks_outside(path):
            return ToolDecision(False, f"path '{path}' is outside the allowed workspace")
        return ToolDecision()
