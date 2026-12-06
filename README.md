# Trade Sentinel AI

A beginner-friendly, local-first financial trade surveillance and anomaly investigation web application.

> **Looking for deep architectural specs, load benchmarks, and developer commands?** See [README_TECHNICAL.md](README_TECHNICAL.md).

---

## 1. What Is Trade Sentinel AI?

**Trade Sentinel AI** is a web application that watches financial trade records (such as stock, cryptocurrency, or foreign-currency orders) and helps human reviewers spot unusual or risky trades quickly.

### A Simple Real-World Example
Imagine an account that normally buys 50 shares of Apple stock around 2:00 PM at the normal market price. One night at 2:15 AM, that same account sends 28 rapid orders in one hour, cancels most of them, trades heavily with itself, and routes $1.2 million through an offshore jurisdiction at an unusual price.

Even if a busy compliance team receives thousands of trades every hour, **Trade Sentinel AI** checks each trade automatically, assigns a risk score from `0` to `100`, explains *why* the trade looks unusual in plain English, and lets an analyst open an investigation case.

### Who Might Use It?
- **Compliance and risk analysts** reviewing flagged trades and documenting investigations.
- **Students and engineers** learning how artificial intelligence (AI) and rule checks work together inside a real full-stack application.
- **Software teams** exploring explainable anomaly detection running completely locally via Docker without cloud lock-in.

---

## 2. Understanding the Problem

Financial firms monitor transactions continuously for several reasons:

- **Unusual trading behavior**: Activity that looks very different from normal market patterns (for example, sudden trade sizes or unusual trading hours).
- **Transaction monitoring**: Automatically checking incoming trades one by one or in bulk spreadsheets (CSV — *Comma-Separated Values* files) to flag items for review.
- **Market manipulation**: Attempts to distort prices or fake trading demand (for example, *wash trading*, where the same actor trades with themselves to create fake volume, or *spoofing*, where someone floods orders and cancels them).
- **Fraud detection**: Identifying unauthorized, deceptive, or policy-violating financial activity.
- **Investigation**: The human follow-up step where an analyst checks the evidence, adds notes, escalates serious cases, or marks harmless false alarms.

### Suspicious Activity Is Not Confirmed Fraud
A high risk score does **not** prove a crime or fraud occurred. For example, a legitimate institutional investor might place a very large trade late at night for valid business reasons. Trade Sentinel AI surfaces **suspicious signals** so trained human investigators can review them and decide whether the case is confirmed or a harmless false positive.

---

## 3. How Does Trade Sentinel AI Work?

Trade Sentinel AI scores every trade through seven clear steps:

```mermaid
flowchart TD
    S1["1. Trade Enters System (Live Form, API, or CSV File)"] --> S2["2. Validate Input Data (Format, Numbers, Safety Checks)"]
    S2 --> S3["3. AI Model Checks Unusual Patterns (Isolation Forest)"]
    S2 --> S4["4. Deterministic Rules Check Known Red Flags"]
    S3 --> S5["5. Risk Engine Combines Both Signals Safely"]
    S4 --> S5
    S5 --> S6["6. Produce Score (0-100), Risk Level & Plain-English Reasons"]
    S6 --> S7["7. Save to Database & Show on Investigator Dashboard"]
```

1. **Transactions enter the application**: A user submits a single trade in the dashboard, sends JSON data to the Application Programming Interface (API), or uploads a `.csv` spreadsheet with up to `5,000` trades.
2. **The system validates transaction data**: Before scoring, the backend checks that required fields exist, numbers are finite (rejecting broken text like `NaN` or `Infinity`), file sizes stay under `5 MB`, and CSV headers are valid.
3. **The AI model looks for unusual patterns**: A pre-trained Machine Learning (ML) model converts each trade into 10 numerical signals and compares how unusual that combination looks compared to normal trades.
4. **Rule-based checks identify known suspicious behavior**: Eight clear financial rules check specific red flags (such as trade value >= `$1,000,000`, high self-trade ratio, or high-risk jurisdiction).
5. **The risk engine combines relevant signals**: The system blends the AI score and rule score, applies context adjustments, and ensures strong AI detections are not silenced even if no rule threshold was crossed.
6. **The system produces a risk assessment**: Every trade receives an ML score, a rule score, a combined hybrid score (`0–100`), a label (`LOW`, `MEDIUM`, `HIGH`, or `CRITICAL`), an anomaly flag (`>= 60.0`), and human-readable reasons.
7. **Investigators inspect results through the dashboard**: Analysts filter transactions, open explanation popups, create investigation cases, update case statuses, and review audit logs.

