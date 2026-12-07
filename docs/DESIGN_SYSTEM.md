# Trade Sentinel AI — Institutional FinTech Design System (`docs/DESIGN_SYSTEM.md`)

## 1. Visual Identity & Core Principles
**Trade Sentinel AI** follows an institutional surveillance workstation aesthetic: calm contrast, precision alignment, crisp 1px hairlines, and unambiguous semantic risk color encoding.

- **Avoided Anti-Patterns**: No neon cyberpunk gradients, no frosted glassmorphism blur stacks, no oversized decorative cards, no gratuitous bounce animations.
- **Themes**: Consistent **Dark Slate (default)** and **Crisp Light** themes implemented via CSS custom properties in `frontend/src/styles/tokens.css`, persisted per browser preference (`ts_theme`) and respecting `prefers-color-scheme`.

---

## 2. Color Palette & Semantic Tokens

| Token | Dark Slate (`data-theme="dark"`) | Crisp Light (`data-theme="light"`) | Usage |
| :--- | :--- | :--- | :--- |
| `--bg-canvas` | `#090d14` | `#f4f6f9` | Application canvas background |
| `--bg-surface` | `#101722` | `#ffffff` | Cards, panels, sidebar, header |
| `--bg-surface-2` | `#162030` | `#eef2f7` | Elevated table headers, active nav pills, secondary surfaces |
| `--border-subtle` | `#233044` | `#d8e0eb` | 1px structural borders & hairline dividers |
| `--text-primary` | `#ecf2f8` | `#0f172a` | Primary content & headings (`>= 7:1` contrast) |
| `--text-muted` | `#94a3b8` | `#475569` | Captions, metadata, timestamps (`>= 4.5:1` AA contrast) |
| `--accent` | `#2563eb` / `#3b82f6` | `#1d4ed8` | Primary interactive actions & focus outlines |
| `--risk-low` | `#22c55e` | `#15803d` | Normal / healthy baseline (`< 35`) |
| `--risk-medium` | `#eab308` | `#b45309` | Elevated watch (`35–64.99`) |
| `--risk-high` | `#f97316` | `#c2410c` | High-confidence anomaly (`65–84.99`) |
| `--risk-critical` | `#ef4444` | `#b91c1c` | Critical multi-signal / wash alert (`>= 85`) |

---

## 3. Typography & Numeric Precision
- **Font Stack**: `Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif` (UI) + `"JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace` (trade IDs, hashes, rule codes).
- **Tabular Figures**: `.num` applies `font-variant-numeric: tabular-nums` on every price, quantity, notional value, timestamp, z-score, and hybrid risk score so table columns scan cleanly vertically.
- **Scale**:
  - Page Title: `1.35rem` (`600`, `-0.02em` tracking)
  - Section Heading: `1.0rem` (`600`)
  - KPI Value: `1.65rem` (`700`, tabular)
  - Body / Table Cell: `0.875rem` (`14px`, line-height `1.45`)
  - Metadata / Badge: `0.75rem` (`12px`, `600`)

---

## 4. Layout Grid, Spacing & Breakpoints
- **4px Baseline Scale**: `--space-1` (`4px`), `--space-2` (`8px`), `--space-3` (`12px`), `--space-4` (`16px`), `--space-5` (`20px`), `--space-6` (`24px`).
- **Desktop Shell**: Collapsible/persistent `240px` left navigation sidebar + `56px` sticky header (`role badge`, live health pill, theme toggle, Getting Started pill, Replay Tour/Help menu, Profile/Sign Out) + `max-width: 1400px` fluid workspace.
- **Responsive Breakpoints**:
  - **Mobile (`< 640px`, e.g., `375x812` Android)**: Slide-over navigation drawer with backdrop & Escape/focus trap, single-column stacked cards, horizontal-scroll-contained tables or responsive stacked data cards (`min-height: 44px` touch targets on all buttons/inputs!).
  - **Tablet (`640px – 1024px`, e.g., `768x1024`)**: Compact 2-column KPI grid, collapsible drawer nav.
  - **Desktop (`>= 1024px`, e.g., `1280x800`, `1920x1080`)**: Persistent sidebar + 4-column KPI strip + 2-column analytical panels.

---

## 5. Motion & Accessibility Rules (`WCAG 2.2 AA`)
- **Focus Visibility**: `:focus-visible` uses high-contrast `2px solid var(--focus-ring)` with `2px` offset across every button, link, tab, select, and input.
- **Touch Targets**: Minimum `44px x 44px` interactive hit area on mobile controls (`@media (max-width: 768px)`).
- **Reduced Motion**: App root wraps UI in `<MotionConfig reducedMotion="user">` (`motion/react`) plus CSS `@media (prefers-reduced-motion: reduce)` disabling non-essential transitions. Transitions stay `120–180ms cubic-bezier(0.2, 0, 0, 1)`.
- **ARIA & Screen Readers**: Semantic `<nav>`, `<main>`, `<header>`, `<aside>`, live toast/status regions (`role="status"` / `aria-live="polite"`), accessible error alerts (`role="alert"`), and trapped Escape-closable dialogs (`AnomalyDetailModal`, `OnboardingWelcomeModal`, mobile nav drawer).
