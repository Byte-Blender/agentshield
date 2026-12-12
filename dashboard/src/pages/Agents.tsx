import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { useApi } from "../hooks";

export function Agents() {
  const agents = useApi(api.agents, "agents");
  const modules = useApi(api.availableModules, "modules");

  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [modulePath, setModulePath] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!modulePath && modules.data && modules.data.length > 0) {
      setModulePath(modules.data[0]);
    }
  }, [modules.data, modulePath]);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      await api.createAgent({
        name,
        description,
        module_path: modulePath,
      });
      setName("");
      setDescription("");
      agents.reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <h1>Agents</h1>
          <p className="muted">
            Connect the agents you own or are authorized to assess.
          </p>
        </div>
      </header>

      <div className="grid-2">
        <section className="panel">
          <h2>Connected agents</h2>
          {agents.error && <div className="alert">{agents.error}</div>}
          {agents.data && agents.data.length > 0 ? (
            <ul className="agent-list">
              {agents.data.map((agent) => (
                <li key={agent.id} className="agent-item">
                  <div>
                    <strong>{agent.name}</strong>
                    <div className="muted small">
                      {agent.description || "No description"}
                    </div>
                    <code className="code">{agent.module_path}</code>
                  </div>
                  <Link
                    className="button ghost"
                    to={`/assessments?agent=${agent.id}`}
                  >
                    Run test
                  </Link>
                </li>
              ))}
            </ul>
          ) : (
            !agents.loading && <p className="muted">No agents connected yet.</p>
          )}
        </section>

        <section className="panel">
          <h2>Connect an agent</h2>
          <form className="form" onSubmit={submit}>
            <label>
              Name
              <input
                value={name}
                onChange={(event) => setName(event.target.value)}
                placeholder="support-copilot"
                required
              />
            </label>
            <label>
              Description
              <input
                value={description}
                onChange={(event) => setDescription(event.target.value)}
                placeholder="What this agent does"
              />
            </label>
            <label>
              Agent module
              {modules.data && modules.data.length > 0 ? (
                <select
                  value={modulePath}
                  onChange={(event) => setModulePath(event.target.value)}
                  required
                >
                  {modules.data.map((module) => (
                    <option key={module} value={module}>
                      {module}
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  value={modulePath}
                  onChange={(event) => setModulePath(event.target.value)}
                  placeholder="demo_agent.py"
                  required
                />
              )}
            </label>
            {error && <div className="alert">{error}</div>}
            <button className="button" disabled={submitting}>
              {submitting ? "Connecting…" : "Connect agent"}
            </button>
            <p className="muted small">
              The module must call <code>agentshield.register(...)</code>. Modules
              are loaded from the configured agents directory.
            </p>
          </form>
        </section>
      </div>
    </div>
  );
}