---

## 4. Understanding the AI Concepts

### Machine Learning (ML)
- **Simple definition**: Software that learns patterns from historical examples instead of following only hand-written `if/else` statements.
- **How Trade Sentinel AI uses it**: During offline setup, the system trains a model on `1,800` synthetic trade examples so it recognizes what typical trades look like.
- **Small example**: Just as a bank notices when a card suddenly buys items far outside your normal spending pattern, ML spots unusual combinations of trade size, speed, and price.

### Anomaly Detection
- **Simple definition**: Finding rare records that stand out from normal data without needing every future fraud trick programmed in advance.
- **How Trade Sentinel AI uses it**: Instead of memorizing only past attacks, the model measures how "isolated" or unusual each new trade looks relative to normal trading behavior.
- **Small example**: If 99% of trades happen during normal market hours with low cancellation rates, an off-hours burst stands out immediately as an anomaly.

### Isolation Forest
- **Simple definition**: A popular Machine Learning algorithm that builds many random decision trees to see how quickly a data point gets separated from normal points. Unusual points get separated in very few splits.
- **How Trade Sentinel AI uses it**: Uses `scikit-learn`'s `IsolationForest` loaded once at backend startup to score each incoming trade independently in about `10 milliseconds`.
- **Small example**: Picking a bright neon jacket out of a crowd of dark coats takes one glance; picking one coat out of hundreds of identical coats takes many questions.

### Deterministic Rules
- **Simple definition**: Exact, predictable `if/else` business checks written by humans.
- **How Trade Sentinel AI uses it**: Runs 8 transparent surveillance rules, including extreme trade value (`>= $1,000,000`), high order-to-trade ratio (`>= 12x`), wash/self-trade ratio (`>= 0.40`), and high-risk jurisdictions (`CAY`, `BVI`, `PAN`, etc.).
- **Small example**: "If `self_trade_ratio >= 0.40`, raise the `RULE_WASH_TRADE` alert immediately."

### Hybrid Scoring
- **Simple definition**: Combining Machine Learning flexibility with strict human rules into one final decision.
- **How Trade Sentinel AI uses it**: Blends ML (`55%`) and rule weights (`45%`), enforces severity floors when multiple rules fire, and protects strong ML detections (`>= 65`) so subtle suspicious patterns just below hard rule cutoffs are still flagged.
- **Small example**: If an account splits trades cleanly below every rule threshold (`self_trade_ratio = 0.34`, `velocity = 11`, `order_to_trade_ratio = 9.5`), rules score `0`, but hybrid scoring preserves the strong ML score (`81.03`) and still flags the trade.

### Risk Score
- **Simple definition**: A single number showing how unusual or risky a transaction appears.
- **How Trade Sentinel AI uses it**: Outputs a `hybrid_score` from `0` to `100` mapped to `LOW` (`< 35`), `MEDIUM` (`35–64.99`), `HIGH` (`65–84.99`), or `CRITICAL` (`>= 85`), marking any score `>= 60` as an anomaly.
- **Small example**: A routine `50`-share daytime stock trade might score `18` (`LOW`), while an off-hours offshore wash trade scores `88` (`CRITICAL`).

### Explainability
- **Simple definition**: Showing *why* software made a decision instead of giving only a mysterious number.
- **How Trade Sentinel AI uses it**: Stores a plain-English summary, every triggered rule name, and the top 4 unusual numeric features (`z-scores`, meaning how far each value is from typical trades).
- **Small example**: Instead of just saying "Score: 81", the dashboard explains: `"Statistical outlier in Self-trade / wash ratio (+8.12)"` and `"High-risk counterparty/jurisdiction"`.

---

## 5. Application Architecture & Technology Stack

Trade Sentinel AI is organized into four clear parts:

1. **Frontend (Web Dashboard)**: The screens, charts, forms, and tables you see in your browser.
2. **Backend (API Server)**: Receives requests from the frontend, checks user permissions, runs validations, and orchestrates scoring and database writes.
3. **AI Engine**: Extracts 10 numerical trade features, runs the pre-trained `IsolationForest` model, applies deterministic rules, and produces explanations.
4. **Database**: Stores users, analyzed transactions, investigation cases, rule counters, and audit logs reliably on disk.

