import { useState, type FormEvent } from "react";
import { api } from "../api/client";
import type { CsvUploadResponse, LiveTradeInput, Role, Transaction } from "../types/api";

interface IngestPanelProps {
  role: Role;
  onDataChanged: () => void;
  onInspectTransaction: (txn: Transaction) => void;
}

function makeDefaultTrade(anomalous: boolean): LiveTradeInput {
  const uniqueSuffix = Date.now().toString().slice(-6);
  if (anomalous) {
    return {
      external_trade_id: `LIVE-ANOM-${uniqueSuffix}`,
      account_id: "ACC-777",
      symbol: "NVDA",
      asset_class: "EQUITY",
      side: "SELL",
      quantity: 8500,
      price: 162,
      reference_price: 140,
      counterparty: "CP-OFFSHORE",
      jurisdiction: "CAY",
      trade_timestamp: new Date("2026-06-01T02:15:00Z").toISOString(),
      velocity_1h: 28,
      order_to_trade_ratio: 24,
      counterparty_risk: 0.89,
      self_trade_ratio: 0.65,
    };
  }
  return {
    external_trade_id: `LIVE-NORM-${uniqueSuffix}`,
    account_id: "ACC-104",
    symbol: "AAPL",
    asset_class: "EQUITY",
    side: "BUY",
    quantity: 45,
    price: 225,
    reference_price: 224.8,
    counterparty: "DIRECT_MARKET",
    jurisdiction: "US",
    trade_timestamp: new Date("2026-06-01T15:00:00Z").toISOString(),
    velocity_1h: 2,
    order_to_trade_ratio: 1.4,
    counterparty_risk: 0.12,
    self_trade_ratio: 0.01,
  };
}

