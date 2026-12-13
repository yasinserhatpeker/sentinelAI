"""Spec service-page-insights: releases.v1 and checks.v1."""

import uuid
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from sentinel.models import DeploymentEvent, DetectionDecision, TelemetryAggregate, TelemetryFeature, Workspace
from sentinel.telemetry_pipeline.service_insights import WindowSummary, release_verdict
from sentinel.tests.helpers import bearer_token, create_superuser
from sentinel.workspaces.scope import use_workspace

RELEASES_URL = "/api/telemetry/v1/releases/"
CHECKS_URL = "/api/telemetry/v1/checks/"


def summary(p95=100.0, errors=0.01, traffic=60.0, minutes=30):
    return WindowSummary(p95_ms=p95, error_rate=errors, requests_per_min=traffic, minutes=minutes)


class ReleaseVerdictTests(TestCase):
    old = timedelta(hours=2)

    def test_steady_when_nothing_moves_past_the_ratios(self):
        self.assertEqual(release_verdict(summary(), summary(p95=140.0), age=self.old), ("steady", []))

    def test_worse_for_latency_errors_or_lost_traffic(self):
        self.assertEqual(release_verdict(summary(), summary(p95=150.0), age=self.old), ("worse", ["latency"]))
        self.assertEqual(release_verdict(summary(errors=0.02), summary(errors=0.04), age=self.old), ("worse", ["errors"]))
        self.assertEqual(release_verdict(summary(), summary(traffic=30.0), age=self.old), ("worse", ["traffic"]))

    def test_error_ratio_alone_is_not_enough_without_a_one_point_rise(self):
        self.assertEqual(release_verdict(summary(errors=0.001), summary(errors=0.005), age=self.old), ("steady", []))
        self.assertEqual(release_verdict(summary(errors=0.0), summary(errors=0.02), age=self.old), ("worse", ["errors"]))

    def test_better_is_the_mirror(self):
        self.assertEqual(release_verdict(summary(p95=150.0), summary(p95=100.0), age=self.old), ("better", ["latency"]))

    def test_too_recent_and_not_enough_data(self):
        self.assertEqual(release_verdict(summary(), summary(), age=timedelta(minutes=10)), ("too_recent", []))
        self.assertEqual(release_verdict(summary(minutes=19), summary(), age=self.old), ("not_enough_data", []))
        self.assertEqual(release_verdict(summary(), summary(minutes=5), age=self.old), ("not_enough_data", []))


class InsightsApiBase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = create_superuser()
        self.now = timezone.now().replace(second=0, microsecond=0)

    def aggregate(self, minute_offset, *, metric, average=1.0, p95=1.0, count=10, instance="orders-api-1", service="orders-api"):
        TelemetryAggregate.objects.create(
            window_start=self.now + timedelta(minutes=minute_offset), environment="local", service=service,
            instance=instance, deployment_id="demo", metric_name=metric, unit="ms",
            dimensions_fingerprint="a", event_count=count, minimum=average, maximum=average,
            average=average, last_value=average, p50=average, p95=p95, p99=p95,
        )

    def get(self, url, **params):
        return self.client.get(url, {"environment": "local", "service": "orders-api", **params}, HTTP_AUTHORIZATION=bearer_token(self.user))


class ReleasesApiTests(InsightsApiBase):
    def release(self, minutes_ago, label="v2", service="orders-api"):
        return DeploymentEvent.objects.create(
            event_id=uuid.uuid4(), deployed_at=self.now - timedelta(minutes=minutes_ago), environment="local",
            service=service, deployment_id=label, commit="abcdef1234567890", description="Yeni sürüm",
        )

    def test_compares_thirty_minutes_on_each_side(self):
        self.release(60)
        for offset in range(-90, -60):
            self.aggregate(offset, metric="http.server.duration", p95=100.0)
            self.aggregate(offset, metric="http.server.request_count", count=60)
        for offset in range(-60, -30):
            self.aggregate(offset, metric="http.server.duration", p95=200.0)
            self.aggregate(offset, metric="http.server.request_count", count=60)

        body = self.get(RELEASES_URL).json()

        self.assertEqual(body["schema_version"], "releases.v1")
        result = body["results"][0]
        self.assertEqual((result["verdict"], result["changed"]), ("worse", ["latency"]))
        self.assertEqual(result["before"]["p95_ms"], 100.0)
        self.assertEqual(result["after"]["p95_ms"], 200.0)
        self.assertEqual(result["after"]["requests_per_min"], 60.0)
        self.assertEqual(result["commit"], "abcdef123456")
        self.assertNotIn("orders-api-1", str(body))

    def test_newest_first_at_most_ten_within_seven_days(self):
        for index in range(12):
            self.release(60 * (index + 1), label=f"v{index}")
        self.release(60 * 24 * 8, label="too-old")
        self.release(5, label="other", service="payments-api")
        results = self.get(RELEASES_URL).json()["results"]
        self.assertEqual([item["deployment_id"] for item in results], [f"v{index}" for index in range(10)])

    def test_recent_release_says_when_it_is_ready(self):
        self.release(10)
        result = self.get(RELEASES_URL).json()["results"][0]
        self.assertEqual(result["verdict"], "too_recent")
        self.assertEqual(result["minutes_until_ready"], 20)

    def test_unknown_service_and_bad_query(self):
        self.assertEqual(self.get(RELEASES_URL, service="nope").status_code, 404)
        self.assertEqual(self.get(RELEASES_URL, service="Bad Name").status_code, 400)

    def test_another_workspace_sees_none_of_it(self):
        self.release(60)
        workspace = Workspace.objects.create(name="Acme", slug="acme")
        with use_workspace(workspace):
            self.assertFalse(DeploymentEvent.objects.exists())

    def test_requires_dashboard_access(self):
        self.assertEqual(self.client.get(RELEASES_URL, {"environment": "local", "service": "orders-api"}).status_code, 401)
        ordinary = get_user_model().objects.create_user(username="insights-user", password="unused")
        response = self.client.get(RELEASES_URL, {"environment": "local", "service": "orders-api"}, HTTP_AUTHORIZATION=bearer_token(ordinary))
        self.assertEqual(response.status_code, 403)


