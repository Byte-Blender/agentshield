import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api";
import { setApiKey, useApiKey } from "../auth";

type Mode = "register" | "login";

export function Auth() {
  const navigate = useNavigate();
  const existingKey = useApiKey();
  const [mode, setMode] = useState<Mode>("register");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const response =
        mode === "register"
          ? await api.register(email, password)
          : await api.login(email, password);
      setApiKey(response.api_key);
      navigate("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <h1>{mode === "register" ? "Create your account" : "Welcome back"}</h1>
          <p className="muted">
            Free plan included: 1 agent and 10 assessments per month.
          </p>
        </div>
      </header>

      <section className="panel auth-panel">
        <div className="auth-tabs">
          <button
            type="button"
            className={`chip-button${mode === "register" ? " active" : ""}`}
            onClick={() => setMode("register")}
          >
            Sign up
          </button>
          <button
            type="button"
            className={`chip-button${mode === "login" ? " active" : ""}`}
            onClick={() => setMode("login")}
          >
            Log in
          </button>
        </div>

        {existingKey && (
          <div className="alert info">
            You are already signed in on this browser.{" "}
            <Link to="/">Continue to the dashboard</Link> or sign in with
            another account below.
          </div>
        )}

        <form className="form" onSubmit={submit}>
          <label>
            Email
            <input
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="you@example.com"
              autoComplete="email"
              required
            />
          </label>
          <label>
            Password
            <input
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder={mode === "register" ? "At least 8 characters" : "Your password"}
              minLength={8}
              autoComplete={mode === "register" ? "new-password" : "current-password"}
              required
            />
          </label>
          {error && <div className="alert">{error}</div>}
          <button className="button" disabled={busy}>
            {busy ? "Please wait…" : mode === "register" ? "Create account" : "Log in"}
          </button>
          <p className="muted small">
            Signing up returns an API key that this browser stores locally. Logging
            in rotates it, so other sessions stop working.
          </p>
        </form>
      </section>
    </div>
  );
}
