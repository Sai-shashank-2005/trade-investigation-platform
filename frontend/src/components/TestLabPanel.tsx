import { useCallback, useEffect, useState, type ChangeEvent, type FormEvent } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Download,
  FileSpreadsheet,
  Table,
  Upload,
} from "lucide-react";
import { api } from "../api/client";
import type { CsvUploadResponse, Role, TestLabCatalog, Transaction } from "../types/api";

interface TestLabPanelProps {
  role: Role;
  onDataChanged: () => void;
  onInspectTransaction: (txn: Transaction) => void;
  onViewSimulatedTransactions: () => void;
  onNotify: (kind: "info" | "success" | "error", msg: string) => void;
}

interface CsvPreviewInfo {
  filename: string;
  sizeBytes: number;
  rowCount: number;
  headers: string[];
  missingRequired: string[];
  warnings: string[];
  validToUpload: boolean;
}

const REQUIRED_COLS = [
  "external_trade_id",
  "account_id",
  "symbol",
  "side",
  "quantity",
  "price",
  "trade_timestamp",
];

function analyzeCsvText(filename: string, sizeBytes: number, text: string): CsvPreviewInfo {
  const warnings: string[] = [];
  if (!filename.toLowerCase().endsWith(".csv")) {
    warnings.push("Filename must end with .csv");
  }
  if (sizeBytes > 5 * 1024 * 1024) {
    warnings.push("File exceeds 5 MB upload ceiling and will be rejected (HTTP 413).");
  }
  if (text.includes("\0")) {
    warnings.push("File contains NUL bytes and will be rejected (HTTP 400).");
  }
  const lines = text
    .replace(/^\uFEFF/, "")
    .split(/\r?\n/)
    .filter((l) => l.trim().length > 0);
  if (lines.length === 0) {
    return {
      filename,
      sizeBytes,
      rowCount: 0,
      headers: [],
      missingRequired: REQUIRED_COLS,
      warnings: [...warnings, "CSV appears empty."],
      validToUpload: false,
    };
  }
  const headers = lines[0].split(",").map((h) => h.trim());
  const headerSet = new Set(headers);
  if (headers.length !== headerSet.size) {
    warnings.push("Duplicate header column names detected (backend rejects with HTTP 400).");
  }
  const missingRequired = REQUIRED_COLS.filter((col) => !headerSet.has(col));
  if (missingRequired.length > 0) {
    warnings.push(`Missing required columns: ${missingRequired.join(", ")}`);
  }
  const rowCount = Math.max(0, lines.length - 1);
  if (rowCount > 5000) {
    warnings.push("Detected > 5,000 rows; backend enforces a 5,000-row cap (HTTP 413).");
  }
  return {
    filename,
    sizeBytes,
    rowCount,
    headers,
    missingRequired,
    warnings,
    validToUpload: filename.toLowerCase().endsWith(".csv") && lines.length >= 1,
  };
}

