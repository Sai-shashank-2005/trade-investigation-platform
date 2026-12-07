import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";

const mockOverview = {
  total_transactions: 1,
  anomaly_count: 1,
  anomaly_rate: 1.0,
  avg_hybrid_score: 88.5,
  open_investigations: 1,
  risk_distribution: [
    { risk_level: "LOW", count: 0 },
    { risk_level: "MEDIUM", count: 0 },
    { risk_level: "HIGH", count: 0 },
    { risk_level: "CRITICAL", count: 1 },
  ],
  top_triggered_rules: [{ code: "RULE_WASH_TRADE", count: 1 }],
  model_metadata: { model_version: "iforest-v1.0.0" },
  evaluation_summary: {
    held_out_test: {
      sample_count: 600,
      anomaly_count: 36,
      hybrid_engine: {
        precision: 0.9474,
        recall: 1.0,
        f1: 0.973,
        roc_auc: 1.0,
        false_positive_rate: 0.0035,
      },
    },
  },
};

const mockTxn = {
  id: 1,
  external_trade_id: "TEST-ANOM-1",
  account_id: "ACC-777",
  symbol: "NVDA",
  asset_class: "EQUITY",
  side: "SELL",
  quantity: 8500,
  price: 162,
  reference_price: 140,
  notional_value: 1377000,
  counterparty: "CP-OFFSHORE",
  jurisdiction: "CAY",
  trade_timestamp: "2026-06-01T02:15:00Z",
  velocity_1h: 28,
  order_to_trade_ratio: 24,
  counterparty_risk: 0.89,
  self_trade_ratio: 0.65,
  ml_score: 91.2,
  rule_score: 100.0,
  hybrid_score: 95.1,
  risk_level: "CRITICAL",
  is_anomaly: true,
  model_version: "iforest-v1.0.0",
  explanations_json: {
    summary: "CRITICAL risk (hybrid 95.1/100)",
    scoring_policy: "Policy D4 · ML+Rules",
    top_reasons: ["Potential wash/self-trade activity"],
    triggered_rules: [
      {
        code: "RULE_WASH_TRADE",
        severity: "CRITICAL",
        weight: 44,
        message: "Potential wash/self-trade activity",
      },
    ],
    feature_contributions: [
      { feature: "self_trade_ratio", label: "Self-trade / wash ratio", value: 0.65, zscore: 11.4 },
    ],
  },
  features_json: {},
  source: "live",
  is_simulated: false,
  created_at: "2026-06-01T02:15:01Z",
};

function makeOnboardingState(
  role: "viewer" | "analyst" | "admin",
  status: "NOT_STARTED" | "IN_PROGRESS" | "COMPLETED" | "SKIPPED" = "SKIPPED",
) {
  return {
    user_id: role === "admin" ? 1 : role === "analyst" ? 2 : 3,
    username: role,
    role,
    onboarding_version: "1.0",
    status,
    current_step: 0,
    role_changed: false,
    checklist: { inspect_overview: false },
    checklist_items: [
      {
        id: "inspect_overview",
        title: "Review Portfolio Overview",
        description: "Verify KPI metrics",
        target_tab: "overview",
        tour_id: null,
      },
    ],
    updated_at: "2026-06-01T00:00:00Z",
  };
}

