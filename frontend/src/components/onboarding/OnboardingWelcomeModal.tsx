import { useEffect, useRef } from "react";
import { ArrowRight, SkipForward } from "lucide-react";
import type { Role } from "../../types/api";
import { BrandMark } from "../BrandMark";
import { ROLE_INTRO_CONTENT } from "./tourDefinitions";

interface OnboardingWelcomeModalProps {
  open: boolean;
  role: Role;
  username: string;
  roleChanged?: boolean;
  canResume?: boolean;
  resumeStep?: number;
  onStartTour: () => void;
  onResumeTour?: () => void;
  onSkip: () => void;
}

export function OnboardingWelcomeModal({
  open,
  role,
  username,
  roleChanged = false,
  canResume = false,
  resumeStep = 0,
  onStartTour,
  onResumeTour,
  onSkip,
}: OnboardingWelcomeModalProps) {
  const startBtnRef = useRef<HTMLButtonElement | null>(null);

  useEffect(() => {
    if (!open) return;
    startBtnRef.current?.focus();
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") {
        onSkip();
      }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open, onSkip]);

  if (!open) return null;

  const content = ROLE_INTRO_CONTENT[role];

  return (
    <div
      className="modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-labelledby="onboarding-welcome-title"
    >
      <div className="modal-card" style={{ maxWidth: 640 }}>
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: "0.75rem",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: "0.55rem" }}>
            <BrandMark size={24} />
            <span className="badge badge-info">{role}</span>
            <span style={{ fontSize: "0.82rem", color: "var(--text-muted)" }}>
              Signed in as {username}
            </span>
          </div>
        </div>

        <h2
          id="onboarding-welcome-title"
          style={{ margin: "0.85rem 0 0.35rem", fontSize: "1.3rem" }}
        >
          {content.headline}
        </h2>
        <p style={{ margin: "0 0 1rem", color: "var(--text-muted)", fontSize: "0.9rem" }}>
          {content.subtitle}
        </p>

        {roleChanged && (
          <div className="alert alert-info" style={{ marginBottom: "0.9rem" }}>
            Your workspace role updated to <strong>{role}</strong>. Here is a tailored introduction
            for your authorized workflows.
          </div>
        )}

        <div className="card-subtle" style={{ marginBottom: "0.9rem" }}>
          <div style={{ fontWeight: 600, fontSize: "0.84rem", marginBottom: "0.45rem" }}>
            Your Core Responsibilities
          </div>
          <ul
            style={{
              margin: 0,
              paddingLeft: "1.2rem",
              fontSize: "0.86rem",
              color: "var(--text-secondary)",
            }}
          >
            {content.responsibilities.map((item) => (
              <li key={item} style={{ marginBottom: "0.3rem" }}>
                {item}
              </li>
            ))}
          </ul>
        </div>

        <div className="grid-2" style={{ gap: "0.65rem", marginBottom: "1.1rem" }}>
          {content.keyTerms.map((k) => (
            <div className="card-subtle" key={k.term}>
              <div style={{ fontWeight: 600, fontSize: "0.82rem", marginBottom: "0.2rem" }}>
                {k.term}
              </div>
              <div style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>{k.meaning}</div>
            </div>
          ))}
        </div>

        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "space-between",
            gap: "0.75rem",
            paddingTop: "0.85rem",
            borderTop: "1px solid var(--border-subtle)",
          }}
        >
          <span style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
            You can replay or skip tours anytime from the Help menu.
          </span>
          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.6rem" }}>
            <button type="button" className="btn btn-secondary" onClick={onSkip}>
              <SkipForward size={15} /> Skip introduction
            </button>
            {canResume && onResumeTour && (
              <button type="button" className="btn btn-secondary" onClick={onResumeTour}>
                Resume step {resumeStep + 1}
              </button>
            )}
            <button type="button" className="btn" ref={startBtnRef} onClick={onStartTour}>
              Start guided tour <ArrowRight size={15} />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
