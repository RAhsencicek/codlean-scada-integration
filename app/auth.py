"""Optional bearer token auth for SCADA clients."""

from __future__ import annotations

from fastapi import Header, HTTPException

from .config import settings


def require_token(authorization: str | None = Header(default=None)) -> None:
    if not settings.scada_api_token:
        return
    expected = f"Bearer {settings.scada_api_token}"
    if authorization != expected:
        raise HTTPException(status_code=401, detail="Unauthorized")