| Technology | Simple Explanation | Why It Is Used |
| :--- | :--- | :--- |
| **FastAPI** | Python framework for building APIs | Powers the backend web server and interactive `/docs` API page |
| **React** | JavaScript library for building user interfaces | Renders the dashboard tabs, charts, tables, and detail modals |
| **TypeScript** | JavaScript with strict type checking | Catches data-shape bugs before code runs in the browser |
| **SQLite** | Lightweight file-based database (`WAL` mode) | Stores all trades, cases, and logs persistently with zero external database setup |
| **SQLAlchemy** | Python toolkit for working with databases | Safely reads and writes records using parameterized queries |
| **Alembic** | Database schema migration tool | Tracks and upgrades database tables and indexes safely over time |
| **Isolation Forest** | Machine learning anomaly detection algorithm (`scikit-learn`) | Spots unusual combinations of trading features automatically |
| **Docker** | Container packaging tool (with Nginx + Docker Compose) | Runs the entire frontend, backend, and database consistently with two commands |

---

## 6. Implemented Features

- **Live Transaction Ingestion**: Submit individual trades from the UI or `POST /api/v1/live-trades` and receive instant risk scores and explanations.
- **CSV Batch Upload & Validation**: Upload `.csv` spreadsheets up to `5 MB` / `5,000` rows, validating encodings, headers, and numeric bounds while skipping duplicate IDs safely.
- **AI Anomaly Detection & 8 Deterministic Rules**: Combines `IsolationForest` with 8 transparent financial checks.
- **Hybrid Risk Scoring & Explanations**: Produces combined `0–100` risk scores, severity labels, triggered rules, and feature outlier breakdowns.
- **Analytics Dashboard**: Displays total trades, anomaly counts, average risk score, risk-level breakdown, and top triggered rules.
- **Investigation Workflows**: Open cases on flagged trades, assign owners, edit notes, and transition statuses (`open`, `in_review`, `escalated`, `resolved_confirmed`, `resolved_false_positive`).
- **Authentication & Role-Based Access Control (RBAC)**: Password login with JSON Web Tokens (JWT) and three roles (`viewer` read-only, `analyst` triage/ingest, `admin` user management).
- **Safe CSV Export & Audit Logs**: Neutralizes dangerous spreadsheet formulas (`=`, `+`, `-`, `@`) on export and logs logins, trade uploads, and case edits.

---

## 7. Dashboard Screenshots

| Sign-In Screen & Live Health Indicator | Operational Overview & Rule Charts |
| :---: | :---: |
| ![Sign-In Screen](docs/screenshots/01_login.png)<br/>*Verifies backend/AI readiness before signing in.* | ![Analytics Overview](docs/screenshots/02_overview.png)<br/>*Summarizes total transactions, anomalies, and top rules.* |
| **Live Trade Entry & CSV Batch Upload** | **Explainable Anomaly Detail Modal** |
| ![Monitor and Upload](docs/screenshots/03_monitor_upload.png)<br/>*Inject single live trades or upload CSV batches.* | ![Anomaly Modal](docs/screenshots/04_anomaly_modal.png)<br/>*Shows ML vs. rule scores, reasons, and feature outliers.* |
| **Filterable Transaction History** | **Investigation Cases & Audit Log** |
| ![Transactions](docs/screenshots/05_transactions.png)<br/>*Search and filter transactions by risk, source, or symbol.* | ![Investigations](docs/screenshots/06_investigations.png)<br/>*Manage investigation cases and inspect audit records.* |

---

## 8. Installation & Quick Start

### Prerequisites (What You Need First)
To run the full application with Docker (recommended for beginners):
- **Git** (to download the code)
- **Docker** and **Docker Compose** (to build and run the isolated containers)
- **Python `3.12+`**, **Node.js `20+`**, and **pnpm** (needed by `make setup` to install local test/development environments)
- Free network ports **`6680`** (dashboard) and **`9999`** (backend API)

### Step-by-Step Quick Start

```bash
git clone https://github.com/Sai-shashank-2005/trade-investigation-platform.git
cd trade-investigation-platform
make setup
make up
```

**What each command does:**
- `git clone ...` downloads the repository to your machine.
- `cd trade-investigation-platform` moves into the project folder.
- `make setup` checks required tools, generates a private `.env` file with random secure passwords (without overwriting if one already exists), installs Python and JavaScript dependencies, and checks the Docker Compose config.
- `make up` builds the Docker images, runs database migrations automatically, and waits until both containers report healthy status.

### Open the Application
- **Web Dashboard (Frontend)**: `http://localhost:6680`
- **Backend API Base / Health**: `http://localhost:9999` (`http://localhost:9999/health`)
- **Interactive API Docs (Swagger)**: `http://localhost:9999/docs`

*(To view the local demo passwords generated inside your private `.env` file, run `grep '^BOOTSTRAP_.*_PASSWORD=' .env` in your terminal.)*

