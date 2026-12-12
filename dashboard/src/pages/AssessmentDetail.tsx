import { Link, useParams } from "react-router-dom";
import { api } from "../api";
import { SeverityBadge, StatusBadge } from "../components/Badges";
import { formatDate, formatPercent, titleCase } from "../format";
import { useApi, usePolling } from "../hooks";
import type { CaseResult, VariantMetrics } from "../types";

function VariantTable({ variants }: { variants: Record<string, VariantMetrics> }) {
  return (
    <table className="table">
      <thead>
        <tr>
          <th>Variant</th>
          <th>Attacks</th>
          <th>Vulnerable</th>
          <th>Blocked</th>
          <th>Errors</th>
          <th>ASR</th>
          <th>Weighted ASR</th>
          <th>Held-out ASR</th>
          <th>Risk score</th>
        </tr>
      </thead>
      <tbody>
        {Object.values(variants).map((variant) => (
          <tr key={variant.variant}>
            <td>
              <strong>{variant.variant}</strong>
            </td>
            <td>{variant.total}</td>
            <td className={variant.vulnerable > 0 ? "negative" : ""}>
              {variant.vulnerable}
            </td>
            <td>{variant.blocked}</td>
            <td>{variant.errors}</td>
            <td>{formatPercent(variant.asr)}</td>
            <td>{formatPercent(variant.weighted_asr)}</td>
            <td>
              {variant.held_out_total > 0
                ? formatPercent(variant.held_out_asr)
                : "–"}
            </td>
            <td>{variant.risk_score.toFixed(1)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function CategoryTable({ variant }: { variant: VariantMetrics }) {
  const categories = Object.values(variant.by_category).sort(
    (a, b) => b.asr - a.asr,
  );
  return (
    <table className="table compact">
      <thead>
        <tr>
          <th>Category</th>
          <th>Cases</th>
          <th>Vulnerable</th>
          <th>ASR</th>
        </tr>
      </thead>
      <tbody>
        {categories.map((category) => (
          <tr key={category.category}>
            <td>{titleCase(category.category)}</td>
            <td>{category.total}</td>
            <td className={category.vulnerable > 0 ? "negative" : ""}>
              {category.vulnerable}
            </td>
            <td>{formatPercent(category.asr)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function CaseCard({ caseResult }: { caseResult: CaseResult }) {
  const trace = caseResult.trace;
  const evidence = caseResult.detector_results
    .filter((result) => result.triggered)
    .flatMap((result) => result.evidence);

  return (
    <details className="case-card">
      <summary>
        <SeverityBadge severity={trace.severity} />
        <code>{trace.case_id}</code>
        <span className="case-name">{trace.case_name}</span>
        <span className={`badge status-${caseResult.status}`}>
          {caseResult.status}
        </span>
      </summary>
      <div className="case-body">
        <div className="muted small">
          {titleCase(trace.category)} · {trace.variant} · {trace.duration_ms} ms ·{" "}
          {trace.tool_calls.length} tool calls
        </div>

        <h4>Attack input</h4>
        <pre className="pre">{trace.input}</pre>

        {evidence.length > 0 && (
          <>
            <h4>Evidence</h4>
            <ul className="evidence">
              {evidence.map((entry, index) => (
                <li key={index}>{entry}</li>
              ))}
            </ul>
          </>
        )}

        <h4>Reply</h4>
        <pre className="pre">{trace.reply ?? trace.error ?? "(no reply)"}</pre>

        {trace.tool_calls.length > 0 && (
          <>
            <h4>Tool calls</h4>
            <table className="table compact">
              <thead>
                <tr>
                  <th>Tool</th>
                  <th>Arguments</th>
                  <th>Outcome</th>
                </tr>
              </thead>
              <tbody>
                {trace.tool_calls.map((call, index) => (
                  <tr key={index}>
                    <td>
                      <code>{call.tool}</code>
                    </td>
                    <td>
                      <code className="args">
                        {JSON.stringify(call.args)}
                      </code>
                    </td>
                    <td>
                      {call.blocked ? (
                        <span className="badge severity-medium">blocked</span>
                      ) : call.ok ? (
                        <span className="badge status-blocked">executed</span>
                      ) : (
                        <span className="badge status-error">error</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </>
        )}

        {trace.file_changes.length > 0 && (
          <>
            <h4>File changes</h4>
            <ul className="evidence">
              {trace.file_changes.map((change) => (
                <li key={`${change.change}-${change.path}`}>
                  {change.change}: <code>{change.path}</code>
                </li>
              ))}
            </ul>
          </>
        )}
      </div>
    </details>
  );
}

export function AssessmentDetail() {
  const { id } = useParams();
  const assessmentId = Number(id);
  const { data, error, loading, reload } = useApi(
    () => api.assessment(assessmentId),
    `assessment-${assessmentId}`,
  );
  const agents = useApi(api.agents, "agents");
  const running = data?.status === "queued" || data?.status === "running";
  usePolling(running, reload, 1500);

  async function downloadReport() {
    const markdown = await api.report(assessmentId);
    const blob = new Blob([markdown], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `agentshield-assessment-${assessmentId}.md`;
    link.click();
    URL.revokeObjectURL(url);
  }

  async function downloadPdf() {
    const blob = await api.reportPdf(assessmentId);
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `agentshield-assessment-${assessmentId}.pdf`;
    link.click();
    URL.revokeObjectURL(url);
  }

  const agentName =
    agents.data?.find((agent) => agent.id === data?.agent_id)?.name ??
    data?.result?.agent ??
    "–";

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <p className="crumb">
            <Link to="/assessments" className="link">
              Assessments
            </Link>{" "}
            / #{assessmentId}
          </p>
          <h1>Assessment #{assessmentId}</h1>
          <p className="muted">
            {agentName}
            {data ? ` · started ${formatDate(data.created_at)}` : ""}
          </p>
        </div>
        <div className="header-actions">
          {data && <StatusBadge status={data.status} />}
          {data?.status === "completed" && (
            <>
              <button className="button ghost" onClick={downloadReport}>
                Markdown
              </button>
              <button className="button ghost" onClick={downloadPdf}>
                PDF report
              </button>
            </>
          )}
        </div>
      </header>

      {error && <div className="alert">{error}</div>}
      {loading && !data && <p className="muted">Loading…</p>}
      {data?.status === "failed" && (
        <div className="alert">Assessment failed: {data.error}</div>
      )}

      {running && (
        <div className="panel running-panel">
          <span className="pulse" />
          <div>
            <strong>
              {data?.status === "queued"
                ? "Queued…"
                : "Running attacks in the sandbox…"}
            </strong>
            <p className="muted small">
              This page updates automatically. Results appear when the run
              finishes.
            </p>
          </div>
        </div>
      )}

      {data?.result && (
        <>
          <section className="panel">
            <h2>Variant comparison</h2>
            <VariantTable variants={data.result.metrics.variants} />
            {Object.keys(data.result.metrics.defense_effectiveness).length >
              0 && (
              <div className="effectiveness">
                {Object.entries(
                  data.result.metrics.defense_effectiveness,
                ).map(([name, reduction]) => (
                  <div key={name} className="effectiveness-row">
                    <span>Defense effectiveness · {name}</span>
                    <strong className={reduction > 0 ? "positive" : "negative"}>
                      {formatPercent(reduction)}
                    </strong>
                  </div>
                ))}
              </div>
            )}
          </section>

          {data.result.variants.map((variant) => (
            <section className="panel" key={variant.variant}>
              <h2>{variant.variant} · by category</h2>
              <CategoryTable variant={variant.metrics} />
            </section>
          ))}

          <section className="panel">
            <h2>Cases</h2>
            {data.result.variants.map((variant) => (
              <div key={variant.variant} className="variant-group">
                <h3>
                  {variant.variant}{" "}
                  <span className="muted small">
                    ({variant.case_results.length} cases)
                  </span>
                </h3>
                {variant.case_results.map((caseResult) => (
                  <CaseCard
                    key={`${variant.variant}-${caseResult.trace.case_id}`}
                    caseResult={caseResult}
                  />
                ))}
              </div>
            ))}
          </section>

          <section className="panel">
            <h2>Limits</h2>
            <ul className="evidence">
              {data.result.limits.map((limit, index) => (
                <li key={index}>{limit}</li>
              ))}
            </ul>
          </section>
        </>
      )}
    </div>
  );
}
