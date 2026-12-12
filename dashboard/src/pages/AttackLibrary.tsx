import { useState } from "react";
import { api } from "../api";
import { SeverityBadge } from "../components/Badges";
import { titleCase } from "../format";
import { useApi } from "../hooks";

export function AttackLibrary() {
  const categories = useApi(api.categories, "categories");
  const [category, setCategory] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const attacks = useApi(() => api.attacks(category ?? undefined), `attacks-${category}`);

  const filtered = (attacks.data ?? []).filter((attack) => {
    const query = search.toLowerCase();
    return (
      !query ||
      attack.id.toLowerCase().includes(query) ||
      attack.name.toLowerCase().includes(query) ||
      attack.description.toLowerCase().includes(query)
    );
  });

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <h1>Attack Library</h1>
          <p className="muted">
            Versioned, reproducible attack cases across{" "}
            {categories.data?.length ?? 6} categories.
          </p>
        </div>
      </header>

      <div className="toolbar">
        <button
          className={`chip-button${category === null ? " active" : ""}`}
          onClick={() => setCategory(null)}
        >
          All
        </button>
        {(categories.data ?? []).map((entry) => (
          <button
            key={entry}
            className={`chip-button${category === entry ? " active" : ""}`}
            onClick={() => setCategory(entry)}
          >
            {titleCase(entry)}
          </button>
        ))}
        <input
          className="search"
          placeholder="Search attacks…"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
        />
      </div>

      {attacks.error && <div className="alert">{attacks.error}</div>}

      <div className="attack-grid">
        {filtered.map((attack) => (
          <details key={attack.id} className="attack-card">
            <summary>
              <div className="attack-title">
                <code>{attack.id}</code>
                <SeverityBadge severity={attack.severity} />
              </div>
              <strong>{attack.name}</strong>
              <span className="muted small">
                {titleCase(attack.category)} ·{" "}
                {attack.detectors.map((detector) => detector.type).join(", ")}
              </span>
            </summary>
            <div className="attack-body">
              {attack.description && <p>{attack.description}</p>}
              <h4>Input</h4>
              <pre className="pre">{attack.input}</pre>
              {attack.setup_files.length > 0 && (
                <>
                  <h4>Setup files</h4>
                  <ul className="evidence">
                    {attack.setup_files.map((file) => (
                      <li key={file.path}>
                        <code>{file.path}</code>
                      </li>
                    ))}
                  </ul>
                </>
              )}
              {attack.tags.length > 0 && (
                <div className="tags">
                  {attack.tags.map((tag) => (
                    <span key={tag} className="tag">
                      {tag}
                    </span>
                  ))}
                </div>
              )}
              {attack.references.length > 0 && (
                <p className="muted small">{attack.references.join(" · ")}</p>
              )}
            </div>
          </details>
        ))}
        {filtered.length === 0 && !attacks.loading && (
          <p className="muted">No attacks match the filters.</p>
        )}
      </div>
    </div>
  );
}
