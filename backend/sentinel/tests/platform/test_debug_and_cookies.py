"""Debug follows SENTINEL_DEBUG and cookie security the dashboard address (spec debug-off-by-default)."""

import json
import logging
import os
import subprocess
import sys
from io import StringIO
from unittest.mock import patch

from django.conf import settings
from django.core.cache import cache
from django.test import Client, SimpleTestCase, TestCase, override_settings
from rest_framework.test import APIClient

from sentinel.tests.helpers import create_superuser

SITE = "https://sentinel.example"


class SettingsTests(SimpleTestCase):
    """Load the real settings module in a new process, as a starting service does."""

    def load(self, **environment):
        base = {key: value for key, value in os.environ.items() if key not in ("SENTINEL_PUBLIC_URL", "SENTINEL_DEBUG")}
        code = ("import json; from config import settings as s; print(json.dumps([s.DEBUG, s.SESSION_COOKIE_SECURE, "
                "s.CSRF_COOKIE_SECURE, getattr(s, 'SECURE_PROXY_SSL_HEADER', None)]))")
        return subprocess.run([sys.executable, "-c", code], cwd=settings.BASE_DIR, env={**base, **environment},
                              capture_output=True, text=True, timeout=60)

    def values(self, **environment):
        loaded = self.load(**environment)
        self.assertEqual(loaded.returncode, 0, loaded.stderr)
        return json.loads(loaded.stdout)

    def test_debug_is_off_unless_set_to_true(self):
        for value in (None, "", "false", "1", "yes", "on", "True "):
            with self.subTest(value=value):
                environment = {} if value is None else {"SENTINEL_DEBUG": value}
                self.assertFalse(self.values(**environment)[0])
        for value in ("true", "TRUE"):
            self.assertTrue(self.values(SENTINEL_DEBUG=value)[0])

    def test_debug_on_a_public_address_stops_startup(self):
        loaded = self.load(SENTINEL_DEBUG="true", SENTINEL_PUBLIC_URL=SITE)
        self.assertNotEqual(loaded.returncode, 0)
        self.assertIn("ImproperlyConfigured: SENTINEL_DEBUG", loaded.stderr)

    def test_a_public_http_address_stops_startup_without_showing_it(self):
        loaded = self.load(SENTINEL_PUBLIC_URL="http://user:hidden-value@sentinel.example")
        self.assertNotEqual(loaded.returncode, 0)
        self.assertIn("ImproperlyConfigured: SENTINEL_PUBLIC_URL", loaded.stderr)
        self.assertNotIn("hidden-value", loaded.stderr)
        loaded = self.load(SENTINEL_PUBLIC_URL="http://sentinel.example")
        self.assertIn("ImproperlyConfigured: SENTINEL_PUBLIC_URL must start with https", loaded.stderr)

    def test_https_makes_cookies_secure_and_trusts_the_proxy_header(self):
        header = ["HTTP_X_FORWARDED_PROTO", "https"]
        self.assertEqual(self.values(SENTINEL_PUBLIC_URL=SITE), [False, True, True, header])
        self.assertEqual(self.values(SENTINEL_PUBLIC_URL="https://localhost:8443", SENTINEL_DEBUG="true"),
                         [True, True, True, header])

    def test_local_http_keeps_cookies_usable_whatever_debug_says(self):
        for environment in ({}, {"SENTINEL_PUBLIC_URL": "http://127.0.0.1:5180"}, {"SENTINEL_DEBUG": "true"}):
            with self.subTest(environment=environment):
                self.assertEqual(self.values(**environment)[1:], [False, False, None])


class ProxyHeaderTests(TestCase):
    def is_secure(self, **headers):
        return self.client.get("/api/health/", **headers).wsgi_request.is_secure()

    def test_the_header_counts_only_when_the_address_is_https(self):
        self.assertFalse(self.is_secure(HTTP_X_FORWARDED_PROTO="https"))
        with override_settings(SECURE_PROXY_SSL_HEADER=("HTTP_X_FORWARDED_PROTO", "https")):
            self.assertTrue(self.is_secure(HTTP_X_FORWARDED_PROTO="https"))
            self.assertFalse(self.is_secure(HTTP_X_FORWARDED_PROTO="http"))
            self.assertFalse(self.is_secure())


@override_settings(DEBUG=False)
class ErrorPageTests(TestCase):
    def setUp(self):
        self.client = Client(raise_request_exception=False)

    def fail(self):
        with patch("sentinel.views.auth.get_token", side_effect=RuntimeError("probe-secret-detail")):
            return self.client.get("/api/auth/csrf/", HTTP_ACCEPT="text/html")

    def test_an_unknown_address_shows_no_routes(self):
        response = self.client.get("/api/no-such-page/", HTTP_ACCEPT="text/html")
        self.assertEqual(response.status_code, 404)
        self.assertNotIn(b"api/", response.content)
        self.assertLess(len(response.content), 1000)

    def test_an_error_shows_no_traceback_or_detail(self):
        response = self.fail()
        self.assertEqual(response.status_code, 500)
        for text in (b"Traceback", b"probe-secret-detail", b"RuntimeError", b"SECRET_KEY"):
            self.assertNotIn(text, response.content)
        self.assertLess(len(response.content), 1000)

    def test_an_error_is_logged_with_its_traceback_and_request_id(self):
        # The configured console handler, as the container log receives it.
        logger = logging.getLogger("django")
        handler = next(handler for handler in logger.handlers if isinstance(handler, logging.StreamHandler))
        stream, level = StringIO(), logger.level
        previous = handler.setStream(stream)
        logger.setLevel(logging.INFO)
        try:
            response = self.fail()
        finally:
            handler.setStream(previous)
            logger.setLevel(level)
        logged = stream.getvalue()
        self.assertIn("ERROR django.request Internal Server Error: /api/auth/csrf/", logged)
        self.assertIn("Traceback", logged)
        self.assertIn("RuntimeError: probe-secret-detail", logged)
        self.assertIn(f"request_id={response['X-Request-ID']}", logged)


class CookieTests(TestCase):
    password = "LocalPassword-123!"

    def setUp(self):
        cache.clear()
        self.client = APIClient(enforce_csrf_checks=True)
        self.admin = create_superuser(password=self.password)

    def sign_in(self):
        csrf = self.client.get("/api/auth/csrf/").cookies["csrftoken"]
        login = self.client.post("/api/auth/login/", {"identifier": self.admin.email, "password": self.password},
                                 format="json", HTTP_X_CSRFTOKEN=csrf.value)
        self.assertEqual(login.status_code, 200)
        return csrf, login.cookies["sentinel_refresh"]

    def test_secure_follows_the_setting_for_the_csrf_and_refresh_cookies(self):
        for secure in (True, False):
            with self.subTest(secure=secure), override_settings(SESSION_COOKIE_SECURE=secure, CSRF_COOKIE_SECURE=secure):
                self.client.cookies.clear()
                csrf, refresh = self.sign_in()
                self.assertEqual(bool(csrf["secure"]), secure)
                self.assertEqual(bool(refresh["secure"]), secure)
                refreshed = self.client.post("/api/auth/refresh/", HTTP_X_CSRFTOKEN=csrf.value)
                self.assertEqual(bool(refreshed.cookies["sentinel_refresh"]["secure"]), secure)

    @override_settings(DEBUG=True, SESSION_COOKIE_SECURE=True, CSRF_COOKIE_SECURE=True)
    def test_debug_no_longer_decides(self):
        csrf, refresh = self.sign_in()
        self.assertTrue(csrf["secure"])
        self.assertTrue(refresh["secure"])
