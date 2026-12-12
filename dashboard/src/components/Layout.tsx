import { NavLink, Outlet } from "react-router-dom";
import { setApiKey, useApiKey } from "../auth";
import { ShieldMark } from "./icons";

const NAV = [
  { to: "/", label: "Overview", end: true },
  { to: "/agents", label: "Agents" },
  { to: "/assessments", label: "Assessments" },
  { to: "/attacks", label: "Attack Library" },
];

export function Layout() {
  const apiKey = useApiKey();
  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">
            <ShieldMark />
          </span>
          <span>AgentShield</span>
        </div>
        <nav className="nav">
          {NAV.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) => `nav-link${isActive ? " active" : ""}`}
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div className="account">
          {apiKey ? (
            <button
              type="button"
              className="nav-link nav-button"
              onClick={() => setApiKey("")}
            >
              Sign out
            </button>
          ) : (
            <NavLink to="/auth" className="nav-link">
              Sign in / Sign up
            </NavLink>
          )}
        </div>
        <details className="api-key">
          <summary>Paste API key</summary>
          <ApiKeyInput />
          <p>Only needed when the server requires authentication.</p>
        </details>
        <div className="sidebar-footer">
          <span className="dot" /> MVP · v0.1.0
        </div>
      </aside>
      <main className="main">
        <Outlet />
      </main>
    </div>
  );
}

function ApiKeyInput() {
  const apiKey = useApiKey();
  return (
    <input
      value={apiKey}
      placeholder="as_live_…"
      onChange={(event) => setApiKey(event.target.value.trim())}
    />
  );
}
