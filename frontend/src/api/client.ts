import type {
  AnalyticsOverview,
  AuditLogEntry,
  CsvUploadResponse,
  Investigation,
  InvestigationStatus,
  LiveTradeInput,
  TokenResponse,
  Transaction,
  TransactionListResponse,
  User,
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
    let message = `Request failed (${res.status})`;
    try {
      const payload = (await res.json()) as { detail?: string };
      if (payload?.detail) {
        message = typeof payload.detail === "string" ? payload.detail : JSON.stringify(payload.detail);
      }
    } catch {
      // Fallback to status text
    }
    throw new ApiError(res.status, message);
  }
  return (await res.json()) as T;
}

export const api = {
  health(): Promise<{ status: string; database: string; model_loaded: boolean; model_version: string | null }> {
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
  getOverview(): Promise<AnalyticsOverview> {
    return request("/api/v1/analytics/overview");
  },
  listTransactions(params: {
    risk_level?: string;
    is_anomaly?: string;
    source?: string;
    search?: string;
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
  uploadCsv(file: File): Promise<CsvUploadResponse> {
    const form = new FormData();
    form.append("file", file);
    return request("/api/v1/transactions/upload", {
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
    payload: { status?: InvestigationStatus; notes?: string }
  ): Promise<Investigation> {
    return request(`/api/v1/investigations/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },
  listAuditLogs(): Promise<AuditLogEntry[]> {
    return request("/api/v1/audit-logs?limit=50");
  },
  async downloadExportCsv(): Promise<void> {
    const token = getStoredToken();
    const res = await fetch(`${BASE_URL}/api/v1/transactions/export`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) {
      throw new ApiError(res.status, "Export failed");
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "trade_sentinel_export.csv";
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },
};
