"""Holdout scenarios declared by the demo system (spec demo-services-decoupling).

The file is ``{"scenarios": [{"name", "fault_type", "service", "url", "parameters"}]}`` and ships
with the demo system, next to its fault targets. ``url`` is a business endpoint of the service;
queue and task faults send their jobs there. The product keeps no list of its own.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit

from django.conf import settings

from ..models import FaultExperiment
from .orchestration import validate_experiment
from .targets import SERVICE_NAME, is_local_host

MAX_SCENARIOS = 20
FIELDS = {"name", "fault_type", "service", "url", "parameters"}


class FaultScenarioInvalid(ValueError):
    """The declared scenarios break a rule; the message is a stable error code."""


def parse_scenarios(raw: str, duration_seconds: int) -> list[dict]:
    """Check every scenario before the first fault starts, so a long run cannot fail half-way."""

    try:
        document = json.loads(raw)
    except ValueError as error:
        raise FaultScenarioInvalid("fault_scenarios_file_unreadable") from error
    scenarios = document.get("scenarios") if isinstance(document, dict) else None
    if not isinstance(scenarios, list) or not 1 <= len(scenarios) <= MAX_SCENARIOS:
        raise FaultScenarioInvalid("fault_scenarios_invalid")
    names = set()
    for scenario in scenarios:
        if not isinstance(scenario, dict) or set(scenario) != FIELDS:
            raise FaultScenarioInvalid("fault_scenarios_invalid")
        name, service, url = scenario["name"], scenario["service"], scenario["url"]
        if not isinstance(name, str) or not SERVICE_NAME.fullmatch(name) or name in names:
            raise FaultScenarioInvalid("fault_scenario_name_invalid")
        names.add(name)
        if not isinstance(service, str) or not SERVICE_NAME.fullmatch(service):
            raise FaultScenarioInvalid("fault_scenario_service_invalid")
        parts = urlsplit(url) if isinstance(url, str) else None
        if parts is None or parts.scheme not in ("http", "https") or not parts.hostname:
            raise FaultScenarioInvalid("fault_scenario_url_invalid")
        if not settings.FAULT_TARGET_ALLOW_REMOTE and not is_local_host(parts.hostname):
            raise FaultScenarioInvalid("fault_scenario_url_not_local")
        if scenario["fault_type"] not in FaultExperiment.FaultType.values or not isinstance(scenario["parameters"], dict):
            raise FaultScenarioInvalid("fault_scenarios_invalid")
        try:
            validate_experiment(service, scenario["fault_type"], duration_seconds, scenario["parameters"])
        except (TypeError, ValueError) as error:
            raise FaultScenarioInvalid(f"fault_scenario_refused:{name}:{error}") from error
    return scenarios


def timed_request(url: str, *, data: dict | None = None) -> dict:
    body = json.dumps(data).encode() if data is not None else None
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"} if body else {},
        method="POST" if body else "GET",
    )
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=8) as response:
            status = response.status
            response.read()
    except urllib.error.HTTPError as error:
        status = error.code
        error.read()
    return {"status": status, "duration_ms": round((time.perf_counter() - started) * 1000, 1)}
