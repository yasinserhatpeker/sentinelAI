"""The product names, contains and runs no monitored system (spec demo-services-decoupling)."""

import re
from pathlib import Path
from unittest import skipUnless

from django.conf import settings
from django.test import SimpleTestCase

from sentinel.tests.helpers import DEMO_SERVICE_MAP

BACKEND = Path(settings.BASE_DIR)
REPOSITORY = BACKEND.parent
COMPOSE = REPOSITORY / "docker-compose.yml"
PRODUCT_SERVICES = {"postgres", "redis", "otel-collector", "api", "worker", "beat", "frontend"}
MONITORED = re.compile(r"\b(" + "|".join(re.escape(row["service"]) for row in DEMO_SERVICE_MAP) + r")\b")


class ProductIndependenceTests(SimpleTestCase):
    def test_product_code_names_no_monitored_service(self):
        tests = BACKEND / "sentinel" / "tests"
        offenders = [
            str(path.relative_to(BACKEND)) for path in BACKEND.rglob("*.py")
            if tests not in path.parents and ".venv" not in path.parts and MONITORED.search(path.read_text(encoding="utf-8"))
        ]
        self.assertEqual(offenders, [])

    # The api image holds only backend/; the full checkout is present locally and in CI.
    @skipUnless(COMPOSE.exists(), "needs the whole repository")
    def test_the_repository_runs_only_the_product(self):
        services = COMPOSE.read_text(encoding="utf-8").split("\nservices:\n", 1)[1].split("\nvolumes:\n", 1)[0]
        self.assertEqual(set(re.findall(r"^  ([a-z][a-z0-9-]*):", services, re.MULTILINE)), PRODUCT_SERVICES)
        for folder in ("demo-services", "workload"):
            self.assertFalse((REPOSITORY / folder).exists(), folder)
        for path in (COMPOSE, REPOSITORY / ".env.example", REPOSITORY / "telemetry" / "collector-config.yaml"):
            self.assertIsNone(MONITORED.search(path.read_text(encoding="utf-8")), path.name)
