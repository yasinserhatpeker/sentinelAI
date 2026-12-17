"""Sign-in follows SENTINEL_PUBLIC_URL (spec configurable-sign-in-origins)."""

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from config.origins import LOCAL_ORIGINS, public_address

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
        self.assertEqual(public_address(SITE), ("sentinel.example", [SITE]))

    def test_a_local_address_also_allows_both_5174_addresses(self):
        for url in LOCAL_ORIGINS:
            self.assertCountEqual(public_address(url).origins, LOCAL_ORIGINS)
        for url in ("http://localhost:5180", "http://127.0.0.1:8080", "http://[::1]:5174"):
            self.assertEqual(public_address(url).origins, [url, *LOCAL_ORIGINS])

    def test_names_that_only_look_local_are_public(self):
        for url in ("http://localhost.example:5174", "http://127.0.0.1.example"):
            self.assertEqual(public_address(url).origins, [url])

    def test_the_origin_has_the_form_a_browser_sends(self):
        for url, origin in (
            ("HTTPS://Sentinel.Example:443", SITE),
            ("http://sentinel.example:80", "http://sentinel.example"),
            ("https://sentinel.example:80", "https://sentinel.example:80"),
            ("https://[2001:DB8:0::1]:8443", "https://[2001:db8::1]:8443"),
        ):
            self.assertEqual(public_address(url).origins, [origin])

    def test_a_malformed_address_is_refused_without_showing_it(self):
        for url in MALFORMED:
            with self.subTest(url=url), self.assertRaises(ImproperlyConfigured) as caught:
                public_address(url)
            self.assertIn("SENTINEL_PUBLIC_URL", str(caught.exception))
            self.assertNotIn("hidden-value", str(caught.exception))
