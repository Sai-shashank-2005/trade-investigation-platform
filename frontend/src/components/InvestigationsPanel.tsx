import { useState } from "react";
import { api } from "../api/client";
import type { AuditLogEntry, Investigation, InvestigationStatus, Role } from "../types/api";

interface InvestigationsPanelProps {
  role: Role;
  investigations: Investigation[];
  auditLogs: AuditLogEntry[];
  loading: boolean;
  error: string | null;
  onRefresh: () => void;
}

const STATUS_OPTIONS: InvestigationStatus[] = [
  "open",
  "in_review",
  "escalated",
  "resolved_confirmed",
  "resolved_false_positive",
];

export function InvestigationsPanel({
  role,
  investigations,
  auditLogs,
  loading,
  error,
  onRefresh,
}: InvestigationsPanelProps) {
  const canWrite = role === "analyst" || role === "admin";
  const [updatingId, setUpdatingId] = useState<number | null>(null);
  const [actionErr, setActionErr] = useState<string | null>(null);

  async function handleStatusChange(invId: number, status: InvestigationStatus) {
    setActionErr(null);
    setUpdatingId(invId);
    try {
      await api.updateInvestigation(invId, { status });
      onRefresh();
    } catch (err) {
      setActionErr(err instanceof Error ? err.message : "Failed to update investigation");
    } finally {
      setUpdatingId(null);
    }
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
      <div className="card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.75rem" }}>
          <h3 style={{ margin: 0 }}>Investigation Cases ({investigations.length})</h3>
          <button type="button" className="btn btn-secondary" onClick={onRefresh}>
            Refresh
          </button>
        </div>

        {(error || actionErr) && (
          <div className="alert alert-error" role="alert" style={{ marginBottom: "0.75rem" }}>
            {actionErr || error}
          </div>
        )}

        {loading ? (
          <div role="status" style={{ color: "var(--muted)" }}>
            Loading investigations...
          </div>
        ) : investigations.length === 0 ? (
          <div style={{ color: "var(--muted)" }}>
            No investigation cases open. Inspect any flagged transaction to create a case.
          </div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Txn ID</th>
                  <th>Title</th>
                  <th>Priority</th>
                  <th>Status</th>
                  <th>Notes</th>
                </tr>
              </thead>
              <tbody>
                {investigations.map((inv) => (
                  <tr key={inv.id}>
                    <td>#{inv.id}</td>
                    <td>{inv.transaction_id}</td>
                    <td>{inv.title}</td>
                    <td>
                      <span className={`badge badge-${inv.priority.toUpperCase()}`}>
                        {inv.priority}
                      </span>
                    </td>
                    <td>
                      {canWrite ? (
                        <select
                          aria-label={`Status for investigation ${inv.id}`}
                          value={inv.status}
                          disabled={updatingId === inv.id}
                          onChange={(e) =>
                            void handleStatusChange(inv.id, e.target.value as InvestigationStatus)
                          }
                        >
                          {STATUS_OPTIONS.map((st) => (
                            <option key={st} value={st}>
                              {st}
                            </option>
                          ))}
                        </select>
                      ) : (
                        <span className="badge badge-info">{inv.status}</span>
                      )}
                    </td>
                    <td style={{ maxWidth: "340px", whiteSpace: "normal" }}>{inv.notes}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {(role === "analyst" || role === "admin") && (
        <div className="card">
          <h3>Recent Audit Trail</h3>
          {auditLogs.length === 0 ? (
            <div style={{ color: "var(--muted)" }}>No audit events recorded yet.</div>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Time</th>
                    <th>Actor</th>
                    <th>Action</th>
                    <th>Resource</th>
                  </tr>
                </thead>
                <tbody>
                  {auditLogs.slice(0, 15).map((log) => (
                    <tr key={log.id}>
                      <td>{new Date(log.created_at).toLocaleString()}</td>
                      <td>{log.actor_username}</td>
                      <td>{log.action}</td>
                      <td>
                        {log.resource_type}:{log.resource_id}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
