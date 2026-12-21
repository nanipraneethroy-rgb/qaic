"""Health check. Reports flags only, never secret values."""
from __future__ import annotations

from fastapi import APIRouter

from app.core.config import get_settings

router = APIRouter()


@router.get("/health")
def health() -> dict[str, bool | str]:
    s = get_settings()
    return {
        "status": "ok",
        "offline_mode": s.offline_mode,
        "supabase_configured": s.supabase_configured,
        "ibm_configured": s.ibm_configured,
    }
