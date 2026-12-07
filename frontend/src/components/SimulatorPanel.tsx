import { useCallback, useEffect, useRef, useState } from "react";
import { Pause, Play, Radio, RotateCcw, Square, Trash2 } from "lucide-react";
import { api } from "../api/client";
import type {
  Role,
  SimulationEvent,
  SimulationScenario,
  SimulationSession,
  Transaction,
} from "../types/api";

interface SimulatorPanelProps {
  role: Role;
  onInspectTransaction: (txn: Transaction) => void;
  onDataChanged: () => void;
  onNotify: (kind: "info" | "success" | "error", msg: string) => void;
}

const SCENARIO_OPTIONS: Array<{ value: SimulationScenario; label: string; desc: string }> = [
  {
    value: "mixed",
    label: "Mixed Surveillance Feed",
    desc: "Routine trades mixed with all anomaly test patterns.",
  },
  {
    value: "normal",
    label: "Normal Trading Activity",
    desc: "Baseline equity/FX/crypto orders during liquidity hours.",
  },
  {
    value: "high_frequency",
    label: "High-Frequency Burst Pattern",
    desc: "Elevated trade velocity & order-to-trade ratio test pattern.",
  },
  {
    value: "unusual_amounts",
    label: "Unusual Block Amounts",
    desc: "Large off-hours off-market block deviations.",
  },
  {
    value: "repeated_patterns",
    label: "Repeated Self-Trade Pattern",
    desc: "Elevated self-trade/wash ratio & offshore routing.",
  },
  {
    value: "structuring",
    label: "Sub-Threshold Structuring",
    desc: "Below deterministic rule cutoffs — tests Policy D4 ML detection.",
  },
];

