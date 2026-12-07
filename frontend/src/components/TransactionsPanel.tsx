import { api } from "../api/client";
import type { Transaction } from "../types/api";

interface TransactionsPanelProps {
  transactions: Transaction[];
  total: number;
  loading: boolean;
  error: string | null;
  riskFilter: string;
  anomalyFilter: string;
  sourceFilter: string;
  search: string;
  includeSimulated?: boolean;
  offset?: number;
  limit?: number;
  onRiskFilterChange: (v: string) => void;
  onAnomalyFilterChange: (v: string) => void;
  onSourceFilterChange: (v: string) => void;
  onSearchChange: (v: string) => void;
  onIncludeSimulatedChange?: (v: boolean) => void;
  onPageChange?: (nextOffset: number) => void;
  onRefresh: () => void;
  onSelectTransaction: (txn: Transaction) => void;
}

export function TransactionsPanel({
  transactions,
  total,
  loading,
  error,
  riskFilter,
  anomalyFilter,
  sourceFilter,
  search,
  includeSimulated = false,
  offset = 0,
  limit = 50,
  onRiskFilterChange,
  onAnomalyFilterChange,
  onSourceFilterChange,
  onSearchChange,
  onIncludeSimulatedChange,
  onPageChange,
  onRefresh,
  onSelectTransaction,
}: TransactionsPanelProps) {
  const startIdx = total === 0 ? 0 : offset + 1;
  const endIdx = Math.min(total, offset + transactions.length);

  return (
    <div className="card" data-tour="transactions-table">
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "space-between",
          alignItems: "center",
          gap: "0.75rem",
          marginBottom: "1rem",
        }}
      >
        <div>
          <h3 style={{ margin: 0 }}>
            Transaction History (<span className="num">{total.toLocaleString()}</span>)
          </h3>
          <div style={{ fontSize: "0.78rem", color: "var(--text-muted)", marginTop: "0.15rem" }}>
            {includeSimulated
              ? "Showing production and [SIM] simulated runs"
              : "Production ledger view · [SIM] transactions hidden by default"}
          </div>
        </div>
        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem" }}>
          <button type="button" className="btn btn-secondary" onClick={onRefresh}>
            Refresh
          </button>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => {
              void api.downloadExportCsv(includeSimulated);
            }}
          >
            Export CSV
          </button>
        </div>
      </div>

      <div className="form-grid" style={{ marginBottom: "0.75rem" }}>
        <div className="field">
          <label htmlFor="filter-search">Search ID / Account / Symbol</label>
          <input
            id="filter-search"
            placeholder="Search..."
            value={search}
            onChange={(e) => onSearchChange(e.target.value)}
          />
        </div>
        <div className="field">
          <label htmlFor="filter-risk">Risk Level</label>
          <select
            id="filter-risk"
            value={riskFilter}
            onChange={(e) => onRiskFilterChange(e.target.value)}
          >
            <option value="ALL">All Levels</option>
            <option value="CRITICAL">CRITICAL</option>
            <option value="HIGH">HIGH</option>
            <option value="MEDIUM">MEDIUM</option>
            <option value="LOW">LOW</option>
          </select>
        </div>
        <div className="field">
          <label htmlFor="filter-anomaly">Anomaly Status</label>
          <select
            id="filter-anomaly"
            value={anomalyFilter}
            onChange={(e) => onAnomalyFilterChange(e.target.value)}
          >
            <option value="ALL">All Trades</option>
            <option value="true">Anomalies Only</option>
            <option value="false">Normal Only</option>
          </select>
        </div>
        <div className="field">
          <label htmlFor="filter-source">Ingestion Source</label>
          <select
            id="filter-source"
            value={sourceFilter}
            onChange={(e) => onSourceFilterChange(e.target.value)}
          >
            <option value="ALL">All Sources</option>
            <option value="live">Live API</option>
            <option value="csv">CSV Upload</option>
          </select>
        </div>
      </div>

      {onIncludeSimulatedChange && (
        <label
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: "0.45rem",
            fontSize: "0.84rem",
            color: "var(--text-secondary)",
            marginBottom: "0.9rem",
            cursor: "pointer",
          }}
        >
          <input
            type="checkbox"
            checked={includeSimulated}
            onChange={(e) => onIncludeSimulatedChange(e.target.checked)}
          />
          Include simulated [SIM] trades
        </label>
      )}

      {error && (
        <div className="alert alert-error" role="alert" style={{ marginBottom: "0.75rem" }}>
          {error}
        </div>
      )}

      {loading ? (
        <div role="status" style={{ padding: "1rem 0", color: "var(--text-muted)" }}>
          Loading transactions...
        </div>
      ) : transactions.length === 0 ? (
        <div style={{ padding: "1.25rem 0", color: "var(--text-muted)" }}>
          No transactions match the selected filters.
        </div>
      ) : (
        <>
          <div className="desktop-table-only">
            <div className="table-wrap" tabIndex={0}>
              <table>
                <thead>
                  <tr>
                    <th>Trade ID</th>
                    <th>Account</th>
                    <th>Symbol</th>
                    <th>Notional</th>
                    <th>ML</th>
                    <th>Rules</th>
                    <th>Hybrid</th>
                    <th>Risk</th>
                    <th>Source</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {transactions.map((txn) => (
                    <tr key={txn.id}>
                      <td>
                        <div
                          style={{
                            display: "flex",
                            alignItems: "center",
                            gap: "0.4rem",
                            flexWrap: "wrap",
                          }}
                        >
                          <span>{txn.external_trade_id}</span>
                          {txn.is_simulated && <span className="badge badge-sim">SIM</span>}
                        </div>
                      </td>
                      <td>{txn.account_id}</td>
                      <td>
                        {txn.symbol} ({txn.side})
                      </td>
                      <td className="num">${txn.notional_value.toLocaleString()}</td>
                      <td className="num">{txn.ml_score.toFixed(1)}</td>
                      <td className="num">{txn.rule_score.toFixed(1)}</td>
                      <td className="num">
                        <strong>{txn.hybrid_score.toFixed(1)}</strong>
                      </td>
                      <td>
                        <span className={`badge badge-${txn.risk_level}`}>{txn.risk_level}</span>
                      </td>
                      <td>{txn.source}</td>
                      <td>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => onSelectTransaction(txn)}
                        >
                          Inspect
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="mobile-cards-only">
            {transactions.map((txn) => (
              <div className="card-subtle" key={txn.id}>
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "flex-start",
                    gap: "0.5rem",
                  }}
                >
                  <div>
                    <strong style={{ fontSize: "0.9rem" }}>{txn.external_trade_id}</strong>
                    <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
                      {txn.account_id} · {txn.symbol} ({txn.side}) · {txn.source}
                    </div>
                  </div>
                  <div style={{ display: "flex", gap: "0.3rem", flexWrap: "wrap" }}>
                    {txn.is_simulated && <span className="badge badge-sim">SIM</span>}
                    <span className={`badge badge-${txn.risk_level}`}>{txn.risk_level}</span>
                  </div>
                </div>
                <div
                  style={{
                    display: "grid",
                    gridTemplateColumns: "repeat(4, minmax(0, 1fr))",
                    gap: "0.4rem",
                    marginTop: "0.6rem",
                    fontSize: "0.78rem",
                  }}
                >
                  <div>
                    <div style={{ color: "var(--text-muted)" }}>Notional</div>
                    <strong className="num">${txn.notional_value.toLocaleString()}</strong>
                  </div>
                  <div>
                    <div style={{ color: "var(--text-muted)" }}>ML</div>
                    <strong className="num">{txn.ml_score.toFixed(1)}</strong>
                  </div>
                  <div>
                    <div style={{ color: "var(--text-muted)" }}>Rules</div>
                    <strong className="num">{txn.rule_score.toFixed(1)}</strong>
                  </div>
                  <div>
                    <div style={{ color: "var(--text-muted)" }}>Hybrid</div>
                    <strong className="num">{txn.hybrid_score.toFixed(1)}</strong>
                  </div>
                </div>
                <button
                  type="button"
                  className="btn btn-secondary"
                  style={{ width: "100%", marginTop: "0.65rem" }}
                  onClick={() => onSelectTransaction(txn)}
                >
                  Inspect
                </button>
              </div>
            ))}
          </div>

          {onPageChange && total > limit && (
            <div
              style={{
                display: "flex",
                flexWrap: "wrap",
                justifyContent: "space-between",
                alignItems: "center",
                gap: "0.6rem",
                marginTop: "0.9rem",
              }}
            >
              <span className="num" style={{ fontSize: "0.82rem", color: "var(--text-muted)" }}>
                Showing {startIdx}–{endIdx} of {total.toLocaleString()}
              </span>
              <div style={{ display: "flex", gap: "0.45rem" }}>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  disabled={offset === 0}
                  onClick={() => onPageChange(Math.max(0, offset - limit))}
                >
                  Previous
                </button>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  disabled={offset + limit >= total}
                  onClick={() => onPageChange(offset + limit)}
                >
                  Next
                </button>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
