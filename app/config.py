"""Runtime configuration for the SCADA integration API."""

from __future__ import annotations

import os
from dataclasses import dataclass


def _clean_base_url(value: str) -> str:
    return value.strip().rstrip("/")


@dataclass(frozen=True)
class Settings:
    codlean_mes_base_url: str = _clean_base_url(os.getenv("CODLEAN_MES_BASE_URL", "http://localhost:5001"))
    scada_api_token: str = os.getenv("SCADA_API_TOKEN", "").strip()
    codlean_mes_timeout_sec: float = float(os.getenv("CODLEAN_MES_TIMEOUT_SEC", "8"))
    codlean_mes_llm_timeout_sec: float = float(os.getenv("CODLEAN_MES_LLM_TIMEOUT_SEC", "75"))


settings = Settings()
