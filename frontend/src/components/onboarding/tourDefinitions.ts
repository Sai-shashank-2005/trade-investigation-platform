import type { Role } from "../../types/api";

export type AppTabId =
  | "overview"
  | "ingest"
  | "transactions"
  | "investigations"
  | "test_lab"
  | "simulator"
  | "admin";

export interface GuidedTourStep {
  targetSelector: string;
  tab: AppTabId;
  title: string;
  description: string;
}

export const ROLE_INTRO_CONTENT: Record<
  Role,
  {
    headline: string;
    subtitle: string;
    responsibilities: string[];
    keyTerms: Array<{ term: string; meaning: string }>;
  }
> = {
  viewer: {
    headline: "Welcome, Compliance Reviewer (Viewer)",
    subtitle:
      "You have read-only visibility across surveillance KPIs, analyzed transactions, risk explanations, and investigation records.",
    responsibilities: [
      "Monitor portfolio anomaly rates and risk-level distribution on Overview.",
      "Filter Transaction History and inspect plain-English AI + rule explanations.",
      "Review open and escalated Investigation Cases without altering records.",
      "Inspect Test Lab schemas and download synthetic sample CSV datasets.",
    ],
    keyTerms: [
      {
        term: "Hybrid Score (0-100)",
        meaning:
          "Blends Isolation Forest ML anomaly detection with 8 deterministic rules; >= 60 flags an anomaly.",
      },
      {
        term: "Suspicious vs. Fraud",
        meaning:
          "A flagged score highlights unusual behavior for human review—not automatic confirmation of fraud.",
      },
    ],
  },
  analyst: {
    headline: "Welcome, Surveillance Analyst",
    subtitle:
      "You investigate anomalies, upload trade batches, stream isolated live simulations, and manage case workflows.",
    responsibilities: [
      "Ingest live trades or CSV batches through the unified AnalysisService pipeline.",
      "Test behaviors safely using Test Lab datasets and the isolated Live Simulator.",
      "Inspect ML z-score outliers and rule triggers, then open and update investigation cases.",
      "Review the operational Audit Trail for login, ingestion, and case history.",
    ],
    keyTerms: [
      {
        term: "Policy D4 Hybrid",
        meaning:
          "Prevents zero deterministic rule scores from suppressing strong calibrated ML anomalies (>= 65).",
      },
      {
        term: "Simulation Isolation",
        meaning:
          "Test Lab & Live Simulator rows tagged [SIM] stay separated from production overview KPIs.",
      },
    ],
  },
  admin: {
    headline: "Welcome, Platform Administrator",
    subtitle:
      "You oversee platform users, RBAC roles, runtime security controls, system health, and full surveillance operations.",
    responsibilities: [
      "Provision new viewer, analyst, or admin accounts and inspect the active user roster.",
      "Verify model readiness, SQLite WAL status, and login rate-limit protections.",
      "Audit operator authentication, CSV ingestion, and investigation actions.",
      "Access all analyst ingestion, Test Lab, and simulation reset tools safely.",
    ],
    keyTerms: [
      {
        term: "Server-Side RBAC",
        meaning:
          "Every FastAPI route enforces role permissions on the backend using signed HS256 JWTs.",
      },
      {
        term: "Rate Limiting",
        meaning:
          "Per-IP (20/60s) and per-username (10/60s) throttling protects /auth/login from brute force.",
      },
    ],
  },
};

export function getRoleWalkthroughSteps(role: Role): GuidedTourStep[] {
  if (role === "viewer") {
    return [
      {
        targetSelector: '[data-tour="overview-kpis"]',
        tab: "overview",
        title: "Surveillance Overview KPIs",
        description:
          "Track production trade totals, flagged anomaly rates, average hybrid risk scores, and active cases. Simulated test runs are excluded automatically.",
      },
      {
        targetSelector: '[data-tour="nav-transactions"]',
        tab: "transactions",
        title: "Transaction History & Filters",
        description:
          "Search by trade ID, account, or symbol, filter by risk severity, and export formula-safe CSV reports.",
      },
      {
        targetSelector: '[data-tour="transactions-table"]',
        tab: "transactions",
        title: "Inspecting Risk Explanations",
        description:
          "Click any row's Inspect action to open its AI + deterministic rule breakdown modal showing why a score was assigned.",
      },
      {
        targetSelector: '[data-tour="investigations-card"]',
        tab: "investigations",
        title: "Investigation Case Queue",
        description:
          "View ongoing compliance investigations and recorded notes (read-only access enforced by the server for viewer accounts).",
      },
      {
        targetSelector: '[data-tour="testlab-datasets"]',
        tab: "test_lab",
        title: "Test Lab Datasets & Schema",
        description:
          "Download synthetic normal, suspicious, or edge-case CSV files and review the authoritative column data dictionary.",
      },
    ];
  }

  if (role === "admin") {
    return [
      {
        targetSelector: '[data-tour="overview-kpis"]',
        tab: "overview",
        title: "System & Surveillance KPIs",
        description:
          "Monitor production transaction volume, anomaly rates, loaded Isolation Forest model version, and open cases.",
      },
      {
        targetSelector: '[data-tour="admin-users-card"]',
        tab: "admin",
        title: "User & Role Management",
        description:
          "Inspect existing accounts and provision new viewer, analyst, or admin users with server-side validation.",
      },
      {
        targetSelector: '[data-tour="admin-posture-card"]',
        tab: "admin",
        title: "Security & Runtime Oversight",
        description:
          "Review active login rate-limit protections, Policy D4 scoring integrity, and simulation data isolation status.",
      },
      {
        targetSelector: '[data-tour="audit-log-card"]',
        tab: "investigations",
        title: "Immutable Audit Activity",
        description:
          "Inspect recorded authentication, ingestion, onboarding, and case-transition events across all operators.",
      },
      {
        targetSelector: '[data-tour="simulator-controls"]',
        tab: "simulator",
        title: "Isolated Live Simulator",
        description:
          "Launch or safely reset isolated synthetic live trade streams without touching production records.",
      },
    ];
  }

  // Analyst walkthrough
  return [
    {
      targetSelector: '[data-tour="overview-kpis"]',
      tab: "overview",
      title: "Surveillance Dashboard",
      description:
        "Review production KPIs, risk distribution buckets, top triggered rules, and held-out benchmark telemetry.",
    },
    {
      targetSelector: '[data-tour="testlab-datasets"]',
      tab: "test_lab",
      title: "Test Lab Sample Datasets",
      description:
        "Download deterministic synthetic CSV datasets (normal, suspicious, mixed, edge cases, or template) without inventing data manually.",
    },
    {
      targetSelector: '[data-tour="testlab-upload"]',
      tab: "test_lab",
      title: "Pre-Upload Inspection & Upload",
      description:
        "Preview file size, detected rows, and headers before submitting through the real CSV validation and scoring pipeline.",
    },
    {
      targetSelector: '[data-tour="simulator-controls"]',
      tab: "simulator",
      title: "Live Trade Simulator",
      description:
        "Stream synthetic scenarios through real-time AI scoring with Start, Pause, Resume, Stop, and isolated Reset controls.",
    },
    {
      targetSelector: '[data-tour="transactions-table"]',
      tab: "transactions",
      title: "Transaction Triage & Filtering",
      description:
        "Toggle simulated trades on/off, filter anomalies, and click Inspect to examine triggered rules and feature z-scores.",
    },
    {
      targetSelector: '[data-tour="investigations-card"]',
      tab: "investigations",
      title: "Investigation Lifecycle & Escalation",
      description:
        "Transition cases through open, in_review, escalated, and resolved outcomes, update notes, and verify audit log entries.",
    },
  ];
}

