# Trade Sentinel AI — Brand Guidelines

## 1. Brand Essence & Emblem Concept
**Trade Sentinel AI** uses an original geometric emblem titled **Aperture Pulse Hex** ([`assets/brand/symbol-dark.svg`](../assets/brand/symbol-dark.svg)):
- **Octagonal Aperture Frame**: Precision containment representing perimeter surveillance integrity and regulatory compliance.
- **Calibrated Telemetry Bars**: Four baseline-to-anomaly execution pillars in progressive Slate, Crisp Ice, Signal Orange, and Calibration Blue.
- **Anomaly Vector & Iris Focal Node**: Ascending Signal Orange path culminating in the highlighted detection node, representing Isolation Forest outlier sensitivity + deterministic surveillance policy attribution.

---

## 2. Color System
| Role | Token / Hex | Surface Usage |
| :--- | :--- | :--- |
| **Deep Obsidian Navy** | `#090E17` | Primary canvas, emblem focal node cutout, dark hero surface |
| **Slate Surface** | `#111927` | Cards, navigation rail, modal container fill |
| **Structural Bezel Slate** | `#273954` / `#354A6B` | Emblem aperture frame, dividers, elevated borders |
| **Signal Orange (Dark Theme)** | `#F97316` / `#FB923C` | Brand focal highlight, AI badge pill (`#090E17` ink), telemetry anomaly vector |
| **Deep Orange (Light Theme)** | `#EA580C` | High-contrast white-text AI pill & light-surface focal vector |
| **Calibration Blue** | `#2563EB` / `#60A5FA` | Primary action CTA (`> 5.1:1` white contrast), baseline rail |
| **Light Typography / Ink** | `#EDF3FA` | Primary wordmark & body ink on dark surfaces |
| **Dark Typography / Ink** | `#0F172A` | Primary wordmark & monochrome lockup ink on light surfaces |

---

## 3. Typography
- **Wordmark & Display Headings**: `Inter`, `system-ui`, `-apple-system`, `sans-serif`, heavy bold (`700–800`), tight tracking (`-0.02em`).
- **Descriptor Subhead**: Semi-bold (`600`), uppercase wide tracking (`+2.4px`) in Slate Gray (`#93A6BE` dark / `#475569` light).
- **Numerical / Telemetry Readouts**: `tabular-nums` alignment everywhere for score columns, latency figures, and risk counts; `JetBrains Mono` / monospace for external trade IDs, rule codes, and CLI paths.

---

## 4. Logo Assets & Variants
| Variant | Vector Source (SVG) | Raster Export (PNG) | Recommended Surface |
| :--- | :--- | :--- | :--- |
| **Compact Emblem (Dark)** | [`assets/brand/symbol-dark.svg`](../assets/brand/symbol-dark.svg) | [`assets/brand/png/symbol-dark-512.png`](../assets/brand/png/symbol-dark-512.png) | Dark dashboards, app launch cards |
| **Compact Emblem (Light)** | [`assets/brand/symbol-light.svg`](../assets/brand/symbol-light.svg) | [`assets/brand/png/symbol-light-512.png`](../assets/brand/png/symbol-light-512.png) | Light cards, white slides, documentation |
| **Compact Emblem (Mono)** | [`assets/brand/symbol-mono.svg`](../assets/brand/symbol-mono.svg) | [`assets/brand/png/symbol-mono-512.png`](../assets/brand/png/symbol-mono-512.png) | Single-ink print, watermarks, high-contrast stencils |
| **Horizontal Lockup (Dark)** | [`assets/brand/logo-horizontal-dark.svg`](../assets/brand/logo-horizontal-dark.svg) | [`assets/brand/png/logo-horizontal-dark.png`](../assets/brand/png/logo-horizontal-dark.png) | Dark README `<picture>`, headers, release decks |
| **Horizontal Lockup (Light)** | [`assets/brand/logo-horizontal-light.svg`](../assets/brand/logo-horizontal-light.svg) | [`assets/brand/png/logo-horizontal-light.png`](../assets/brand/png/logo-horizontal-light.png) | Light README `<picture>`, PDF manuals |
| **Horizontal Lockup (Mono)** | [`assets/brand/logo-horizontal-mono.svg`](../assets/brand/logo-horizontal-mono.svg) | [`assets/brand/png/logo-horizontal-mono.png`](../assets/brand/png/logo-horizontal-mono.png) | Monochrome reports |
| **Social / Open Graph Card** | [`assets/brand/og-card.svg`](../assets/brand/og-card.svg) | [`assets/brand/png/og-card.png`](../assets/brand/png/og-card.png) (`1200x630`) | GitHub social preview, repository embeds |
| **Favicons & App Icons** | [`frontend/public/favicon.svg`](../frontend/public/favicon.svg) | [`favicon.ico`](../frontend/public/favicon.ico), [`apple-touch-icon.png`](../frontend/public/apple-touch-icon.png), [`app-icon-192.png`](../assets/brand/png/app-icon-192.png) | Browser tabs, iOS/Android bookmarks |

---

## 5. Clear Space & Usage Rules
- **Minimum Clear Space**: Maintain at least `0.25x` the emblem height of clear margin around all sides of the mark and horizontal wordmark.
- **Minimum Sizing**: Compact emblem should not render below `18px` (`16px` raster favicon is tuned separately in `favicon.ico`); horizontal lockup should not render below `180px` wide.
- **GitHub README Light/Dark Adaptation**: Always wrap dark & light logo variants inside `<picture>` using `<source media="(prefers-color-scheme: dark)" ...>` and `<source media="(prefers-color-scheme: light)" ...>`.

### Prohibited Modifications
- Do **not** stretch, skew, or squash SVG aspect ratios.
- Do **not** recolor the Signal Orange vector (`#F97316` / `#EA580C`) into low-contrast pastels or substitute generic clip-art shields/brains.
- Do **not** place the `symbol-dark.svg` light-gray bars unframed onto bright white backgrounds (`symbol-light.svg` provides the high-contrast `#0F172A` inner bezel).
