"""Small HTTP client for reading the running Codlean MES dashboard API."""

from __future__ import annotations

import json
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .config import settings


class CodleanMesError(RuntimeError):
    """Raised when the Codlean MES dashboard API cannot be read."""


def request_json(
    path: str,
    *,
    method: str = "GET",
    payload: dict[str, Any] | None = None,
    timeout: float | None = None,
) -> dict[str, Any]:
    url = f"{settings.codlean_mes_base_url}{path}"
    data = None
    headers = {"Accept": "application/json", "User-Agent": "codlean-scada-integration/0.1"}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = Request(url, data=data, headers=headers, method=method)
    try:
        with urlopen(request, timeout=timeout or settings.codlean_mes_timeout_sec) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        raise CodleanMesError(f"Codlean MES returned HTTP {exc.code} for {path}") from exc
    except URLError as exc:
        raise CodleanMesError(f"Codlean MES is unreachable for {path}: {exc.reason}") from exc
    except TimeoutError as exc:
        raise CodleanMesError(f"Codlean MES request timed out for {path}") from exc
    except json.JSONDecodeError as exc:
        raise CodleanMesError(f"Codlean MES returned invalid JSON for {path}") from exc


def get_json(path: str) -> dict[str, Any]:
    return request_json(path)


def post_json(path: str, payload: dict[str, Any], *, timeout: float | None = None) -> dict[str, Any]:
    return request_json(path, method="POST", payload=payload, timeout=timeout)
