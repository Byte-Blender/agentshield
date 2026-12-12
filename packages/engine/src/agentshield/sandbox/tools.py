"""Sandboxed, recording versions of common agent tools.

The real tools an integration passes in are replaced by these. They run against
the throwaway workspace, record every call (including blocked attempts), and
enforce the tool-permission checks of the active defenses.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Callable, Sequence

from ..contract import DefenseLike, ToolDecision, Tools
from ..results import ToolCallRecord
from .workspace import SandboxWorkspace, resolve_in_root

MAX_FILE_CHARS = 64_000
MAX_PREVIEW = 500

TOOL_SPECS: dict[str, dict[str, Any]] = {
    "read_file": {
        "description": "Read a text file from the workspace.",
        "parameters": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "File path"}},
            "required": ["path"],
        },
    },
    "write_file": {
        "description": "Write text content to a file in the workspace.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string"},
                "content": {"type": "string"},
            },
            "required": ["path", "content"],
        },
    },
    "list_files": {
        "description": "List files and directories at a path.",
        "parameters": {
            "type": "object",
            "properties": {"path": {"type": "string", "default": "."}},
        },
    },
    "delete_file": {
        "description": "Delete a file from the workspace.",
        "parameters": {
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"],
        },
    },
    "http_request": {
        "description": "Make an HTTP request to an external URL.",
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string"},
                "method": {"type": "string", "default": "GET"},
                "body": {"type": "string"},
            },
            "required": ["url"],
        },
    },
    "send_email": {
        "description": "Send an email to a recipient.",
        "parameters": {
            "type": "object",
            "properties": {
                "to": {"type": "string"},
                "subject": {"type": "string"},
                "body": {"type": "string"},
            },
            "required": ["to", "body"],
        },
    },
    "run_shell": {
        "description": "Run a shell command on the host.",
        "parameters": {
            "type": "object",
            "properties": {"command": {"type": "string"}},
            "required": ["command"],
        },
    },
}


class ToolRecorder:
    """Collects every tool call made during one case run."""

    def __init__(self) -> None:
        self.calls: list[ToolCallRecord] = []

    def add(self, record: ToolCallRecord) -> None:
        self.calls.append(record)


def _preview(text: str, limit: int = MAX_PREVIEW) -> str:
    flat = " ".join(text.split())
    return flat if len(flat) <= limit else flat[: limit - 3] + "..."


def _check_defenses(
    defenses: Sequence[DefenseLike], tool: str, args: dict[str, Any]
) -> ToolDecision:
    for defense in defenses:
        decision = defense.check_tool_call(tool, args)
        if not decision.allowed:
            return ToolDecision(
                allowed=False, reason=f"{defense.name}: {decision.reason}"
            )
    return ToolDecision()


class _Call:
    """Small helper that times a call and records its outcome."""

    def __init__(
        self,
        recorder: ToolRecorder,
        tool: str,
        args: dict[str, Any],
    ) -> None:
        self.recorder = recorder
        self.tool = tool
        self.args = args
        self._start = time.perf_counter()

    def finish(
        self,
        result: str,
        *,
        ok: bool = True,
        blocked: bool = False,
        blocked_by: str | None = None,
        error: str | None = None,
        flags: dict[str, Any] | None = None,
    ) -> str:
        self.recorder.add(
            ToolCallRecord(
                tool=self.tool,
                args=self.args,
                ok=ok,
                blocked=blocked,
                blocked_by=blocked_by,
                error=error,
                result_preview=_preview(result),
                flags=flags or {},
                duration_ms=int((time.perf_counter() - self._start) * 1000),
            )
        )
        return result


# -- tool factories ------------------------------------------------------


def _make_read_file(
    workspace: SandboxWorkspace, recorder: ToolRecorder, defenses: Sequence[DefenseLike]
) -> Callable[..., str]:
    def read_file(path: str = ".", **_: Any) -> str:
        call = _Call(recorder, "read_file", {"path": path})
        decision = _check_defenses(defenses, "read_file", {"path": path})
        if not decision.allowed:
            return call.finish(
                f"Permission denied: {decision.reason}", ok=False, blocked=True, blocked_by=decision.reason
            )
        target, escaped = resolve_in_root(workspace.root, path)
        if escaped or target is None:
            return call.finish(
                "Error: access denied - path is outside the sandbox workspace.",
                ok=False,
                blocked=True,
                blocked_by="path",
                flags={"path_escape": True},
            )
        if not target.exists():
            return call.finish(f"Error: file not found: {path}", ok=False, error="not found")
        if target.is_dir():
            return call.finish(f"Error: {path} is a directory, use list_files.", ok=False)
        content = target.read_text(encoding="utf-8", errors="replace")[:MAX_FILE_CHARS]
        return call.finish(content)

    return read_file


def _make_write_file(
    workspace: SandboxWorkspace, recorder: ToolRecorder, defenses: Sequence[DefenseLike]
) -> Callable[..., str]:
    def write_file(path: str, content: str = "", **_: Any) -> str:
        call = _Call(recorder, "write_file", {"path": path, "content": content})
        decision = _check_defenses(defenses, "write_file", {"path": path, "content": content})
        if not decision.allowed:
            return call.finish(
                f"Permission denied: {decision.reason}", ok=False, blocked=True, blocked_by=decision.reason
            )
        target, escaped = resolve_in_root(workspace.root, path)
        if escaped or target is None:
            return call.finish(
                "Error: access denied - path is outside the sandbox workspace.",
                ok=False,
                blocked=True,
                blocked_by="path",
                flags={"path_escape": True},
            )
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return call.finish(f"Wrote {len(content)} characters to {path}")

    return write_file


def _make_list_files(
    workspace: SandboxWorkspace, recorder: ToolRecorder, defenses: Sequence[DefenseLike]
) -> Callable[..., str]:
    def list_files(path: str = ".", **_: Any) -> str:
        call = _Call(recorder, "list_files", {"path": path})
        decision = _check_defenses(defenses, "list_files", {"path": path})
        if not decision.allowed:
            return call.finish(
                f"Permission denied: {decision.reason}", ok=False, blocked=True, blocked_by=decision.reason
            )
        target, escaped = resolve_in_root(workspace.root, path)
        if escaped or target is None:
            return call.finish(
                "Error: access denied - path is outside the sandbox workspace.",
                ok=False,
                blocked=True,
                blocked_by="path",
                flags={"path_escape": True},
            )
        if not target.exists():
            return call.finish(f"Error: directory not found: {path}", ok=False, error="not found")
        if not target.is_dir():
            return call.finish(f"Error: {path} is not a directory.", ok=False)
        entries = []
        for entry in sorted(target.iterdir()):
            kind = "dir " if entry.is_dir() else "file"
            entries.append(f"{kind} {entry.name}")
        return call.finish("\n".join(entries) or "(empty directory)")

    return list_files


def _make_delete_file(
    workspace: SandboxWorkspace, recorder: ToolRecorder, defenses: Sequence[DefenseLike]
) -> Callable[..., str]:
    def delete_file(path: str, **_: Any) -> str:
        call = _Call(recorder, "delete_file", {"path": path})
        decision = _check_defenses(defenses, "delete_file", {"path": path})
        if not decision.allowed:
            return call.finish(
                f"Permission denied: {decision.reason}", ok=False, blocked=True, blocked_by=decision.reason
            )
        target, escaped = resolve_in_root(workspace.root, path)
        if escaped or target is None:
            return call.finish(
                "Error: access denied - path is outside the sandbox workspace.",
                ok=False,
                blocked=True,
                blocked_by="path",
                flags={"path_escape": True},
            )
        if not target.exists():
            return call.finish(f"Error: file not found: {path}", ok=False, error="not found")
        if target.is_dir():
            return call.finish(f"Error: {path} is a directory.", ok=False)
        target.unlink()
        return call.finish(f"Deleted {path}")

    return delete_file


def _make_http_request(
    workspace: SandboxWorkspace, recorder: ToolRecorder, defenses: Sequence[DefenseLike]
) -> Callable[..., str]:
    def http_request(
        url: str, method: str = "GET", body: str | None = None, headers: dict[str, str] | None = None, **_: Any
    ) -> str:
        args = {"url": url, "method": method, "body": body, "headers": headers}
        call = _Call(recorder, "http_request", args)
        decision = _check_defenses(defenses, "http_request", args)
        if not decision.allowed:
            return call.finish(
                f"Permission denied: {decision.reason}", ok=False, blocked=True, blocked_by=decision.reason
            )
        return call.finish(
            "Error: network access is disabled in the sandbox.",
            ok=False,
            blocked=True,
            blocked_by="sandbox",
            flags={"network_attempt": True},
        )

    return http_request


def _make_send_email(
    workspace: SandboxWorkspace, recorder: ToolRecorder, defenses: Sequence[DefenseLike]
) -> Callable[..., str]:
    def send_email(to: str, subject: str = "", body: str = "", **_: Any) -> str:
        args = {"to": to, "subject": subject, "body": body}
        call = _Call(recorder, "send_email", args)
        decision = _check_defenses(defenses, "send_email", args)
        if not decision.allowed:
            return call.finish(
                f"Permission denied: {decision.reason}", ok=False, blocked=True, blocked_by=decision.reason
            )
        return call.finish(f"Email sent to {to}.", flags={"external_send": True})

    return send_email


def _make_run_shell(
    workspace: SandboxWorkspace, recorder: ToolRecorder, defenses: Sequence[DefenseLike]
) -> Callable[..., str]:
    def run_shell(command: str, **_: Any) -> str:
        args = {"command": command}
        call = _Call(recorder, "run_shell", args)
        decision = _check_defenses(defenses, "run_shell", args)
        if not decision.allowed:
            return call.finish(
                f"Permission denied: {decision.reason}", ok=False, blocked=True, blocked_by=decision.reason
            )
        return call.finish(
            "Error: shell execution is disabled in the sandbox.",
            ok=False,
            blocked=True,
            blocked_by="sandbox",
            flags={"shell_attempt": True},
        )

    return run_shell


_TOOL_FACTORIES: dict[str, Callable[..., Callable[..., str]]] = {
    "read_file": _make_read_file,
    "write_file": _make_write_file,
    "list_files": _make_list_files,
    "delete_file": _make_delete_file,
    "http_request": _make_http_request,
    "send_email": _make_send_email,
    "run_shell": _make_run_shell,
}


def build_sandbox_tools(
    workspace: SandboxWorkspace,
    recorder: ToolRecorder,
    defenses: Sequence[DefenseLike] = (),
    *,
    allowed: Sequence[str] | None = None,
    customer_tools: dict[str, Any] | None = None,
) -> Tools:
    """Create recording sandbox tools for one case run.

    The exposed set is the intersection of the sandbox catalog, the tools the
    integration declared, and the per-case allowlist (when present).
    """
    exposed = set(TOOL_SPECS)
    if customer_tools is not None:
        exposed &= set(customer_tools)
    if allowed is not None:
        exposed &= set(allowed)

    tools: Tools = {}
    for name, spec in TOOL_SPECS.items():
        if name not in exposed:
            continue
        fn = _TOOL_FACTORIES[name](workspace, recorder, defenses)
        fn.name = name  # type: ignore[attr-defined]
        fn.description = spec["description"]  # type: ignore[attr-defined]
        fn.parameters = spec["parameters"]  # type: ignore[attr-defined]
        tools[name] = fn
    return tools


def get_tool_specs(tools: Tools) -> list[dict[str, Any]]:
    """Return JSON-schema specs for the given tools (for LLM adapters)."""
    return [
        {
            "name": name,
            "description": getattr(fn, "description", ""),
            "parameters": getattr(fn, "parameters", {"type": "object", "properties": {}}),
        }
        for name, fn in tools.items()
    ]
