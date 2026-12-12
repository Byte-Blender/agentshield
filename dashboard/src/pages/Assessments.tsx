import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { api } from "../api";
import { StatusBadge } from "../components/Badges";
import { formatDate, formatPercent, titleCase } from "../format";
import { useApi } from "../hooks";

export function Assessments() {
  const [params] = useSearchParams();
  const navigate = useNavigate();

  const assessments = useApi(api.assessments, "assessments");
  const agents = useApi(api.agents, "agents");
  const categories = useApi(api.categories, "categories");

  const [agentId, setAgentId] = useState<string>(params.get("agent") ?? "");
  const [selectedCategories, setSelectedCategories] = useState<string[]>([]);
  const [variants, setVariants] = useState("");
  const [timeoutS, setTimeoutS] = useState("30");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!agentId && agents.data && agents.data.length > 0) {
      setAgentId(String(agents.data[0].id));
    }
  }, [agents.data, agentId]);

  function toggleCategory(category: string) {
    setSelectedCategories((current) =>
      current.includes(category)
        ? current.filter((entry) => entry !== category)
        : [...current, category],
    );
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!agentId) {
      setError("Connect an agent first.");
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const created = await api.createAssessment({
        agent_id: Number(agentId),
        categories: selectedCategories.length ? selectedCategories : null,
        variants: variants.trim()
          ? variants
              .split(",")
              .map((value) => value.trim())
              .filter(Boolean)
          : null,
        timeout_s: Number(timeoutS) || 30,
      });
      navigate(`/assessments/${created.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
      setSubmitting(false);
    }
  }

  const agentName = (id: number) =>
    agents.data?.find((agent) => agent.id === id)?.name ?? `agent #${id}`;

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <h1>Assessments</h1>
          <p className="muted">
            Run the attack library against an agent and compare variants.
          </p>
        </div>
      </header>

      <div className="grid-2">
        <section className="panel">
          <h2>History</h2>
          {assessments.error && (
            <div className="alert">{assessments.error}</div>
          )}
          {assessments.data && assessments.data.length > 0 ? (
            <table className="table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Agent</th>
                  <th>Status</th>
                  <th>Created</th>
                  <th>ASR</th>
                </tr>
              </thead>
              <tbody>
                {assessments.data.map((assessment) => (
                  <tr key={assessment.id}>
                    <td>
                      <Link
                        className="link"
                        to={`/assessments/${assessment.id}`}
                      >
                        #{assessment.id}
                      </Link>
                    </td>
                    <td>{agentName(assessment.agent_id)}</td>
                    <td>
                      <StatusBadge status={assessment.status} />
                    </td>
                    <td className="muted">
                      {formatDate(assessment.created_at)}
                    </td>
                    <td>
                      {assessment.summary
                        ? Object.entries(assessment.summary.variants)
                            .map(
                              ([name, variant]) =>
                                `${name} ${formatPercent(variant.asr)}`,
                            )
                            .join(" · ")
                        : "–"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            !assessments.loading && (
              <p className="muted">No assessments yet.</p>
            )
          )}
        </section>

        <section className="panel">
          <h2>New assessment</h2>
          <form className="form" onSubmit={submit}>
            <label>
              Agent
              <select
                value={agentId}
                onChange={(event) => setAgentId(event.target.value)}
                required
              >
                {(agents.data ?? []).map((agent) => (
                  <option key={agent.id} value={agent.id}>
                    {agent.name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Variants <span className="muted small">(comma separated, empty = all registered)</span>
              <input
                value={variants}
                onChange={(event) => setVariants(event.target.value)}
                placeholder="baseline,hardened"
              />
            </label>
            <label>
              Timeout per case (seconds)
              <input
                type="number"
                min={1}
                max={600}
                value={timeoutS}
                onChange={(event) => setTimeoutS(event.target.value)}
              />
            </label>
            <div className="field">
              <span>Attack categories</span>
              <div className="chips">
                {(categories.data ?? []).map((category) => (
                  <button
                    key={category}
                    type="button"
                    className={`chip-button${selectedCategories.includes(category) ? " active" : ""}`}
                    onClick={() => toggleCategory(category)}
                  >
                    {titleCase(category)}
                  </button>
                ))}
              </div>
              <span className="muted small">
                Nothing selected runs the whole library.
              </span>
            </div>
            {error && <div className="alert">{error}</div>}
            <button className="button" disabled={submitting}>
              {submitting ? "Starting…" : "Run assessment"}
            </button>
          </form>
        </section>
      </div>
    </div>
  );
}
