import { Suspense, lazy, useCallback, useEffect, useRef, useState } from "react";
import { domAnimation, LazyMotion, MotionConfig } from "motion/react";
import {
  Activity,
  AlertTriangle,
  FlaskConical,
  HelpCircle,
  List,
  LogOut,
  Menu,
  Moon,
  Radio,
  RotateCcw,
  Settings,
  Sun,
  UploadCloud,
  X,
} from "lucide-react";
import { ApiError, api, getStoredToken, setStoredToken } from "./api/client";
import { AnomalyDetailModal } from "./components/AnomalyDetailModal";
import { BrandMark } from "./components/BrandMark";
import { IngestPanel } from "./components/IngestPanel";
import { InvestigationsPanel } from "./components/InvestigationsPanel";
import { LoginPanel } from "./components/LoginPanel";
import { OverviewPanel } from "./components/OverviewPanel";
import { ToastBanner, type ToastItem } from "./components/ToastBanner";
import { TransactionsPanel } from "./components/TransactionsPanel";
import { GettingStartedChecklist } from "./components/onboarding/GettingStartedChecklist";
import { OnboardingWelcomeModal } from "./components/onboarding/OnboardingWelcomeModal";
import type { AppTabId } from "./components/onboarding/tourDefinitions";
import { useProductTour } from "./components/onboarding/useProductTour";
import type {
  AnalyticsOverview,
  AuditLogEntry,
  Investigation,
  OnboardingState,
  Role,
  Transaction,
  User,
} from "./types/api";

const TestLabPanel = lazy(() =>
  import("./components/TestLabPanel").then((m) => ({ default: m.TestLabPanel })),
);
const SimulatorPanel = lazy(() =>
  import("./components/SimulatorPanel").then((m) => ({ default: m.SimulatorPanel })),
);
const AdminPanel = lazy(() =>
  import("./components/AdminPanel").then((m) => ({ default: m.AdminPanel })),
);

const THEME_STORAGE_KEY = "ts_theme";

interface NavItem {
  id: AppTabId;
  label: string;
  section: "Surveillance" | "Testing & Simulation" | "Administration";
  adminOnly?: boolean;
  dataTour?: string;
}

const NAV_ITEMS: NavItem[] = [
  { id: "overview", label: "Overview", section: "Surveillance" },
  { id: "ingest", label: "Monitor & Upload", section: "Surveillance" },
  {
    id: "transactions",
    label: "Transactions",
    section: "Surveillance",
    dataTour: "nav-transactions",
  },
  { id: "investigations", label: "Investigations", section: "Surveillance" },
  { id: "test_lab", label: "Test Lab", section: "Testing & Simulation" },
  { id: "simulator", label: "Live Simulator", section: "Testing & Simulation" },
  { id: "admin", label: "Admin Console", section: "Administration", adminOnly: true },
];

const TAB_TITLES: Record<AppTabId, { title: string; subtitle: string }> = {
  overview: {
    title: "Surveillance Overview",
    subtitle:
      "Portfolio anomaly rate, risk distribution, and offline Isolation Forest benchmark posture.",
  },
  ingest: {
    title: "Monitor & Upload",
    subtitle:
      "Submit single live trades or CSV batches through the unified AnalysisService pipeline.",
  },
  transactions: {
    title: "Transaction History",
    subtitle: "Filter scored production ledger records or inspect isolated [SIM] runs.",
  },
  investigations: {
    title: "Investigations & Audit Trail",
    subtitle:
      "Escalate flagged trades, update compliance outcomes, save analyst notes, and review audit logs.",
  },
  test_lab: {
    title: "Synthetic Test Lab",
    subtitle:
      "Download structured CSV test packs, inspect client headers, and verify schema validation.",
  },
  simulator: {
    title: "Live Trade Simulator",
    subtitle:
      "Stream synthetic surveillance scenarios via SSE in complete isolation from production analytics.",
  },
  admin: {
    title: "Administrator Console",
    subtitle: "Manage user provisioning, RBAC enforcement, rate limiting, and model readiness.",
  },
};

function NavIcon({ id }: { id: AppTabId }) {
  switch (id) {
    case "overview":
      return <Activity size={16} />;
    case "ingest":
      return <UploadCloud size={16} />;
    case "transactions":
      return <List size={16} />;
    case "investigations":
      return <AlertTriangle size={16} />;
    case "test_lab":
      return <FlaskConical size={16} />;
    case "simulator":
      return <Radio size={16} />;
    case "admin":
      return <Settings size={16} />;
  }
}

