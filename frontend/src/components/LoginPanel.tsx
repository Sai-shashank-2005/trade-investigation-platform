import { useState, type FormEvent } from "react";
import { ShieldAlert } from "lucide-react";

interface LoginPanelProps {
  onLogin: (username: string, password: string) => Promise<void>;
  backendStatus: string;
}

export function LoginPanel({ onLogin, backendStatus }: LoginPanelProps) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await onLogin(username.trim(), password);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="login-wrapper">
      <div className="card login-card">
        <div className="brand" style={{ marginBottom: "0.75rem" }}>
          <ShieldAlert size={22} color="#3b82f6" />
          <span>Trade Sentinel AI</span>
        </div>
        <p style={{ color: "var(--muted)", marginTop: 0, fontSize: "0.9rem" }}>
          Sign in to access live trade surveillance, anomaly explanations, and investigation cases.
        </p>
        <div style={{ marginBottom: "1rem", fontSize: "0.8rem", color: "var(--muted)" }}>
          API status:{" "}
          <span className={`badge ${backendStatus === "ok" ? "badge-LOW" : "badge-HIGH"}`}>
            {backendStatus}
          </span>
        </div>

        {error && (
          <div className="alert alert-error" role="alert" style={{ marginBottom: "0.85rem" }}>
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: "0.85rem" }}>
          <div className="field">
            <label htmlFor="login-username">Username</label>
            <input
              id="login-username"
              name="username"
              type="text"
              required
              autoComplete="username"
              placeholder="analyst / viewer / admin"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor="login-password">Password</label>
            <input
              id="login-password"
              name="password"
              type="password"
              required
              autoComplete="current-password"
              placeholder="Enter password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </div>
          <button className="btn" type="submit" disabled={loading}>
            {loading ? "Signing in..." : "Sign In"}
          </button>
        </form>
      </div>
    </div>
  );
}
