import { useCallback, useEffect, useState } from "react";
import { Activity, FileSearch, LayoutDashboard, LogOut, ShieldAlert, Upload } from "lucide-react";
import { ApiError, api, getStoredToken, setStoredToken } from "./api/client";
import { AnomalyDetailModal } from "./components/AnomalyDetailModal";
import { IngestPanel } from "./components/IngestPanel";
import { InvestigationsPanel } from "./components/InvestigationsPanel";
import { LoginPanel } from "./components/LoginPanel";
import { OverviewPanel } from "./components/OverviewPanel";
import { TransactionsPanel } from "./components/TransactionsPanel";
import type {
  AnalyticsOverview,
  AuditLogEntry,
  Investigation,
  Transaction,
  User,
} from "./types/api";

type TabId = "overview" | "ingest" | "transactions" | "investigations";

export default function App() {
  const [user, setUser] = useState<User | null>(null);
  const [authChecking, setAuthChecking] = useState(true);
  const [backendStatus, setBackendStatus] = useState("checking");
  const [activeTab, setActiveTab] = useState<TabId>("overview");

  const [overview, setOverview] = useState<AnalyticsOverview | null>(null);
  const [overviewLoading, setOverviewLoading] = useState(false);
  const [overviewError, setOverviewError] = useState<string | null>(null);

  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [totalTxns, setTotalTxns] = useState(0);
  const [txnsLoading, setTxnsLoading] = useState(false);
  const [txnsError, setTxnsError] = useState<string | null>(null);
  const [riskFilter, setRiskFilter] = useState("ALL");
  const [anomalyFilter, setAnomalyFilter] = useState("ALL");
  const [sourceFilter, setSourceFilter] = useState("ALL");
  const [search, setSearch] = useState("");

  const [investigations, setInvestigations] = useState<Investigation[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLogEntry[]>([]);
  const [invLoading, setInvLoading] = useState(false);
  const [invError, setInvError] = useState<string | null>(null);

  const [selectedTxn, setSelectedTxn] = useState<Transaction | null>(null);

  const handleUnauthorized = useCallback((err: unknown) => {
    if (err instanceof ApiError && err.status === 401) {
      setStoredToken(null);
      setUser(null);
    }
  }, []);

  const loadOverview = useCallback(async () => {
    setOverviewLoading(true);
    setOverviewError(null);
    try {
      const data = await api.getOverview();
      setOverview(data);
    } catch (err) {
      handleUnauthorized(err);
      setOverviewError(err instanceof Error ? err.message : "Failed to load overview");
    } finally {
      setOverviewLoading(false);
    }
  }, [handleUnauthorized]);

  const loadTransactions = useCallback(async () => {
    setTxnsLoading(true);
    setTxnsError(null);
    try {
      const res = await api.listTransactions({
        risk_level: riskFilter,
        is_anomaly: anomalyFilter,
        source: sourceFilter,
        search,
        limit: 50,
      });
      setTransactions(res.items);
      setTotalTxns(res.total);
    } catch (err) {
      handleUnauthorized(err);
      setTxnsError(err instanceof Error ? err.message : "Failed to load transactions");
    } finally {
      setTxnsLoading(false);
    }
  }, [anomalyFilter, handleUnauthorized, riskFilter, search, sourceFilter]);

  const loadInvestigations = useCallback(
    async (currentRole?: User["role"]) => {
      setInvLoading(true);
      setInvError(null);
      try {
        const cases = await api.listInvestigations();
        setInvestigations(cases);
        if (currentRole === "analyst" || currentRole === "admin") {
          const logs = await api.listAuditLogs();
          setAuditLogs(logs);
        }
      } catch (err) {
        handleUnauthorized(err);
        setInvError(err instanceof Error ? err.message : "Failed to load investigations");
      } finally {
        setInvLoading(false);
      }
    },
    [handleUnauthorized]
  );

  const refreshAll = useCallback(
    (role?: User["role"]) => {
      void loadOverview();
      void loadTransactions();
      void loadInvestigations(role ?? user?.role);
    },
    [loadInvestigations, loadOverview, loadTransactions, user?.role]
  );

  useEffect(() => {
    let active = true;
    async function bootstrap() {
      try {
        const health = await api.health();
        if (active) setBackendStatus(health.status);
      } catch {
        if (active) setBackendStatus("unreachable");
      }

      const token = getStoredToken();
      if (!token) {
        if (active) setAuthChecking(false);
        return;
      }
      try {
        const me = await api.getMe();
        if (active) {
          setUser(me);
        }
      } catch {
        setStoredToken(null);
      } finally {
        if (active) setAuthChecking(false);
      }
    }
    void bootstrap();
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (user) {
      void loadOverview();
      void loadInvestigations(user.role);
    }
  }, [user, loadOverview, loadInvestigations]);

  useEffect(() => {
    if (user) {
      void loadTransactions();
    }
  }, [user, loadTransactions]);

  async function handleLogin(username: string, password: string) {
    const res = await api.login(username, password);
    setStoredToken(res.access_token);
    setUser(res.user);
    setActiveTab("overview");
  }

  function handleLogout() {
    setStoredToken(null);
    setUser(null);
    setOverview(null);
    setTransactions([]);
    setInvestigations([]);
    setAuditLogs([]);
  }

  if (authChecking) {
    return (
      <div className="login-wrapper" role="status">
        Loading Trade Sentinel AI...
      </div>
    );
  }

  if (!user) {
    return <LoginPanel onLogin={handleLogin} backendStatus={backendStatus} />;
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <ShieldAlert size={20} color="#3b82f6" />
          <span>Trade Sentinel AI</span>
          <span className="badge badge-info">{user.role}</span>
        </div>

        <nav className="nav-tabs" aria-label="Main navigation">
          <button
            type="button"
            className={`tab-btn ${activeTab === "overview" ? "active" : ""}`}
            onClick={() => setActiveTab("overview")}
          >
            <LayoutDashboard size={16} /> Overview
          </button>
          <button
            type="button"
            className={`tab-btn ${activeTab === "ingest" ? "active" : ""}`}
            onClick={() => setActiveTab("ingest")}
          >
            <Upload size={16} /> Monitor &amp; Upload
          </button>
          <button
            type="button"
            className={`tab-btn ${activeTab === "transactions" ? "active" : ""}`}
            onClick={() => setActiveTab("transactions")}
          >
            <Activity size={16} /> Transactions
          </button>
          <button
            type="button"
            className={`tab-btn ${activeTab === "investigations" ? "active" : ""}`}
            onClick={() => setActiveTab("investigations")}
          >
            <FileSearch size={16} /> Investigations
          </button>
        </nav>

        <div style={{ display: "flex", alignItems: "center", gap: "0.75rem" }}>
          <span style={{ fontSize: "0.85rem", color: "var(--muted)" }}>{user.username}</span>
          <button type="button" className="btn btn-secondary" onClick={handleLogout}>
            <LogOut size={15} /> Sign Out
          </button>
        </div>
      </header>

      <main className="main-content">
        {activeTab === "overview" && (
          <OverviewPanel
            overview={overview}
            loading={overviewLoading}
            error={overviewError}
            onRetry={() => void loadOverview()}
          />
        )}

        {activeTab === "ingest" && (
          <IngestPanel
            role={user.role}
            onDataChanged={() => refreshAll(user.role)}
            onInspectTransaction={(txn) => setSelectedTxn(txn)}
          />
        )}

        {activeTab === "transactions" && (
          <TransactionsPanel
            transactions={transactions}
            total={totalTxns}
            loading={txnsLoading}
            error={txnsError}
            riskFilter={riskFilter}
            anomalyFilter={anomalyFilter}
            sourceFilter={sourceFilter}
            search={search}
            onRiskFilterChange={setRiskFilter}
            onAnomalyFilterChange={setAnomalyFilter}
            onSourceFilterChange={setSourceFilter}
            onSearchChange={setSearch}
            onRefresh={() => void loadTransactions()}
            onSelectTransaction={(txn) => setSelectedTxn(txn)}
          />
        )}

        {activeTab === "investigations" && (
          <InvestigationsPanel
            role={user.role}
            investigations={investigations}
            auditLogs={auditLogs}
            loading={invLoading}
            error={invError}
            onRefresh={() => void loadInvestigations(user.role)}
          />
        )}
      </main>

      <AnomalyDetailModal
        transaction={selectedTxn}
        role={user.role}
        onClose={() => setSelectedTxn(null)}
        onCaseCreated={() => {
          void loadInvestigations(user.role);
          void loadOverview();
        }}
      />
    </div>
  );
}
