"""Sign-in follows SENTINEL_PUBLIC_URL (spec configurable-sign-in-origins)."""

import os
import subprocess
import sys

from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.test import APIClient

from config.origins import LOCAL_ORIGINS, public_address
from sentinel.tests.helpers import create_superuser

SITE = "https://sentinel.example"
MALFORMED = (
    "", " ", "sentinel.example", "//sentinel.example", "ftp://sentinel.example", "https://", "https://*.example",
    "https://sentinel.example/app", "https://sentinel.example?x=1", "https://sentinel.example#x",
    "https://user:hidden-value@sentinel.example", "https://sentinel.example:0", "https://sentinel.example:65536",
    "https://sentinel.example:port", "https://sentinel.example\n", " https://sentinel.example", "https://a b.example",
    "https://sentinel..example", "https://-sentinel.example", "https://séntinel.example", "http://[::1", "http://[:::]",
    "https://sentinel.example,https://other.example", "null",
)


class PublicAddressTests(SimpleTestCase):
    def test_a_public_address_allows_only_itself(self):
        self.assertEqual(public_address(SITE), ("sentinel.example", [SITE], False, True))

    def test_a_local_address_also_allows_both_5174_addresses(self):
        for url in LOCAL_ORIGINS:
            self.assertCountEqual(public_address(url).origins, LOCAL_ORIGINS)
        for url in ("http://localhost:5180", "http://127.0.0.1:8080", "http://[::1]:5174"):
            self.assertEqual(public_address(url).origins, [url, *LOCAL_ORIGINS])

    def test_names_that_only_look_local_are_public(self):
        for url in ("https://localhost.example:5174", "https://127.0.0.1.example"):
            self.assertEqual(public_address(url)[1:3], ([url], False))

    def test_a_public_address_must_be_https(self):
        # Spec debug-off-by-default: Secure cookies are dropped on plain HTTP.
        for url in ("http://sentinel.example", "http://192.168.1.20:5174", "http://localhost.example:5174",
                    "http://user:hidden-value@sentinel.example"):
            with self.subTest(url=url), self.assertRaises(ImproperlyConfigured) as caught:
                public_address(url)
            self.assertIn("SENTINEL_PUBLIC_URL", str(caught.exception))
            self.assertNotIn("hidden-value", str(caught.exception))

    def test_only_https_makes_cookies_secure(self):
        for url, local, secure in ((LOCAL_ORIGINS[0], True, False), ("https://localhost:8443", True, True), (SITE, False, True)):
            self.assertEqual(public_address(url)[2:], (local, secure))

    def test_the_origin_has_the_form_a_browser_sends(self):
        for url, origin in (
            ("HTTPS://Sentinel.Example:443", SITE),
            ("http://LOCALHOST:80", "http://localhost"),
            ("https://sentinel.example:80", "https://sentinel.example:80"),
            ("https://[2001:DB8:0::1]:8443", "https://[2001:db8::1]:8443"),
        ):
            self.assertEqual(public_address(url).origins[0], origin)

    def test_a_malformed_address_is_refused_without_showing_it(self):
        for url in MALFORMED:
            with self.subTest(url=url), self.assertRaises(ImproperlyConfigured) as caught:
                public_address(url)
            self.assertIn("SENTINEL_PUBLIC_URL", str(caught.exception))
            self.assertNotIn("hidden-value", str(caught.exception))


