"""Live trade ingestion, CSV batch upload, history, and safe export routes."""

from __future__ import annotations

import csv
import io

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import get_analysis_service, require_roles
from app.core.config import get_settings
from app.core.security import sanitize_csv_cell
from app.db.session import get_db
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.trade import (
    CsvUploadResponse,
    LiveTradeRequest,
    TransactionListResponse,
    TransactionResponse,
)
from app.services.analysis_service import (
    AnalysisService,
    DuplicateTradeError,
    InvalidCsvError,
    PayloadTooLargeError,
    query_transactions,
)

router = APIRouter(tags=["transactions"])


@router.post(
    "/live-trades",
    response_model=TransactionResponse,
    status_code=status.HTTP_201_CREATED,
)
def ingest_live_trade(
    payload: LiveTradeRequest,
    actor: User = Depends(require_roles("analyst", "admin")),
    db: Session = Depends(get_db),
    service: AnalysisService = Depends(get_analysis_service),
) -> TransactionResponse:
    """Ingest, score independently, and persist a single live trade."""
    try:
        txn = service.ingest_live_trade(db, payload, actor=actor)
    except DuplicateTradeError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return TransactionResponse.model_validate(txn)


@router.post(
    "/transactions/upload",
    response_model=CsvUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_transactions_csv(
    file: UploadFile = File(...),
    is_simulated: bool = Query(default=False),
    simulation_session_id: str | None = Query(default=None, max_length=64),
    actor: User = Depends(require_roles("analyst", "admin")),
    db: Session = Depends(get_db),
    service: AnalysisService = Depends(get_analysis_service),
) -> CsvUploadResponse:
    """Ingest, validate, score independently, and persist a CSV trade batch."""
    filename = file.filename or "upload.csv"
    if not filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .csv files are accepted",
        )
    settings = get_settings()
    chunks: list[bytes] = []
    total_read = 0
    chunk_size = 65_536
    while True:
        chunk = await file.read(chunk_size)
        if not chunk:
            break
        total_read += len(chunk)
        if total_read > settings.max_csv_upload_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"CSV exceeds maximum size of {settings.max_csv_upload_bytes} bytes",
            )
        chunks.append(chunk)
    raw_bytes = b"".join(chunks)
    try:
        result = service.ingest_csv_batch(
            db,
            raw_bytes,
            filename=filename,
            actor=actor,
            is_simulated=is_simulated,
            simulation_session_id=simulation_session_id,
        )
    except PayloadTooLargeError as exc:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail=str(exc)
        ) from exc
    except InvalidCsvError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return CsvUploadResponse(
        filename=result["filename"],
        total_rows=result["total_rows"],
        inserted_count=result["inserted_count"],
        skipped_duplicates=result["skipped_duplicates"],
        failed_count=result["failed_count"],
        anomaly_count=result["anomaly_count"],
        errors=result["errors"],
        results=[TransactionResponse.model_validate(t) for t in result["results"]],
    )


@router.get("/transactions", response_model=TransactionListResponse)
def list_transactions(
    risk_level: str | None = Query(default=None),
    is_anomaly: bool | None = Query(default=None),
    source: str | None = Query(default=None),
    symbol: str | None = Query(default=None),
    search: str | None = Query(default=None, max_length=64),
    include_simulated: bool = Query(default=False),
    simulation_session_id: str | None = Query(default=None, max_length=64),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _user: User = Depends(require_roles("viewer", "analyst", "admin")),
    db: Session = Depends(get_db),
) -> TransactionListResponse:
    """List analyzed transactions with filtering and pagination."""
    total, items = query_transactions(
        db,
        risk_level=risk_level,
        is_anomaly=is_anomaly,
        source=source,
        symbol=symbol,
        search=search,
        include_simulated=include_simulated,
        simulation_session_id=simulation_session_id,
        limit=limit,
        offset=offset,
    )
    return TransactionListResponse(
        total=total,
        items=[TransactionResponse.model_validate(t) for t in items],
    )


@router.get("/transactions/export")
def export_transactions_csv(
    risk_level: str | None = Query(default=None),
    is_anomaly: bool | None = Query(default=None),
    include_simulated: bool = Query(default=False),
    _user: User = Depends(require_roles("viewer", "analyst", "admin")),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    """Export analyzed transactions as CSV with formula-injection neutralization."""
    _total, items = query_transactions(
        db,
        risk_level=risk_level,
        is_anomaly=is_anomaly,
        include_simulated=include_simulated,
        limit=1000,
        offset=0,
    )
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "id",
            "external_trade_id",
            "account_id",
            "symbol",
            "side",
            "quantity",
            "price",
            "notional_value",
            "jurisdiction",
            "ml_score",
            "rule_score",
            "hybrid_score",
            "risk_level",
            "is_anomaly",
            "source",
            "trade_timestamp",
        ]
    )
    for t in items:
        writer.writerow(
            [
                t.id,
                sanitize_csv_cell(t.external_trade_id),
                sanitize_csv_cell(t.account_id),
                sanitize_csv_cell(t.symbol),
                sanitize_csv_cell(t.side),
                t.quantity,
                t.price,
                t.notional_value,
                sanitize_csv_cell(t.jurisdiction),
                t.ml_score,
                t.rule_score,
                t.hybrid_score,
                t.risk_level,
                t.is_anomaly,
                t.source,
                t.trade_timestamp.isoformat(),
            ]
        )
    buffer.seek(0)
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="trade_sentinel_export.csv"'},
    )


@router.get("/transactions/{transaction_id}", response_model=TransactionResponse)
def get_transaction(
    transaction_id: int,
    _user: User = Depends(require_roles("viewer", "analyst", "admin")),
    db: Session = Depends(get_db),
) -> TransactionResponse:
    """Retrieve full details and explainable risk breakdown for one transaction."""
    txn = db.get(Transaction, transaction_id)
    if txn is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")
    return TransactionResponse.model_validate(txn)
