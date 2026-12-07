# Isolated Live Trade Simulator Architecture

## 1. Goals & Safety Boundaries
The **Live Simulator** (`Live Simulator` sidebar tab) demonstrates real-time trade scoring, streaming risk histograms, and investigation escalation using the **exact same `AnalysisService.ingest_live_trade` pipeline and offline `IsolationForest` artifact (`iforest-v1.0.0`)**—without mutating model weights or polluting production metrics.

- **Synthetic Identification**: Simulated trades carry `source="simulation"`, `is_simulated=True`, `simulation_session_id`, and `simulation_scenario`.
- **Production Exclusion**: `AnalyticsService.get_analytics_overview()`, `_increment_rule_counts()`, `GET /api/v1/transactions` (default `include_simulated=false`), and `GET /api/v1/transactions/export` exclude simulated records automatically.
- **Safe Reset**: `DELETE /api/v1/simulator/reset` (`analyst`/`admin`) stops active simulation tasks and removes **only** records where `is_simulated=True` (plus their linked investigation cases), leaving all production transactions and cases untouched (`production_rows_untouched: true`).

## 2. Bounded Concurrency & Persistence (`SimulationManager`)
[`simulator_service.py`](../backend/app/services/simulator_service.py) enforces strict bounds suitable for single-node SQLite WAL deployment:
- `MAX_GLOBAL_ACTIVE = 2` concurrent simulator streams globally
- `MAX_USER_ACTIVE = 1` active stream per authenticated user (`HTTP 429` returned cleanly on excess starts)
- `max_volume = 150` trades per stream, `interval_ms` bounded to `[150, 5000]`
- Background asyncio tasks open isolated short-lived SQLAlchemy sessions (`sessionmaker(bind=db.get_bind())`) per trade tick via `asyncio.to_thread(...)`, preventing request-scoped session sharing or SQLite lock contention.

## 3. Supported Test Scenarios
1. **`normal`**: Routine liquid trades (`LOW`/`MEDIUM` expected).
2. **`high_frequency`**: Elevated 1-hour execution velocity bursts (`velocity_1h` spikes).
3. **`unusual_amounts`**: Fat-finger price deviations and large notional blocks.
4. **`repeated_patterns`**: High order-to-trade spoofing and elevated self-trade wash ratios.
5. **`structuring`**: Sub-threshold multi-signal anomalies tuned just below deterministic rule cutoffs (`RULE_* = 0.0`), demonstrating `Policy D4` ML preservation.
6. **`mixed`**: Balanced stream blending baseline executions and surveillance anomalies.

## 4. SSE Streaming & Nginx Configuration
- Backend `GET /api/v1/simulator/sessions/{session_id}/stream` streams Server-Sent Events (`snapshot`, `trade`, `heartbeat`, `done`) cleanly.
- [`frontend/src/api/client.ts`](../frontend/src/api/client.ts) reads SSE via authenticated `fetch()` (`Authorization: Bearer <token>` header—never passing JWTs in URL query strings).
- [`frontend/nginx.conf`](../frontend/nginx.conf) configures `proxy_http_version 1.1`, `proxy_buffering off;`, `proxy_cache off;`, and `proxy_read_timeout 300s;` inside `location /api/` so live events render immediately without proxy buffering delays.
- Browser reload state recovery automatically reconnects to active `running` / `paused` sessions via `GET /api/v1/simulator/sessions`.
