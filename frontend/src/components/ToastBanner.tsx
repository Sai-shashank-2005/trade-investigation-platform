import { X } from "lucide-react";

export interface ToastItem {
  id: number;
  kind: "info" | "success" | "error";
  message: string;
}

interface ToastBannerProps {
  toasts: ToastItem[];
  onDismiss: (id: number) => void;
}

export function ToastBanner({ toasts, onDismiss }: ToastBannerProps) {
  if (toasts.length === 0) return null;
  return (
    <div className="toast-container" aria-live="polite" aria-atomic="true">
      {toasts.map((t) => (
        <div
          key={t.id}
          className="toast"
          role="status"
          style={{
            borderLeft: `3px solid ${
              t.kind === "error"
                ? "var(--critical)"
                : t.kind === "success"
                  ? "var(--low)"
                  : "var(--accent)"
            }`,
          }}
        >
          <span>{t.message}</span>
          <button
            type="button"
            className="icon-btn"
            style={{ minWidth: 28, minHeight: 28 }}
            aria-label="Dismiss notification"
            onClick={() => onDismiss(t.id)}
          >
            <X size={14} />
          </button>
        </div>
      ))}
    </div>
  );
}
