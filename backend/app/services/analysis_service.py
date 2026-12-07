"""Unified trade analysis, live ingestion, and CSV batch ingestion service."""

from __future__ import annotations

import csv
import io
from collections import Counter
from typing import Any

from pydantic import ValidationError
from sqlalchemy import desc, func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.ml.features import TradeFeatures, extract_trade_features, parse_timestamp_utc
from app.ml.predictor import MLPrediction, ModelPredictor
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.trade import BatchRowError, LiveTradeRequest
from app.services.audit_service import record_audit_event
from app.services.risk_engine import RiskEngine

REQUIRED_CSV_COLUMNS = {
    "external_trade_id",
    "account_id",
    "symbol",
    "side",
    "quantity",
    "price",
    "trade_timestamp",
}

ALLOWED_CSV_COLUMNS = REQUIRED_CSV_COLUMNS | {
    "notional_value",
    "reference_price",
    "asset_volatility",
    "asset_class",
    "counterparty",
    "jurisdiction",
    "velocity_1h",
    "order_to_trade_ratio",
    "counterparty_risk",
    "self_trade_ratio",
}


class DuplicateTradeError(Exception):
    """Raised when an external_trade_id already exists."""


class PayloadTooLargeError(Exception):
    """Raised when an uploaded CSV exceeds configured limits."""


class InvalidCsvError(Exception):
    """Raised when CSV headers or encoding are invalid."""


