"""FastAPI app exposing SCADA-friendly Codlean MES data."""

from __future__ import annotations

from typing import Any

from fastapi import Depends, FastAPI, HTTPException

from .auth import require_token
from .client import CodleanMesError, get_json, post_json
from .config import settings
from .transform import transform_fleet, transform_machine

app = FastAPI(
    title="Codlean SCADA Integration API",
    version="0.1.0",
    description="SCADA-friendly REST API for Codlean MES machine risk and AI insights.",
)


def read_codlean(path: str) -> dict[str, Any]:
    try:
        return get_json(path)
    except CodleanMesError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


def read_ai_health() -> dict[str, Any]:
    return read_codlean("/api/ai/health")


def read_machines() -> dict[str, Any]:
    return read_codlean("/api/machines")


def request_machine_ai(machine_id: str, question: str | None = None) -> dict[str, Any]:
    prompt = question or f"{machine_id} mevcut durumunu SCADA ekranı için kısa ve aksiyon odaklı yorumla."
    try:
        return post_json(
            "/api/ask",
            {"machine_id": machine_id, "question": prompt},
            timeout=settings.codlean_mes_llm_timeout_sec,
        )
    except CodleanMesError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/")
def root() -> dict[str, Any]:
    return {
        "service": "codlean-scada-integration",
        "status": "ok",
        "docs": "/docs",
    }


@app.get("/health")
def health() -> dict[str, Any]:
    dashboard_health = read_codlean("/api/health")
    ai_health = read_ai_health()
    return {
        "service": "codlean-scada-integration",
        "status": "ok",
        "codlean_mes": {
            "base_url": settings.codlean_mes_base_url,
            "status": dashboard_health.get("status"),
            "data_flow": (dashboard_health.get("data_flow") or {}).get("level"),
        },
        "ai": {
            "status": ai_health.get("overall_status"),
            "mode": ai_health.get("mode"),
            "model": (ai_health.get("local_llm") or {}).get("model"),
        },
    }


@app.get("/scada/fleet", dependencies=[Depends(require_token)])
def scada_fleet() -> dict[str, Any]:
    return transform_fleet(read_machines(), read_ai_health())


@app.get("/scada/machines", dependencies=[Depends(require_token)])
def scada_machines() -> dict[str, Any]:
    fleet = transform_fleet(read_machines(), read_ai_health())
    return {
        "service": fleet["service"],
        "data_health": fleet["data_health"],
        "ai_health": fleet["ai_health"],
        "machines": fleet["machines"],
        "generated_at": fleet["generated_at"],
    }


@app.get("/scada/machines/{machine_id}", dependencies=[Depends(require_token)])
def scada_machine(machine_id: str) -> dict[str, Any]:
    machines_payload = read_machines()
    data_health = machines_payload.get("data_freshness") or machines_payload.get("kafka_lag") or {}
    ai_health = read_ai_health()
    for machine in machines_payload.get("machines") or []:
        if str(machine.get("id")).upper() == machine_id.upper():
            return transform_machine(machine, data_health, ai_health)
    raise HTTPException(status_code=404, detail=f"Machine not found: {machine_id}")


@app.get("/scada/machines/{machine_id}/ai-insight", dependencies=[Depends(require_token)])
def scada_machine_ai_insight(machine_id: str, question: str | None = None) -> dict[str, Any]:
    ai_result = request_machine_ai(machine_id.upper(), question)
    return {
        "service": "codlean-scada-integration",
        "machine_id": ai_result.get("machine_id", machine_id.upper()),
        "question": ai_result.get("question") or question,
        "ai_answer": ai_result.get("answer"),
        "ai_status": ai_result.get("ai_status"),
        "data_health": ai_result.get("data_health"),
        "insight": ai_result.get("insight"),
        "generated_at": ai_result.get("timestamp"),
    }


@app.get("/scada/alerts", dependencies=[Depends(require_token)])
def scada_alerts() -> dict[str, Any]:
    fleet = transform_fleet(read_machines(), read_ai_health())
    alerts = [
        machine
        for machine in fleet["machines"]
        if machine["risk_score"] >= 35 or machine["critical_sensors"]
    ]
    return {
        "service": fleet["service"],
        "data_health": fleet["data_health"],
        "ai_health": fleet["ai_health"],
        "alerts": alerts,
        "generated_at": fleet["generated_at"],
    }
