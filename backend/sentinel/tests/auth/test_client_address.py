"""The visitor's address behind trusted proxies (spec client-address-behind-proxy)."""

import os
import subprocess
import sys

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import RequestFactory, SimpleTestCase, override_settings

from config.proxies import trusted_proxies
from sentinel.common.client_address import client_address

PROXY, OUTER = "172.20.0.5", "10.0.3.2"
VISITOR_A, VISITOR_B = "198.51.100.7", "203.0.113.9"
BEHIND_PROXY = override_settings(TRUSTED_PROXIES=trusted_proxies(f"{PROXY},10.0.3.0/28"))


class TrustedProxiesSettingTests(SimpleTestCase):
    def test_addresses_and_networks_are_read(self):
        self.assertEqual([str(network) for network in trusted_proxies(" 172.20.0.5, 10.0.3.0/28 ,2001:db8::/48")],
                         ["172.20.0.5/32", "10.0.3.0/28", "2001:db8::/48"])

    def test_empty_trusts_no_proxy(self):
        self.assertEqual(trusted_proxies(""), ())
        self.assertEqual(trusted_proxies("  "), ())

    def test_an_ipv4_address_written_as_ipv6_is_read_as_ipv4(self):
        self.assertEqual([str(network) for network in trusted_proxies("::ffff:172.20.0.5")], ["172.20.0.5/32"])

    def test_malformed_or_trust_everything_is_refused_without_printing_the_value(self):
        for value in ("hidden-value", "172.20.0.5,", "10.0.0.1,,10.0.0.2", "172.20.0.5;10.0.0.1", "172.20.0.300", "10.0.0.0/33",
                      "proxy.example", "0.0.0.0/0", "::/0", "::ffff:0.0.0.0/96", "172.20.0.5:8000"):
            with self.subTest(value=value), self.assertRaises(ImproperlyConfigured) as caught:
                trusted_proxies(value)
            self.assertIn("SENTINEL_TRUSTED_PROXIES", str(caught.exception))
            self.assertNotIn(value, str(caught.exception))


class StartupTests(SimpleTestCase):
    """Load the real settings module in a new process, as a starting service does."""

    def load(self, **environment):
        base = {key: value for key, value in os.environ.items() if key != "SENTINEL_TRUSTED_PROXIES"}
        code = "from config import settings as s; print([str(n) for n in s.TRUSTED_PROXIES])"
        return subprocess.run([sys.executable, "-c", code], cwd=settings.BASE_DIR, env={**base, **environment},
                              capture_output=True, text=True, timeout=60)

    def test_without_the_setting_no_proxy_is_trusted(self):
        self.assertEqual(self.load().stdout.strip(), "[]")

    def test_the_setting_is_read(self):
        self.assertEqual(self.load(SENTINEL_TRUSTED_PROXIES=PROXY).stdout.strip(), "['172.20.0.5/32']")

    def test_a_bad_setting_stops_startup(self):
        for value in ("hidden-value", "0.0.0.0/0"):
            loaded = self.load(SENTINEL_TRUSTED_PROXIES=value)
            self.assertNotEqual(loaded.returncode, 0)
            self.assertIn("ImproperlyConfigured: SENTINEL_TRUSTED_PROXIES", loaded.stderr)
            self.assertNotIn("hidden-value", loaded.stderr)


def address_of(remote, forwarded=None):
    headers = {"HTTP_X_FORWARDED_FOR": forwarded} if forwarded is not None else {}
    return client_address(RequestFactory().get("/", REMOTE_ADDR=remote, **headers))


class ClientAddressTests(SimpleTestCase):
    @override_settings(TRUSTED_PROXIES=())
    def test_without_the_setting_the_header_is_ignored(self):
        self.assertEqual(address_of(PROXY, VISITOR_A), PROXY)

    @BEHIND_PROXY
    def test_a_trusted_proxy_names_the_visitor(self):
        self.assertEqual(address_of(PROXY, VISITOR_A), VISITOR_A)

    @BEHIND_PROXY
    def test_entries_the_visitor_wrote_are_never_reached(self):
        self.assertEqual(address_of(PROXY, f"9.9.9.9, {VISITOR_A}"), VISITOR_A)
        self.assertEqual(address_of(PROXY, f"{PROXY}, {VISITOR_A}"), VISITOR_A)
        self.assertEqual(address_of(PROXY, f"9.9.9.9, 8.8.8.8,{VISITOR_A}"), VISITOR_A)  # Two headers, joined.

    @BEHIND_PROXY
    def test_a_direct_request_from_an_untrusted_address_has_its_header_ignored(self):
        self.assertEqual(address_of(VISITOR_A, "9.9.9.9"), VISITOR_A)
        self.assertEqual(address_of(VISITOR_A, PROXY), VISITOR_A)

    @BEHIND_PROXY
    def test_two_trusted_proxies_in_a_row(self):
        self.assertEqual(address_of(PROXY, f"9.9.9.9, {VISITOR_A}, {OUTER}"), VISITOR_A)

    @BEHIND_PROXY
    def test_an_unreadable_entry_stops_at_the_last_trusted_proxy(self):
        for forwarded in ("", " ", "unknown", f"{VISITOR_A}:4711", "garbage, ", f"{VISITOR_A}, _hidden"):
            with self.subTest(forwarded=forwarded):
                self.assertEqual(address_of(PROXY, forwarded), PROXY)
        self.assertEqual(address_of(PROXY, f"{VISITOR_A}, unknown, {OUTER}"), OUTER)

    @BEHIND_PROXY
    def test_only_trusted_proxies_count_as_the_leftmost(self):
        self.assertEqual(address_of(PROXY, f"{OUTER}, {PROXY}"), OUTER)

    @BEHIND_PROXY
    def test_ipv6_counts_per_64_and_mapped_ipv4_as_ipv4(self):
        self.assertEqual(address_of("2001:db8:1:2:aaaa::1"), "2001:db8:1:2::/64")
        self.assertEqual(address_of(PROXY, "2001:db8:1:2:ffff::9"), "2001:db8:1:2::/64")
        self.assertEqual(address_of(f"::ffff:{VISITOR_A}"), VISITOR_A)
        self.assertEqual(address_of(f"::ffff:{PROXY}", f"::ffff:{VISITOR_B}"), VISITOR_B)
