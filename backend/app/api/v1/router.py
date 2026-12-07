"""API v1 router aggregator."""

from fastapi import APIRouter

from app.api.v1 import analytics, auth, investigations, onboarding, simulator, test_lab, trades

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(auth.router)
api_v1_router.include_router(trades.router)
api_v1_router.include_router(investigations.router)
api_v1_router.include_router(analytics.router)
api_v1_router.include_router(onboarding.router)
api_v1_router.include_router(test_lab.router)
api_v1_router.include_router(simulator.router)
