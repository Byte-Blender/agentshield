import { NavLink, Outlet } from "react-router-dom";
import { ShieldMark } from "./icons";

const NAV = [
  { to: "/", label: "Overview", end: true },
  { to: "/agents", label: "Agents" },
  { to: "/assessments", label: "Assessments" },
  { to: "/attacks", label: "Attack Library" },
];

export function Layout() {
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
