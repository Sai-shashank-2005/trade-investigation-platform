# UX Research, Tooling Evaluation & Skill Selection (`docs/UX_RESEARCH_AND_TOOLING.md`)

Evaluated against Trade Sentinel AI's actual stack: **React `18.3.1`**, **TypeScript `5.6.3`**, **Vite `6.0.3`**, **pnpm `9.15.4`**, and **Playwright `1.65.2`**.

---

## 1. Library & Package Evaluation

| Candidate | Verified Version & License | React 18.3 / TS 5.6 Compatibility | Gzipped Bundle Impact | Accessibility & Key Capabilities | Decision |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`driver.js`** | `1.14.0` (MIT) | Full (framework-agnostic TS + `.d.ts`) | **~5 kB** (`0` runtime deps) | Focus management, keyboard nav, multi-route step transitions, responsive popover positioning, missing-element handling | **Selected** for guided product walkthroughs |
| **`motion`** (`motion/react`) | `15.0.1` (MIT) | Core APIs (`LazyMotion`, `m`, `domAnimation`, `AnimatePresence`, `MotionConfig`, `useReducedMotion`) compatible with React `18.2+` (avoid `AnimateView`, React `19.3+`) | **~5 kB** initial via `LazyMotion` + `m` | First-class `<MotionConfig reducedMotion="user">` OS reduced-motion enforcement | **Selected** (purposeful modal/drawer/panel transitions only) |
| **`@axe-core/playwright`** | `4.14.0` (MPL-2.0, devOnly) | Native TypeScript + `playwright-core >= 1.0.0` | **0 B** (devDependency) | Automated WCAG 2.0/2.1/2.2 `AA` audits (`AxeBuilder`) across desktop and mobile viewports | **Selected** as mandatory E2E accessibility gate |
| **Tailwind CSS v4 + shadcn/ui** | `tailwindcss 4.3.5` / `radix-ui` (MIT) | Full | `~7 kB` CSS + `~15–25 kB` JS | Strong Radix focus trapping; requires migrating existing 315-line semantic token CSS | **Not adopted** — retain & upgrade existing pure CSS custom properties token system (zero churn, ~1–4 kB CSS, preserved selectors; implement WAI-ARIA focus trap & Escape hooks directly) |
| **Storybook** | `8.x` (MIT) | Full | Dev-only (~150+ MB node_modules bloat) | Isolated component sandbox | **Not adopted** — unnecessary overhead for a compact operational console already verified via Vitest + Playwright + axe-core |

---

## 2. Design & Engineering Skills Evaluation

1. **Installed Project Skills Inspected (`.agents/skills/` & `~/.gemini/`)**: Verified `ai-ml-pipeline`, `backend-api-db`, `devops-deploy`, `repo-architecture`, `security-review`, and `testing-debugging` are active locally.
2. **External UX Skills Evaluated**:
   - **`vercel-labs/agent-skills` (`web-design-guidelines`, MIT)**: Very high fit — concise UI/UX, form accessibility, focus-ring, contrast, and responsive layout checklist aligned with our TypeScript + CSS token architecture.
   - **`anthropics/skills` (`frontend-design`, Apache-2.0)**: High fit — institutional visual craft guidance (information-dense surfaces, crisp tabular typography, purposeful hierarchy without generic gradients or glassmorphism slop).
   - **`nextlevelbuilder/ui-ux-pro-max` (MIT)**: Moderate fit — assumes Tailwind/shadcn class patterns; skipped in favor of our pure CSS token system to avoid dual styling dialects.

---

## 3. Architectural Principles Adopted
- **Institutional Financial UI**: Cool slate surfaces, dark/light theme support driven via semantic CSS custom properties (`tokens.css`), `tabular-nums` alignment on all amounts, timestamps, and risk scores, subtle 1px hairline borders instead of heavy drop shadows or neon gradients.
- **Lazy-Loaded Optional Flows**: Split interactive walkthrough (`driver.js`) and Live Simulator / Test Lab components cleanly via React `lazy`/`Suspense` so core login and overview routes stay minimal.
- **Accessible Overlays**: Every modal, onboarding welcome dialog, and mobile drawer implements `role="dialog"`, `aria-modal="true"`, `Escape` key closing, Tab focus trapping, and focus restoration.
