"""Bounded, isolated live trade simulation runner passing trades through AnalysisService."""

from __future__ import annotations

import queue
import threading
import time
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any, Literal, cast

import numpy as np
from sqlalchemy import ColumnElement, delete, select
from sqlalchemy.engine import CursorResult
from sqlalchemy.orm import Session, sessionmaker

from app.models.investigation import Investigation
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.simulator import (
    SimulationEvent,
    SimulationResetResponse,
    SimulationScenario,
    SimulationSessionResponse,
    SimulationStartRequest,
    SimulationStatus,
)
from app.schemas.trade import LiveTradeRequest
from app.services.analysis_service import AnalysisService
from app.services.audit_service import record_audit_event

MAX_GLOBAL_ACTIVE = 2
MAX_USER_ACTIVE = 1
MAX_SUBSCRIBERS_PER_SESSION = 5
MAX_SESSION_HISTORY = 24
MAX_RECENT_EVENTS = 60

_SIM_SYMBOLS = [
    ("AAPL", "EQUITY", 225.0),
    ("MSFT", "EQUITY", 430.0),
    ("NVDA", "EQUITY", 140.0),
    ("BTC-USD", "CRYPTO", 95000.0),
    ("EUR-USD", "FX", 1.08),
]


class SimulationLimitError(Exception):
    """Raised when active simulation concurrency limits are exceeded."""


class SimulationNotFoundError(Exception):
    """Raised when a simulation session ID is unknown or unauthorized."""


@dataclass
class _SimSession:
    session_id: str
    owner_id: int
    owner_username: str
    scenario: SimulationScenario
    status: SimulationStatus
    total_count: int
    interval_ms: int
    seed: int
    started_at: datetime
    updated_at: datetime
    start_monotonic: float = field(default_factory=time.monotonic)
    processed_count: int = 0
    flagged_count: int = 0
    normal_count: int = 0
    rejected_count: int = 0
    score_histogram: dict[str, int] = field(
        default_factory=lambda: {"0-34": 0, "35-59": 0, "60-84": 0, "85-100": 0}
    )
    recent_events: list[SimulationEvent] = field(default_factory=list)
    subscribers: list[queue.Queue[SimulationEvent | None]] = field(default_factory=list)
    stop_event: threading.Event = field(default_factory=threading.Event)
    resume_event: threading.Event = field(default_factory=threading.Event)

    def __post_init__(self) -> None:
        self.resume_event.set()

    def snapshot(self) -> SimulationSessionResponse:
        elapsed = max(0.05, time.monotonic() - self.start_monotonic)
        tps = round(self.processed_count / elapsed, 2) if self.processed_count > 0 else 0.0
        return SimulationSessionResponse(
            session_id=self.session_id,
            owner_id=self.owner_id,
            owner_username=self.owner_username,
            scenario=self.scenario,
            status=self.status,
            total_count=self.total_count,
            interval_ms=self.interval_ms,
            processed_count=self.processed_count,
            flagged_count=self.flagged_count,
            normal_count=self.normal_count,
            rejected_count=self.rejected_count,
            throughput_tps=tps,
            score_histogram=dict(self.score_histogram),
            recent_events=list(self.recent_events),
            started_at=self.started_at,
            updated_at=self.updated_at,
        )


def _bucket_score(score: float) -> str:
    if score >= 85.0:
        return "85-100"
    if score >= 60.0:
        return "60-84"
    if score >= 35.0:
        return "35-59"
    return "0-34"