export function SimulatorPanel({
  role,
  onInspectTransaction,
  onDataChanged,
  onNotify,
}: SimulatorPanelProps) {
  const canWrite = role === "analyst" || role === "admin";
  const [scenario, setScenario] = useState<SimulationScenario>("mixed");
  const [totalCount, setTotalCount] = useState(20);
  const [intervalMs, setIntervalMs] = useState(650);

  const [session, setSession] = useState<SimulationSession | null>(null);
  const [events, setEvents] = useState<SimulationEvent[]>([]);
  const [busy, setBusy] = useState(false);
  const [resetting, setResetting] = useState(false);
  const [streamConnected, setStreamConnected] = useState(false);

  const abortRef = useRef<AbortController | null>(null);

  const connectStream = useCallback(
    (sessionId: string) => {
      abortRef.current?.abort();
      const ctrl = new AbortController();
      abortRef.current = ctrl;
      setStreamConnected(true);

      void api.streamSimulationEvents(sessionId, ctrl.signal, {
        onSnapshot: (snap) => {
          setSession(snap);
          setEvents(snap.recent_events.slice().reverse());
        },
        onTrade: (ev) => {
          setEvents((prev) => {
            const withoutSame = prev.filter(
              (item) => !(item.seq === ev.seq && item.stage === "processing"),
            );
            return [ev, ...withoutSame].slice(0, 60);
          });
          // Periodically refresh snapshot counters safely on terminal stage
          if (ev.stage === "analyzed" || ev.stage === "flagged" || ev.stage === "rejected") {
            void api
              .getSimulationSession(sessionId)
              .then((snap) => setSession(snap))
              .catch(() => {});
          }
        },
        onDone: (finalSnap) => {
          setSession(finalSnap);
          setEvents(finalSnap.recent_events.slice().reverse());
          setStreamConnected(false);
          onDataChanged();
        },
        onError: () => {
          setStreamConnected(false);
        },
      });
    },
    [onDataChanged],
  );

  // Recover latest session on mount / refresh cleanly
  useEffect(() => {
    if (!canWrite) return;
    let active = true;
    void api
      .listSimulationSessions()
      .then((list) => {
        if (!active || list.length === 0) return;
        const latest = list[0];
        setSession(latest);
        setEvents(latest.recent_events.slice().reverse());
        if (latest.status === "running" || latest.status === "paused") {
          connectStream(latest.session_id);
        }
      })
      .catch(() => {});

    return () => {
      active = false;
      abortRef.current?.abort();
    };
  }, [canWrite, connectStream]);

  if (!canWrite) {
    return (
      <div className="card">
        <div className="alert alert-info">
          Live simulated transaction streaming requires an <strong>analyst</strong> or{" "}
          <strong>admin</strong> account. Your current role (<strong>{role}</strong>) is read-only.
        </div>
      </div>
    );
  }

  async function handleStart() {
    setBusy(true);
    try {
      const started = await api.startSimulation({
        scenario,
        total_count: totalCount,
        interval_ms: intervalMs,
      });
      setSession(started);
      setEvents([]);
      connectStream(started.session_id);
      onNotify(
        "info",
        `Started isolated simulation (${started.scenario}, ${started.total_count} trades).`,
      );
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Could not start simulation");
    } finally {
      setBusy(false);
    }
  }

  async function handlePause() {
    if (!session) return;
    try {
      const updated = await api.pauseSimulation(session.session_id);
      setSession(updated);
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Failed to pause simulation");
    }
  }

  async function handleResume() {
    if (!session) return;
    try {
      const updated = await api.resumeSimulation(session.session_id);
      setSession(updated);
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Failed to resume simulation");
    }
  }

  async function handleStop() {
    if (!session) return;
    try {
      const updated = await api.stopSimulation(session.session_id);
      setSession(updated);
      abortRef.current?.abort();
      setStreamConnected(false);
      onDataChanged();
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Failed to stop simulation");
    }
  }

  async function handleSafeReset() {
    setResetting(true);
    try {
      abortRef.current?.abort();
      setStreamConnected(false);
      const res = await api.resetSimulationData();
      setSession(null);
      setEvents([]);
      onDataChanged();
      onNotify(
        "success",
        `Cleared ${res.deleted_transactions} simulated trades and ${res.deleted_investigations} sim cases. Production records untouched.`,
      );
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Failed to reset simulation data");
    } finally {
      setResetting(false);
    }
  }

  async function handleInspectEvent(txnId: number) {
    try {
      const fullTxn = await api.getTransaction(txnId);
      onInspectTransaction(fullTxn);
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Failed to load transaction");
    }
  }

  const isRunning = session?.status === "running";
  const isPaused = session?.status === "paused";
  const histEntries = Object.entries(
    session?.score_histogram ?? { "0-34": 0, "35-59": 0, "60-84": 0, "85-100": 0 },
  );
  const maxHist = Math.max(1, ...histEntries.map(([, v]) => v));

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
      <div className="alert alert-info">
        <span>
          <strong>Isolated Test Simulation Only:</strong> Every trade generated here uses synthetic
          identifiers (<code>[SIM]</code>), executes through the real FastAPI + Isolation Forest
          pipeline without altering model weights, and stays excluded from production overview KPIs.
          No real market or brokerage orders exist.
        </span>
      </div>

      <div className="card" data-tour="simulator-controls">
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
          <h3 style={{ margin: 0, display: "flex", alignItems: "center", gap: "0.45rem" }}>
            <Radio size={18} color={isRunning ? "var(--low)" : "var(--accent)"} /> Live Simulated
            Trade Stream
          </h3>
          <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
            {session && (
              <span
                className={`badge ${isRunning ? "badge-LOW" : isPaused ? "badge-MEDIUM" : "badge-info"}`}
              >
                {session.status.toUpperCase()}
              </span>
            )}
            {streamConnected && <span className="badge badge-sim">SSE LIVE</span>}
          </div>
        </div>

        <div className="form-grid" style={{ marginBottom: "0.9rem" }}>
          <div className="field">
            <label htmlFor="sim-scenario">Test Pattern Scenario</label>
            <select
              id="sim-scenario"
              value={scenario}
              disabled={isRunning || isPaused}
              onChange={(e) => setScenario(e.target.value as SimulationScenario)}
            >
              {SCENARIO_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div className="field">
            <label htmlFor="sim-speed">Injection Interval (ms)</label>
            <select
              id="sim-speed"
              value={intervalMs}
              disabled={isRunning || isPaused}
              onChange={(e) => setIntervalMs(Number(e.target.value))}
            >
              <option value={250}>Fast (250 ms / trade)</option>
              <option value={650}>Normal (650 ms / trade)</option>
              <option value={1200}>Observational (1,200 ms / trade)</option>
            </select>
          </div>

          <div className="field">
            <label htmlFor="sim-volume">Trade Volume (1-150)</label>
            <input
              id="sim-volume"
              type="number"
              min={1}
              max={150}
              value={totalCount}
              disabled={isRunning || isPaused}
              onChange={(e) =>
                setTotalCount(Math.min(150, Math.max(1, Number(e.target.value) || 1)))
              }
            />
          </div>
        </div>

        <div style={{ fontSize: "0.8rem", color: "var(--text-muted)", marginBottom: "0.85rem" }}>
          {SCENARIO_OPTIONS.find((o) => o.value === scenario)?.desc}
        </div>

        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.55rem" }}>
          <button
            type="button"
            className="btn"
            disabled={busy || isRunning || isPaused}
            onClick={() => void handleStart()}
          >
            <Play size={15} /> Start Simulation
          </button>

          {isRunning && (
            <button type="button" className="btn btn-secondary" onClick={() => void handlePause()}>
              <Pause size={15} /> Pause
            </button>
          )}

          {isPaused && (
            <button type="button" className="btn btn-secondary" onClick={() => void handleResume()}>
              <RotateCcw size={15} /> Resume
            </button>
          )}

          {(isRunning || isPaused) && (
            <button type="button" className="btn btn-secondary" onClick={() => void handleStop()}>
              <Square size={15} /> Stop
            </button>
          )}

          <button
            type="button"
            className="btn btn-danger"
            disabled={resetting}
            onClick={() => void handleSafeReset()}
          >
            <Trash2 size={15} /> {resetting ? "Resetting..." : "Reset Simulated Data"}
          </button>
        </div>
      </div>

      {session && (
        <div className="grid-2">
          <div className="card">
            <h3>Live Simulation Analytics ({session.session_id})</h3>
            <div
              className="grid-4"
              style={{ gridTemplateColumns: "repeat(auto-fit, minmax(110px, 1fr))", gap: "0.6rem" }}
            >
              <div className="card-subtle">
                <div className="kpi-label">Processed</div>
                <div className="kpi-value" style={{ fontSize: "1.25rem" }}>
                  {session.processed_count}/{session.total_count}
                </div>
              </div>
              <div className="card-subtle">
                <div className="kpi-label">Flagged</div>
                <div
                  className="kpi-value"
                  style={{ fontSize: "1.25rem", color: "var(--critical)" }}
                >
                  {session.flagged_count}
                </div>
              </div>
              <div className="card-subtle">
                <div className="kpi-label">Normal</div>
                <div className="kpi-value" style={{ fontSize: "1.25rem", color: "var(--low)" }}>
                  {session.normal_count}
                </div>
              </div>
              <div className="card-subtle">
                <div className="kpi-label">Throughput</div>
                <div className="kpi-value" style={{ fontSize: "1.25rem" }}>
                  {session.throughput_tps.toFixed(1)}/s
                </div>
              </div>
            </div>
          </div>

          <div className="card">
            <h3>Simulated Score Distribution</h3>
            {histEntries.map(([bucket, cnt]) => (
              <div className="bar-row" key={bucket}>
                <span className="num" style={{ width: 64, fontSize: "0.8rem" }}>
                  {bucket}
                </span>
                <div className="bar-track">
                  <div
                    className="bar-fill"
                    style={{
                      width: `${Math.round((cnt / maxHist) * 100)}%`,
                      background:
                        bucket === "85-100"
                          ? "var(--critical)"
                          : bucket === "60-84"
                            ? "var(--high)"
                            : bucket === "35-59"
                              ? "var(--medium)"
                              : "var(--low)",
                    }}
                  />
                </div>
                <span className="num" style={{ width: 28, textAlign: "right", fontWeight: 600 }}>
                  {cnt}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="card">
        <h3 style={{ marginBottom: "0.75rem" }}>Live Event Stream ({events.length})</h3>
        {events.length === 0 ? (
          <div style={{ color: "var(--text-muted)", fontSize: "0.88rem" }}>
            No simulation events yet. Choose a scenario above and click{" "}
            <strong>Start Simulation</strong>.
          </div>
        ) : (
          <div className="table-wrap" tabIndex={0}>
            <table>
              <thead>
                <tr>
                  <th>#</th>
                  <th>Trade ID</th>
                  <th>Symbol</th>
                  <th>Notional</th>
                  <th>Stage</th>
                  <th>Score</th>
                  <th>Risk</th>
                  <th>Summary / Action</th>
                </tr>
              </thead>
              <tbody>
                {events.map((ev) => (
                  <tr key={`${ev.seq}-${ev.stage}`}>
                    <td className="num">{ev.seq}</td>
                    <td>
                      <code>{ev.external_trade_id}</code>{" "}
                      <span className="badge badge-sim">SIM</span>
                    </td>
                    <td>
                      {ev.symbol} ({ev.side})
                    </td>
                    <td className="num">${ev.notional_value.toLocaleString()}</td>
                    <td>
                      <span
                        className={`badge ${
                          ev.stage === "flagged"
                            ? "badge-CRITICAL"
                            : ev.stage === "rejected"
                              ? "badge-HIGH"
                              : ev.stage === "analyzed"
                                ? "badge-LOW"
                                : "badge-info"
                        }`}
                      >
                        {ev.stage}
                      </span>
                    </td>
                    <td className="num">
                      {ev.hybrid_score !== null ? ev.hybrid_score.toFixed(1) : "—"}
                    </td>
                    <td>
                      {ev.risk_level ? (
                        <span className={`badge badge-${ev.risk_level}`}>{ev.risk_level}</span>
                      ) : (
                        "—"
                      )}
                    </td>
                    <td>
                      <div
                        style={{
                          display: "flex",
                          alignItems: "center",
                          gap: "0.45rem",
                          flexWrap: "wrap",
                        }}
                      >
                        <span style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
                          {ev.explanation_summary ?? "Scoring..."}
                        </span>
                        {ev.transaction_id !== null && (
                          <button
                            type="button"
                            className="btn btn-secondary btn-sm"
                            onClick={() => {
                              if (ev.transaction_id !== null) {
                                void handleInspectEvent(ev.transaction_id);
                              }
                            }}
                          >
                            Inspect &amp; Escalate
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
