import { CheckCircle2, Circle, Compass, RotateCcw, X } from "lucide-react";
import type { OnboardingState } from "../../types/api";
import type { AppTabId } from "./tourDefinitions";

interface GettingStartedChecklistProps {
  onboarding: OnboardingState;
  onNavigateTab: (tab: AppTabId) => void;
  onLaunchFeatureTour: (tourId: string) => void;
  onToggleItem: (itemId: string) => void;
  onDismiss: () => void;
  onReplayFullTour: () => void;
}

export function GettingStartedChecklist({
  onboarding,
  onNavigateTab,
  onLaunchFeatureTour,
  onToggleItem,
  onDismiss,
  onReplayFullTour,
}: GettingStartedChecklistProps) {
  if (onboarding.checklist.__dismissed__) return null;

  const items = onboarding.checklist_items;
  const completedCount = items.filter((item) => Boolean(onboarding.checklist[item.id])).length;
  const pct = items.length > 0 ? Math.round((completedCount / items.length) * 100) : 0;

  return (
    <section className="card" aria-label="Getting started checklist">
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "space-between",
          alignItems: "center",
          gap: "0.65rem",
          marginBottom: "0.7rem",
        }}
      >
        <div>
          <h3 style={{ margin: 0 }}>Getting Started ({onboarding.role})</h3>
          <div style={{ fontSize: "0.8rem", color: "var(--text-muted)", marginTop: "0.15rem" }}>
            <span className="num">
              {completedCount} of {items.length}
            </span>{" "}
            steps completed ({pct}%)
          </div>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
          <button type="button" className="btn btn-secondary btn-sm" onClick={onReplayFullTour}>
            <RotateCcw size={13} /> Replay tour
          </button>
          <button
            type="button"
            className="icon-btn"
            style={{ minWidth: 32, minHeight: 32 }}
            aria-label="Dismiss getting started checklist"
            onClick={onDismiss}
          >
            <X size={14} />
          </button>
        </div>
      </div>

      <div className="bar-track" style={{ marginBottom: "0.8rem", height: 7 }}>
        <div className="bar-fill" style={{ width: `${pct}%`, background: "var(--accent)" }} />
      </div>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(230px, 1fr))",
          gap: "0.6rem",
        }}
      >
        {items.map((item) => {
          const done = Boolean(onboarding.checklist[item.id]);
          return (
            <div
              key={item.id}
              className="card-subtle"
              style={{
                display: "flex",
                flexDirection: "column",
                justifyContent: "space-between",
                gap: "0.55rem",
                opacity: done ? 0.8 : 1,
              }}
            >
              <div style={{ display: "flex", alignItems: "flex-start", gap: "0.5rem" }}>
                <button
                  type="button"
                  onClick={() => onToggleItem(item.id)}
                  aria-label={`${done ? "Completed" : "Mark complete"}: ${item.title}`}
                  style={{
                    background: "transparent",
                    border: "none",
                    padding: 0,
                    marginTop: 2,
                    cursor: "pointer",
                    color: done ? "var(--low)" : "var(--text-muted)",
                  }}
                >
                  {done ? <CheckCircle2 size={17} /> : <Circle size={17} />}
                </button>
                <div>
                  <div style={{ fontWeight: 600, fontSize: "0.84rem" }}>{item.title}</div>
                  <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
                    {item.description}
                  </div>
                </div>
              </div>

              <div style={{ display: "flex", gap: "0.45rem", flexWrap: "wrap" }}>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() => {
                    onNavigateTab(item.target_tab as AppTabId);
                    if (item.tour_id) onLaunchFeatureTour(item.tour_id);
                  }}
                >
                  <Compass size={13} /> Guide me
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