def _build_synthetic_trade(
    rng: np.random.Generator,
    scenario: SimulationScenario,
    session_id: str,
    seq: int,
) -> LiveTradeRequest:
    base_dt = datetime(2026, 6, 20, 0, 0, tzinfo=UTC)
    sym, asset_cls, base_px = _SIM_SYMBOLS[int(rng.integers(0, len(_SIM_SYMBOLS)))]
    ext_id = f"SIM-{session_id[:6].upper()}-{seq:04d}"

    mode: SimulationScenario = scenario
    if scenario == "mixed":
        sub_modes: tuple[SimulationScenario, ...] = (
            "high_frequency",
            "unusual_amounts",
            "repeated_patterns",
            "structuring",
        )
        mode = "normal" if seq % 4 != 0 else sub_modes[int(rng.integers(0, len(sub_modes)))]

    if mode == "normal":
        ref_px = round(base_px * float(rng.uniform(0.98, 1.02)), 4)
        px = round(ref_px * (1.0 + float(rng.normal(0.0, 0.005))), 4)
        qty = max(1.0, round(float(np.exp(rng.normal(8.8, 0.7))) / max(px, 0.01), 3))
        ts = (base_dt + timedelta(hours=14, minutes=seq % 55)).isoformat()
        return LiveTradeRequest(
            external_trade_id=ext_id,
            account_id=f"SIM-ACC-{100 + (seq % 15)}",
            symbol=sym,
            asset_class=asset_cls,  # type: ignore[arg-type]
            side="BUY" if seq % 2 == 0 else "SELL",
            quantity=qty,
            price=px,
            reference_price=ref_px,
            counterparty=f"SIM-CP-{1 + (seq % 8):02d}",
            jurisdiction="US",
            trade_timestamp=datetime.fromisoformat(ts),
            velocity_1h=float(rng.integers(1, 5)),
            order_to_trade_ratio=round(float(rng.uniform(1.1, 3.8)), 2),
            counterparty_risk=round(float(rng.uniform(0.08, 0.25)), 3),
            self_trade_ratio=round(float(rng.uniform(0.0, 0.06)), 3),
        )

    if mode == "high_frequency":
        ref_px = base_px
        px = round(ref_px * 1.055, 4)
        ts = (base_dt + timedelta(hours=15, minutes=seq % 50)).isoformat()
        return LiveTradeRequest(
            external_trade_id=ext_id,
            account_id="SIM-ACC-HFT-01",
            symbol="NVDA",
            asset_class="EQUITY",
            side="BUY" if seq % 2 == 0 else "SELL",
            quantity=950.0,
            price=px,
            reference_price=ref_px if ref_px != base_px else 140.0,
            counterparty="SIM-CP-HFT",
            jurisdiction="US",
            trade_timestamp=datetime.fromisoformat(ts),
            velocity_1h=float(rng.integers(24, 48)),
            order_to_trade_ratio=round(float(rng.uniform(18.0, 32.0)), 2),
            counterparty_risk=0.44,
            self_trade_ratio=0.14,
        )

    if mode == "unusual_amounts":
        px = 498.0
        ts = (base_dt + timedelta(hours=2, minutes=seq % 50)).isoformat()
        return LiveTradeRequest(
            external_trade_id=ext_id,
            account_id="SIM-ACC-BLK-02",
            symbol="MSFT",
            asset_class="EQUITY",
            side="SELL",
            quantity=4200.0,
            price=px,
            reference_price=430.0,
            counterparty="SIM-CP-OFFSHORE",
            jurisdiction="BVI",
            trade_timestamp=datetime.fromisoformat(ts),
            velocity_1h=8.0,
            order_to_trade_ratio=3.2,
            counterparty_risk=0.84,
            self_trade_ratio=0.18,
        )

    if mode == "repeated_patterns":
        ts = (base_dt + timedelta(hours=16, minutes=seq % 50)).isoformat()
        return LiveTradeRequest(
            external_trade_id=ext_id,
            account_id="SIM-ACC-WASH-03",
            symbol="AAPL",
            asset_class="EQUITY",
            side="BUY" if seq % 2 == 0 else "SELL",
            quantity=2400.0,
            price=242.0,
            reference_price=225.0,
            counterparty="SIM-CP-MIRROR",
            jurisdiction="CAY",
            trade_timestamp=datetime.fromisoformat(ts),
            velocity_1h=22.0,
            order_to_trade_ratio=14.5,
            counterparty_risk=0.82,
            self_trade_ratio=0.68,
        )

    # structuring: sub-threshold pattern testing Policy D4 ML preservation
    ts = (base_dt + timedelta(hours=14, minutes=seq % 50)).isoformat()
    return LiveTradeRequest(
        external_trade_id=ext_id,
        account_id="SIM-ACC-STR-04",
        symbol="AAPL",
        asset_class="EQUITY",
        side="BUY",
        quantity=105.0,
        price=225.0,
        reference_price=224.5,
        counterparty="SIM-CP-HK01",
        jurisdiction="HK",
        trade_timestamp=datetime.fromisoformat(ts),
        velocity_1h=11.0,
        order_to_trade_ratio=9.5,
        counterparty_risk=0.62,
        self_trade_ratio=0.34,
    )


