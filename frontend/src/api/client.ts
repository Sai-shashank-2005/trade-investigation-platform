import type {
  AnalyticsOverview,
  AuditLogEntry,
  CsvUploadResponse,
  Investigation,
  InvestigationStatus,
  LiveTradeInput,
  OnboardingState,
  OnboardingStatus,
  SimulationEvent,
  SimulationResetResult,
  SimulationScenario,
  SimulationSession,
  TestLabCatalog,
  TokenResponse,
  Transaction,
  TransactionListResponse,
  User,
  UserCreateInput,
} from "../types/api";

const BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/$/, "");
const TOKEN_STORAGE_KEY = "ts_access_token";

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export function getStoredToken(): string | null {
  try {
    return sessionStorage.getItem(TOKEN_STORAGE_KEY);
  } catch {
    return null;
  }
}

export function setStoredToken(token: string | null): void {
  try {
    if (token) {
      sessionStorage.setItem(TOKEN_STORAGE_KEY, token);
    } else {
      sessionStorage.removeItem(TOKEN_STORAGE_KEY);
    }
  } catch {
    // Ignore storage errors in restricted environments
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(init.headers);
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (!(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`${BASE_URL}${path}`, { ...init, headers });
  if (!res.ok) {
    if (res.status === 401 && path !== "/api/v1/auth/login" && token) {
      setStoredToken(null);
      window.dispatchEvent(new CustomEvent("ts:unauthorized"));
    }
    let message = `Request failed (${res.status})`;
    try {
      const payload = (await res.json()) as { detail?: string };
      if (payload?.detail) {
        message =
          typeof payload.detail === "string" ? payload.detail : JSON.stringify(payload.detail);
      }
    } catch {
      // Fallback to status text
    }
    throw new ApiError(res.status, message);
  }
  return (await res.json()) as T;
}

async function triggerBlobDownload(path: string, fallbackName: string): Promise<void> {
  const token = getStoredToken();
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) {
    throw new ApiError(res.status, `Download failed (${res.status})`);
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = fallbackName;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export const api = {
  health(): Promise<{
    status: string;
    database: string;
    model_loaded: boolean;
    model_version: string | null;
  }> {
    return request("/health");
  },
  login(username: string, password: string): Promise<TokenResponse> {
    return request("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    });
  },
  getMe(): Promise<User> {
    return request("/api/v1/auth/me");
  },
  listUsers(): Promise<User[]> {
    return request("/api/v1/auth/users");
  },
  createUser(payload: UserCreateInput): Promise<User> {
    return request("/api/v1/auth/users", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  getOnboardingStatus(): Promise<OnboardingState> {
    return request("/api/v1/onboarding/status");
  },
  updateOnboardingStatus(payload: {
    status?: OnboardingStatus;
    current_step?: number;
    complete_checklist_item?: string;
    checklist_dismissed?: boolean;
    reset?: boolean;
  }): Promise<OnboardingState> {
    return request("/api/v1/onboarding/status", {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },
  getOverview(): Promise<AnalyticsOverview> {
    return request("/api/v1/analytics/overview");
  },
  getTransaction(id: number): Promise<Transaction> {
    return request(`/api/v1/transactions/${id}`);
  },
  listTransactions(params: {
    risk_level?: string;
    is_anomaly?: string;
    source?: string;
    search?: string;
    include_simulated?: boolean;
    simulation_session_id?: string;
    limit?: number;
    offset?: number;
  }): Promise<TransactionListResponse> {
    const qs = new URLSearchParams();
    if (params.risk_level && params.risk_level !== "ALL") qs.set("risk_level", params.risk_level);
    if (params.is_anomaly === "true" || params.is_anomaly === "false") {
      qs.set("is_anomaly", params.is_anomaly);
    }
    if (params.source && params.source !== "ALL") qs.set("source", params.source);
    if (params.search?.trim()) qs.set("search", params.search.trim());
    if (params.include_simulated) qs.set("include_simulated", "true");
    if (params.simulation_session_id) qs.set("simulation_session_id", params.simulation_session_id);
    qs.set("limit", String(params.limit ?? 50));
    qs.set("offset", String(params.offset ?? 0));
    return request(`/api/v1/transactions?${qs.toString()}`);
  },
  ingestLiveTrade(payload: LiveTradeInput): Promise<Transaction> {
    return request("/api/v1/live-trades", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  uploadCsv(file: File, options?: { is_simulated?: boolean }): Promise<CsvUploadResponse> {
    const form = new FormData();
    form.append("file", file);
    const qs = options?.is_simulated ? "?is_simulated=true" : "";
    return request(`/api/v1/transactions/upload${qs}`, {
      method: "POST",
      body: form,
    });
  },
  listInvestigations(status?: string): Promise<Investigation[]> {
    const qs = status && status !== "ALL" ? `?status=${encodeURIComponent(status)}` : "";
    return request(`/api/v1/investigations${qs}`);
  },
  createInvestigation(payload: {
    transaction_id: number;
    priority: "low" | "medium" | "high" | "critical";
    title: string;
    notes: string;
  }): Promise<Investigation> {
    return request("/api/v1/investigations", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  updateInvestigation(
    id: number,
    payload: {
      status?: InvestigationStatus;
      priority?: "low" | "medium" | "high" | "critical";
      notes?: string;
    },
  ): Promise<Investigation> {
    return request(`/api/v1/investigations/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },
  listAuditLogs(): Promise<AuditLogEntry[]> {
    return request("/api/v1/audit-logs?limit=100");
  },
  downloadExportCsv(includeSimulated = false): Promise<void> {
    const qs = includeSimulated ? "?include_simulated=true" : "";
    return triggerBlobDownload(`/api/v1/transactions/export${qs}`, "trade_sentinel_export.csv");
  },
  getTestLabDatasets(): Promise<TestLabCatalog> {
    return request("/api/v1/test-lab/datasets");
  },
  downloadTestLabDataset(datasetId: string): Promise<void> {
    return triggerBlobDownload(
      `/api/v1/test-lab/datasets/${encodeURIComponent(datasetId)}/download`,
      `trade_sentinel_${datasetId}.csv`,
    );
  },
  listSimulationSessions(): Promise<SimulationSession[]> {
    return request("/api/v1/simulator/sessions");
  },
  startSimulation(payload: {
    scenario: SimulationScenario;
    total_count: number;
    interval_ms: number;
  }): Promise<SimulationSession> {
    return request("/api/v1/simulator/sessions", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  getSimulationSession(sessionId: string): Promise<SimulationSession> {
    return request(`/api/v1/simulator/sessions/${encodeURIComponent(sessionId)}`);
  },
  pauseSimulation(sessionId: string): Promise<SimulationSession> {
    return request(`/api/v1/simulator/sessions/${encodeURIComponent(sessionId)}/pause`, {
      method: "POST",
    });
  },
  resumeSimulation(sessionId: string): Promise<SimulationSession> {
    return request(`/api/v1/simulator/sessions/${encodeURIComponent(sessionId)}/resume`, {
      method: "POST",
    });
  },
  stopSimulation(sessionId: string): Promise<SimulationSession> {
    return request(`/api/v1/simulator/sessions/${encodeURIComponent(sessionId)}/stop`, {
      method: "POST",
    });
  },
  resetSimulationData(): Promise<SimulationResetResult> {
    return request("/api/v1/simulator/reset", { method: "DELETE" });
  },
  async streamSimulationEvents(
    sessionId: string,
    signal: AbortSignal,
    handlers: {
      onSnapshot: (s: SimulationSession) => void;
      onTrade: (ev: SimulationEvent) => void;
      onDone: (s: SimulationSession) => void;
      onError: (err: Error) => void;
    },
  ): Promise<void> {
    const token = getStoredToken();
    try {
      const res = await fetch(
        `${BASE_URL}/api/v1/simulator/sessions/${encodeURIComponent(sessionId)}/stream`,
        {
          headers: token ? { Authorization: `Bearer ${token}` } : {},
          signal,
        },
      );
      if (!res.ok || !res.body) {
        throw new ApiError(res.status, `Stream failed (${res.status})`);
      }
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buf = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true });
        const blocks = buf.split("\n\n");
        buf = blocks.pop() ?? "";
        for (const block of blocks) {
          if (!block.trim() || block.startsWith(":")) continue;
          let evType = "message";
          let dataLine = "";
          for (const line of block.split("\n")) {
            if (line.startsWith("event:")) evType = line.slice(6).trim();
            if (line.startsWith("data:")) dataLine += line.slice(5).trim();
          }
          if (!dataLine) continue;
          const parsed = JSON.parse(dataLine) as unknown;
          if (evType === "snapshot") handlers.onSnapshot(parsed as SimulationSession);
          else if (evType === "trade") handlers.onTrade(parsed as SimulationEvent);
          else if (evType === "done") handlers.onDone(parsed as SimulationSession);
        }
      }
    } catch (err) {
      if (signal.aborted) return;
      handlers.onError(err instanceof Error ? err : new Error("Stream disconnected"));
    }
  },
};
