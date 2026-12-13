"""Read-only service page insights: release comparisons and plain checks (spec service-page-insights).

Nothing here stores data or judges anew. Releases compare the 30 minutes on each side of a
deployment with fixed, documented ratios; checks repeat what detection already decided and
report the usual value next to the window's value. Instance identities never leave this module:
only a count.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import ceil
from datetime import datetime, timedelta
from statistics import median

from django.db.models import Count, F, Max, Sum

from ..models import DeploymentEvent, DetectionDecision, TelemetryAggregate, TelemetryFeature

RELEASES_SCHEMA = "releases.v1"
CHECKS_SCHEMA = "checks.v1"

RELEASE_LIMIT = 10
RELEASE_LOOKBACK = timedelta(days=7)
RELEASE_WINDOW = timedelta(minutes=30)
# A side with fewer minutes of data than this cannot be compared.
RELEASE_MIN_MINUTES = 20
# Verdict ratios, after ÷ before. Approved 2026-12-13 with the spec.
WORSE_RATIO = 1.5
BETTER_RATIO = 1 / 1.5
# A failed-rate change must also move by at least one percentage point.
ERROR_RATE_MIN_DELTA = 0.01
TRAFFIC_DROP_RATIO = 0.5

LATENCY_METRIC = "http.server.duration"
ERROR_METRIC = "http.server.error_rate"
TRAFFIC_METRIC = "http.server.request_count"

CHECK_LOOKBACK = timedelta(hours=24)
FEATURE_MINUTES = 5
# Signal → feature field. Order is the order shown on the page.
CHECK_SIGNALS: dict[str, tuple[str, str]] = {
    "latency": ("latency_p95_ms", "ms"),
    "errors": ("error_rate", "ratio"),
    "cpu": ("cpu_average", "percent"),
    "memory": ("memory_average_mb", "mb"),
    "queue": ("queue_depth_max", "count"),
    "database": ("db_query_p95_ms", "ms"),
    "tasks": ("failed_task_count", "count"),
}
# Instances are counted on the metric a serving copy always sends, so a worker reporting queue
# depth under the same service name is not mistaken for a second copy.
INSTANCE_METRICS = (TRAFFIC_METRIC, "runtime.cpu.usage")


@dataclass(frozen=True)
class WindowSummary:
    p95_ms: float | None
    error_rate: float | None
    requests_per_min: float | None
    minutes: int

    def as_dict(self) -> dict:
        return {
            "p95_ms": _round(self.p95_ms),
            "error_rate": _round(self.error_rate, 4),
            "requests_per_min": _round(self.requests_per_min),
            "minutes": self.minutes,
        }


def _round(value: float | None, digits: int = 1) -> float | None:
    return None if value is None else round(value, digits)


def summarize_window(environment: str, service: str, start: datetime, end: datetime) -> WindowSummary:
    """p95 is the mean of each minute's highest p95; failed rate and requests are event-weighted."""
    rows = (
        TelemetryAggregate.objects.filter(
            environment=environment, service=service,
            metric_name__in=(LATENCY_METRIC, ERROR_METRIC, TRAFFIC_METRIC),
            window_start__gte=start, window_start__lt=end,
        )
        .values("metric_name", "window_start")
        .annotate(count=Sum("event_count"), weighted=Sum(F("average") * F("event_count")), p95=Max("p95"))
    )
    latency: list[float] = []
    error_weighted = error_count = 0.0
    traffic_total = 0.0
    traffic_minutes: set[datetime] = set()
    minutes: set[datetime] = set()
    for row in rows:
        minutes.add(row["window_start"])
        if row["metric_name"] == LATENCY_METRIC and row["p95"] is not None:
            latency.append(row["p95"])
        elif row["metric_name"] == ERROR_METRIC and row["count"]:
            error_weighted += row["weighted"] or 0.0
            error_count += row["count"]
        elif row["metric_name"] == TRAFFIC_METRIC:
            traffic_total += row["count"] or 0
            traffic_minutes.add(row["window_start"])
    return WindowSummary(
        p95_ms=sum(latency) / len(latency) if latency else None,
        error_rate=error_weighted / error_count if error_count else None,
        requests_per_min=traffic_total / len(traffic_minutes) if traffic_minutes else None,
        minutes=len(minutes),
    )


def release_verdict(before: WindowSummary, after: WindowSummary, *, age: timedelta) -> tuple[str, list[str]]:
    """`too_recent`, `not_enough_data`, or `worse` / `better` / `steady` with the measures that moved."""
    if age < RELEASE_WINDOW:
        return "too_recent", []
    if before.minutes < RELEASE_MIN_MINUTES or after.minutes < RELEASE_MIN_MINUTES:
        return "not_enough_data", []
    worse: list[str] = []
    better: list[str] = []
    if before.p95_ms and after.p95_ms is not None:
        ratio = after.p95_ms / before.p95_ms
        if ratio >= WORSE_RATIO:
            worse.append("latency")
        elif ratio <= BETTER_RATIO:
            better.append("latency")
    if before.error_rate is not None and after.error_rate is not None:
        delta = after.error_rate - before.error_rate
        if delta >= ERROR_RATE_MIN_DELTA and (before.error_rate == 0 or after.error_rate / before.error_rate >= WORSE_RATIO):
            worse.append("errors")
        elif -delta >= ERROR_RATE_MIN_DELTA and (after.error_rate == 0 or after.error_rate / before.error_rate <= BETTER_RATIO):
            better.append("errors")
    if before.requests_per_min and after.requests_per_min is not None and after.requests_per_min / before.requests_per_min <= TRAFFIC_DROP_RATIO:
        worse.append("traffic")
    if worse:
        return "worse", worse
    if better:
        return "better", better
    return "steady", []


