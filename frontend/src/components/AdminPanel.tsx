import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Eye, EyeOff, RefreshCw, ShieldCheck, UserPlus, Users } from "lucide-react";
import { api } from "../api/client";
import type { Role, User } from "../types/api";

interface AdminPanelProps {
  role: Role;
  backendStatus: string;
  modelVersion?: string | null;
  onNotify: (kind: "info" | "success" | "error", msg: string) => void;
}

export function AdminPanel({ role, backendStatus, modelVersion, onNotify }: AdminPanelProps) {
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [newRole, setNewRole] = useState<Role>("analyst");
  const [showPw, setShowPw] = useState(false);
  const [creating, setCreating] = useState(false);

  const loadUsers = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const list = await api.listUsers();
      setUsers(list);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load user roster");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (role === "admin") {
      void loadUsers();
    }
  }, [loadUsers, role]);

  if (role !== "admin") {
    return (
      <div className="card">
        <div className="alert alert-error" role="alert">
          Administrator privileges are required to view user provisioning and platform controls.
        </div>
      </div>
    );
  }

  async function handleCreateUser(e: FormEvent) {
    e.preventDefault();
    setCreating(true);
    setError(null);
    try {
      const created = await api.createUser({
        username: username.trim(),
        email: email.trim(),
        password,
        role: newRole,
      });
      onNotify("success", `Provisioned ${created.role} account '${created.username}'.`);
      setUsername("");
      setEmail("");
      setPassword("");
      await loadUsers();
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to create user";
      setError(msg);
      onNotify("error", msg);
    } finally {
      setCreating(false);
    }
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
      <div className="grid-2">
        <div className="card" data-tour="admin-users-card">
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              marginBottom: "0.75rem",
            }}
          >
            <h3 style={{ margin: 0, display: "flex", alignItems: "center", gap: "0.45rem" }}>
              <Users size={17} /> User &amp; Role Roster ({users.length})
            </h3>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => void loadUsers()}
            >
              <RefreshCw size={13} /> Refresh
            </button>
          </div>

          {error && (
            <div className="alert alert-error" role="alert" style={{ marginBottom: "0.75rem" }}>
              {error}
            </div>
          )}

          {loading ? (
            <div role="status" style={{ color: "var(--text-muted)" }}>
              Loading accounts...
            </div>
          ) : (
            <div className="table-wrap" tabIndex={0}>
              <table>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Username</th>
                    <th>Email</th>
                    <th>Role</th>
                    <th>Active</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((u) => (
                    <tr key={u.id}>
                      <td className="num">#{u.id}</td>
                      <td>
                        <strong>{u.username}</strong>
                      </td>
                      <td>{u.email}</td>
                      <td>
                        <span className="badge badge-info">{u.role}</span>
                      </td>
                      <td>{u.is_active ? "Yes" : "Disabled"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="card" data-tour="admin-posture-card">
          <h3 style={{ display: "flex", alignItems: "center", gap: "0.45rem" }}>
            <UserPlus size={17} /> Provision New Account
          </h3>
          <form
            onSubmit={handleCreateUser}
            style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}
          >
            <div className="form-grid">
              <div className="field">
                <label htmlFor="admin-new-username">Username</label>
                <input
                  id="admin-new-username"
                  value={username}
                  required
                  minLength={3}
                  maxLength={64}
                  placeholder="j.smith"
                  onChange={(e) => setUsername(e.target.value)}
                />
              </div>
              <div className="field">
                <label htmlFor="admin-new-email">Email</label>
                <input
                  id="admin-new-email"
                  type="email"
                  value={email}
                  required
                  placeholder="j.smith@firm.local"
                  onChange={(e) => setEmail(e.target.value)}
                />
              </div>
            </div>

            <div className="form-grid">
              <div className="field">
                <label htmlFor="admin-new-role">Authoritative Role</label>
                <select
                  id="admin-new-role"
                  value={newRole}
                  onChange={(e) => setNewRole(e.target.value as Role)}
                >
                  <option value="viewer">viewer (Read-Only Compliance)</option>
                  <option value="analyst">analyst (Surveillance &amp; Investigation)</option>
                  <option value="admin">admin (User &amp; Platform Governance)</option>
                </select>
              </div>
              <div className="field">
                <label htmlFor="admin-new-password">Password (&gt;= 8 chars)</label>
                <div className="password-wrap">
                  <input
                    id="admin-new-password"
                    type={showPw ? "text" : "password"}
                    value={password}
                    required
                    minLength={8}
                    placeholder="Minimum 8 characters"
                    onChange={(e) => setPassword(e.target.value)}
                  />
                  <button
                    type="button"
                    className="password-toggle"
                    aria-label={showPw ? "Hide password" : "Show password"}
                    onClick={() => setShowPw((p) => !p)}
                  >
                    {showPw ? <EyeOff size={15} /> : <Eye size={15} />}
                  </button>
                </div>
              </div>
            </div>

            <button type="submit" className="btn" disabled={creating}>
              {creating ? "Provisioning..." : "Create User"}
            </button>
          </form>

          <div className="card-subtle" style={{ marginTop: "1rem" }}>
            <div
              style={{
                display: "flex",
                alignItems: "center",
                gap: "0.45rem",
                fontWeight: 600,
                fontSize: "0.86rem",
                marginBottom: "0.45rem",
              }}
            >
              <ShieldCheck size={16} color="var(--low)" /> Active Security &amp; Runtime Controls
            </div>
            <ul
              style={{
                margin: 0,
                paddingLeft: "1.2rem",
                fontSize: "0.8rem",
                color: "var(--text-muted)",
              }}
            >
              <li>
                Health: <code>{backendStatus}</code> · Model:{" "}
                <code>{modelVersion ?? "iforest-v1.0.0"}</code>
              </li>
              <li>
                Auth: PBKDF2-HMAC-SHA256 (260k iterations) + HS256 JWT + anti-enumeration dummy hash
              </li>
              <li>
                Login rate limit: 20/min per IP &amp; 10/min per username (HTTP 429 + Retry-After)
              </li>
              <li>
                Simulation data: strictly isolated via <code>is_simulated=true</code> from
                production overview KPIs
              </li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
