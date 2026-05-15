"""Machine code mapping between Codlean and SCADA.

SCADA codes are not known yet, so the first version keeps HPR codes unchanged.
When the SCADA team shares their codes, update DEFAULT_MACHINE_MAPPING or load
this from a config file.
"""

from __future__ import annotations


DEFAULT_MACHINE_MAPPING: dict[str, str] = {
    "HPR001": "HPR001",
    "HPR002": "HPR002",
    "HPR003": "HPR003",
    "HPR004": "HPR004",
    "HPR005": "HPR005",
    "HPR006": "HPR006",
}


def scada_code(machine_id: str) -> str:
    return DEFAULT_MACHINE_MAPPING.get(machine_id, machine_id)
