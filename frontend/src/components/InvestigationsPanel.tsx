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
  const [statusFilter, setStatusFilter] = useState<string>("ALL");
  const [editingId, setEditingId] = useState<number | null>(null);
  const [draftNotes, setDraftNotes] = useState("");
  const [actionErr, setActionErr] = useState<string | null>(null);

  const visibleCases =
    statusFilter === "ALL"
      ? investigations
      : investigations.filter((inv) => inv.status === statusFilter);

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

  async function handleSaveNotes(invId: number) {
    setActionErr(null);
    setUpdatingId(invId);
    try {
      await api.updateInvestigation(invId, { notes: draftNotes });
      setEditingId(null);
      onRefresh();
    } catch (err) {
      setActionErr(err instanceof Error ? err.message : "Failed to save notes");
    } finally {
      setUpdatingId(null);
    }
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
      <div className="card" data-tour="investigations-card">
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            justifyContent: "space-between",
            alignItems: "center",
            gap: "0.75rem",
            marginBottom: "0.75rem",
          }}
        >
          <h3 style={{ margin: 0 }}>Investigation Cases ({visibleCases.length})</h3>
          <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", flexWrap: "wrap" }}>
            <label
              htmlFor="inv-status-filter"
              style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}
            >
              Filter
            </label>
            <select
              id="inv-status-filter"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              style={{
                background: "var(--bg-surface-2)",
                border: "1px solid var(--border-subtle)",
                borderRadius: 7,
                padding: "0.35rem 0.55rem",
                color: "var(--text-primary)",
                fontSize: "0.84rem",
              }}
            >
              <option value="ALL">All Statuses</option>
              {STATUS_OPTIONS.map((st) => (
                <option key={st} value={st}>
                  {st}
                </option>
              ))}
            </select>
            <button type="button" className="btn btn-secondary btn-sm" onClick={onRefresh}>
              Refresh
            </button>
          </div>
        </div>

        {(error || actionErr) && (
          <div className="alert alert-error" role="alert" style={{ marginBottom: "0.75rem" }}>
            {actionErr || error}
          </div>
        )}

        {loading ? (
          <div role="status" style={{ color: "var(--text-muted)" }}>
            Loading investigations...
          </div>
        ) : visibleCases.length === 0 ? (
          <div style={{ color: "var(--text-muted)" }}>
            No investigation cases match the current view. Inspect any flagged transaction to create
            a case.
          </div>
        ) : (
          <>
            <div className="desktop-table-only">
              <div className="table-wrap" tabIndex={0}>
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
                    {visibleCases.map((inv) => (
                      <tr key={inv.id}>
                        <td className="num">#{inv.id}</td>
                        <td className="num">{inv.transaction_id}</td>
                        <td>
                          <div
                            style={{
                              display: "flex",
                              alignItems: "center",
                              gap: "0.4rem",
                              flexWrap: "wrap",
                            }}
                          >
                            <span>{inv.title}</span>
                            {inv.is_simulated && <span className="badge badge-sim">SIM</span>}
                          </div>
                        </td>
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
                                void handleStatusChange(
                                  inv.id,
                                  e.target.value as InvestigationStatus,
                                )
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
                        <td style={{ maxWidth: "360px", whiteSpace: "normal" }}>
                          {editingId === inv.id ? (
                            <div
                              style={{ display: "flex", flexDirection: "column", gap: "0.4rem" }}
                            >
                              <textarea
                                aria-label={`Notes for investigation ${inv.id}`}
                                rows={2}
                                value={draftNotes}
                                onChange={(e) => setDraftNotes(e.target.value)}
                              />
                              <div style={{ display: "flex", gap: "0.4rem" }}>
                                <button
                                  type="button"
                                  className="btn btn-sm"
                                  disabled={updatingId === inv.id}
                                  onClick={() => void handleSaveNotes(inv.id)}
                                >
                                  Save Notes
                                </button>
                                <button
                                  type="button"
                                  className="btn btn-secondary btn-sm"
                                  onClick={() => setEditingId(null)}
                                >
                                  Cancel
                                </button>
                              </div>
                            </div>
                          ) : (
                            <div
                              style={{
                                display: "flex",
                                justifyContent: "space-between",
                                alignItems: "flex-start",
                                gap: "0.5rem",
                              }}
                            >
                              <span>{inv.notes}</span>
                              {canWrite && (
                                <button
                                  type="button"
                                  className="btn btn-secondary btn-sm"
                                  onClick={() => {
                                    setEditingId(inv.id);
                                    setDraftNotes(inv.notes);
                                  }}
                                >
                                  Edit
                                </button>
                              )}
                            </div>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="mobile-cards-only">
              {visibleCases.map((inv) => (
                <div className="card-subtle" key={inv.id}>
                  <div
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "flex-start",
                      gap: "0.5rem",
                    }}
                  >
                    <div>
                      <strong>
                        #{inv.id} · {inv.title}
                      </strong>
                      <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
                        Transaction #{inv.transaction_id}
                      </div>
                    </div>
                    <div style={{ display: "flex", gap: "0.3rem", flexWrap: "wrap" }}>
                      {inv.is_simulated && <span className="badge badge-sim">SIM</span>}
                      <span className={`badge badge-${inv.priority.toUpperCase()}`}>
                        {inv.priority}
                      </span>
                    </div>
                  </div>
                  <p
                    style={{
                      margin: "0.5rem 0",
                      fontSize: "0.84rem",
                      color: "var(--text-secondary)",
                    }}
                  >
                    {inv.notes}
                  </p>
                  {canWrite && (
                    <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
                      <select
                        aria-label={`Mobile status for investigation ${inv.id}`}
                        value={inv.status}
                        disabled={updatingId === inv.id}
                        style={{ flex: 1, minHeight: 44 }}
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
                    </div>
                  )}
                </div>
              ))}
            </div>
          </>
        )}
      </div>

      {(role === "analyst" || role === "admin") && (
        <div className="card" data-tour="audit-log-card">
          <h3>Recent Audit Trail</h3>
          {auditLogs.length === 0 ? (
            <div style={{ color: "var(--text-muted)" }}>No audit events recorded yet.</div>
          ) : (
            <div className="table-wrap" tabIndex={0}>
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