export function TestLabPanel({
  role,
  onDataChanged,
  onInspectTransaction,
  onViewSimulatedTransactions,
  onNotify,
}: TestLabPanelProps) {
  const canWrite = role === "analyst" || role === "admin";
  const [catalog, setCatalog] = useState<TestLabCatalog | null>(null);
  const [loadingCatalog, setLoadingCatalog] = useState(true);
  const [showSchema, setShowSchema] = useState(false);

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<CsvPreviewInfo | null>(null);
  const [isolateAsSim, setIsolateAsSim] = useState(true);
  const [confirmed, setConfirmed] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState<CsvUploadResponse | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);

  const loadCatalog = useCallback(async () => {
    setLoadingCatalog(true);
    try {
      const data = await api.getTestLabDatasets();
      setCatalog(data);
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Failed to load Test Lab catalog");
    } finally {
      setLoadingCatalog(false);
    }
  }, [onNotify]);

  useEffect(() => {
    void loadCatalog();
  }, [loadCatalog]);

  async function handleDownload(datasetId: string, name: string) {
    try {
      await api.downloadTestLabDataset(datasetId);
      onNotify("success", `Downloaded ${name}`);
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Download failed");
    }
  }

  async function handleFileSelect(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0] ?? null;
    setSelectedFile(file);
    setUploadResult(null);
    setUploadError(null);
    setConfirmed(false);
    if (!file) {
      setPreview(null);
      return;
    }
    try {
      const sampleText = await file.slice(0, 600_000).text();
      setPreview(analyzeCsvText(file.name, file.size, sampleText));
    } catch {
      setPreview({
        filename: file.name,
        sizeBytes: file.size,
        rowCount: 0,
        headers: [],
        missingRequired: [],
        warnings: ["Could not preview file text locally."],
        validToUpload: true,
      });
    }
  }

  async function handleUpload(e: FormEvent) {
    e.preventDefault();
    if (!selectedFile || !canWrite) return;
    setUploading(true);
    setUploadError(null);
    try {
      const res = await api.uploadCsv(selectedFile, { is_simulated: isolateAsSim });
      setUploadResult(res);
      onDataChanged();
      onNotify(
        "success",
        `Processed ${res.total_rows} rows: ${res.inserted_count} inserted, ${res.anomaly_count} flagged.`,
      );
    } catch (err) {
      const msg = err instanceof Error ? err.message : "CSV upload failed";
      setUploadError(msg);
      onNotify("error", msg);
    } finally {
      setUploading(false);
    }
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
      <div className="alert alert-info">
        <span>
          <strong>Synthetic Test Lab:</strong>{" "}
          {catalog?.synthetic_disclosure ??
            "All downloadable datasets are deterministically generated synthetic records — never real financial accounts."}
        </span>
      </div>

      <div className="card" data-tour="testlab-datasets">
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            justifyContent: "space-between",
            alignItems: "center",
            gap: "0.75rem",
            marginBottom: "0.9rem",
          }}
        >
          <div>
            <h3 style={{ margin: 0, display: "flex", alignItems: "center", gap: "0.45rem" }}>
              <FileSpreadsheet size={18} /> Downloadable Synthetic Test Datasets
            </h3>
            <div style={{ fontSize: "0.82rem", color: "var(--text-muted)", marginTop: "0.2rem" }}>
              Deterministic CSV fixtures matching the backend upload contract (max{" "}
              {catalog?.limits.max_csv_rows.toLocaleString() ?? "5,000"} rows / 5 MB).
            </div>
          </div>

          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => setShowSchema((s) => !s)}
          >
            <Table size={14} /> {showSchema ? "Hide CSV Schema" : "View CSV Schema"}
          </button>
        </div>

        {loadingCatalog ? (
          <div role="status" style={{ color: "var(--text-muted)" }}>
            Loading synthetic datasets...
          </div>
        ) : (
          <div className="grid-3">
            {(catalog?.datasets ?? []).map((ds) => (
              <div
                key={ds.id}
                className="card-subtle"
                style={{
                  display: "flex",
                  flexDirection: "column",
                  justifyContent: "space-between",
                  gap: "0.65rem",
                }}
              >
                <div>
                  <div
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      gap: "0.4rem",
                      marginBottom: "0.35rem",
                    }}
                  >
                    <span className="badge badge-info">{ds.category}</span>
                    <span
                      className="num"
                      style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}
                    >
                      {ds.row_count} rows · seed {ds.seed}
                    </span>
                  </div>
                  <div style={{ fontWeight: 600, fontSize: "0.9rem", marginBottom: "0.25rem" }}>
                    {ds.name}
                  </div>
                  <p
                    style={{
                      margin: "0 0 0.45rem",
                      fontSize: "0.8rem",
                      color: "var(--text-muted)",
                    }}
                  >
                    {ds.description}
                  </p>
                  <div style={{ fontSize: "0.76rem", color: "var(--text-secondary)" }}>
                    <strong>Expected:</strong> {ds.expected_summary}
                  </div>
                </div>

                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() => void handleDownload(ds.id, ds.name)}
                >
                  <Download size={14} /> Download CSV
                </button>
              </div>
            ))}
          </div>
        )}

        {showSchema && catalog && (
          <div style={{ marginTop: "1rem" }}>
            <h4 style={{ margin: "0 0 0.5rem", fontSize: "0.9rem" }}>
              CSV Column Schema &amp; Data Dictionary
            </h4>
            <div className="table-wrap" tabIndex={0}>
              <table>
                <thead>
                  <tr>
                    <th>Column</th>
                    <th>Type / Values</th>
                    <th>Required</th>
                    <th>Description</th>
                    <th>Example</th>
                  </tr>
                </thead>
                <tbody>
                  {catalog.data_dictionary.map((col) => (
                    <tr key={col.column}>
                      <td>
                        <code>{col.column}</code>
                      </td>
                      <td style={{ fontSize: "0.8rem" }}>{col.type}</td>
                      <td>
                        <span className={`badge ${col.required ? "badge-HIGH" : "badge-LOW"}`}>
                          {col.required ? "Required" : "Optional"}
                        </span>
                      </td>
                      <td style={{ fontSize: "0.8rem" }}>{col.description}</td>
                      <td>
                        <code>{col.example}</code>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>

      <div className="card" data-tour="testlab-upload">
        <h3 style={{ display: "flex", alignItems: "center", gap: "0.45rem" }}>
          <Upload size={18} /> Pre-Upload Inspection &amp; CSV Ingestion
        </h3>

        {!canWrite ? (
          <div className="alert alert-info">
            Read-only role (<strong>{role}</strong>): you can inspect the schema and download all
            sample CSVs above. CSV ingestion requires an <strong>analyst</strong> or{" "}
            <strong>admin</strong> account.
          </div>
        ) : (
          <form
            onSubmit={handleUpload}
            style={{ display: "flex", flexDirection: "column", gap: "0.9rem" }}
          >
            <div className="form-grid">
              <div className="field">
                <label htmlFor="testlab-csv-input">
                  Select CSV file (.csv &lt;= 5 MB, &lt;= 5,000 rows)
                </label>
                <input
                  id="testlab-csv-input"
                  type="file"
                  accept=".csv,text/csv"
                  onChange={(e) => void handleFileSelect(e)}
                />
              </div>
            </div>

            {preview && (
              <div
                className="card-subtle"
                style={{ display: "flex", flexDirection: "column", gap: "0.55rem" }}
              >
                <div
                  style={{
                    display: "flex",
                    flexWrap: "wrap",
                    gap: "0.75rem",
                    alignItems: "center",
                    fontSize: "0.84rem",
                  }}
                >
                  <span>
                    <strong>File:</strong> {preview.filename}
                  </span>
                  <span className="num">
                    <strong>Size:</strong> {(preview.sizeBytes / 1024).toFixed(2)} KB
                  </span>
                  <span className="num">
                    <strong>Detected rows:</strong> {preview.rowCount}
                  </span>
                  <span
                    className={`badge ${preview.warnings.length === 0 ? "badge-LOW" : "badge-MEDIUM"}`}
                  >
                    {preview.warnings.length === 0
                      ? "Pre-check OK"
                      : `${preview.warnings.length} warning(s)`}
                  </span>
                </div>

                {preview.headers.length > 0 && (
                  <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
                    <strong>Mapped headers ({preview.headers.length}):</strong>{" "}
                    <code>{preview.headers.join(", ")}</code>
                  </div>
                )}

                {preview.warnings.map((w) => (
                  <div
                    key={w}
                    className="alert alert-warn"
                    style={{ padding: "0.45rem 0.65rem", fontSize: "0.8rem" }}
                  >
                    <AlertTriangle size={15} style={{ flexShrink: 0, marginTop: 2 }} />
                    <span>{w}</span>
                  </div>
                ))}

                <label
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: "0.5rem",
                    fontSize: "0.84rem",
                    cursor: "pointer",
                  }}
                >
                  <input
                    type="checkbox"
                    checked={isolateAsSim}
                    onChange={(e) => setIsolateAsSim(e.target.checked)}
                  />
                  <span>
                    Tag uploaded batch as isolated synthetic test data (<code>[SIM]</code>, excluded
                    from production KPIs)
                  </span>
                </label>

                <label
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: "0.5rem",
                    fontSize: "0.84rem",
                    cursor: "pointer",
                  }}
                >
                  <input
                    type="checkbox"
                    checked={confirmed}
                    onChange={(e) => setConfirmed(e.target.checked)}
                  />
                  <span>
                    I confirm submitting this file through the Trade Sentinel AI validation and
                    scoring pipeline.
                  </span>
                </label>
              </div>
            )}

            {uploadError && (
              <div className="alert alert-error" role="alert">
                {uploadError}
              </div>
            )}

            <div style={{ display: "flex", flexWrap: "wrap", gap: "0.65rem" }}>
              <button
                type="submit"
                className="btn"
                disabled={
                  uploading || !selectedFile || !confirmed || !(preview?.validToUpload ?? false)
                }
              >
                <Upload size={15} /> {uploading ? "Processing CSV..." : "Confirm & Analyze CSV"}
              </button>
              {uploadResult && (
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={onViewSimulatedTransactions}
                >
                  View Uploaded Transactions
                </button>
              )}
            </div>

            {uploadResult && (
              <div
                className="card-subtle"
                style={{ display: "flex", flexDirection: "column", gap: "0.65rem" }}
              >
                <div
                  style={{
                    display: "flex",
                    flexWrap: "wrap",
                    gap: "0.75rem",
                    alignItems: "center",
                    fontSize: "0.86rem",
                  }}
                >
                  <CheckCircle2 size={17} color="var(--low)" />
                  <strong>Batch Complete: {uploadResult.filename}</strong>
                  <span className="num">Received: {uploadResult.total_rows}</span>
                  <span className="num">Accepted: {uploadResult.inserted_count}</span>
                  <span className="num">Duplicates: {uploadResult.skipped_duplicates}</span>
                  <span className="num">Rejected: {uploadResult.failed_count}</span>
                  <span className="badge badge-CRITICAL num">
                    Flagged: {uploadResult.anomaly_count}
                  </span>
                </div>

                {uploadResult.errors.length > 0 && (
                  <div className="table-wrap" tabIndex={0}>
                    <table>
                      <thead>
                        <tr>
                          <th>CSV Row</th>
                          <th>Trade ID</th>
                          <th>Validation Error</th>
                        </tr>
                      </thead>
                      <tbody>
                        {uploadResult.errors.slice(0, 12).map((err) => (
                          <tr key={`${err.row_number}-${err.reason}`}>
                            <td className="num">{err.row_number}</td>
                            <td>
                              <code>{err.external_trade_id ?? "—"}</code>
                            </td>
                            <td>{err.reason}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}

                {uploadResult.results.length > 0 && (
                  <div className="table-wrap" tabIndex={0}>
                    <table>
                      <thead>
                        <tr>
                          <th>Trade ID</th>
                          <th>Symbol</th>
                          <th>Hybrid Score</th>
                          <th>Risk</th>
                          <th>Inspect</th>
                        </tr>
                      </thead>
                      <tbody>
                        {uploadResult.results.slice(0, 8).map((txn) => (
                          <tr key={txn.id}>
                            <td>
                              <code>{txn.external_trade_id}</code>
                            </td>
                            <td>{txn.symbol}</td>
                            <td className="num">{txn.hybrid_score.toFixed(1)}</td>
                            <td>
                              <span className={`badge badge-${txn.risk_level}`}>
                                {txn.risk_level}
                              </span>
                            </td>
                            <td>
                              <button
                                type="button"
                                className="btn btn-secondary btn-sm"
                                onClick={() => onInspectTransaction(txn)}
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
            )}
          </form>
        )}
      </div>
    </div>
  );
}
