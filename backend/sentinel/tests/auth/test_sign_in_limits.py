"""Sign-in limits count each visitor behind a proxy (spec client-address-behind-proxy)."""

from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from sentinel.tests.auth.test_client_address import BEHIND_PROXY, PROXY, VISITOR_A, VISITOR_B
from sentinel.tests.helpers import create_superuser
from sentinel.views.auth import SIGNUP_LIMIT_PER_HOUR
from sentinel.views.sso import RATE_LIMIT_PER_MINUTE


@BEHIND_PROXY
class LimitsBehindAProxyTests(TestCase):
    password = "LocalPassword-123!"

    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def via_proxy(self, visitor, forged=""):
        return {"REMOTE_ADDR": PROXY, "HTTP_X_FORWARDED_FOR": f"{forged}{visitor}"}

    def sign_up(self, number, **meta):
        payload = {"name": "Probe", "email": f"visitor{number}@example.test", "password": "Wq8!zirconium-Lamp",
                   "workspace_name": f"Project {number}"}
        return self.client.post("/api/auth/signup/", payload, format="json", **meta).status_code

    def sign_in(self, password, **meta):
        payload = {"identifier": self.user.email, "password": password}
        return self.client.post("/api/auth/login/", payload, format="json", **meta).status_code

    def start_sso(self, **meta):
        return self.client.get("/api/auth/v1/sso/unknown/start/", **meta)["Location"].split("sso_error=")[-1]

    def test_visitors_have_separate_sign_up_counts(self):
        statuses = [self.sign_up(number, **self.via_proxy(VISITOR_A)) for number in range(SIGNUP_LIMIT_PER_HOUR + 1)]
        self.assertEqual(statuses, [201] * SIGNUP_LIMIT_PER_HOUR + [429])
        self.assertEqual(self.sign_up(99, **self.via_proxy(VISITOR_B)), 201)

    def test_a_forged_header_does_not_avoid_the_sign_up_limit(self):
        through_proxy = [self.sign_up(number, **self.via_proxy(VISITOR_A, forged=f"192.0.2.{number}, "))
                         for number in range(SIGNUP_LIMIT_PER_HOUR + 1)]
        self.assertEqual(through_proxy[-1], 429)
        direct = [self.sign_up(10 + number, REMOTE_ADDR=VISITOR_B, HTTP_X_FORWARDED_FOR=f"192.0.2.{number}")
                  for number in range(SIGNUP_LIMIT_PER_HOUR + 1)]
        self.assertEqual(direct[-1], 429)

    def test_failed_sign_ins_lock_only_the_visitor_who_made_them(self):
        self.user = create_superuser(password=self.password)
        for number in range(5):
            self.assertEqual(self.sign_in("wrong", **self.via_proxy(VISITOR_A, forged=f"192.0.2.{number}, ")), 401)
        self.assertEqual(self.sign_in(self.password, **self.via_proxy(VISITOR_A, forged="192.0.2.99, ")), 401)
        self.assertEqual(self.sign_in(self.password, **self.via_proxy(VISITOR_B)), 200)

    def test_provider_sign_in_is_limited_per_visitor(self):
        for number in range(RATE_LIMIT_PER_MINUTE):
            self.assertEqual(self.start_sso(**self.via_proxy(VISITOR_A, forged=f"192.0.2.{number}, ")), "sso_unavailable")
        self.assertEqual(self.start_sso(**self.via_proxy(VISITOR_A, forged="192.0.2.99, ")), "sso_rate_limited")
        self.assertEqual(self.start_sso(**self.via_proxy(VISITOR_B)), "sso_unavailable")

    @override_settings(TRUSTED_PROXIES=())
    def test_without_the_setting_visitors_behind_a_proxy_share_one_count(self):
        for number in range(SIGNUP_LIMIT_PER_HOUR):
            self.assertEqual(self.sign_up(number, **self.via_proxy(VISITOR_A)), 201)
        self.assertEqual(self.sign_up(99, **self.via_proxy(VISITOR_B)), 429)
