# Synthetic Test Lab Guide

## 1. Purpose
The **Test Lab** workspace (`Test Lab` sidebar tab) eliminates guesswork when validating CSV ingestion, error reporting, and AI anomaly scoring. All fixtures are deterministically seeded synthetic trade records—no external accounts or real brokerage records are used.

## 2. Backend Endpoints
- `GET /api/v1/test-lab/datasets` (`viewer`, `analyst`, `admin`): Returns catalog metadata, server ingestion limits (`5,242,880` bytes max / `5,000` rows max matching live CSV upload), and the authoritative 14-column `DATA_DICTIONARY`.
- `GET /api/v1/test-lab/datasets/{dataset_id}/download` (`viewer`, `analyst`, `admin`): Generates and streams downloadable `.csv` fixtures cleanly with formula-safe headers.

## 3. Available Synthetic Test Packs
| Dataset ID | Rows | Seed | Purpose |
| :--- | :---: | :---: | :--- |
| `dataset_a_normal` | 25 | 202601 | Baseline normal equity/FX/crypto orders expecting `LOW`/`MEDIUM` scores (`< 60`). |
| `dataset_b_suspicious` | 20 | 202602 | Deliberate wash-trade, spoofing OTT, velocity burst, offshore block, and sub-threshold structuring scenarios (`HIGH`/`CRITICAL`). |
| `dataset_c_mixed` | 40 | 202603 | Realistic triage mix (32 baseline + 8 anomalous rows) for investigation testing. |
| `dataset_d_edge_cases` | 10 | 202604 | Boundary validation pack (negative quantity, `NaN` price, malformed timestamp, missing symbol, duplicate ID) paired with valid control rows. |
| `dataset_e_large` | 500 | 202605 | Controlled vectorized batch throughput benchmark within server caps. |
| `template` | 1 | 202600 | Clean schema starter CSV with headers and one valid synthetic example row. |

## 4. Client-Side Pre-Upload Inspector & Isolation
In [`TestLabPanel.tsx`](../frontend/src/components/TestLabPanel.tsx), selecting any `.csv` file runs immediate local client inspection before sending bytes to `POST /api/v1/transactions/upload`:
- Verifies extension `.csv` / non-empty size `<= 5 MB` and line count `<= 5,000`.
- Checks required headers (`external_trade_id`, `account_id`, `symbol`, `side`, `quantity`, `price`, `trade_timestamp`) and warns if optional columns will fall back to defaults.
- Defaults **Tag uploaded batch as isolated synthetic test data (`[SIM]`)** to checked (`?is_simulated=true`) and requires explicit operator confirmation before enabling **Confirm & Analyze CSV**.
- Displays post-upload summary metrics (`Received`, `Accepted`, `Duplicates`, `Rejected`, `Flagged`) plus a per-row validation error table and one-click anomaly inspection.