def list_releases(environment: str, service: str, now: datetime) -> list[dict]:
    events = DeploymentEvent.objects.filter(
        environment=environment, service=service, deployed_at__gte=now - RELEASE_LOOKBACK, deployed_at__lte=now,
    ).order_by("-deployed_at")[:RELEASE_LIMIT]
    results = []
    for event in events:
        age = now - event.deployed_at
        before = summarize_window(environment, service, event.deployed_at - RELEASE_WINDOW, event.deployed_at)
        after = summarize_window(environment, service, event.deployed_at, min(now, event.deployed_at + RELEASE_WINDOW))
        verdict, changed = release_verdict(before, after, age=age)
        ready_in = max(1, ceil((RELEASE_WINDOW - age).total_seconds() / 60)) if verdict == "too_recent" else None
        results.append({
            "id": str(event.pk),
            "deployed_at": event.deployed_at.isoformat(),
            "deployment_id": event.deployment_id,
            "commit": event.commit[:12],
            "description": event.description,
            "before": before.as_dict(),
            "after": after.as_dict(),
            "verdict": verdict,
            "changed": changed,
            "minutes_until_ready": ready_in,
        })
    return results


def _features(environment: str, service: str, start: datetime, end: datetime):
    # Each window exists once per feature schema; any one carries the same base fields.
    schema = (
        TelemetryFeature.objects.filter(environment=environment, service=service, window_start__gte=start, window_start__lt=end)
        .values("schema_version").annotate(rows=Count("id")).order_by("-rows", "-schema_version").first()
    )
    if schema is None:
        return TelemetryFeature.objects.none()
    return TelemetryFeature.objects.filter(
        environment=environment, service=service, schema_version=schema["schema_version"],
        window_start__gte=start, window_start__lt=end,
    )


def _named_fields(reasons: list[str]) -> set[str]:
    fields = {field for field, _ in CHECK_SIGNALS.values()}
    return {part for reason in reasons for part in str(reason).split(".") if part in fields}


def service_checks(environment: str, service: str, start: datetime, end: datetime, now: datetime) -> dict:
    window = list(_features(environment, service, start, end))
    history = list(_features(environment, service, start - CHECK_LOOKBACK, start))
    decisions = DetectionDecision.objects.filter(
        environment=environment, service=service, is_anomaly=True,
        feature__window_start__gte=start - CHECK_LOOKBACK, feature__window_start__lt=end,
    ).values("feature__window_start", "reasons")
    named_by_window: dict[datetime, set[str]] = {}
    for decision in decisions:
        named_by_window.setdefault(decision["feature__window_start"], set()).update(_named_fields(decision["reasons"] or []))
    flagged_windows = set(named_by_window)
    in_window = {moment: fields for moment, fields in named_by_window.items() if start <= moment < end}
    named_minutes: dict[str, int] = {}
    for fields in in_window.values():
        for field in fields:
            named_minutes[field] = named_minutes.get(field, 0) + FEATURE_MINUTES
    unattributed = sum(1 for fields in in_window.values() if not fields) * FEATURE_MINUTES

    results = []
    for signal, (field, unit) in CHECK_SIGNALS.items():
        values = [getattr(row, field) for row in window if getattr(row, field) is not None]
        if not values:
            continue
        differed = [getattr(row, field) for row in window if getattr(row, field) is not None and field in in_window.get(row.window_start, ())]
        usual = [getattr(row, field) for row in history if getattr(row, field) is not None and row.window_start not in flagged_windows]
        results.append({
            "signal": signal,
            "value": round(median(values), 4),
            "usual": round(median(usual), 4) if len(usual) >= 3 else None,
            "unit": unit,
            "flagged": field in named_minutes,
            # The value is the window's median, which can match the usual value; the flagged
            # minutes and their own median show what detection saw.
            "flagged_minutes": named_minutes.get(field, 0),
            "flagged_value": round(median(differed), 4) if differed else None,
        })
    return {
        "schema_version": CHECKS_SCHEMA,
        "instance_count": concurrent_instances(environment, service, now),
        "unattributed_minutes": unattributed,
        "results": results,
    }


def concurrent_instances(environment: str, service: str, now: datetime) -> int | None:
    """Most serving copies seen in the same minute over the last 24 hours; restarts are not copies."""
    for metric in INSTANCE_METRICS:
        # At most 1,440 minute rows, so the peak is taken here rather than as a nested aggregate.
        copies = (
            TelemetryAggregate.objects.filter(
                environment=environment, service=service, metric_name=metric, window_start__gte=now - CHECK_LOOKBACK,
            )
            .values("window_start").annotate(copies=Count("instance", distinct=True))
            .values_list("copies", flat=True)
        )
        peak = max(copies, default=0)
        if peak:
            return peak
    return None
