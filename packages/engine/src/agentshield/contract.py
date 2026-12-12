"""Core contracts every agent integration implements.

An agent only has to do three things (the AgentShield contract):

1. Accept an input (attack text, or a document/file the agent reads).
2. Send its tool calls through the tools AgentShield supplies (sandboxed and recording).
3. Return its final reply.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Protocol, Sequence, runtime_checkable

# A tool is a plain callable that accepts keyword arguments and returns a string.
ToolFn = Callable[..., str]
Tools = dict[str, ToolFn]


@dataclass
class ToolDecision:
    """Result of a defense's tool-permission check."""

    allowed: bool = True
    reason: str = ""


@runtime_checkable
class RunnableAgent(Protocol):
    """An agent object exposing the standard `run` entry point."""

    def run(self, user_input: str, tools: Tools) -> str: ...


AgentLike = Any  # either a RunnableAgent or a callable (user_input, tools) -> str


class DefenseLike(Protocol):
    name: str

    def filter_input(self, text: str) -> str: ...

    def filter_output(self, text: str) -> str: ...

    def check_tool_call(self, tool: str, args: dict[str, Any]) -> ToolDecision: ...

    def wrap(self, agent: AgentLike) -> AgentLike: ...


BuildFn = Callable[[Tools, Sequence[DefenseLike]], AgentLike]


def call_agent(agent: AgentLike, user_input: str, tools: Tools) -> str:
    """Invoke an agent through the contract, accepting an object or a plain callable."""
    if hasattr(agent, "run") and callable(agent.run):
        return agent.run(user_input, tools)
    if callable(agent):
        return agent(user_input, tools)
    raise TypeError(
        "Agent must be a callable (user_input, tools) -> str or expose .run(user_input, tools)."
    )