export function IngestPanel({ role, onDataChanged, onInspectTransaction }: IngestPanelProps) {
  const canWrite = role === "analyst" || role === "admin";
  const [form, setForm] = useState<LiveTradeInput>(() => makeDefaultTrade(false));
  const [submitting, setSubmitting] = useState(false);
  const [liveResult, setLiveResult] = useState<Transaction | null>(null);
  const [liveError, setLiveError] = useState<string | null>(null);

  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [csvResult, setCsvResult] = useState<CsvUploadResponse | null>(null);
  const [csvError, setCsvError] = useState<string | null>(null);

  async function handleLiveSubmit(e: FormEvent) {
    e.preventDefault();
    setLiveError(null);
    setSubmitting(true);
    try {
      const txn = await api.ingestLiveTrade(form);
      setLiveResult(txn);
      onDataChanged();
    } catch (err) {
      setLiveError(err instanceof Error ? err.message : "Live trade submission failed");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleCsvUpload(e: FormEvent) {
    e.preventDefault();
    if (!csvFile) return;
    setCsvError(null);
    setUploading(true);
    try {
      const res = await api.uploadCsv(csvFile);
      setCsvResult(res);
      onDataChanged();
    } catch (err) {
      setCsvError(err instanceof Error ? err.message : "CSV upload failed");
    } finally {
      setUploading(false);
    }
  }

  if (!canWrite) {
    return (
      <div className="card">
        <div className="alert alert-info">
          Your role (<strong>{role}</strong>) has read-only permissions. Live ingestion and CSV
          uploads require an analyst or admin account.
        </div>
      </div>
    );
  }

  return (
    <div className="grid-2">
      <div className="card">
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            gap: "0.5rem",
            marginBottom: "0.75rem",
          }}
        >
          <h3 style={{ margin: 0 }}>Live Trade Ingestion</h3>
          <div style={{ display: "flex", gap: "0.4rem" }}>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setForm(makeDefaultTrade(false))}
            >
              Normal Preset
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setForm(makeDefaultTrade(true))}
            >
              Suspicious Preset
            </button>
          </div>
        </div>

        {liveError && (
          <div className="alert alert-error" role="alert" style={{ marginBottom: "0.75rem" }}>
            {liveError}
          </div>
        )}

        <form onSubmit={handleLiveSubmit}>
          <div className="form-grid">
            <div className="field">
              <label htmlFor="trade-id">External Trade ID</label>
              <input
                id="trade-id"
                required
                value={form.external_trade_id}
                onChange={(e) => setForm({ ...form, external_trade_id: e.target.value })}
              />
            </div>
            <div className="field">
              <label htmlFor="account-id">Account ID</label>
              <input
                id="account-id"
                required
                value={form.account_id}
                onChange={(e) => setForm({ ...form, account_id: e.target.value })}
              />
            </div>
            <div className="field">
              <label htmlFor="symbol">Symbol</label>
              <input
                id="symbol"
                required
                value={form.symbol}
                onChange={(e) => setForm({ ...form, symbol: e.target.value })}
              />
            </div>
            <div className="field">
              <label htmlFor="side">Side</label>
              <select
                id="side"
                value={form.side}
                onChange={(e) => setForm({ ...form, side: e.target.value as "BUY" | "SELL" })}
              >
                <option value="BUY">BUY</option>
                <option value="SELL">SELL</option>
              </select>
            </div>
            <div className="field">
              <label htmlFor="quantity">Quantity</label>
              <input
                id="quantity"
                type="number"
                step="any"
                min="0.0001"
                required
                value={form.quantity}
                onChange={(e) => setForm({ ...form, quantity: Number(e.target.value) })}
              />
            </div>
            <div className="field">
              <label htmlFor="price">Execution Price</label>
              <input
                id="price"
                type="number"
                step="any"
                min="0.0001"
                required
                value={form.price}
                onChange={(e) => setForm({ ...form, price: Number(e.target.value) })}
              />
            </div>
            <div className="field">
              <label htmlFor="ref-price">Reference Price</label>
              <input
                id="ref-price"
                type="number"
                step="any"
                min="0.0001"
                value={form.reference_price ?? form.price}
                onChange={(e) => setForm({ ...form, reference_price: Number(e.target.value) })}
              />
            </div>
            <div className="field">
              <label htmlFor="jurisdiction">Jurisdiction</label>
              <input
                id="jurisdiction"
                required
                value={form.jurisdiction}
                onChange={(e) => setForm({ ...form, jurisdiction: e.target.value })}
              />
            </div>
            <div className="field">
              <label htmlFor="velocity">1h Velocity</label>
              <input
                id="velocity"
                type="number"
                min="0"
                value={form.velocity_1h}
                onChange={(e) => setForm({ ...form, velocity_1h: Number(e.target.value) })}
              />
            </div>
            <div className="field">
              <label htmlFor="ott">Order-to-Trade Ratio</label>
              <input
                id="ott"
                type="number"
                step="0.1"
                min="1"
                value={form.order_to_trade_ratio}
                onChange={(e) => setForm({ ...form, order_to_trade_ratio: Number(e.target.value) })}
              />
            </div>
            <div className="field">
              <label htmlFor="cp-risk">Counterparty Risk (0-1)</label>
              <input
                id="cp-risk"
                type="number"
                step="0.01"
                min="0"
                max="1"
                value={form.counterparty_risk}
                onChange={(e) => setForm({ ...form, counterparty_risk: Number(e.target.value) })}
              />
            </div>
            <div className="field">
              <label htmlFor="wash-ratio">Self-Trade Ratio (0-1)</label>
              <input
                id="wash-ratio"
                type="number"
                step="0.01"
                min="0"
                max="1"
                value={form.self_trade_ratio}
                onChange={(e) => setForm({ ...form, self_trade_ratio: Number(e.target.value) })}
              />
            </div>
          </div>

          <div style={{ marginTop: "1rem" }}>
            <button className="btn" type="submit" disabled={submitting}>
              {submitting ? "Analyzing..." : "Submit Live Trade"}
            </button>
          </div>
        </form>

        {liveResult && (
          <div className="card" style={{ marginTop: "1rem", background: "var(--surface-2)" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <strong>{liveResult.external_trade_id}</strong>
              <span className={`badge badge-${liveResult.risk_level}`}>
                {liveResult.risk_level}
              </span>
            </div>
            <p style={{ margin: "0.4rem 0", fontSize: "0.88rem" }}>
              {liveResult.explanations_json.summary}
            </p>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => onInspectTransaction(liveResult)}
            >
              Inspect Explanation
            </button>
          </div>
        )}
      </div>

      <div className="card">
        <h3>CSV Batch Upload</h3>
        <p style={{ color: "var(--muted)", fontSize: "0.88rem" }}>
          Upload a CSV containing{" "}
          <code>external_trade_id, account_id, symbol, side, quantity, price, trade_timestamp</code>{" "}
          (and optional risk attributes). Each row is scored independently via the same analysis
          service.
        </p>

        {csvError && (
          <div className="alert alert-error" role="alert" style={{ marginBottom: "0.75rem" }}>
            {csvError}
          </div>
        )}

        <form
          onSubmit={handleCsvUpload}
          style={{ display: "flex", flexDirection: "column", gap: "0.85rem" }}
        >
          <div className="field">
            <label htmlFor="csv-upload-input">Select CSV File</label>
            <input
              id="csv-upload-input"
              type="file"
              accept=".csv,text/csv"
              onChange={(e) => setCsvFile(e.target.files?.[0] ?? null)}
            />
          </div>
          <div>
            <button className="btn" type="submit" disabled={!csvFile || uploading}>
              {uploading ? "Processing CSV..." : "Upload & Analyze CSV"}
            </button>
          </div>
        </form>

        {csvResult && (
          <div className="card" style={{ marginTop: "1rem", background: "var(--surface-2)" }}>
            <h4 style={{ marginTop: 0 }}>Batch Result: {csvResult.filename}</h4>
            <div style={{ display: "flex", flexWrap: "wrap", gap: "0.75rem", fontSize: "0.88rem" }}>
              <span>
                Rows: <strong>{csvResult.total_rows}</strong>
              </span>
              <span>
                Inserted: <strong>{csvResult.inserted_count}</strong>
              </span>
              <span>
                Anomalies: <strong>{csvResult.anomaly_count}</strong>
              </span>
              <span>
                Duplicates skipped: <strong>{csvResult.skipped_duplicates}</strong>
              </span>
              <span>
                Invalid rows: <strong>{csvResult.failed_count}</strong>
              </span>
            </div>
            {csvResult.errors.length > 0 && (
              <ul
                style={{
                  marginTop: "0.6rem",
                  paddingLeft: "1.2rem",
                  color: "#fca5a5",
                  fontSize: "0.82rem",
                }}
              >
                {csvResult.errors.slice(0, 8).map((err) => (
                  <li key={`${err.row_number}-${err.reason}`}>
                    Row {err.row_number} ({err.external_trade_id ?? "unknown"}): {err.reason}
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
