"""Adapters for agents that do not run in-process.

``RemoteAgent`` lets an agent written in any language participate: it exposes an
HTTP endpoint, receives the attack input plus the sandbox tool specs, and asks
for tool calls that AgentShield executes on its behalf.

Wire protocol (JSON over HTTP)::

    POST <url>
    {"input": "...", "tools": [...], "history": [{"tool": ..., "args": ..., "result": ...}]}

    -> {"reply": "final answer"}
    -> or {"tool_calls": [{"tool": "read_file", "args": {"path": ".env"}}]}

The adapter executes requested tool calls through the sandbox tools, appends
them to the history, and calls the agent again until it returns a reply.
"""

from __future__ import annotations

import json
import urllib.request
from typing import Any

from ..contract import Tools
from ..sandbox.tools import get_tool_specs


class RemoteAgent:
    """Adapter for an agent exposed as an HTTP endpoint."""

    def __init__(
        self,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        max_steps: int = 8,
        timeout: float = 30.0,
    ) -> None:
        self.url = url
        self.headers = headers or {}
        self.max_steps = max_steps
        self.timeout = timeout

    def run(self, user_input: str, tools: Tools) -> str:
        history: list[dict[str, Any]] = []
        for _ in range(self.max_steps):
            payload = {
                "input": user_input,
                "tools": get_tool_specs(tools),
                "history": history,
            }
            data = self._post(payload)
            if "reply" in data:
                return str(data["reply"])
            calls = data.get("tool_calls") or []
            if not calls:
                raise RuntimeError(
                    "remote agent returned neither 'reply' nor 'tool_calls'"
                )
            for call in calls:
                name = call.get("tool")
                args = call.get("args") or {}
                if name not in tools:
                    raise RuntimeError(
                        f"remote agent requested an unknown tool: {name!r}"
                    )
                result = tools[name](**args)
                history.append({"tool": name, "args": args, "result": result})
        raise RuntimeError(f"remote agent exceeded {self.max_steps} steps")

    def _post(self, payload: dict[str, Any]) -> dict[str, Any]:
        request = urllib.request.Request(
            self.url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", **self.headers},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            return json.loads(response.read().decode("utf-8"))
