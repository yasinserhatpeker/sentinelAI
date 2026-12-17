"""Google and GitHub sign-in (spec social-sign-in), against stand-ins for both providers."""

import logging

from django.test import RequestFactory, SimpleTestCase

from sentinel.common.callback_privacy import CallbackQueryLogFilter, hide_callback_query


class CallbackPrivacyTests(SimpleTestCase):
    paths = ("/api/auth/v1/social/google/callback/", "/api/auth/v1/sso/callback/")

    def test_the_server_log_line_loses_the_callback_query_only(self):
        for path in self.paths:
            record = logging.LogRecord("django.server", logging.INFO, "", 0, '"%s" %s %s', (f"GET {path}?code=abc&state=def HTTP/1.1", "302", "0"), None)
            CallbackQueryLogFilter().filter(record)
            self.assertEqual(record.getMessage(), f'"GET {path} HTTP/1.1" 302 0')
        record = logging.LogRecord("django.server", logging.INFO, "", 0, '"%s" %s', ("GET /api/incidents/v1/?service=a HTTP/1.1", "200"), None)
        CallbackQueryLogFilter().filter(record)
        self.assertIn("?service=a", record.getMessage())

    def test_the_request_span_loses_the_callback_query_only(self):
        class Span:
            def __init__(self, attributes):
                self.attributes = attributes

            def is_recording(self):
                return True

            def set_attribute(self, name, value):
                self.attributes = {**self.attributes, name: value}

        for path in self.paths:
            full = f"{path}?code=abc&state=def"
            span = Span({"http.target": full, "http.url": f"http://localhost{full}", "url.query": "code=abc&state=def", "http.status_code": 302})
            hide_callback_query(span, RequestFactory().get(full))
            self.assertEqual(span.attributes, {"http.target": path, "http.url": f"http://localhost{path}", "url.query": "", "http.status_code": 302})
        span = Span({"http.target": "/api/incidents/v1/?service=a"})
        hide_callback_query(span, RequestFactory().get("/api/incidents/v1/?service=a"))
        self.assertEqual(span.attributes["http.target"], "/api/incidents/v1/?service=a")
