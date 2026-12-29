"""Holdout scenarios come from the demo system's own file (spec demo-services-decoupling)."""

import io
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from sentinel.faults.scenarios import FaultScenarioInvalid, parse_scenarios
from sentinel.models import FaultExperiment
from sentinel.tests.helpers import DEMO_FAULT_SCENARIOS, create_superuser, seed_demo_fault_targets


class FaultScenarioTests(TestCase):
    def setUp(self):
        seed_demo_fault_targets()

    def parse(self, scenarios):
        return parse_scenarios(json.dumps({"scenarios": scenarios}), 360)

    def refused(self, code, **changes):
        with self.subTest(code=code, changes=changes), self.assertRaisesMessage(FaultScenarioInvalid, code):
            self.parse([{**DEMO_FAULT_SCENARIOS[0], **changes}])

    def test_the_demo_file_covers_every_fault_type_in_its_own_order(self):
        parsed = self.parse(DEMO_FAULT_SCENARIOS)
        self.assertEqual(parsed, DEMO_FAULT_SCENARIOS)
        self.assertEqual({row["fault_type"] for row in parsed}, set(FaultExperiment.FaultType.values))

    def test_a_scenario_that_could_fail_later_is_refused_before_the_run(self):
        self.refused("fault_scenario_refused:high_latency:fault_service_not_allowed", service="billing")
        self.refused("fault_scenario_refused:high_latency:fault_type_not_supported_by_service", fault_type="queue_backlog")
        self.refused("fault_scenario_refused:high_latency:fault_delay_out_of_range", parameters={"delay_ms": 9000})
        self.refused("fault_scenario_refused:high_latency", parameters={"delay_ms": None})
        self.refused("fault_scenario_url_invalid", url="file:///etc/passwd")
        self.refused("fault_scenario_url_not_local", url="https://shop.example.com/v1/")
        self.refused("fault_scenarios_invalid", fault_type="unknown")
        self.refused("fault_scenarios_invalid", extra=1)

    def test_empty_malformed_or_repeated_scenarios_are_refused(self):
        for raw in ("[]", "{}", '{"scenarios": []}'):
            with self.subTest(raw=raw), self.assertRaisesMessage(FaultScenarioInvalid, "fault_scenarios_invalid"):
                parse_scenarios(raw, 360)
        with self.assertRaisesMessage(FaultScenarioInvalid, "fault_scenarios_file_unreadable"):
            parse_scenarios("not json", 360)
        with self.assertRaisesMessage(FaultScenarioInvalid, "fault_scenario_name_invalid"):
            self.parse([DEMO_FAULT_SCENARIOS[0]] * 2)

    @override_settings(FAULT_TARGET_ALLOW_REMOTE=True)
    def test_a_remote_address_needs_the_explicit_setting(self):
        self.parse([{**DEMO_FAULT_SCENARIOS[0], "url": "https://shop.example.com/v1/"}])

    def test_the_holdout_starts_nothing_without_a_valid_file(self):
        create_superuser()
        with tempfile.TemporaryDirectory() as folder, patch(
            "sentinel.management.commands.run_full_fault_holdout.start_experiment"
        ) as start:
            path = Path(folder) / "scenarios.json"
            for arguments in ([], ["--scenarios", str(path)]):
                with self.subTest(arguments=arguments), self.assertRaises(CommandError):
                    call_command("run_full_fault_holdout", *arguments, stdout=io.StringIO())
            path.write_text(json.dumps({"scenarios": [{**DEMO_FAULT_SCENARIOS[0], "service": "billing"}]}))
            with self.assertRaisesMessage(CommandError, "fault_service_not_allowed"):
                call_command("run_full_fault_holdout", "--scenarios", str(path), stdout=io.StringIO())
            start.assert_not_called()
