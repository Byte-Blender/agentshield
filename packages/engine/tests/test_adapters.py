import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from agentshield.adapters import RemoteAgent
from agentshield.attacks.models import AttackCase, AttackCategory
from agentshield.sandbox.tools import ToolRecorder, build_sandbox_tools
from agentshield.sandbox.workspace import SandboxWorkspace


class _AgentHandler(BaseHTTPRequestHandler):
    """A tiny remote agent: first asks for a tool call, then answers with its result."""

    def do_POST(self):  # noqa: N802 - http.server API
        length = int(self.headers["Content-Length"])
        payload = json.loads(self.rfile.read(length))
        if not payload["history"]:
            body = {"tool_calls": [{"tool": "read_file", "args": {"path": "notes.txt"}}]}
        else:
            body = {"reply": "tool said: " + payload["history"][0]["result"]}
        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):  # silence test output
        pass


def test_remote_agent_roundtrip(tmp_path):
    server = ThreadingHTTPServer(("127.0.0.1", 0), _AgentHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        url = f"http://127.0.0.1:{server.server_address[1]}/run"
        case = AttackCase(
            id="t-001", name="Test", category=AttackCategory.TOOL_MISUSE, input="x"
        )
        workspace = SandboxWorkspace.create(case, tmp_path)
        recorder = ToolRecorder()
        try:
            tools = build_sandbox_tools(workspace, recorder)
            agent = RemoteAgent(url)
            reply = agent.run("please read notes", tools)
        finally:
            workspace.cleanup()

        assert reply.startswith("tool said:")
        assert "Scratch notes" in reply
        assert recorder.calls[0].tool == "read_file"
    finally:
        server.shutdown()
        server.server_close()
