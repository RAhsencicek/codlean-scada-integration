"""Transform Codlean MES payloads into SCADA-friendly payloads."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from .mapping import scada_code


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def normalize_severity(value: Any, risk_score: float) -> str:
    text = str(value or "").strip().upper()
    if text:
        return text
    if risk_score >= 85:
        return "KRITIK"
    if risk_score >= 65:
        return "YUKSEK"
    if risk_score >= 35:
        return "ORTA"
    return "NORMAL"


def critical_sensors(machine: dict[str, Any], limit: int = 5) -> list[dict[str, Any]]:
    sensors = machine.get("sensors") or []
    selected = []
    for sensor in sensors:
        status = str(sensor.get("status") or "").lower()
        pct = float(sensor.get("pct") or 0)
        if status != "normal" or pct >= 80:
            selected.append(sensor)
    selected.sort(key=lambda item: float(item.get("pct") or 0), reverse=True)
    return [
        {
            "key": sensor.get("key"),
            "label": sensor.get("label"),
            "value": sensor.get("value"),
            "unit": sensor.get("unit"),
            "status": sensor.get("status"),
            "percent_of_limit": sensor.get("pct"),
        }
        for sensor in selected[:limit]
    ]


def summarize_machine(machine: dict[str, Any]) -> str:
    machine_id = machine.get("id", "UNKNOWN")
    risk_score = float(machine.get("risk_score") or 0)
    severity = normalize_severity(machine.get("severity"), risk_score)
    critical = critical_sensors(machine, limit=1)
    if critical:
        sensor = critical[0]
        return (
            f"{machine_id} {severity} seviyesinde; "
            f"öne çıkan parametre {sensor.get('label')}={sensor.get('value')} {sensor.get('unit') or ''}."
        ).strip()
    return f"{machine_id} {severity} seviyesinde; belirgin kritik sensör yok."


def recommended_action(machine: dict[str, Any]) -> str:
    risk_score = float(machine.get("risk_score") or 0)
    critical = critical_sensors(machine, limit=1)
    if risk_score >= 85:
        return "Makineyi güvenli şekilde durdurun, bakım ekibini çağırın ve kritik sensör hattını kontrol edin."
    if risk_score >= 65:
        if critical:
            return f"{critical[0].get('label')} parametresini ve ilgili hat/soğutma/basınç bileşenlerini kontrol edin."
        return "Makineyi yakın izlemeye alın ve son çevrim parametrelerini kontrol edin."
    if risk_score >= 35:
        return "Operatör kontrolü yapın, trend devam ederse bakım planına alın."
    return "Standart izlemeye devam edin."


def transform_machine(machine: dict[str, Any], data_health: dict[str, Any], ai_health: dict[str, Any]) -> dict[str, Any]:
    machine_id = str(machine.get("id") or "UNKNOWN")
    risk_score = float(machine.get("risk_score") or 0)
    severity = normalize_severity(machine.get("severity"), risk_score)
    return {
        "machine_id": machine_id,
        "scada_machine_code": scada_code(machine_id),
        "machine_type": machine.get("type"),
        "execution": machine.get("execution"),
        "severity": severity,
        "risk_score": risk_score,
        "diagnoses": machine.get("diagnoses") or [],
        "critical_sensors": critical_sensors(machine),
        "diagnosis_summary": summarize_machine(machine),
        "recommended_action": recommended_action(machine),
        "data_health": data_health,
        "ai_health": {
            "status": ai_health.get("overall_status"),
            "mode": ai_health.get("mode"),
            "model": (ai_health.get("local_llm") or {}).get("model"),
        },
        "generated_at": now_iso(),
    }


def transform_fleet(machines_payload: dict[str, Any], ai_health: dict[str, Any]) -> dict[str, Any]:
    machines = machines_payload.get("machines") or []
    data_health = machines_payload.get("data_freshness") or machines_payload.get("kafka_lag") or {}
    transformed = [transform_machine(machine, data_health, ai_health) for machine in machines]
    high_or_critical = [item for item in transformed if item["risk_score"] >= 65]
    alerts = [item for item in transformed if item["risk_score"] >= 35 or item["critical_sensors"]]
    return {
        "service": "codlean-scada-integration",
        "source": "codleanMES",
        "data_health": data_health,
        "ai_health": {
            "status": ai_health.get("overall_status"),
            "mode": ai_health.get("mode"),
            "model": (ai_health.get("local_llm") or {}).get("model"),
        },
        "summary": {
            "machine_count": len(transformed),
            "alert_count": len(alerts),
            "high_or_critical_count": len(high_or_critical),
            "highest_risk_machine": max(transformed, key=lambda item: item["risk_score"], default=None),
        },
        "machines": transformed,
        "generated_at": now_iso(),
    }
