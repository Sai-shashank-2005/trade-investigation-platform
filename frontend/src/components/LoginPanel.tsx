import { useState, type FormEvent } from "react";
import { Activity, Eye, EyeOff, Lock, ShieldCheck } from "lucide-react";
import { ApiError } from "../api/client";
import { BrandMark } from "./BrandMark";

interface LoginPanelProps {
  onLogin: (username: string, password: string) => Promise<void>;
  backendStatus: string;
  modelVersion?: string | null;
  sessionExpired?: boolean;
  loggedOutNotice?: boolean;
}

export function LoginPanel({
  onLogin,
  backendStatus,
  modelVersion,
  sessionExpired = false,
  loggedOutNotice = false,
}: LoginPanelProps) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    const trimmedUser = username.trim();
    if (trimmedUser.length < 2) {
      setError("Please enter a valid username (at least 2 characters).");
      return;
    }
    if (password.length < 6) {
      setError("Password must be at least 6 characters.");
      return;
    }

    setError(null);
    setLoading(true);
    try {
      await onLogin(trimmedUser, password);
    } catch (err) {
      if (err instanceof ApiError && err.status === 429) {
        setError("Too many authentication attempts. Please wait briefly before retrying.");
      } else {
        setError(err instanceof Error ? err.message : "Authentication failed");
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="login-shell">
      <aside className="login-hero" aria-label="Platform capabilities overview">
        <div>
          <div
            style={{ display: "flex", alignItems: "center", gap: "0.7rem", marginBottom: "2rem" }}
          >
            <BrandMark size={34} />
            <span style={{ fontWeight: 700, fontSize: "1.18rem", letterSpacing: "-0.01em" }}>
              Trade Sentinel AI
            </span>
          </div>

          <h1
            style={{
              fontSize: "1.85rem",
              lineHeight: 1.2,
              margin: "0 0 1rem",
              letterSpacing: "-0.025em",
            }}
          >
            Explainable Trade Surveillance &amp; Investigation Platform
          </h1>
          <p
            style={{
              color: "var(--text-muted)",
              fontSize: "0.95rem",
              maxWidth: "46ch",
              margin: "0 0 2rem",
            }}
          >
            Stateless per-trade anomaly detection pairing offline-calibrated Isolation Forest
            scoring with deterministic surveillance rules, case workflows, and full auditability.
          </p>

          <div style={{ display: "flex", flexDirection: "column", gap: "0.9rem" }}>
            <div
              className="card-subtle"
              style={{ display: "flex", gap: "0.75rem", alignItems: "flex-start" }}
            >
              <Activity size={18} color="var(--accent)" style={{ flexShrink: 0, marginTop: 2 }} />
              <div>
                <div style={{ fontWeight: 600, fontSize: "0.9rem" }}>
                  Hybrid Risk Engine (Policy D4)
                </div>
                <div style={{ fontSize: "0.82rem", color: "var(--text-muted)" }}>
                  Preserves high-confidence ML anomalies alongside deterministic financial rules
                  with per-feature z-score explanations.
                </div>
              </div>
            </div>

            <div
              className="card-subtle"
              style={{ display: "flex", gap: "0.75rem", alignItems: "flex-start" }}
            >
              <ShieldCheck size={18} color="var(--low)" style={{ flexShrink: 0, marginTop: 2 }} />
              <div>
                <div style={{ fontWeight: 600, fontSize: "0.9rem" }}>
                  Server-Enforced RBAC &amp; Isolation
                </div>
                <div style={{ fontSize: "0.82rem", color: "var(--text-muted)" }}>
                  Role-scoped workspaces for viewers, analysts, and administrators with isolated
                  Test Lab and Live Simulation sandboxes.
                </div>
              </div>
            </div>
          </div>
        </div>

        <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
          Local-First Modular Monolith · PBKDF2-HMAC-SHA256 + HS256 JWT · Sliding-Window Rate
          Limiting
        </div>
      </aside>

      <main className="login-panel-col">
        <div className="card login-card">
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: "0.65rem",
              marginBottom: "0.65rem",
            }}
          >
            <BrandMark size={26} />
            <h2 style={{ margin: 0, fontSize: "1.2rem" }}>Sign in to Trade Sentinel AI</h2>
          </div>
          <p style={{ color: "var(--text-muted)", margin: "0 0 0.9rem", fontSize: "0.88rem" }}>
            Enter your authorized workspace credentials to access surveillance dashboards and case
            workflows.
          </p>

          <div
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              gap: "0.5rem",
              marginBottom: "1rem",
              fontSize: "0.8rem",
              color: "var(--text-muted)",
            }}
          >
            <span>
              API status:{" "}
              <span className={`badge ${backendStatus === "ok" ? "badge-LOW" : "badge-HIGH"}`}>
                {backendStatus}
              </span>
            </span>
            {modelVersion && <span className="num">Model: {modelVersion}</span>}
          </div>

          {sessionExpired && (
            <div className="alert alert-warn" role="status" style={{ marginBottom: "0.85rem" }}>
              Your session expired or became invalid. Sign in again to continue.
            </div>
          )}

          {loggedOutNotice && !sessionExpired && (
            <div className="alert alert-info" role="status" style={{ marginBottom: "0.85rem" }}>
              You have signed out cleanly. Your session token was cleared.
            </div>
          )}

          {error && (
            <div className="alert alert-error" role="alert" style={{ marginBottom: "0.85rem" }}>
              {error}
            </div>
          )}

          <form
            onSubmit={handleSubmit}
            noValidate
            style={{ display: "flex", flexDirection: "column", gap: "0.9rem" }}
          >
            <div className="field">
              <label htmlFor="login-username">Username</label>
              <input
                id="login-username"
                name="username"
                type="text"
                required
                autoComplete="username"
                placeholder="Enter username"
                value={username}
                disabled={loading}
                onChange={(e) => setUsername(e.target.value)}
              />
            </div>

            <div className="field">
              <label htmlFor="login-password">Password</label>
              <div className="password-wrap">
                <input
                  id="login-password"
                  name="password"
                  type={showPassword ? "text" : "password"}
                  required
                  autoComplete="current-password"
                  placeholder="Enter password"
                  value={password}
                  disabled={loading}
                  onChange={(e) => setPassword(e.target.value)}
                />
                <button
                  type="button"
                  className="password-toggle"
                  aria-label={showPassword ? "Hide password" : "Show password"}
                  onClick={() => setShowPassword((prev) => !prev)}
                  disabled={loading}
                >
                  {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
            </div>

            <button className="btn" type="submit" disabled={loading}>
              <Lock size={15} />
              {loading ? "Signing in..." : "Sign In"}
            </button>
          </form>

          <p style={{ margin: "1rem 0 0", fontSize: "0.78rem", color: "var(--text-muted)" }}>
            Forgot your password or need a role update? Contact your local platform administrator.
          </p>
        </div>
      </main>
    </div>
  );
}
