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
  onRiskFilterChange: (v: string) => void;
  onAnomalyFilterChange: (v: string) => void;
  onSourceFilterChange: (v: string) => void;
  onSearchChange: (v: string) => void;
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
  onRiskFilterChange,
  onAnomalyFilterChange,
  onSourceFilterChange,
  onSearchChange,
  onRefresh,
  onSelectTransaction,
}: TransactionsPanelProps) {
  return (
    <div className="card">
      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", gap: "0.75rem", marginBottom: "1rem" }}>
        <h3 style={{ margin: 0 }}>Transaction History ({total})</h3>
        <div style={{ display: "flex", gap: "0.5rem" }}>
          <button type="button" className="btn btn-secondary" onClick={onRefresh}>
            Refresh
          </button>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => {
              void api.downloadExportCsv();
            }}
          >
            Export CSV
          </button>
        </div>
      </div>

      <div className="form-grid" style={{ marginBottom: "1rem" }}>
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
          <select id="filter-risk" value={riskFilter} onChange={(e) => onRiskFilterChange(e.target.value)}>
            <option value="ALL">All Levels</option>
            <option value="CRITICAL">CRITICAL</option>
            <option value="HIGH">HIGH</option>
            <option value="MEDIUM">MEDIUM</option>
            <option value="LOW">LOW</option>
          </select>
        </div>
        <div className="field">
          <label htmlFor="filter-anomaly">Anomaly Status</label>
          <select id="filter-anomaly" value={anomalyFilter} onChange={(e) => onAnomalyFilterChange(e.target.value)}>
            <option value="ALL">All Trades</option>
            <option value="true">Anomalies Only</option>
            <option value="false">Normal Only</option>
          </select>
        </div>
        <div className="field">
          <label htmlFor="filter-source">Ingestion Source</label>
          <select id="filter-source" value={sourceFilter} onChange={(e) => onSourceFilterChange(e.target.value)}>
            <option value="ALL">All Sources</option>
            <option value="live">Live API</option>
            <option value="csv">CSV Upload</option>
          </select>
        </div>
      </div>

      {error && (
        <div className="alert alert-error" role="alert" style={{ marginBottom: "0.75rem" }}>
          {error}
        </div>
      )}

      {loading ? (
        <div role="status" style={{ padding: "1rem 0", color: "var(--muted)" }}>
          Loading transactions...
        </div>
      ) : transactions.length === 0 ? (
        <div style={{ padding: "1.25rem 0", color: "var(--muted)" }}>
          No transactions match the selected filters.
        </div>
      ) : (
        <div className="table-wrap">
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
                  <td>{txn.external_trade_id}</td>
                  <td>{txn.account_id}</td>
                  <td>
                    {txn.symbol} ({txn.side})
                  </td>
                  <td>${txn.notional_value.toLocaleString()}</td>
                  <td>{txn.ml_score.toFixed(1)}</td>
                  <td>{txn.rule_score.toFixed(1)}</td>
                  <td>
                    <strong>{txn.hybrid_score.toFixed(1)}</strong>
                  </td>
                  <td>
                    <span className={`badge badge-${txn.risk_level}`}>{txn.risk_level}</span>
                  </td>
                  <td>{txn.source}</td>
                  <td>
                    <button
                      type="button"
                      className="btn btn-secondary"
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
      )}
    </div>
  );
}