class ChecksApiTests(InsightsApiBase):
    def feature(self, minutes_ago, **values):
        return TelemetryFeature.objects.create(
            schema_version="features.v2", environment="local", service="orders-api",
            window_start=self.now - timedelta(minutes=minutes_ago), source_window_count=5, **values,
        )

    def decision(self, feature, reasons):
        DetectionDecision.objects.create(
            feature=feature, environment="local", service="orders-api", detector_type="isolation_forest",
            detector_version="1.0.0", configuration_version="test.v1", is_anomaly=True, severity="warning",
            score=0.9, reasons=reasons,
        )

    def window(self):
        return {"start": (self.now - timedelta(minutes=30)).isoformat(), "end": self.now.isoformat()}

    def test_lists_sent_signals_with_usual_value_and_detection_flags(self):
        for minutes_ago in range(60, 300, 5):
            self.feature(minutes_ago, latency_p95_ms=50.0, memory_average_mb=300.0)
        flagged = self.feature(10, latency_p95_ms=55.0, memory_average_mb=420.0)
        self.feature(20, latency_p95_ms=52.0, memory_average_mb=410.0)
        self.decision(flagged, ["isolation_forest.univariate_guard.memory_average_mb"])
        self.aggregate(-5, metric="http.server.request_count")

        body = self.get(CHECKS_URL, **self.window()).json()

        self.assertEqual(body["schema_version"], "checks.v1")
        by_signal = {item["signal"]: item for item in body["results"]}
        self.assertEqual(set(by_signal), {"latency", "memory"}, "signals the service does not send are not listed")
        self.assertTrue(by_signal["memory"]["flagged"])
        self.assertEqual(by_signal["memory"]["flagged_minutes"], 5)
        self.assertEqual(by_signal["memory"]["flagged_value"], 420.0, "the value of the minutes that differed")
        self.assertIsNone(by_signal["latency"]["flagged_value"])
        self.assertFalse(by_signal["latency"]["flagged"])
        self.assertEqual(by_signal["memory"]["usual"], 300.0)
        self.assertEqual(body["unattributed_minutes"], 0)

    def test_decision_that_names_no_signal_counts_as_unattributed(self):
        self.decision(self.feature(10, latency_p95_ms=55.0), ["isolation_forest.outlier"])
        self.aggregate(-5, metric="http.server.request_count")
        body = self.get(CHECKS_URL, **self.window()).json()
        self.assertEqual(body["unattributed_minutes"], 5)
        self.assertFalse(body["results"][0]["flagged"])

    def test_instance_count_counts_copies_in_the_same_minute_not_restarts(self):
        self.aggregate(-120, metric="http.server.request_count", instance="old-container")
        self.aggregate(-5, metric="http.server.request_count", instance="new-container")
        self.aggregate(-5, metric="queue.depth", instance="worker-container")
        self.assertEqual(self.get(CHECKS_URL, **self.window()).json()["instance_count"], 1)
        self.aggregate(-5, metric="http.server.request_count", instance="second-copy")
        self.assertEqual(self.get(CHECKS_URL, **self.window()).json()["instance_count"], 2)

    def test_window_is_bounded_and_scoped(self):
        self.aggregate(-5, metric="http.server.request_count")
        too_long = {"start": (self.now - timedelta(hours=25)).isoformat(), "end": self.now.isoformat()}
        self.assertEqual(self.get(CHECKS_URL, **too_long).status_code, 400)
        self.assertEqual(self.get(CHECKS_URL, service="nope", **self.window()).status_code, 404)