export const FEATURE_TOURS: Record<string, GuidedTourStep[]> = {
  viewer_overview: [
    {
      targetSelector: '[data-tour="overview-kpis"]',
      tab: "overview",
      title: "KPI Strip",
      description: "Production trade count, flagged anomalies, average score, and open case count.",
    },
  ],
  viewer_transactions: [
    {
      targetSelector: '[data-tour="transactions-table"]',
      tab: "transactions",
      title: "Filtered History",
      description: "Use risk, anomaly, source, and text filters to pinpoint specific transactions.",
    },
  ],
  viewer_explanation: [
    {
      targetSelector: '[data-tour="transactions-table"]',
      tab: "transactions",
      title: "Open Risk Breakdown",
      description:
        "Select Inspect on any row to view ML vs. rule attribution and z-score outliers.",
    },
  ],
  viewer_investigations: [
    {
      targetSelector: '[data-tour="investigations-card"]',
      tab: "investigations",
      title: "Compliance Case Queue",
      description: "Review active and resolved cases created by analysts.",
    },
  ],
  viewer_test_lab: [
    {
      targetSelector: '[data-tour="testlab-datasets"]',
      tab: "test_lab",
      title: "Synthetic CSV Catalog",
      description: "Inspect the schema data dictionary and download synthetic sample files.",
    },
  ],
  analyst_overview: [
    {
      targetSelector: '[data-tour="overview-kpis"]',
      tab: "overview",
      title: "Surveillance KPIs",
      description: "High-level health of production trades excluding isolated simulation runs.",
    },
  ],
  analyst_test_lab: [
    {
      targetSelector: '[data-tour="testlab-datasets"]',
      tab: "test_lab",
      title: "1. Choose a Sample CSV",
      description:
        "Download Dataset B (Suspicious) or C (Mixed) to test detection behavior quickly.",
    },
    {
      targetSelector: '[data-tour="testlab-upload"]',
      tab: "test_lab",
      title: "2. Validate & Upload",
      description:
        "Drop or choose your CSV here to preview headers and row counts before ingestion.",
    },
  ],
  analyst_simulator: [
    {
      targetSelector: '[data-tour="simulator-controls"]',
      tab: "simulator",
      title: "Real-Time Simulation Controls",
      description: "Pick a scenario, adjust speed and volume, and watch isolated trades flow live.",
    },
  ],
  analyst_transactions: [
    {
      targetSelector: '[data-tour="transactions-table"]',
      tab: "transactions",
      title: "Inspect & Escalate",
      description:
        "Click Inspect on any flagged transaction to open the Anomaly Modal and create a case.",
    },
  ],
  analyst_investigations: [
    {
      targetSelector: '[data-tour="investigations-card"]',
      tab: "investigations",
      title: "Case Status & Notes",
      description:
        "Move cases from open -> in_review -> escalated -> resolved and record investigator notes.",
    },
  ],
  admin_overview: [
    {
      targetSelector: '[data-tour="overview-kpis"]',
      tab: "overview",
      title: "Platform KPIs",
      description:
        "Monitor overall platform volume, anomaly rates, and active investigation backlog.",
    },
  ],
  admin_console: [
    {
      targetSelector: '[data-tour="admin-users-card"]',
      tab: "admin",
      title: "User & Role Roster",
      description: "Create accounts and audit user roles (viewer, analyst, admin).",
    },
    {
      targetSelector: '[data-tour="admin-posture-card"]',
      tab: "admin",
      title: "Security & Config Posture",
      description: "Verify runtime security headers, rate-limit thresholds, and model status.",
    },
  ],
  admin_audit: [
    {
      targetSelector: '[data-tour="audit-log-card"]',
      tab: "investigations",
      title: "Operator Audit Trail",
      description: "Track logins, CSV batches, live simulations, and investigation updates.",
    },
  ],
};