class AnalysisService:
    """Unified ingestion and scoring service for live trades and CSV uploads."""

    def __init__(self, predictor: ModelPredictor, risk_engine: RiskEngine | None = None) -> None:
        self.predictor = predictor
        self.risk_engine = risk_engine or RiskEngine()

    @staticmethod
    def _increment_rule_counts(db: Session, transactions: list[Transaction]) -> None:
        counts: Counter[str] = Counter()
        for txn in transactions:
            for rule in txn.explanations_json.get("triggered_rules", []):
                raw_code = str(rule.get("code") or "").strip()[:64]
                if raw_code:
                    counts[raw_code] += 1
        if not counts:
            return
        db.execute(
            text(
                "INSERT INTO rule_trigger_counts (rule_code, trigger_count) "
                "VALUES (:code, :delta) "
                "ON CONFLICT (rule_code) DO UPDATE SET "
                "trigger_count = rule_trigger_counts.trigger_count + excluded.trigger_count"
            ),
            [{"code": code, "delta": int(delta)} for code, delta in counts.items()],
        )

    def _build_transaction_model(
        self,
        payload: LiveTradeRequest,
        features: TradeFeatures,
        ml_pred: MLPrediction,
        source: str,
        actor: User | None,
        is_simulated: bool = False,
        simulation_session_id: str | None = None,
        simulation_scenario: str | None = None,
    ) -> Transaction:
        risk = self.risk_engine.evaluate(features, ml_pred)
        ref_price = (
            payload.reference_price if payload.reference_price is not None else payload.price
        )
        return Transaction(
            external_trade_id=payload.external_trade_id,
            account_id=payload.account_id,
            symbol=payload.symbol.upper(),
            asset_class=features.asset_class,
            side=features.side,
            quantity=payload.quantity,
            price=payload.price,
            reference_price=ref_price,
            notional_value=features.notional_value,
            counterparty=payload.counterparty,
            jurisdiction=features.jurisdiction,
            trade_timestamp=parse_timestamp_utc(payload.trade_timestamp),
            velocity_1h=payload.velocity_1h,
            order_to_trade_ratio=payload.order_to_trade_ratio,
            counterparty_risk=payload.counterparty_risk,
            self_trade_ratio=payload.self_trade_ratio,
            ml_score=risk.ml_score,
            rule_score=risk.rule_score,
            hybrid_score=risk.hybrid_score,
            risk_level=risk.risk_level,
            is_anomaly=risk.is_anomaly,
            model_version=risk.model_version,
            explanations_json=risk.explanations,
            features_json=features.by_name,
            source=source,
            is_simulated=is_simulated,
            simulation_session_id=simulation_session_id,
            simulation_scenario=simulation_scenario,
            ingested_by_id=actor.id if actor else None,
        )

    def ingest_live_trade(
        self,
        db: Session,
        payload: LiveTradeRequest,
        actor: User | None = None,
        source: str = "live",
        is_simulated: bool = False,
        simulation_session_id: str | None = None,
        simulation_scenario: str | None = None,
    ) -> Transaction:
        """Analyze and persist a single live trade transaction."""
        features = extract_trade_features(payload.model_dump())
        ml_pred = self.predictor.predict_one(features)
        txn = self._build_transaction_model(
            payload,
            features,
            ml_pred,
            source=source,
            actor=actor,
            is_simulated=is_simulated,
            simulation_session_id=simulation_session_id,
            simulation_scenario=simulation_scenario,
        )
        db.add(txn)
        try:
            db.flush()
        except IntegrityError as exc:
            db.rollback()
            raise DuplicateTradeError(
                f"Trade '{payload.external_trade_id}' already exists"
            ) from exc

        # Keep production rule counters completely isolated from simulated test traffic
        if not is_simulated:
            self._increment_rule_counts(db, [txn])
        record_audit_event(
            db,
            actor,
            "LIVE_SIMULATION_TRADE_INGESTED" if is_simulated else "LIVE_TRADE_INGESTED",
            "transaction",
            str(txn.id),
            {
                "external_trade_id": txn.external_trade_id,
                "hybrid_score": txn.hybrid_score,
                "risk_level": txn.risk_level,
                "is_simulated": is_simulated,
                "simulation_session_id": simulation_session_id,
            },
        )
        db.commit()
        db.refresh(txn)
        return txn

    def ingest_csv_batch(
        self,
        db: Session,
        raw_bytes: bytes,
        filename: str,
        actor: User | None = None,
        is_simulated: bool = False,
        simulation_session_id: str | None = None,
    ) -> dict[str, Any]:
        """Parse, validate, independently score, and persist a CSV batch of trades."""
        settings = get_settings()
        if len(raw_bytes) > settings.max_csv_upload_bytes:
            raise PayloadTooLargeError(
                f"CSV exceeds maximum size of {settings.max_csv_upload_bytes} bytes"
            )
        if not raw_bytes.strip():
            raise InvalidCsvError("Uploaded CSV file is empty")

        try:
            text = raw_bytes.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise InvalidCsvError("CSV must be valid UTF-8 text") from exc

        if "\x00" in text:
            raise InvalidCsvError("CSV contains invalid NUL bytes")

        try:
            reader = csv.DictReader(io.StringIO(text))
            if not reader.fieldnames:
                raise InvalidCsvError("CSV header row is missing")

            if any(h is None or not h.strip() for h in reader.fieldnames):
                raise InvalidCsvError("CSV header contains an empty column name")

            header_list = [h.strip() for h in reader.fieldnames]
            if len(header_list) != len(set(header_list)):
                raise InvalidCsvError("CSV header contains duplicate column names")
            reader.fieldnames = header_list

            normalized_headers = set(header_list)
            missing = REQUIRED_CSV_COLUMNS - normalized_headers
            if missing:
                raise InvalidCsvError(f"CSV missing required columns: {', '.join(sorted(missing))}")
            unknown = normalized_headers - ALLOWED_CSV_COLUMNS
            if unknown:
                raise InvalidCsvError(
                    f"CSV contains unsupported columns: {', '.join(sorted(unknown))}"
                )

            rows: list[dict[Any, Any]] = []
            for raw_row in reader:
                if len(rows) >= settings.max_csv_rows:
                    raise PayloadTooLargeError(
                        f"CSV exceeds maximum row limit of {settings.max_csv_rows}"
                    )
                rows.append(raw_row)
        except csv.Error as exc:
            raise InvalidCsvError(f"Malformed CSV syntax: {exc}") from exc

        validated_items: list[tuple[int, LiveTradeRequest, TradeFeatures]] = []
        errors: list[BatchRowError] = []

        for idx, raw_row in enumerate(rows, start=2):
            if None in raw_row and raw_row[None]:
                ext_id = str(raw_row.get("external_trade_id") or "").strip() or None
                errors.append(
                    BatchRowError(
                        row_number=idx,
                        external_trade_id=ext_id,
                        reason="Row has extra unexpected columns",
                    )
                )
                continue

            cleaned: dict[str, Any] = {
                str(k).strip(): (v.strip() if isinstance(v, str) else v)
                for k, v in raw_row.items()
                if k is not None and str(k).strip()
            }
            for opt_key in (
                "notional_value",
                "reference_price",
                "asset_volatility",
                "asset_class",
                "counterparty",
                "jurisdiction",
                "velocity_1h",
                "order_to_trade_ratio",
                "counterparty_risk",
                "self_trade_ratio",
            ):
                if cleaned.get(opt_key) == "":
                    cleaned.pop(opt_key, None)

            ext_id = cleaned.get("external_trade_id")
            try:
                payload = LiveTradeRequest.model_validate(cleaned)
                features = extract_trade_features(payload.model_dump())
            except (ValidationError, ValueError) as exc:
                msg = (
                    "; ".join(err.get("msg", "Invalid field") for err in exc.errors())
                    if isinstance(exc, ValidationError)
                    else str(exc)
                )
                errors.append(BatchRowError(row_number=idx, external_trade_id=ext_id, reason=msg))
                continue

            validated_items.append((idx, payload, features))

        predictions = self.predictor.predict_batch_independent(
            [item[2] for item in validated_items]
        )

        inserted: list[Transaction] = []
        skipped_duplicates = 0

        for (idx, payload, features), ml_pred in zip(validated_items, predictions, strict=True):
            txn = self._build_transaction_model(
                payload,
                features,
                ml_pred,
                source="simulation" if is_simulated else "csv",
                actor=actor,
                is_simulated=is_simulated,
                simulation_session_id=simulation_session_id,
                simulation_scenario="test_lab_csv" if is_simulated else None,
            )
            try:
                with db.begin_nested():
                    db.add(txn)
                    db.flush()
                inserted.append(txn)
            except IntegrityError:
                skipped_duplicates += 1
                errors.append(
                    BatchRowError(
                        row_number=idx,
                        external_trade_id=payload.external_trade_id,
                        reason="Duplicate external_trade_id skipped",
                    )
                )

        if not is_simulated:
            self._increment_rule_counts(db, inserted)
        record_audit_event(
            db,
            actor,
            "CSV_SIMULATION_UPLOADED" if is_simulated else "CSV_BATCH_UPLOADED",
            "batch",
            filename,
            {
                "total_rows": len(rows),
                "inserted_count": len(inserted),
                "skipped_duplicates": skipped_duplicates,
                "failed_count": len(errors) - skipped_duplicates,
                "is_simulated": is_simulated,
                "simulation_session_id": simulation_session_id,
            },
        )
        db.commit()
        for txn in inserted:
            db.refresh(txn)

        return {
            "filename": filename,
            "total_rows": len(rows),
            "inserted_count": len(inserted),
            "skipped_duplicates": skipped_duplicates,
            "failed_count": len(errors) - skipped_duplicates,
            "anomaly_count": sum(1 for t in inserted if t.is_anomaly),
            "errors": errors,
            "results": inserted,
        }