describe("Trade Sentinel AI Dashboard", () => {
  beforeEach(() => {
    sessionStorage.clear();
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it("renders login screen with password toggle, authenticates, skips welcome, and inspects anomaly explanation", async () => {
    let onboardingStatus: "NOT_STARTED" | "SKIPPED" = "NOT_STARTED";

    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.endsWith("/health")) {
        return new Response(
          JSON.stringify({
            status: "ok",
            database: "ok",
            model_loaded: true,
            model_version: "iforest-v1.0.0",
          }),
          { status: 200 },
        );
      }
      if (url.endsWith("/api/v1/auth/login")) {
        return new Response(
          JSON.stringify({
            access_token: "fake-jwt",
            token_type: "bearer",
            expires_in: 3600,
            user: {
              id: 2,
              username: "analyst",
              email: "analyst@tradesentinel.local",
              role: "analyst",
              is_active: true,
              created_at: "2026-06-01T00:00:00Z",
            },
          }),
          { status: 200 },
        );
      }
      if (url.endsWith("/api/v1/onboarding/status")) {
        if (init?.method === "PATCH") {
          onboardingStatus = "SKIPPED";
        }
        return new Response(JSON.stringify(makeOnboardingState("analyst", onboardingStatus)), {
          status: 200,
        });
      }
      if (url.endsWith("/api/v1/analytics/overview")) {
        return new Response(JSON.stringify(mockOverview), { status: 200 });
      }
      if (url.includes("/api/v1/transactions?")) {
        return new Response(JSON.stringify({ total: 1, items: [mockTxn] }), { status: 200 });
      }
      if (url.includes("/api/v1/investigations")) {
        return new Response(JSON.stringify([]), { status: 200 });
      }
      if (url.includes("/api/v1/audit-logs")) {
        return new Response(JSON.stringify([]), { status: 200 });
      }
      return new Response(JSON.stringify({ detail: "Not found" }), { status: 404 });
    });

    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    const userInput = await screen.findByLabelText(/username/i);
    const passInput = screen.getByLabelText("Password");
    expect(passInput).toHaveAttribute("type", "password");
    fireEvent.click(screen.getByRole("button", { name: "Show password" }));
    expect(passInput).toHaveAttribute("type", "text");

    fireEvent.change(userInput, { target: { value: "analyst" } });
    fireEvent.change(passInput, { target: { value: "SentinelAnalyst!2026" } });
    fireEvent.click(screen.getByRole("button", { name: /sign in/i }));

    // Welcome modal appears on first login and can be skipped
    expect(await screen.findByText(/Welcome, Surveillance Analyst/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /skip introduction/i }));

    await screen.findByText(/Analyzed Trades/i);
    expect(screen.getByText(/97\.3%/)).toBeInTheDocument();
    expect(screen.getByLabelText("Getting started checklist")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /transactions/i }));
    const matches = await screen.findAllByText("TEST-ANOM-1");
    expect(matches.length).toBeGreaterThanOrEqual(1);

    fireEvent.click(screen.getAllByRole("button", { name: /inspect/i })[0]);
    await waitFor(() => {
      expect(screen.getByRole("dialog")).toBeInTheDocument();
    });
    expect(screen.getByText(/Potential wash\/self-trade activity/i)).toBeInTheDocument();
  });

  it("shows read-only notice for viewer on Monitor & Upload tab and hides Admin Console", async () => {
    sessionStorage.setItem("ts_access_token", "viewer-tok");
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.endsWith("/health")) {
          return new Response(
            JSON.stringify({
              status: "ok",
              database: "ok",
              model_loaded: true,
              model_version: "iforest-v1.0.0",
            }),
            { status: 200 },
          );
        }
        if (url.endsWith("/api/v1/auth/me")) {
          return new Response(
            JSON.stringify({
              id: 3,
              username: "viewer",
              email: "viewer@tradesentinel.local",
              role: "viewer",
              is_active: true,
              created_at: "2026-06-01T00:00:00Z",
            }),
            { status: 200 },
          );
        }
        if (url.endsWith("/api/v1/onboarding/status")) {
          return new Response(JSON.stringify(makeOnboardingState("viewer", "SKIPPED")), {
            status: 200,
          });
        }
        if (url.endsWith("/api/v1/analytics/overview")) {
          return new Response(JSON.stringify(mockOverview), { status: 200 });
        }
        if (url.includes("/api/v1/transactions?")) {
          return new Response(JSON.stringify({ total: 0, items: [] }), { status: 200 });
        }
        if (url.includes("/api/v1/investigations")) {
          return new Response(JSON.stringify([]), { status: 200 });
        }
        return new Response("{}", { status: 200 });
      }),
    );

    render(<App />);
    await screen.findByText(/Analyzed Trades/i);
    expect(screen.queryByRole("button", { name: /admin console/i })).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /monitor & upload/i }));
    expect(await screen.findByText(/read-only permissions/i)).toBeInTheDocument();
  });

  it("allows admin to switch theme and view Admin Console user roster", async () => {
    sessionStorage.setItem("ts_access_token", "admin-tok");
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.endsWith("/health")) {
          return new Response(
            JSON.stringify({
              status: "ok",
              database: "ok",
              model_loaded: true,
              model_version: "iforest-v1.0.0",
            }),
            { status: 200 },
          );
        }
        if (url.endsWith("/api/v1/auth/me")) {
          return new Response(
            JSON.stringify({
              id: 1,
              username: "admin",
              email: "admin@tradesentinel.local",
              role: "admin",
              is_active: true,
              created_at: "2026-06-01T00:00:00Z",
            }),
            { status: 200 },
          );
        }
        if (url.endsWith("/api/v1/onboarding/status")) {
          return new Response(JSON.stringify(makeOnboardingState("admin", "COMPLETED")), {
            status: 200,
          });
        }
        if (url.endsWith("/api/v1/analytics/overview")) {
          return new Response(JSON.stringify(mockOverview), { status: 200 });
        }
        if (url.includes("/api/v1/transactions?")) {
          return new Response(JSON.stringify({ total: 0, items: [] }), { status: 200 });
        }
        if (url.includes("/api/v1/investigations")) {
          return new Response(JSON.stringify([]), { status: 200 });
        }
        if (url.includes("/api/v1/audit-logs")) {
          return new Response(JSON.stringify([]), { status: 200 });
        }
        if (url.endsWith("/api/v1/auth/users")) {
          return new Response(
            JSON.stringify([
              {
                id: 1,
                username: "admin",
                email: "admin@tradesentinel.local",
                role: "admin",
                is_active: true,
                created_at: "2026-06-01T00:00:00Z",
              },
            ]),
            { status: 200 },
          );
        }
        return new Response("{}", { status: 200 });
      }),
    );

    render(<App />);
    await screen.findByText(/Analyzed Trades/i);

    fireEvent.click(screen.getByRole("button", { name: /switch to light theme/i }));
    expect(document.documentElement.getAttribute("data-theme")).toBe("light");

    fireEvent.click(screen.getByRole("button", { name: /admin console/i }));
    expect(await screen.findByText(/User & Role Roster/i)).toBeInTheDocument();
  });

  it("loads Test Lab synthetic dataset catalog for analyst", async () => {
    sessionStorage.setItem("ts_access_token", "analyst-tok");
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.endsWith("/health")) {
          return new Response(
            JSON.stringify({
              status: "ok",
              database: "ok",
              model_loaded: true,
              model_version: "iforest-v1.0.0",
            }),
            { status: 200 },
          );
        }
        if (url.endsWith("/api/v1/auth/me")) {
          return new Response(
            JSON.stringify({
              id: 2,
              username: "analyst",
              email: "analyst@tradesentinel.local",
              role: "analyst",
              is_active: true,
              created_at: "2026-06-01T00:00:00Z",
            }),
            { status: 200 },
          );
        }
        if (url.endsWith("/api/v1/onboarding/status")) {
          return new Response(JSON.stringify(makeOnboardingState("analyst", "COMPLETED")), {
            status: 200,
          });
        }
        if (url.endsWith("/api/v1/analytics/overview")) {
          return new Response(JSON.stringify(mockOverview), { status: 200 });
        }
        if (url.includes("/api/v1/transactions?")) {
          return new Response(JSON.stringify({ total: 0, items: [] }), { status: 200 });
        }
        if (url.includes("/api/v1/investigations")) {
          return new Response(JSON.stringify([]), { status: 200 });
        }
        if (url.includes("/api/v1/audit-logs")) {
          return new Response(JSON.stringify([]), { status: 200 });
        }
        if (url.endsWith("/api/v1/test-lab/datasets")) {
          return new Response(
            JSON.stringify({
              synthetic_disclosure: "100% synthetic test files",
              limits: { max_csv_upload_bytes: 5242880, max_csv_rows: 10000 },
              data_dictionary: [
                {
                  column: "external_trade_id",
                  type: "string",
                  required: true,
                  description: "Unique trade identifier",
                  example: "SIM-1001",
                },
              ],
              datasets: [
                {
                  id: "dataset_b_suspicious",
                  name: "Dataset B — Suspicious Behavior Pack",
                  category: "Suspicious",
                  description: "Synthetic high-risk wash/offshore anomalies",
                  row_count: 20,
                  seed: 2026,
                  expected_summary: "High anomaly rate",
                },
              ],
            }),
            { status: 200 },
          );
        }
        return new Response("{}", { status: 200 });
      }),
    );

    render(<App />);
    await screen.findByText(/Analyzed Trades/i);
    fireEvent.click(screen.getByRole("button", { name: /^Test Lab$/i }));
    expect(await screen.findByText(/Dataset B — Suspicious Behavior Pack/i)).toBeInTheDocument();
    expect(screen.getByText(/100% synthetic test files/i)).toBeInTheDocument();
  });
});
