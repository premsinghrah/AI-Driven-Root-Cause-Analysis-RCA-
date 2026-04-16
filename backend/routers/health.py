"""
Health check router.
"""
from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/api/health")
async def health():
    return {"status": "ok", "service": "AI-RCA Engine", "version": "1.0.0"}
