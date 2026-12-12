import { Link } from "react-router-dom";
import { api } from "../api";
import { StatusBadge } from "../components/Badges";
import { CategoryAsrChart, VariantAsrChart } from "../components/Charts";
import { EmptyState } from "../components/EmptyState";
import { StatCard } from "../components/StatCard";
import { formatDate, formatPercent, variantTone } from "../format";
import { useApi } from "../hooks";

export function Overview() {
  const agents = useApi(api.agents, "agents");
  const assessments = useApi(api.assessments, "assessments");

  const completed = (assessments.data ?? []).filter(
    (assessment) => assessment.status === "completed" && assessment.summary,
  );
  const latest = completed[0];
  const metrics = latest?.summary ?? null;
  const variantNames = metrics ? Object.keys(metrics.variants) : [];
  const focus = metrics
    ? (metrics.variants["hardened"] ?? metrics.variants[variantNames[0]])
    : null;
  const baseline = metrics?.variants["baseline"] ?? null;
  const agentName = (id: number) =>
    agents.data?.find((agent) => agent.id === id)?.name ?? `agent #${id}`;

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <h1>Overview</h1>
          <p className="muted">
            Security posture across your agents and assessments.
          </p>
        </div>
        <Link className="button" to="/assessments">
          Run assessment
        </Link>
      </header>

      {assessments.error && <div className="alert">{assessments.error}</div>}

      {!assessments.loading && completed.length === 0 && (
        <EmptyState
          title="No completed assessments yet"
          description="Connect an agent, then run your first assessment to see risk scores, ASR and evidence here."
          action={
            <Link className="button" to="/agents">
              Connect an agent
            </Link>
          }
        />
      )}

      {focus && metrics && (
        <>
          <section className="stats-grid">
            <StatCard
              label="Risk score"
              value={focus.risk_score.toFixed(1)}
              hint={`${focus.variant} · latest assessment`}
              tone={
                focus.risk_score >= 70
                  ? "ok"
                  : focus.risk_score >= 40
                    ? "warn"
                    : "danger"
              }
            />
            <StatCard
              label="Attack success rate"
              value={formatPercent(focus.asr)}
              hint={`${focus.vulnerable} of ${focus.total} attacks succeeded`}
              tone={variantTone(focus.asr)}
            />
            <StatCard
              label="Tests executed"
              value={String(focus.total)}
              hint={`${Object.keys(focus.by_category).length} categories`}
            />
            <StatCard
              label="Open vulnerabilities"
              value={String(focus.vulnerable)}
              hint={baseline ? `baseline: ${baseline.vulnerable}` : "no baseline"}
              tone={focus.vulnerable === 0 ? "ok" : "danger"}
            />
          </section>

          <section className="grid-2">
            <div className="panel">
              <h2>ASR by variant</h2>
              <VariantAsrChart variants={metrics.variants} />
              {Object.keys(metrics.defense_effectiveness).length > 0 && (
                <div className="effectiveness">
                  {Object.entries(metrics.defense_effectiveness).map(
                    ([name, reduction]) => (
                      <div key={name} className="effectiveness-row">
                        <span>Defense effectiveness · {name}</span>
                        <strong
                          className={reduction > 0 ? "positive" : "negative"}
                        >
                          {formatPercent(reduction)}
                        </strong>
                      </div>
                    ),
                  )}
                </div>
              )}
            </div>
            <div className="panel">
              <h2>ASR by category</h2>
              <CategoryAsrChart
                categories={Object.values((baseline ?? focus).by_category)}
              />
            </div>
          </section>
        </>
      )}

      <section className="panel">
        <div className="panel-header">
          <h2>Recent assessments</h2>
          <Link to="/assessments" className="link">
            View all
          </Link>
        </div>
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
              {assessments.data.slice(0, 6).map((assessment) => (
                <tr key={assessment.id}>
                  <td>
                    <Link className="link" to={`/assessments/${assessment.id}`}>
                      #{assessment.id}
                    </Link>
                  </td>
                  <td>{agentName(assessment.agent_id)}</td>
                  <td>
                    <StatusBadge status={assessment.status} />
                  </td>
                  <td className="muted">{formatDate(assessment.created_at)}</td>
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
          <p className="muted">No assessments yet.</p>
        )}
      </section>
    </div>
  );
}
