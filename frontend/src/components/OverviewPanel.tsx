import type { AnalyticsOverview } from "../types/api";

interface OverviewPanelProps {
  overview: AnalyticsOverview | null;
  loading: boolean;
  error: string | null;
  onRetry: () => void;
}

const LEVEL_COLORS: Record<string, string> = {
  LOW: "var(--low)",
  MEDIUM: "var(--medium)",
  HIGH: "var(--high)",
  CRITICAL: "var(--critical)",
};

export function OverviewPanel({ overview, loading, error, onRetry }: OverviewPanelProps) {
  if (loading && !overview) {
    return (
      <div className="card" role="status">
        Loading surveillance overview...
      </div>
    );
  }

  if (error) {
    return (
      <div className="card">
        <div className="alert alert-error" role="alert">
          {error}
        </div>
        <button className="btn btn-secondary" style={{ marginTop: "0.75rem" }} onClick={onRetry}>
          Retry
        </button>
      </div>
    );
  }

  if (!overview) {
    return <div className="card">No analytics available yet.</div>;
  }

  const maxBucket = Math.max(1, ...overview.risk_distribution.map((r) => r.count));
  const testHybrid = overview.evaluation_summary?.held_out_test?.hybrid_engine;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
      <div className="grid-4">
        <div className="card">
          <div className="kpi-label">Analyzed Trades</div>
          <div className="kpi-value">{overview.total_transactions}</div>
          <div className="kpi-sub">Unified live + CSV ingestion</div>
        </div>
        <div className="card">
          <div className="kpi-label">Flagged Anomalies</div>
          <div className="kpi-value">{overview.anomaly_count}</div>
          <div className="kpi-sub">{(overview.anomaly_rate * 100).toFixed(1)}% anomaly rate</div>
        </div>
        <div className="card">
          <div className="kpi-label">Avg Hybrid Score</div>
          <div className="kpi-value">{overview.avg_hybrid_score.toFixed(1)}</div>
          <div className="kpi-sub">0-100 calibrated scale</div>
        </div>
        <div className="card">
          <div className="kpi-label">Open Investigations</div>
          <div className="kpi-value">{overview.open_investigations}</div>
          <div className="kpi-sub">Active analyst cases</div>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <h3>Risk Distribution</h3>
          {overview.total_transactions === 0 ? (
            <p style={{ color: "var(--muted)" }}>
              No transactions analyzed yet. Submit a live trade or upload a CSV batch to populate risk distribution.
            </p>
          ) : (
            overview.risk_distribution.map((bucket) => (
              <div className="bar-row" key={bucket.risk_level}>
                <span style={{ width: "80px", fontSize: "0.82rem" }}>{bucket.risk_level}</span>
                <div className="bar-track">
                  <div
                    className="bar-fill"
                    style={{
                      width: `${Math.round((bucket.count / maxBucket) * 100)}%`,
                      background: LEVEL_COLORS[bucket.risk_level] ?? "var(--accent)",
                    }}
                  />
                </div>
                <span style={{ width: "36px", textAlign: "right", fontWeight: 600 }}>
                  {bucket.count}
                </span>
              </div>
            ))
          )}
        </div>

        <div className="card">
          <h3>AI Model &amp; Held-Out Benchmark</h3>
          <p style={{ marginTop: 0, color: "var(--muted)", fontSize: "0.88rem" }}>
            Model: <strong>{overview.model_metadata?.model_version ?? "iforest-v1.0.0"}</strong> (offline Isolation Forest + deterministic rules)
          </p>
          {testHybrid ? (
            <div className="grid-2" style={{ gap: "0.6rem" }}>
              <div>
                <div className="kpi-label">Held-Out Precision</div>
                <strong>{(testHybrid.precision * 100).toFixed(1)}%</strong>
              </div>
              <div>
                <div className="kpi-label">Held-Out Recall</div>
                <strong>{(testHybrid.recall * 100).toFixed(1)}%</strong>
              </div>
              <div>
                <div className="kpi-label">Held-Out F1</div>
                <strong>{(testHybrid.f1 * 100).toFixed(1)}%</strong>
              </div>
              <div>
                <div className="kpi-label">False Positive Rate</div>
                <strong>{(testHybrid.false_positive_rate * 100).toFixed(2)}%</strong>
              </div>
            </div>
          ) : (
            <p style={{ color: "var(--muted)" }}>Evaluation report not found.</p>
          )}

          {overview.top_triggered_rules.length > 0 && (
            <div style={{ marginTop: "1rem" }}>
              <div className="kpi-label" style={{ marginBottom: "0.4rem" }}>
                Top Triggered Rules
              </div>
              <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem" }}>
                {overview.top_triggered_rules.map((r) => (
                  <span className="badge badge-info" key={r.code}>
                    {r.code} ({r.count})
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