### Stop the Application Safely
```bash
make down
```
This stops the containers while **keeping your database volume and `.env` file intact**. Run `make help` to see all available commands (including `make test`, `make lint`, `make health`, and `make logs`).

---

## 9. Understanding the Project Structure

```text
trade-investigation-platform/
├── backend/       # Python FastAPI server, AI model training/inference, database models & tests
├── frontend/      # React + TypeScript web dashboard, Vite config, Nginx proxy & browser tests
├── benchmarks/    # Scripts and JSON reports measuring AI accuracy, speed, soak & OWASP ZAP scans
├── docs/          # Architecture, case study, benchmark compendium, screenshots & release audits
├── scripts/       # Helper shell/Python scripts (such as secure .env secret generation)
├── Makefile       # Single-command shortcuts (`make setup`, `make up`, `make test`, `make down`)
└── docker-compose.yml
```

- **`backend/`**: Contains the API routes (`app/api/`), business logic and hybrid risk engine (`app/services/`), ML training/prediction (`app/ml/`), pre-trained artifacts (`artifacts/`), database migrations (`alembic/`), and automated tests (`tests/`).
- **`frontend/`**: Contains the React TypeScript user interface (`src/`), Nginx production web server config (`nginx.conf`), unit tests (`Vitest`), and browser end-to-end tests (`Playwright`).
- **`benchmarks/`**: Contains reproducible Python scripts and raw results for model evaluation, CSV upload speedups, 15-minute load soak testing, real-world dataset evaluation, and OWASP ZAP security scans.
- **`docs/`**: Contains deep-dive guides, screenshots, and audit reports.
- **`scripts/`**: Contains [`init_local_env.sh`](scripts/init_local_env.sh) and checkpoint utilities.

---

## 10. Understanding the Results

### Plain-English Guide to Evaluation Metrics
Suppose we test the system on `100` trades where `10` are real anomalies and `90` are normal:
- **Precision** (*"When it raises an alarm, how often is it right?"*): If it flags `10` trades and `9` are truly anomalous, Precision is `90%`.
- **Recall** (*"Out of all real anomalies, how many did it catch?"*): If there were `10` anomalies and it caught `9`, Recall is `90%`.
- **F1 Score**: A single balance between Precision and Recall (`0.0` to `1.0`, higher is better).
- **False-Positive Rate (FPR)**: The share of normal trades wrongly flagged as suspicious (for example, `1` normal trade flagged out of `90` = `1.1%` FPR).
- **ROC-AUC** (*Area Under the Receiver Operating Characteristic Curve*): Measures how well risk scores rank true anomalies higher than normal trades (`0.5` = random guessing, `1.0` = perfect ranking).

### Benchmark Results (Synthetic vs. Real-World)

| Benchmark Dataset | Scope & Conditions | Precision | Recall | F1 Score | ROC-AUC | False-Positive Rate |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Synthetic Trade Surveillance** (`n = 600` test, `36` anomalies, `6%` rate) | Generated synthetic trading patterns matching the app's 10 features | `0.9231` | `1.0000` | `0.9600` | `1.0000` | `0.0053` |
| **Synthetic Sub-Threshold Structuring** | Subtle multi-signal test just below fixed rule cutoffs | `—` | `—` | `0.9799` | `—` | `—` |
| **Real-World ULB Credit Card (`OpenML #1597`) — Zero-Shot Pretrained Model** | Mapped `Amount` only (`10,000` test rows, missing trade fields & card `V1..V28` features) | `1.0000` | **`0.1467`** | `0.2558` | `0.5778` | `0.0000` |
| **Real-World ULB Credit Card (`OpenML #1597`) — Native 29-Feature Isolation Forest** | Re-fitted chronologically on real card `V1..V28` + `Amount` (`56,962` test rows, `75` frauds = `0.13%` rate) | `0.0802` | **`0.5600`** | `0.1402` | **`0.9520`** | `0.0085` |

### Why Synthetic Scores Do Not Guarantee Real-World Performance
- Synthetic data is clean, balanced (`6%` anomalies), and generated to mirror known manipulation scenarios. Real-world financial data is noisy, shifts over time, and has extreme rarity (`0.13%` fraud in the held-out ULB split).
- **Important Recall Limitation**: As shown above, when the pretrained market-surveillance model was tested zero-shot on credit-card logs lacking market-microstructure signals, recall dropped to `14.67%` (`ROC-AUC 0.5778`). Even when re-fitted natively on the real ULB dataset's 29 features without seeing fraud labels, the unsupervised Isolation Forest ranked frauds well (`0.9520` ROC-AUC) **but caught `56.0%` of frauds (`42 / 75`) at `8.02%` precision** (`0.85%` FPR)—making it useful as a **first-stage triage queue** for human analysts rather than an automated block/approve engine.
- **License & Attribution**: Real-world experiments used the publicly available *Credit Card Fraud Detection* dataset (`MLG-ULB & Worldline`, OpenML `#1597`, **Database Contents License DbCL v1.0**, Dal Pozzolo et al., CIDM IEEE 2015), cached outside Git under `.state/`.

