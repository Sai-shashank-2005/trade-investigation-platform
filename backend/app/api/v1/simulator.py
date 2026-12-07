"""Live trade simulation control, SSE stream, and safe reset API routes."""

from __future__ import annotations

import asyncio
import json
import queue
from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_analysis_service, require_roles
from app.db.session import get_db
from app.models.user import User
from app.schemas.simulator import (
    SimulationResetResponse,
    SimulationSessionResponse,
    SimulationStartRequest,
)
from app.services.analysis_service import AnalysisService
from app.services.simulator_service import (
    SimulationLimitError,
    SimulationNotFoundError,
    simulation_manager,
)

router = APIRouter(prefix="/simulator", tags=["simulator"])


@router.get("/sessions", response_model=list[SimulationSessionResponse])
def list_simulation_sessions(
    current_user: User = Depends(require_roles("analyst", "admin")),
) -> list[SimulationSessionResponse]:
    """List simulation sessions owned by user (or all for admin)."""
    return simulation_manager.list_sessions(current_user)


@router.post(
    "/sessions", response_model=SimulationSessionResponse, status_code=status.HTTP_201_CREATED
)
def start_simulation_session(
    payload: SimulationStartRequest,
    current_user: User = Depends(require_roles("analyst", "admin")),
    db: Session = Depends(get_db),
    service: AnalysisService = Depends(get_analysis_service),
) -> SimulationSessionResponse:
    """Start an isolated bounded live-trade simulation session."""
    session_factory = sessionmaker(
        bind=db.get_bind(),
        autoflush=False,
        autocommit=False,
        class_=Session,
    )
    try:
        return simulation_manager.start_session(
            user=current_user,
            req=payload,
            session_factory=session_factory,
            analysis_service=service,
        )
    except SimulationLimitError as exc:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc)) from exc


@router.get("/sessions/{session_id}", response_model=SimulationSessionResponse)
def get_simulation_session(
    session_id: str,
    current_user: User = Depends(require_roles("analyst", "admin")),
) -> SimulationSessionResponse:
    """Retrieve live snapshot and recent events for simulation recovery after refresh."""
    try:
        return simulation_manager.get_session(session_id, current_user)
    except SimulationNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/sessions/{session_id}/pause", response_model=SimulationSessionResponse)
def pause_simulation_session(
    session_id: str,
    current_user: User = Depends(require_roles("analyst", "admin")),
) -> SimulationSessionResponse:
    try:
        return simulation_manager.pause_session(session_id, current_user)
    except SimulationNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/sessions/{session_id}/resume", response_model=SimulationSessionResponse)
def resume_simulation_session(
    session_id: str,
    current_user: User = Depends(require_roles("analyst", "admin")),
) -> SimulationSessionResponse:
    try:
        return simulation_manager.resume_session(session_id, current_user)
    except SimulationNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/sessions/{session_id}/stop", response_model=SimulationSessionResponse)
def stop_simulation_session(
    session_id: str,
    current_user: User = Depends(require_roles("analyst", "admin")),
) -> SimulationSessionResponse:
    try:
        return simulation_manager.stop_session(session_id, current_user)
    except SimulationNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/sessions/{session_id}/stream")
async def stream_simulation_events(
    session_id: str,
    current_user: User = Depends(require_roles("analyst", "admin")),
) -> StreamingResponse:
    """Stream simulation lifecycle events over Server-Sent Events (SSE)."""
    try:
        sub_queue, snap = simulation_manager.subscribe(session_id, current_user)
    except SimulationNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except SimulationLimitError as exc:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc)) from exc

    async def _event_generator() -> AsyncIterator[str]:
        try:
            yield f"event: snapshot\ndata: {snap.model_dump_json()}\n\n"
            while True:
                try:
                    item = await asyncio.to_thread(sub_queue.get, True, 1.5)
                except queue.Empty:
                    yield ": heartbeat\n\n"
                    continue
                if item is None:
                    try:
                        final_snap = simulation_manager.get_session(session_id, current_user)
                    except SimulationNotFoundError:
                        final_snap = snap
                    yield f"event: done\ndata: {final_snap.model_dump_json()}\n\n"
                    break
                yield f"event: trade\ndata: {json.dumps(item.model_dump())}\n\n"
        finally:
            simulation_manager.unsubscribe(session_id, sub_queue)

    return StreamingResponse(
        _event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.delete("/reset", response_model=SimulationResetResponse)
def reset_simulation_data(
    current_user: User = Depends(require_roles("analyst", "admin")),
    db: Session = Depends(get_db),
) -> SimulationResetResponse:
    """Safely delete ONLY isolated simulated transactions & linked sim investigations."""
    return simulation_manager.reset_simulation_data(db, current_user)