class SimulationManager:
    """Thread-safe manager for bounded, isolated live trade simulation sessions."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._sessions: dict[str, _SimSession] = {}

    def _active_count_locked(self, owner_id: int | None = None) -> int:
        return sum(
            1
            for s in self._sessions.values()
            if s.status in {"running", "paused"} and (owner_id is None or s.owner_id == owner_id)
        )

    def _prune_old_sessions_locked(self) -> None:
        if len(self._sessions) <= MAX_SESSION_HISTORY:
            return
        completed = [
            s.session_id
            for s in sorted(self._sessions.values(), key=lambda x: x.updated_at)
            if s.status in {"completed", "stopped"}
        ]
        for sid in completed[: max(0, len(self._sessions) - MAX_SESSION_HISTORY)]:
            self._sessions.pop(sid, None)

    def _emit_event(self, sess: _SimSession, event: SimulationEvent) -> None:
        with self._lock:
            sess.recent_events.append(event)
            if len(sess.recent_events) > MAX_RECENT_EVENTS:
                sess.recent_events = sess.recent_events[-MAX_RECENT_EVENTS:]
            sess.updated_at = datetime.now(UTC)
            subs = list(sess.subscribers)
        for q in subs:
            try:
                q.put_nowait(event)
            except queue.Full:
                pass

    def _close_subscribers(self, sess: _SimSession) -> None:
        with self._lock:
            subs = list(sess.subscribers)
        for q in subs:
            try:
                q.put_nowait(None)
            except queue.Full:
                pass

    def start_session(
        self,
        *,
        user: User,
        req: SimulationStartRequest,
        session_factory: sessionmaker[Session],
        analysis_service: AnalysisService,
    ) -> SimulationSessionResponse:
        with self._lock:
            self._prune_old_sessions_locked()
            if self._active_count_locked() >= MAX_GLOBAL_ACTIVE:
                raise SimulationLimitError(
                    f"Maximum {MAX_GLOBAL_ACTIVE} concurrent simulations reached globally."
                )
            if self._active_count_locked(owner_id=user.id) >= MAX_USER_ACTIVE:
                raise SimulationLimitError(
                    "An active simulation is already running. Stop it before starting another."
                )

            sid = uuid.uuid4().hex[:12]
            now = datetime.now(UTC)
            sess = _SimSession(
                session_id=sid,
                owner_id=user.id,
                owner_username=user.username,
                scenario=req.scenario,
                status="running",
                total_count=req.total_count,
                interval_ms=req.interval_ms,
                seed=req.seed,
                started_at=now,
                updated_at=now,
            )
            self._sessions[sid] = sess
            snap = sess.snapshot()

        worker = threading.Thread(
            target=self._run_loop,
            args=(sess, session_factory, analysis_service),
            daemon=True,
            name=f"sim-{sid}",
        )
        worker.start()
        return snap

    def _run_loop(
        self,
        sess: _SimSession,
        session_factory: sessionmaker[Session],
        analysis_service: AnalysisService,
    ) -> None:
        rng = np.random.default_rng(sess.seed)
        try:
            for seq in range(1, sess.total_count + 1):
                if sess.stop_event.is_set():
                    break
                while not sess.resume_event.is_set():
                    if sess.stop_event.is_set():
                        break
                    sess.resume_event.wait(timeout=0.15)
                if sess.stop_event.is_set():
                    break

                payload = _build_synthetic_trade(rng, sess.scenario, sess.session_id, seq)
                now_iso = datetime.now(UTC).isoformat()

                # Stage 1: Received & Validated
                self._emit_event(
                    sess,
                    SimulationEvent(
                        seq=seq,
                        session_id=sess.session_id,
                        external_trade_id=payload.external_trade_id,
                        account_id=payload.account_id,
                        symbol=payload.symbol,
                        asset_class=payload.asset_class,
                        side=payload.side,
                        quantity=payload.quantity,
                        price=payload.price,
                        notional_value=round(payload.quantity * payload.price, 2),
                        stage="processing",
                        timestamp=now_iso,
                    ),
                )

                try:
                    with session_factory() as db:
                        actor = db.get(User, sess.owner_id)
                        txn = analysis_service.ingest_live_trade(
                            db,
                            payload,
                            actor=actor,
                            source="simulation",
                            is_simulated=True,
                            simulation_session_id=sess.session_id,
                            simulation_scenario=sess.scenario,
                        )
                    stage: Literal["analyzed", "flagged"] = (
                        "flagged" if txn.is_anomaly else "analyzed"
                    )
                    with self._lock:
                        sess.processed_count += 1
                        if txn.is_anomaly:
                            sess.flagged_count += 1
                        else:
                            sess.normal_count += 1
                        bucket = _bucket_score(txn.hybrid_score)
                        sess.score_histogram[bucket] = sess.score_histogram.get(bucket, 0) + 1
                    self._emit_event(
                        sess,
                        SimulationEvent(
                            seq=seq,
                            session_id=sess.session_id,
                            transaction_id=txn.id,
                            external_trade_id=txn.external_trade_id,
                            account_id=txn.account_id,
                            symbol=txn.symbol,
                            asset_class=txn.asset_class,
                            side=txn.side,
                            quantity=txn.quantity,
                            price=txn.price,
                            notional_value=round(txn.notional_value, 2),
                            stage=stage,
                            hybrid_score=txn.hybrid_score,
                            ml_score=txn.ml_score,
                            rule_score=txn.rule_score,
                            risk_level=txn.risk_level,
                            is_anomaly=txn.is_anomaly,
                            explanation_summary=str(txn.explanations_json.get("summary") or ""),
                            timestamp=datetime.now(UTC).isoformat(),
                        ),
                    )
                except Exception as exc:
                    with self._lock:
                        sess.processed_count += 1
                        sess.rejected_count += 1
                    self._emit_event(
                        sess,
                        SimulationEvent(
                            seq=seq,
                            session_id=sess.session_id,
                            external_trade_id=payload.external_trade_id,
                            account_id=payload.account_id,
                            symbol=payload.symbol,
                            asset_class=payload.asset_class,
                            side=payload.side,
                            quantity=payload.quantity,
                            price=payload.price,
                            notional_value=round(payload.quantity * payload.price, 2),
                            stage="rejected",
                            explanation_summary=str(exc)[:180],
                            timestamp=datetime.now(UTC).isoformat(),
                        ),
                    )

                if seq < sess.total_count and not sess.stop_event.is_set():
                    sess.stop_event.wait(timeout=sess.interval_ms / 1000.0)
        finally:
            with self._lock:
                if sess.stop_event.is_set():
                    sess.status = "stopped"
                elif sess.status in {"running", "paused"}:
                    sess.status = "completed"
                sess.updated_at = datetime.now(UTC)
            self._close_subscribers(sess)

    def _get_authorized_session(self, session_id: str, user: User) -> _SimSession:
        with self._lock:
            sess = self._sessions.get(session_id)
            if sess is None:
                raise SimulationNotFoundError("Simulation session not found")
            if user.role != "admin" and sess.owner_id != user.id:
                raise SimulationNotFoundError("Simulation session not accessible")
            return sess

    def get_session(self, session_id: str, user: User) -> SimulationSessionResponse:
        sess = self._get_authorized_session(session_id, user)
        with self._lock:
            return sess.snapshot()

    def list_sessions(self, user: User) -> list[SimulationSessionResponse]:
        with self._lock:
            visible = [
                s for s in self._sessions.values() if user.role == "admin" or s.owner_id == user.id
            ]
            visible.sort(key=lambda s: s.updated_at, reverse=True)
            return [s.snapshot() for s in visible]

    def pause_session(self, session_id: str, user: User) -> SimulationSessionResponse:
        sess = self._get_authorized_session(session_id, user)
        with self._lock:
            if sess.status == "running":
                sess.status = "paused"
                sess.resume_event.clear()
                sess.updated_at = datetime.now(UTC)
            return sess.snapshot()

    def resume_session(self, session_id: str, user: User) -> SimulationSessionResponse:
        sess = self._get_authorized_session(session_id, user)
        with self._lock:
            if sess.status == "paused":
                sess.status = "running"
                sess.resume_event.set()
                sess.updated_at = datetime.now(UTC)
            return sess.snapshot()

    def stop_session(self, session_id: str, user: User) -> SimulationSessionResponse:
        sess = self._get_authorized_session(session_id, user)
        with self._lock:
            sess.stop_event.set()
            sess.resume_event.set()
            if sess.status in {"running", "paused"}:
                sess.status = "stopped"
            sess.updated_at = datetime.now(UTC)
            return sess.snapshot()

    def subscribe(
        self, session_id: str, user: User
    ) -> tuple[queue.Queue[SimulationEvent | None], SimulationSessionResponse]:
        sess = self._get_authorized_session(session_id, user)
        q: queue.Queue[SimulationEvent | None] = queue.Queue(maxsize=256)
        with self._lock:
            if sess.status in {"running", "paused"}:
                if len(sess.subscribers) >= MAX_SUBSCRIBERS_PER_SESSION:
                    raise SimulationLimitError(
                        f"Max subscribers ({MAX_SUBSCRIBERS_PER_SESSION}) "
                        f"reached for session {session_id}"
                    )
                sess.subscribers.append(q)
            else:
                q.put_nowait(None)
            snap = sess.snapshot()
        return q, snap

    def unsubscribe(self, session_id: str, q: queue.Queue[SimulationEvent | None]) -> None:
        with self._lock:
            sess = self._sessions.get(session_id)
            if sess and q in sess.subscribers:
                sess.subscribers.remove(q)

    def reset_simulation_data(self, db: Session, user: User) -> SimulationResetResponse:
        """Stop owned active simulations (or all for admin) and delete simulated rows."""
        stopped = 0
        owned_session_ids: list[str] = []
        with self._lock:
            for sid, sess in self._sessions.items():
                if user.role == "admin" or sess.owner_id == user.id:
                    owned_session_ids.append(sid)
                    if sess.status in {"running", "paused"}:
                        sess.stop_event.set()
                        sess.resume_event.set()
                        sess.status = "stopped"
                        sess.updated_at = datetime.now(UTC)
                        stopped += 1

        sim_filter: ColumnElement[bool]
        if user.role == "admin":
            sim_filter = Transaction.is_simulated.is_(True)
            scope_desc = "is_simulated == True (global admin reset)"
        else:
            sim_filter = Transaction.is_simulated.is_(True) & (
                Transaction.simulation_session_id.is_(None)
                | Transaction.simulation_session_id.in_(owned_session_ids)
            )
            scope_desc = "is_simulated == True (user sessions & Test Lab CSVs)"

        sim_txn_ids_subq = select(Transaction.id).where(sim_filter)
        inv_result = cast(
            CursorResult[Any],
            db.execute(
                delete(Investigation).where(Investigation.transaction_id.in_(sim_txn_ids_subq))
            ),
        )
        txn_result = cast(
            CursorResult[Any],
            db.execute(delete(Transaction).where(sim_filter)),
        )
        deleted_inv = int(inv_result.rowcount or 0)
        deleted_txns = int(txn_result.rowcount or 0)

        record_audit_event(
            db,
            user,
            "SIMULATION_DATA_RESET",
            "simulation",
            "isolated",
            {
                "stopped_sessions": stopped,
                "deleted_transactions": deleted_txns,
                "deleted_investigations": deleted_inv,
                "scope": scope_desc,
            },
        )
        db.commit()
        return SimulationResetResponse(
            stopped_sessions=stopped,
            deleted_transactions=deleted_txns,
            deleted_investigations=deleted_inv,
            production_rows_untouched=True,
            details={"scope": scope_desc},
        )


simulation_manager = SimulationManager()