def query_transactions(
    db: Session,
    risk_level: str | None = None,
    is_anomaly: bool | None = None,
    source: str | None = None,
    symbol: str | None = None,
    search: str | None = None,
    include_simulated: bool = False,
    simulation_session_id: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[int, list[Transaction]]:
    """Filter and paginate analyzed transactions (excluding simulated data by default)."""
    filters = []
    if simulation_session_id:
        filters.append(Transaction.simulation_session_id == simulation_session_id.strip())
    elif not include_simulated:
        filters.append(Transaction.is_simulated.is_(False))
    if risk_level:
        filters.append(Transaction.risk_level == risk_level.upper())
    if is_anomaly is not None:
        filters.append(Transaction.is_anomaly == is_anomaly)
    if source:
        filters.append(Transaction.source == source.lower())
    if symbol:
        filters.append(Transaction.symbol == symbol.upper())
    if search:
        pattern = f"%{search.strip()}%"
        filters.append(
            Transaction.external_trade_id.ilike(pattern)
            | Transaction.account_id.ilike(pattern)
            | Transaction.symbol.ilike(pattern)
            | Transaction.counterparty.ilike(pattern)
        )

    count_stmt = select(func.count(Transaction.id)).where(*filters)
    total = int(db.scalar(count_stmt) or 0)

    list_stmt = (
        select(Transaction)
        .where(*filters)
        .order_by(desc(Transaction.created_at), desc(Transaction.id))
        .offset(offset)
        .limit(limit)
    )
    items = list(db.scalars(list_stmt).all())
    return total, items