function getInitialTheme(): "dark" | "light" {
  try {
    const saved = localStorage.getItem(THEME_STORAGE_KEY);
    if (saved === "light" || saved === "dark") return saved;
  } catch {
    // Ignore storage errors
  }
  return "dark";
}

export default function App() {
  const [theme, setTheme] = useState<"dark" | "light">(getInitialTheme);
  const [user, setUser] = useState<User | null>(null);
  const [booting, setBooting] = useState(true);
  const [backendStatus, setBackendStatus] = useState("checking...");
  const [sessionExpired, setSessionExpired] = useState(false);
  const [loggedOutNotice, setLoggedOutNotice] = useState(false);

  const [tab, setTab] = useState<AppTabId>("overview");
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [helpMenuOpen, setHelpMenuOpen] = useState(false);
  const helpMenuRef = useRef<HTMLDivElement | null>(null);

  const [onboarding, setOnboarding] = useState<OnboardingState | null>(null);
  const [welcomeOpen, setWelcomeOpen] = useState(false);
  const [toasts, setToasts] = useState<ToastItem[]>([]);
  const toastIdRef = useRef(1);

  const [overview, setOverview] = useState<AnalyticsOverview | null>(null);
  const [overviewLoading, setOverviewLoading] = useState(false);
  const [overviewErr, setOverviewErr] = useState<string | null>(null);

  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [txnTotal, setTxnTotal] = useState(0);
  const [txnLoading, setTxnLoading] = useState(false);
  const [txnErr, setTxnErr] = useState<string | null>(null);
  const [riskFilter, setRiskFilter] = useState("ALL");
  const [anomalyFilter, setAnomalyFilter] = useState("ALL");
  const [sourceFilter, setSourceFilter] = useState("ALL");
  const [search, setSearch] = useState("");
  const [includeSimulated, setIncludeSimulated] = useState(false);
  const [txnOffset, setTxnOffset] = useState(0);
  const txnLimit = 50;

  const [investigations, setInvestigations] = useState<Investigation[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLogEntry[]>([]);
  const [invLoading, setInvLoading] = useState(false);
  const [invErr, setInvErr] = useState<string | null>(null);

  const [selectedTxn, setSelectedTxn] = useState<Transaction | null>(null);

  const notify = useCallback((kind: ToastItem["kind"], message: string) => {
    const id = toastIdRef.current++;
    setToasts((prev) => [...prev.slice(-3), { id, kind, message }]);
    window.setTimeout(() => {
      setToasts((prev) => prev.filter((item) => item.id !== id));
    }, 4500);
  }, []);

  const dismissToast = useCallback((id: number) => {
    setToasts((prev) => prev.filter((item) => item.id !== id));
  }, []);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    try {
      localStorage.setItem(THEME_STORAGE_KEY, theme);
    } catch {
      // Ignore storage errors
    }
  }, [theme]);

  useEffect(() => {
    function handleUnauthorized() {
      setStoredToken(null);
      setUser(null);
      setOnboarding(null);
      setWelcomeOpen(false);
      setSessionExpired(true);
      setLoggedOutNotice(false);
    }
    window.addEventListener("ts:unauthorized", handleUnauthorized);
    return () => window.removeEventListener("ts:unauthorized", handleUnauthorized);
  }, []);

  useEffect(() => {
    if (!helpMenuOpen) return;
    function onDocClick(e: MouseEvent) {
      if (helpMenuRef.current && !helpMenuRef.current.contains(e.target as Node)) {
        setHelpMenuOpen(false);
      }
    }
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") setHelpMenuOpen(false);
    }
    document.addEventListener("mousedown", onDocClick);
    window.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDocClick);
      window.removeEventListener("keydown", onKey);
    };
  }, [helpMenuOpen]);

  useEffect(() => {
    if (!mobileMenuOpen) return;
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") setMobileMenuOpen(false);
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [mobileMenuOpen]);

  const checkHealth = useCallback(async () => {
    try {
      const h = await api.health();
      setBackendStatus(h.status === "ok" ? "ok" : "degraded");
    } catch {
      setBackendStatus("unreachable");
    }
  }, []);

  const loadOverview = useCallback(async () => {
    setOverviewLoading(true);
    setOverviewErr(null);
    try {
      const data = await api.getOverview();
      setOverview(data);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        setStoredToken(null);
        setUser(null);
        return;
      }
      setOverviewErr(err instanceof Error ? err.message : "Failed to load overview");
    } finally {
      setOverviewLoading(false);
    }
  }, []);

  const loadTransactions = useCallback(async () => {
    setTxnLoading(true);
    setTxnErr(null);
    try {
      const res = await api.listTransactions({
        risk_level: riskFilter,
        is_anomaly: anomalyFilter,
        source: sourceFilter,
        search,
        include_simulated: includeSimulated,
        limit: txnLimit,
        offset: txnOffset,
      });
      setTransactions(res.items);
      setTxnTotal(res.total);
    } catch (err) {
      setTxnErr(err instanceof Error ? err.message : "Failed to load transactions");
    } finally {
      setTxnLoading(false);
    }
  }, [riskFilter, anomalyFilter, sourceFilter, search, includeSimulated, txnOffset]);

  const loadInvestigations = useCallback(async (role: Role) => {
    setInvLoading(true);
    setInvErr(null);
    try {
      const [cases, logs] = await Promise.all([
        api.listInvestigations(),
        role === "analyst" || role === "admin" ? api.listAuditLogs() : Promise.resolve([]),
      ]);
      setInvestigations(cases);
      setAuditLogs(logs);
    } catch (err) {
      setInvErr(err instanceof Error ? err.message : "Failed to load investigations");
    } finally {
      setInvLoading(false);
    }
  }, []);

  const loadOnboarding = useCallback(async () => {
    try {
      const ob = await api.getOnboardingStatus();
      setOnboarding(ob);
      setWelcomeOpen(ob.status === "NOT_STARTED");
    } catch {
      // Non-fatal fallback for lightweight mocks/offline tests
      setOnboarding(null);
      setWelcomeOpen(false);
    }
  }, []);

  useEffect(() => {
    async function init() {
      await checkHealth();
      const token = getStoredToken();
      if (token) {
        try {
          const me = await api.getMe();
          setUser(me);
        } catch {
          setStoredToken(null);
        }
      }
      setBooting(false);
    }
    void init();
  }, [checkHealth]);

  const refreshAll = useCallback(
    (activeUser: User) => {
      void loadOverview();
      void loadTransactions();
      void loadInvestigations(activeUser.role);
    },
    [loadOverview, loadTransactions, loadInvestigations],
  );

  useEffect(() => {
    if (!user) return;
    refreshAll(user);
    void loadOnboarding();
  }, [user, refreshAll, loadOnboarding]);

  useEffect(() => {
    if (!user) return;
    void loadTransactions();
  }, [user, loadTransactions]);

  const updateOnboarding = useCallback(
    async (payload: {
      status?: "NOT_STARTED" | "IN_PROGRESS" | "COMPLETED" | "SKIPPED";
      current_step?: number;
      complete_checklist_item?: string;
      checklist_dismissed?: boolean;
      reset?: boolean;
    }) => {
      try {
        const updated = await api.updateOnboardingStatus(payload);
        setOnboarding(updated);
        return updated;
      } catch {
        return null;
      }
    },
    [],
  );

  const navigateTab = useCallback(
    (nextTab: AppTabId) => {
      if (nextTab === "admin" && user?.role !== "admin") {
        notify("error", "Administrator privileges are required.");
        return;
      }
      setTab(nextTab);
      setMobileMenuOpen(false);
    },
    [user?.role, notify],
  );

  const { startRoleTour, startFeatureTour, stopActiveTour } = useProductTour({
    onNavigateTab: navigateTab,
    onProgress: (stepIndex, status) => {
      void updateOnboarding({ status, current_step: stepIndex });
    },
  });

  async function handleLogin(username: string, password: string) {
    const res = await api.login(username, password);
    setStoredToken(res.access_token);
    setSessionExpired(false);
    setLoggedOutNotice(false);
    setTab("overview");
    setUser(res.user);
  }

  function handleLogout() {
    stopActiveTour();
    setStoredToken(null);
    setUser(null);
    setOverview(null);
    setTransactions([]);
    setInvestigations([]);
    setAuditLogs([]);
    setOnboarding(null);
    setWelcomeOpen(false);
    setSessionExpired(false);
    setLoggedOutNotice(true);
    setTab("overview");
  }

  async function handleStartTour(startStep = 0) {
    if (!user) return;
    setWelcomeOpen(false);
    setHelpMenuOpen(false);
    await updateOnboarding({ status: "IN_PROGRESS", current_step: startStep });
    startRoleTour(user.role, startStep);
  }

  async function handleSkipOnboarding() {
    setWelcomeOpen(false);
    await updateOnboarding({ status: "SKIPPED" });
    notify("info", "Onboarding skipped. Replay anytime from the Help menu.");
  }

  async function handleToggleChecklistItem(itemId: string) {
    if (!onboarding) return;
    await updateOnboarding({ complete_checklist_item: itemId });
  }

  async function handleDismissChecklist() {
    await updateOnboarding({ checklist_dismissed: true });
  }

  async function handleResetChecklist() {
    setHelpMenuOpen(false);
    const updated = await updateOnboarding({ reset: true });
    if (updated) {
      setWelcomeOpen(true);
    }
  }

  if (booting) {
    return (
      <div
        role="status"
        style={{
          minHeight: "100vh",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          color: "var(--text-muted)",
        }}
      >
        Initializing Trade Sentinel AI...
      </div>
    );
  }

  if (!user) {
    return (
      <MotionConfig reducedMotion="user">
        <LazyMotion features={domAnimation}>
          <LoginPanel
            onLogin={handleLogin}
            backendStatus={backendStatus}
            modelVersion={overview?.model_metadata?.model_version}
            sessionExpired={sessionExpired}
            loggedOutNotice={loggedOutNotice}
          />
        </LazyMotion>
      </MotionConfig>
    );
  }

  const visibleNavItems = NAV_ITEMS.filter((item) => !item.adminOnly || user.role === "admin");
  const sections: Array<NavItem["section"]> = [
    "Surveillance",
    "Testing & Simulation",
    "Administration",
  ];
  const headerInfo = TAB_TITLES[tab];

  function renderNavButtons() {
    return sections.map((section) => {
      const items = visibleNavItems.filter((item) => item.section === section);
      if (items.length === 0) return null;
      return (
        <div key={section}>
          <div className="nav-section-label">{section}</div>
          {items.map((item) => (
            <button
              key={item.id}
              type="button"
              data-tour={item.dataTour}
              className={`tab-btn ${tab === item.id ? "active" : ""}`}
              aria-current={tab === item.id ? "page" : undefined}
              onClick={() => navigateTab(item.id)}
            >
              <NavIcon id={item.id} />
              <span>{item.label}</span>
            </button>
          ))}
        </div>
      );
    });
  }

  return (
    <MotionConfig reducedMotion="user">
      <LazyMotion features={domAnimation}>
        <div className="app-layout">
          <aside className="sidebar" aria-label="Primary navigation">
            <div className="sidebar-brand">
              <BrandMark size={28} />
              <div>
                <div className="sidebar-brand-title">Trade Sentinel AI</div>
                <div style={{ fontSize: "0.72rem", color: "var(--text-muted)" }}>
                  Surveillance v1.2
                </div>
              </div>
            </div>

            <nav className="sidebar-nav">{renderNavButtons()}</nav>

            <div
              className="card-subtle"
              style={{
                display: "flex",
                flexDirection: "column",
                gap: "0.35rem",
                fontSize: "0.78rem",
              }}
            >
              <div
                style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}
              >
                <strong>{user.username}</strong>
                <span className="badge badge-info">{user.role}</span>
              </div>
              <div style={{ color: "var(--text-muted)" }}>
                Backend:{" "}
                <strong
                  style={{
                    color: backendStatus === "ok" ? "var(--low)" : "var(--critical)",
                  }}
                >
                  {backendStatus}
                </strong>
              </div>
            </div>
          </aside>

          {mobileMenuOpen && (
            <div
              className="drawer-backdrop"
              role="dialog"
              aria-modal="true"
              aria-label="Mobile Navigation"
              onClick={(e) => {
                if (e.target === e.currentTarget) setMobileMenuOpen(false);
              }}
              onKeyDown={(e) => {
                if (e.key === "Escape") setMobileMenuOpen(false);
              }}
            >
              <div className="drawer-panel">
                <div
                  style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}
                >
                  <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                    <BrandMark size={22} />
                    <strong>Trade Sentinel AI</strong>
                  </div>
                  <button
                    type="button"
                    className="icon-btn"
                    aria-label="Close navigation menu"
                    onClick={() => setMobileMenuOpen(false)}
                  >
                    <X size={16} />
                  </button>
                </div>
                <nav className="sidebar-nav">{renderNavButtons()}</nav>
              </div>
            </div>
          )}

          <div className="workspace-col">
            <header className="topbar">
              <div className="topbar-left">
                <button
                  type="button"
                  className="icon-btn mobile-menu-btn"
                  aria-label="Open navigation menu"
                  aria-expanded={mobileMenuOpen}
                  onClick={() => setMobileMenuOpen(true)}
                >
                  <Menu size={18} />
                </button>
                <div style={{ minWidth: 0 }}>
                  <span style={{ fontWeight: 700, fontSize: "0.94rem" }}>{headerInfo.title}</span>
                  <div
                    style={{
                      fontSize: "0.76rem",
                      color: "var(--text-muted)",
                      whiteSpace: "nowrap",
                      overflow: "hidden",
                      textOverflow: "ellipsis",
                    }}
                  >
                    API:{" "}
                    <span className={`badge badge-${backendStatus === "ok" ? "LOW" : "CRITICAL"}`}>
                      {backendStatus}
                    </span>
                  </div>
                </div>
              </div>

              <div className="topbar-actions">
                <button
                  type="button"
                  className="icon-btn"
                  aria-label={theme === "dark" ? "Switch to light theme" : "Switch to dark theme"}
                  title={theme === "dark" ? "Light theme" : "Dark theme"}
                  onClick={() => setTheme((prev) => (prev === "dark" ? "light" : "dark"))}
                >
                  {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
                </button>

                <div style={{ position: "relative" }} ref={helpMenuRef}>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    aria-expanded={helpMenuOpen}
                    aria-haspopup="menu"
                    onClick={() => setHelpMenuOpen((prev) => !prev)}
                  >
                    <HelpCircle size={15} />
                    <span>Help</span>
                  </button>
                  {helpMenuOpen && (
                    <div
                      role="menu"
                      aria-label="Onboarding and help actions"
                      style={{
                        position: "absolute",
                        right: 0,
                        top: "calc(100% + 6px)",
                        width: 245,
                        background: "var(--bg-surface)",
                        border: "1px solid var(--border-strong)",
                        borderRadius: 10,
                        padding: "0.45rem",
                        boxShadow: "0 12px 28px rgba(0, 0, 0, 0.35)",
                        display: "flex",
                        flexDirection: "column",
                        gap: "0.3rem",
                        zIndex: 50,
                      }}
                    >
                      <button
                        type="button"
                        role="menuitem"
                        className="btn btn-secondary btn-sm"
                        style={{ justifyContent: "flex-start" }}
                        onClick={() => void handleStartTour(0)}
                      >
                        <RotateCcw size={14} /> Replay {user.role} tour
                      </button>
                      {onboarding?.status === "IN_PROGRESS" && (
                        <button
                          type="button"
                          role="menuitem"
                          className="btn btn-secondary btn-sm"
                          style={{ justifyContent: "flex-start" }}
                          onClick={() => void handleStartTour(onboarding.current_step)}
                        >
                          Resume tour (step {onboarding.current_step + 1})
                        </button>
                      )}
                      <button
                        type="button"
                        role="menuitem"
                        className="btn btn-secondary btn-sm"
                        style={{ justifyContent: "flex-start" }}
                        onClick={() => {
                          setHelpMenuOpen(false);
                          void startFeatureTour("test_lab_tour");
                        }}
                      >
                        Test Lab feature tour
                      </button>
                      <button
                        type="button"
                        role="menuitem"
                        className="btn btn-secondary btn-sm"
                        style={{ justifyContent: "flex-start" }}
                        onClick={() => {
                          setHelpMenuOpen(false);
                          void startFeatureTour("simulator_tour");
                        }}
                      >
                        Live Simulator tour
                      </button>
                      <button
                        type="button"
                        role="menuitem"
                        className="btn btn-secondary btn-sm"
                        style={{ justifyContent: "flex-start" }}
                        onClick={() => void handleResetChecklist()}
                      >
                        Reset onboarding checklist
                      </button>
                    </div>
                  )}
                </div>

                <span className="badge badge-info">{user.role}</span>

                <button type="button" className="btn btn-secondary btn-sm" onClick={handleLogout}>
                  <LogOut size={14} />
                  <span>Sign Out</span>
                </button>
              </div>
            </header>

            <main className="main-content">
              <div className="page-header">
                <div>
                  <h1 className="page-title">{headerInfo.title}</h1>
                  <p className="page-subtitle">{headerInfo.subtitle}</p>
                </div>
              </div>

              {tab === "overview" && (
                <>
                  {onboarding && (
                    <GettingStartedChecklist
                      onboarding={onboarding}
                      onNavigateTab={navigateTab}
                      onLaunchFeatureTour={(tourId) => {
                        void startFeatureTour(tourId);
                      }}
                      onToggleItem={(itemId) => {
                        void handleToggleChecklistItem(itemId);
                      }}
                      onDismiss={() => {
                        void handleDismissChecklist();
                      }}
                      onReplayFullTour={() => {
                        void handleStartTour(0);
                      }}
                    />
                  )}
                  <OverviewPanel
                    overview={overview}
                    loading={overviewLoading}
                    error={overviewErr}
                    onRetry={() => void loadOverview()}
                  />
                </>
              )}

              {tab === "ingest" && (
                <IngestPanel
                  role={user.role}
                  onDataChanged={() => refreshAll(user)}
                  onInspectTransaction={setSelectedTxn}
                />
              )}

              {tab === "transactions" && (
                <TransactionsPanel
                  transactions={transactions}
                  total={txnTotal}
                  loading={txnLoading}
                  error={txnErr}
                  riskFilter={riskFilter}
                  anomalyFilter={anomalyFilter}
                  sourceFilter={sourceFilter}
                  search={search}
                  includeSimulated={includeSimulated}
                  offset={txnOffset}
                  limit={txnLimit}
                  onRiskFilterChange={(v) => {
                    setTxnOffset(0);
                    setRiskFilter(v);
                  }}
                  onAnomalyFilterChange={(v) => {
                    setTxnOffset(0);
                    setAnomalyFilter(v);
                  }}
                  onSourceFilterChange={(v) => {
                    setTxnOffset(0);
                    setSourceFilter(v);
                  }}
                  onSearchChange={(v) => {
                    setTxnOffset(0);
                    setSearch(v);
                  }}
                  onIncludeSimulatedChange={(v) => {
                    setTxnOffset(0);
                    setIncludeSimulated(v);
                  }}
                  onPageChange={setTxnOffset}
                  onRefresh={() => void loadTransactions()}
                  onSelectTransaction={setSelectedTxn}
                />
              )}

              {tab === "investigations" && (
                <InvestigationsPanel
                  role={user.role}
                  investigations={investigations}
                  auditLogs={auditLogs}
                  loading={invLoading}
                  error={invErr}
                  onRefresh={() => void loadInvestigations(user.role)}
                />
              )}

              {tab === "test_lab" && (
                <Suspense fallback={<div className="card">Loading Test Lab...</div>}>
                  <TestLabPanel
                    role={user.role}
                    onDataChanged={() => refreshAll(user)}
                    onInspectTransaction={setSelectedTxn}
                    onViewSimulatedTransactions={() => {
                      setIncludeSimulated(true);
                      setTxnOffset(0);
                      navigateTab("transactions");
                    }}
                    onNotify={notify}
                  />
                </Suspense>
              )}

              {tab === "simulator" && (
                <Suspense fallback={<div className="card">Loading Live Simulator...</div>}>
                  <SimulatorPanel
                    role={user.role}
                    onInspectTransaction={setSelectedTxn}
                    onDataChanged={() => refreshAll(user)}
                    onNotify={notify}
                  />
                </Suspense>
              )}

              {tab === "admin" && (
                <Suspense fallback={<div className="card">Loading Admin Console...</div>}>
                  <AdminPanel
                    role={user.role}
                    backendStatus={backendStatus}
                    modelVersion={overview?.model_metadata?.model_version}
                    onNotify={notify}
                  />
                </Suspense>
              )}
            </main>
          </div>
        </div>

        <OnboardingWelcomeModal
          open={welcomeOpen}
          role={user.role}
          username={user.username}
          roleChanged={onboarding?.role_changed ?? false}
          canResume={onboarding?.status === "IN_PROGRESS"}
          resumeStep={onboarding?.current_step ?? 0}
          onStartTour={() => void handleStartTour(0)}
          onResumeTour={() => void handleStartTour(onboarding?.current_step ?? 0)}
          onSkip={() => void handleSkipOnboarding()}
        />

        <AnomalyDetailModal
          transaction={selectedTxn}
          role={user.role}
          onClose={() => setSelectedTxn(null)}
          onCaseCreated={() => {
            void loadOverview();
            void loadInvestigations(user.role);
          }}
          onJumpToInvestigations={() => navigateTab("investigations")}
        />

        <ToastBanner toasts={toasts} onDismiss={dismissToast} />
      </LazyMotion>
    </MotionConfig>
  );
}