---

## 11. Security & Reliability

- **Login Rate Limiting**: Limits repeated login attempts per IP address (`20` per `60s`) and per username (`10` per `60s`), returning `HTTP 429` with a `Retry-After` header, while executing equal password-hashing work on missing usernames to reduce username guessing.
- **Password & Token Security**: Hashes passwords with `PBKDF2-HMAC-SHA256` (`260,000` iterations and random salts) and uses signed `JWT` tokens with strict `APP_ENV=production` secret guards.
- **Input Validation & Export Safety**: Enforces `5 MB` / `5,000`-row CSV caps, rejects malformed files/NUL bytes cleanly (`400`/`413`), and neutralizes spreadsheet formula prefixes on export.
- **Database Migrations**: Alembic manages schema updates (`0001_initial_schema` -> `0002_analytics_summary`) reproducibly, including a `64 MB` SQLite journal size limit added after a 15-minute soak test.
- **Automated Tests & Security Scanning**: Verified with `29` backend tests (`pytest` + `Hypothesis`), frontend `Vitest` and `Playwright` end-to-end browser tests, a `15`-minute `61,271`-request soak test (`0.0%` errors), and **OWASP ZAP** scans (`64 PASS / 0 FAIL` frontend, `119 PASS / 0 FAIL` backend OpenAPI).

> **Important Note**: Automated tests and dynamic security scans reduce engineering risk, **but no scan or test suite guarantees complete security** against all possible threats or production misconfigurations.

---

## 12. Learning Resources Inside This Repository

| Document | Purpose |
| :--- | :--- |
| [`README_TECHNICAL.md`](README_TECHNICAL.md) | Full developer, API, benchmark, and Make command technical reference |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Deep dive into system boundaries, Hybrid `Policy D4`, concurrency, and database schema |
| [`docs/CASE_STUDY.md`](docs/CASE_STUDY.md) | Engineering stories of the 8 real defects uncovered and fixed during QA & soak testing |
| [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md) | Complete AI accuracy tables, CSV speedup, analytics scaling (`100..50k` rows), and soak numbers |
| [`docs/DEMO_STORYBOARD.md`](docs/DEMO_STORYBOARD.md) | 3-minute guided walkthrough script for live demos |
| [`docs/FINAL_RELEASE_REPORT.md`](docs/FINAL_RELEASE_REPORT.md) | Overall `v1.0.0` validation scorecard across code, security, soak, and deployment gates |
| [`docs/PRE_RELEASE_AUDIT.md`](docs/PRE_RELEASE_AUDIT.md) | Pre-publication secret scan, dependency audit, and GitHub release readiness check |

---

## 13. Implemented Now vs. Future Improvements

- **Completed & Verified Today**: Local Docker Compose stack (`Nginx` + `FastAPI` + `SQLite WAL`), unified live & CSV scoring, non-suppressive `Policy D4` hybrid scoring, RBAC + login rate limiting, `rule_trigger_counts` analytics optimization, `29` backend tests, `Playwright` end-to-end tests, OWASP ZAP scans, 15-minute soak test, and ULB real-world evaluation.
- **Planned / Not Yet Implemented**:
  - **PostgreSQL + PgBouncer** for multi-writer enterprise scale (local deployment currently uses SQLite WAL).
  - **Shared Redis rate limiting** across multiple API worker replicas (current limiter runs inside each backend process).
  - **Asynchronous background job queue** for CSV uploads larger than `5,000` rows.
  - **Offline retraining on real institutional trade surveillance data** (current model parameters are calibrated on synthetic surveillance features).
  - **Public cloud hosting deployment** (not yet provisioned; current stack runs locally via Docker Compose).

---

## 14. License & Contributing

- **License**: Released under the [MIT License](LICENSE).
- **Contributing**:
  1. Fork/clone the repository and run `make setup` to prepare your local environment.
  2. Create a feature branch from `main`.
  3. Keep changes well-tested and run `make lint` and `make test` before opening a pull request.
  4. Never commit `.env` files, local `.db` files, or secrets.
