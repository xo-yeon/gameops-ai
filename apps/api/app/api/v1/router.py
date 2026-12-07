from fastapi import APIRouter

from app.api.v1 import ai, datalab, fixtures, health, mock_ops, ops_runs, proposals, reports, rewards, trends

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router)
api_router.include_router(fixtures.router)
api_router.include_router(reports.router)
api_router.include_router(rewards.router)
api_router.include_router(trends.router)
api_router.include_router(proposals.router)
api_router.include_router(ai.router)
api_router.include_router(datalab.router)
api_router.include_router(mock_ops.router)
api_router.include_router(ops_runs.router)