class SettingsTests(SimpleTestCase):
    """Load the real settings module in a new process, as a starting service does."""

    def load(self, **environment):
        base = {key: value for key, value in os.environ.items() if key not in ("SENTINEL_PUBLIC_URL", "SENTINEL_DEBUG")}
        code = "from config import settings as s; print(s.CSRF_TRUSTED_ORIGINS, s.ALLOWED_HOSTS)"
        return subprocess.run([sys.executable, "-c", code], cwd=settings.BASE_DIR, env={**base, **environment},
                              capture_output=True, text=True, timeout=60)

    def test_settings_follow_the_public_address(self):
        loaded = self.load(SENTINEL_PUBLIC_URL=f"{SITE}/")
        self.assertEqual(loaded.stdout.strip(), f"{[SITE]} {['localhost', '127.0.0.1', 'api', 'testserver', 'sentinel.example']}")

    def test_without_the_setting_both_local_addresses_work(self):
        self.assertEqual(self.load().stdout.strip(), f"{list(LOCAL_ORIGINS)} {['localhost', '127.0.0.1', 'api', 'testserver', 'host.docker.internal']}")

    def test_an_empty_or_malformed_setting_stops_startup(self):
        for url in ("", "https://user:hidden-value@sentinel.example"):
            loaded = self.load(SENTINEL_PUBLIC_URL=url)
            self.assertNotEqual(loaded.returncode, 0)
            self.assertIn("ImproperlyConfigured: SENTINEL_PUBLIC_URL", loaded.stderr)
            self.assertNotIn("hidden-value", loaded.stderr)


def configured(url):
    """The settings an installation at ``url`` runs with."""

    address = public_address(url)
    return override_settings(PUBLIC_URL=url, CSRF_TRUSTED_ORIGINS=address.origins, ALLOWED_HOSTS=["api", address.host])


@override_settings(SOCIAL_PROVIDERS={"google": ("", ""), "github": ("test-id", "test-secret")})
class SignInOriginTests(TestCase):
    password = "LocalPassword-123!"

    def setUp(self):
        cache.clear()
        self.client = APIClient(enforce_csrf_checks=True)
        self.admin = create_superuser(password=self.password)

    def post(self, path, body=None, *, origin, host="api:8000", **headers):
        token = self.client.get("/api/auth/csrf/", HTTP_HOST=host).cookies["csrftoken"].value
        return self.client.post(f"/api/auth/{path}", body or {}, format="json", HTTP_HOST=host,
                                HTTP_ORIGIN=origin, HTTP_X_CSRFTOKEN=token, **headers)

    def login(self, origin, **extra):
        return self.post("login/", {"identifier": self.admin.email, "password": self.password}, origin=origin, **extra)

    def every_endpoint(self, origin):
        signup = {"name": "Ada", "email": "ada@acme.test", "password": "Quiet-Harbor-42!", "workspace_name": "Acme"}
        return [
            self.login(origin).status_code,
            self.post("refresh/", origin=origin).status_code,
            self.post("logout/", origin=origin).status_code,
            self.post("signup/", signup, origin=origin).status_code,
            self.post("v1/social/github/start/", origin=origin).status_code,
        ]

    def test_every_endpoint_accepts_the_configured_address(self):
        for url in (SITE, "http://localhost:5180"):
            with self.subTest(url=url), configured(url):
                self.assertEqual(self.every_endpoint(url), [200, 200, 204, 201, 200])
            self.admin._meta.model.objects.filter(email="ada@acme.test").delete()

    def test_every_endpoint_refuses_an_unknown_address(self):
        with configured(SITE):
            self.assertEqual(self.every_endpoint("https://untrusted.example"), [403] * 5)

    def test_local_addresses_work_only_for_a_local_installation(self):
        for url, status in (("http://localhost:5180", 200), (SITE, 403)):
            with configured(url):
                for origin in LOCAL_ORIGINS:
                    self.assertEqual(self.login(origin).status_code, status)

    def test_close_but_different_addresses_are_refused(self):
        with configured(SITE):
            for origin in ("null", "", "http://sentinel.example", f"{SITE}:8443", "https://app.sentinel.example",
                           "https://sentinel.example.untrusted.example", f"{SITE}/"):
                with self.subTest(origin=origin):
                    self.assertEqual(self.login(origin).status_code, 403)

    def test_a_cross_site_request_is_refused_even_from_the_configured_address(self):
        with configured(SITE):
            self.assertEqual(self.login(SITE, HTTP_SEC_FETCH_SITE="cross-site").status_code, 403)

    def test_the_public_host_name_is_accepted_and_an_unknown_one_is_not(self):
        with configured(SITE):
            self.assertEqual(self.login(SITE, host="sentinel.example").status_code, 200)
            self.assertEqual(self.client.get("/api/auth/csrf/", HTTP_HOST="untrusted.example").status_code, 400)
