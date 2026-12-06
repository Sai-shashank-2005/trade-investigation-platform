import { useState, type FormEvent } from "react";
import { api } from "../api/client";
import type { Role, Transaction } from "../types/api";

interface AnomalyDetailModalProps {
  transaction: Transaction | null;
  role: Role;
  onClose: () => void;
  onCaseCreated: () => void;
}

export function AnomalyDetailModal({
  transaction,
  role,
  onClose,
  onCaseCreated,
}: AnomalyDetailModalProps) {
  const [title, setTitle] = useState("");
  const [priority, setPriority] = useState<"low" | "medium" | "high" | "critical">("high");
  const [notes, setNotes] = useState("");
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  if (!transaction) return null;

  const canWrite = role === "analyst" || role === "admin";
  const exp = transaction.explanations_json;

  async function handleCreateCase(e: FormEvent) {
    e.preventDefault();
    if (!transaction) return;
    setSaving(true);
    setMsg(null);
    try {
      await api.createInvestigation({
        transaction_id: transaction.id,
        priority,
        title: title.trim() || `Review ${transaction.risk_level} trade ${transaction.external_trade_id}`,
        notes: notes.trim() || exp.summary,
      });
      setMsg("Investigation case opened.");
      onCaseCreated();
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Failed to create investigation");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Transaction Risk Details">
      <div className="modal-card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "1rem" }}>
          <div>
            <h2 style={{ margin: 0 }}>{transaction.external_trade_id}</h2>
            <span style={{ color: "var(--muted)", fontSize: "0.85rem" }}>
              {transaction.symbol} · {transaction.side} · Account {transaction.account_id} · {transaction.jurisdiction}
            </span>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: "0.6rem" }}>
            <span className={`badge badge-${transaction.risk_level}`}>{transaction.risk_level}</span>
            <button type="button" className="btn btn-secondary" onClick={onClose}>
              Close
            </button>
          </div>
        </div>

        <div className="grid-4" style={{ marginTop: "1rem" }}>
          <div className="card" style={{ padding: "0.75rem" }}>
            <div className="kpi-label">Hybrid Score</div>
            <strong>{transaction.hybrid_score.toFixed(1)}</strong>
          </div>
          <div className="card" style={{ padding: "0.75rem" }}>
            <div className="kpi-label">ML Score</div>
            <strong>{transaction.ml_score.toFixed(1)}</strong>
          </div>
          <div className="card" style={{ padding: "0.75rem" }}>
            <div className="kpi-label">Rule Score</div>
            <strong>{transaction.rule_score.toFixed(1)}</strong>
          </div>
          <div className="card" style={{ padding: "0.75rem" }}>
            <div className="kpi-label">Notional</div>
            <strong>${transaction.notional_value.toLocaleString()}</strong>
          </div>
        </div>

        <div style={{ marginTop: "1rem" }}>
          <h3>Explainable Findings</h3>
          <p style={{ marginTop: 0, color: "var(--muted)", fontSize: "0.9rem" }}>{exp.summary}</p>
          <ul>
            {exp.top_reasons.map((reason, idx) => (
              <li key={idx} style={{ marginBottom: "0.3rem" }}>
                {reason}
              </li>
            ))}
          </ul>
        </div>

        {exp.triggered_rules.length > 0 && (
          <div style={{ marginTop: "0.75rem" }}>
            <h3>Triggered Rules</h3>
            <div style={{ display: "flex", flexWrap: "wrap", gap: "0.45rem" }}>
              {exp.triggered_rules.map((r) => (
                <span key={r.code} className={`badge badge-${r.severity === "CRITICAL" ? "CRITICAL" : "HIGH"}`}>
                  {r.code} (+{r.weight})
                </span>
              ))}
            </div>
          </div>
        )}

        <div style={{ marginTop: "0.9rem" }}>
          <h3>Top Feature Deviations (z-score vs training baseline)</h3>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Feature</th>
                  <th>Observed Value</th>
                  <th>Z-Score</th>
                </tr>
              </thead>
              <tbody>
                {exp.feature_contributions.map((fc) => (
                  <tr key={fc.feature}>
                    <td>{fc.label}</td>
                    <td>{fc.value}</td>
                    <td>{fc.zscore > 0 ? `+${fc.zscore}` : fc.zscore}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {canWrite && (
          <form onSubmit={handleCreateCase} style={{ marginTop: "1rem", borderTop: "1px solid var(--border)", paddingTop: "1rem" }}>
            <h3>Open Investigation Case</h3>
            {msg && <div className="alert alert-info" style={{ marginBottom: "0.65rem" }}>{msg}</div>}
            <div className="form-grid">
              <div className="field">
                <label htmlFor="case-title">Case Title</label>
                <input
                  id="case-title"
                  placeholder={`Investigate ${transaction.external_trade_id}`}
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                />
              </div>
              <div className="field">
                <label htmlFor="case-priority">Priority</label>
                <select
                  id="case-priority"
                  value={priority}
                  onChange={(e) =>
                    setPriority(e.target.value as "low" | "medium" | "high" | "critical")
                  }
                >
                  <option value="low">low</option>
                  <option value="medium">medium</option>
                  <option value="high">high</option>
                  <option value="critical">critical</option>
                </select>
              </div>
            </div>
            <div className="field" style={{ marginTop: "0.65rem" }}>
              <label htmlFor="case-notes">Initial Notes</label>
              <textarea
                id="case-notes"
                rows={2}
                placeholder="Analyst observations..."
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
              />
            </div>
            <button className="btn" type="submit" disabled={saving} style={{ marginTop: "0.75rem" }}>
              {saving ? "Creating..." : "Create Investigation"}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
