"""Google and GitHub sign-in (spec social-sign-in), against stand-ins for both providers."""

import json
import logging
import time
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings
from rest_framework.test import APIClient

from sentinel.auth import social
from sentinel.auth.oidc import SsoError
from sentinel.common.callback_privacy import CallbackQueryLogFilter, hide_callback_query
from sentinel.models import AuditEntry, IdentityProvider, SocialIdentity, Workspace, WorkspaceMembership
from sentinel.tests.helpers import bearer_token
from sentinel.views.social import FLOW_COOKIE

SIGNING_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
PUBLIC_JWK = {**jwt.algorithms.RSAAlgorithm.to_jwk(SIGNING_KEY.public_key(), as_dict=True), "kid": "g1", "use": "sig", "alg": "RS256"}
GOOGLE = {"issuer": "https://accounts.google.com", "authorization_endpoint": "https://accounts.google.com/o/oauth2/v2/auth",
          "token_endpoint": "https://oauth2.googleapis.com/token", "jwks_uri": "https://www.googleapis.com/oauth2/v3/certs",
          "code_challenge_methods_supported": ["plain", "S256"]}
PROVIDERS = {"google": ("google-client", "google-secret-value"), "github": ("github-client", "github-secret-value")}
SITE = "https://sentinel.example"
User = get_user_model()


class FakeProviders:
    """Answers Google and GitHub requests; the test sets who comes back."""

    def __init__(self):
        self.claims, self.key = {}, SIGNING_KEY
        self.person = {"id": 4242, "login": "ayse-dev", "name": "Ayşe Demir"}
        self.emails = [{"email": "other@acme.test", "primary": False, "verified": True},
                       {"email": "Ayse@acme.test", "primary": True, "verified": True}]
        self.forms, self.revoked, self.revoke_fails = [], [], False

    def http_json(self, url, form=None, *, bearer="", expect=dict):
        if url == f"{GOOGLE['issuer']}/.well-known/openid-configuration":
            return dict(GOOGLE)
        if url == GOOGLE["jwks_uri"]:
            return {"keys": [PUBLIC_JWK]}
        if url == GOOGLE["token_endpoint"]:
            self.forms.append(form)
            now = int(time.time())
            claims = {"iss": GOOGLE["issuer"], "aud": "google-client", "sub": "google-1", "iat": now, "exp": now + 300,
                      "email": "ayse@acme.test", "email_verified": True, "name": "Ayşe Demir", **self.claims}
            claims = {name: value for name, value in claims.items() if value is not None}
            return {"id_token": jwt.encode(claims, self.key, algorithm="RS256", headers={"kid": "g1"}), "access_token": "google-token"}
        if url == social.GITHUB_TOKEN_URL:
            self.forms.append(form)
            return {"access_token": "github-token"}
        assert bearer == "github-token"
        return self.person if url.endswith("/user") else self.emails

    def send(self, url, *, method="GET", data=None, headers=None):
        assert (method, url) == ("DELETE", "https://api.github.com/applications/github-client/token")
        if self.revoke_fails:
            raise SsoError("sso_provider_error")
        self.revoked.append(json.loads(data)["access_token"])
        return b""


@override_settings(SOCIAL_PROVIDERS=PROVIDERS, PUBLIC_URL=SITE, SSO_ALLOW_PRIVATE_ISSUER=True)
class Fixtures(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient(enforce_csrf_checks=True)
        self.fake = FakeProviders()
        for name in ("http_json", "send"):
            patcher = patch(f"sentinel.auth.oidc.{name}", getattr(self.fake, name))
            patcher.start()
            self.addCleanup(patcher.stop)

    def start(self, provider="google", **body):
        self.client.get("/api/auth/csrf/")
        response = self.client.post(f"/api/auth/v1/social/{provider}/start/", body, format="json",
                                    HTTP_X_CSRFTOKEN=self.client.cookies["csrftoken"].value)
        self.assertEqual(response.status_code, 200, response.content)
        return self.query_of(response)

    def query_of(self, response):
        return {name: values[0] for name, values in parse_qs(urlsplit(response.json()["redirect"]).query).items()}

    def come_back(self, query, provider="google", **params):
        self.fake.claims = {"nonce": query.get("nonce"), **self.fake.claims}
        response = self.client.get(f"/api/auth/v1/social/{provider}/callback/", {"state": query["state"], "code": "one-time-code", **params})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response["Location"].startswith(SITE))
        self.fake.claims.pop("nonce", None)
        return response

    def round_trip(self, provider="google", **body):
        return self.come_back(self.start(provider, **body), provider)

    def assert_refused(self, response, code, page="/login"):
        self.assertEqual(response["Location"], f"{SITE}{page}?social_error={code}")
        self.assertNotIn("sentinel_refresh", response.cookies)

    def connect(self, user, provider="google"):
        response = self.client.post(f"/api/auth/v1/social/connections/{provider}/", HTTP_AUTHORIZATION=bearer_token(user))
        return self.come_back(self.query_of(response), provider) if response.status_code == 200 else response

    def password_user(self, email="owner@acme.test"):
        user = User.objects.create_user(username=email, email=email, password="Lovelace-Engine-1843")
        workspace = Workspace.objects.create(name=email, slug=email.split("@")[0], plan=Workspace.Plan.FREE)
        WorkspaceMembership.objects.create(user=user, workspace=workspace, role="owner")
        return user


class SignInTests(Fixtures):
    def test_a_new_person_gets_an_account_a_free_project_and_a_session(self):
        for provider, subject in (("google", "google-1"), ("github", "4242")):
            with self.subTest(provider=provider):
                User.objects.all().delete()
                Workspace.objects.all().delete()
                response = self.round_trip(provider)
                self.assertEqual(response["Location"], f"{SITE}/kurulum")
                user = User.objects.get()
                self.assertEqual((user.username, user.email, user.first_name), ("ayse@acme.test", "ayse@acme.test", "Ayşe Demir"))
                self.assertFalse(user.has_usable_password())
                membership = WorkspaceMembership.objects.get(user=user)
                self.assertEqual((membership.role, membership.workspace.plan, membership.workspace.name), ("owner", "free", "Ayşe Demir"))
                identity = SocialIdentity.objects.get(user=user)
                self.assertEqual((identity.provider, identity.subject), (provider, subject))
                self.assertEqual(AuditEntry.objects.filter(action="account.signed_up").latest("occurred_at").summary, {"method": provider})
                refreshed = self.client.post("/api/auth/refresh/", HTTP_X_CSRFTOKEN=self.client.cookies["csrftoken"].value)
                self.assertEqual(refreshed.status_code, 200)

    def test_requests_carry_pkce_exact_address_and_smallest_scope(self):
        google, github = self.start("google"), self.start("github")
        self.assertEqual((google["scope"], github["scope"]), ("openid email profile", "user:email"))
        for provider, query in (("google", google), ("github", github)):
            self.assertEqual(query["redirect_uri"], f"{SITE}/api/auth/v1/social/{provider}/callback/")
            self.assertEqual(query["code_challenge_method"], "S256")
        self.come_back(github, "github")
        self.assertTrue(self.fake.forms[0]["code_verifier"])

    def test_a_returning_person_is_known_by_the_permanent_id_after_an_email_change(self):
        for provider in ("google", "github"):
            with self.subTest(provider=provider):
                User.objects.all().delete()
                self.fake.claims, self.fake.emails = {}, [{"email": "ayse@acme.test", "primary": True, "verified": True}]
                self.round_trip(provider)
                self.fake.claims = {"email": "new@acme.test"}
                self.fake.emails = [{"email": "new@acme.test", "primary": True, "verified": True}]
                self.assertEqual(self.round_trip(provider)["Location"], f"{SITE}/panel")
                self.assertEqual(User.objects.get().email, "ayse@acme.test")
                self.assertEqual(SocialIdentity.objects.get().email_at_sign_in, "new@acme.test")

    def test_an_email_that_has_an_account_is_never_connected_by_itself(self):
        owner = self.password_user("ayse@acme.test")
        for provider in ("google", "github"):
            self.assert_refused(self.round_trip(provider), "social_link_required")
        self.assertFalse(SocialIdentity.objects.exists())
        self.assertEqual(User.objects.get(), owner)

    def test_the_other_provider_with_the_same_email_is_refused_too(self):
        self.round_trip("google")
        self.client.cookies.pop("sentinel_refresh")
        self.assert_refused(self.round_trip("github"), "social_link_required")

    def test_unverified_or_missing_email_is_refused(self):
        for claims in ({"email_verified": False}, {"email_verified": None}, {"email_verified": "true"}, {"email": None}):
            self.fake.claims = claims
            self.assert_refused(self.round_trip("google"), "social_email_missing")
        for emails in ([], [{"email": "a@acme.test", "primary": True, "verified": False}], [{"email": "a@acme.test", "primary": False, "verified": True}]):
            self.fake.emails = emails
            self.assert_refused(self.round_trip("github"), "social_email_missing")
        self.assertFalse(User.objects.exists())

    def test_failed_token_checks_are_refused_and_audited(self):
        for claims in ({"nonce": "wrong"}, {"aud": "someone-else"}, {"iss": "https://evil.example"}, {"exp": 1}, {"azp": "another"}):
            self.fake.claims = claims
            self.assert_refused(self.round_trip(), "social_token_invalid")
        self.fake.claims, self.fake.key = {}, OTHER_KEY
        self.assert_refused(self.round_trip(), "social_token_invalid")
        self.fake.person = {"id": True, "login": "x"}
        self.assert_refused(self.round_trip("github"), "social_token_invalid")
        self.assertEqual(AuditEntry.objects.filter(action="account.social_refused").count(), 7)

    def test_state_is_bound_to_the_browser_the_provider_and_one_use(self):
        query = self.start()
        self.assert_refused(self.come_back({**query, "state": "forged-ş"}), "social_state_invalid")
        self.assert_refused(self.come_back(query), "social_state_invalid")
        query = self.start()
        self.assert_refused(self.come_back(query, "github"), "social_state_invalid")
        query = self.start()
        self.client.cookies.pop("sentinel_social_flow")
        self.assert_refused(self.come_back(query), "social_state_invalid")
        query = self.start()
        cache.clear()  # Ten minutes later.
        self.assert_refused(self.come_back(query), "social_state_invalid")
        self.assert_refused(self.come_back(self.start(), error="access_denied"), "social_provider_error")
        self.assertFalse(User.objects.exists())

    def test_start_needs_csrf_and_the_same_site(self):
        self.assertEqual(self.client.post("/api/auth/v1/social/google/start/", {}, format="json").status_code, 403)
        self.client.get("/api/auth/csrf/")
        token = self.client.cookies["csrftoken"].value
        crossed = self.client.post("/api/auth/v1/social/google/start/", {}, format="json", HTTP_X_CSRFTOKEN=token, HTTP_SEC_FETCH_SITE="cross-site")
        self.assertEqual(crossed.status_code, 403)

    def test_a_disabled_account_cannot_sign_in(self):
        self.round_trip()
        User.objects.update(is_active=False)
        self.client.cookies.pop("sentinel_refresh")
        self.assert_refused(self.round_trip(), "social_account_disabled")

    def test_a_project_that_requires_company_sign_in_stays_closed(self):
        self.round_trip()
        user = User.objects.get()
        acme = Workspace.objects.create(name="Acme", slug="acme", plan=Workspace.Plan.ENTERPRISE)
        WorkspaceMembership.objects.create(user=user, workspace=acme, role="viewer")
        IdentityProvider.objects.create(workspace=acme, issuer="https://login.example.com", client_id="x", client_secret_encrypted="x", require_sso=True)
        access = self.client.post("/api/auth/refresh/", HTTP_X_CSRFTOKEN=self.client.cookies["csrftoken"].value).json()["access"]
        headers = {"HTTP_AUTHORIZATION": f"Bearer {access}"}
        self.assertEqual(self.client.get("/api/workspaces/v1/current/", HTTP_X_SENTINEL_WORKSPACE="acme", **headers).status_code, 404)
        own = WorkspaceMembership.objects.exclude(workspace=acme).get(user=user).workspace.slug
        self.assertEqual(self.client.get("/api/workspaces/v1/current/", HTTP_X_SENTINEL_WORKSPACE=own, **headers).status_code, 200)

    def test_only_new_accounts_count_towards_the_sign_up_limit(self):
        for _ in range(7):
            self.assertIn(self.round_trip()["Location"], (f"{SITE}/kurulum", f"{SITE}/panel"))
        for index in range(2, 6):
            self.fake.claims = {"sub": f"google-{index}", "email": f"person{index}@acme.test"}
            self.assertEqual(self.round_trip()["Location"], f"{SITE}/kurulum")
        self.client.cookies.pop("sentinel_refresh")
        self.fake.claims = {"sub": "google-6", "email": "person6@acme.test"}
        self.assert_refused(self.round_trip(), "social_signup_throttled")

    def test_invitation_and_requested_page_survive_and_bad_ones_are_dropped(self):
        self.assertEqual(self.round_trip(invitation="sntinv_abc-123")["Location"], f"{SITE}/katil#sntinv_abc-123")
        self.assertEqual(self.round_trip(next="/olaylar/7?sekme=kanit")["Location"], f"{SITE}/login?next=%2Folaylar%2F7%3Fsekme%3Dkanit")
        for bad in ("//evil.example", "/\\evil.example", "https://evil.example", 7, "/" + "a" * 600):
            self.assertEqual(self.round_trip(next=bad)["Location"], f"{SITE}/panel")
        self.assertEqual(self.round_trip(invitation="a b\r\nc")["Location"], f"{SITE}/panel")

    def test_a_refusal_hands_the_invitation_and_requested_page_back(self):
        base = f"{SITE}/login?social_error=social_provider_error"
        cancelled = self.come_back(self.start(invitation="sntinv_abc-123"), error="access_denied")
        self.assertEqual(cancelled["Location"], f"{base}&next=%2Fkatil#sntinv_abc-123")
        self.assertEqual(self.come_back(self.start(next="/olaylar"), error="access_denied")["Location"], f"{base}&next=%2Folaylar")


class PrivacyTests(Fixtures):
    def test_only_the_id_email_and_times_are_stored(self):
        self.round_trip("google")
        self.assertEqual({field.name for field in SocialIdentity._meta.fields},
                         {"id", "provider", "user", "subject", "email_at_sign_in", "last_sign_in_at", "created_at"})
        stored = json.dumps([list(model.objects.values()) for model in (User, SocialIdentity, AuditEntry, Workspace)], default=str)
        for secret in ("google-token", "one-time-code", "google-secret-value", "code_verifier"):
            self.assertNotIn(secret, stored)
        self.assertNotIn("google-1", json.dumps(list(AuditEntry.objects.values()), default=str))

    def test_github_token_is_revoked_and_a_failed_revocation_does_not_matter(self):
        self.round_trip("github")
        self.assertEqual(self.fake.revoked, ["github-token"])
        self.fake.revoke_fails = True
        self.assertEqual(self.round_trip("github")["Location"], f"{SITE}/panel")

    def test_github_token_is_revoked_when_the_email_is_refused(self):
        self.fake.emails = []
        self.round_trip("github")
        self.assertEqual(self.fake.revoked, ["github-token"])

    def test_a_provider_without_credentials_is_off_and_secrets_are_not_returned(self):
        with override_settings(SOCIAL_PROVIDERS={"google": ("id", ""), "github": PROVIDERS["github"]}):
            self.assertEqual(self.client.get("/api/auth/v1/social/").json(), {"providers": ["github"]})
            self.client.get("/api/auth/csrf/")
            refused = self.client.post("/api/auth/v1/social/google/start/", {}, format="json", HTTP_X_CSRFTOKEN=self.client.cookies["csrftoken"].value)
            self.assertEqual((refused.status_code, refused.json()["error"]["code"]), (400, "social_unavailable"))
        query = self.start("github")
        self.assertNotIn("github-secret-value", str(query))
        with override_settings(SOCIAL_PROVIDERS={}):
            self.assert_refused(self.come_back(query, "github"), "social_unavailable")


class ConnectionTests(Fixtures):
    def rows(self, user):
        response = self.client.get("/api/auth/v1/social/connections/", HTTP_AUTHORIZATION=bearer_token(user))
        return {row["provider"]: row for row in response.json()["results"]}

    def disconnect(self, user, provider="google"):
        return self.client.delete(f"/api/auth/v1/social/connections/{provider}/", HTTP_AUTHORIZATION=bearer_token(user))

    def test_connect_then_sign_in_then_disconnect(self):
        owner = self.password_user()
        for provider in ("google", "github"):
            response = self.connect(owner, provider)
            self.assertEqual(response["Location"], f"{SITE}/profil?social_linked={provider}")
            self.assertNotIn("sentinel_refresh", response.cookies)
        rows = self.rows(owner)
        self.assertTrue(all(row["connected"] and row["can_disconnect"] for row in rows.values()))
        self.assertEqual(rows["google"]["email"], "ayse@acme.test")
        self.assertEqual(self.round_trip()["Location"], f"{SITE}/panel")
        self.assertEqual(self.disconnect(owner).status_code, 204)
        self.assertFalse(self.rows(owner)["google"]["connected"])
        self.assertEqual(list(AuditEntry.objects.filter(action__startswith="account.social_").order_by("occurred_at").values_list("action", flat=True)),
                         ["account.social_linked", "account.social_linked", "account.social_unlinked"])

    def test_an_account_connected_to_someone_else_is_refused(self):
        self.connect(self.password_user("first@acme.test"))
        second = self.password_user("second@acme.test")
        self.assert_refused(self.connect(second), "social_already_linked", page="/profil")
        self.assertFalse(SocialIdentity.objects.filter(user=second).exists())

    def test_one_account_per_provider(self):
        owner = self.password_user()
        self.connect(owner)
        again = self.connect(owner)
        self.assertEqual((again.status_code, again.json()["error"]["code"]), (400, "social_already_linked"))

    def test_the_last_way_to_sign_in_cannot_be_disconnected(self):
        self.round_trip("google")
        user = User.objects.get()
        self.assertFalse(self.rows(user)["google"]["can_disconnect"])
        refused = self.disconnect(user)
        self.assertEqual((refused.status_code, refused.json()["error"]["code"]), (400, "social_last_method"))
        self.connect(user, "github")
        self.assertEqual(self.disconnect(user, "google").status_code, 204)
        self.assertEqual(self.disconnect(user, "github").status_code, 400)

    def test_a_provider_that_is_off_does_not_count_as_a_way_to_sign_in(self):
        self.round_trip("google")
        user = User.objects.get()
        self.connect(user, "github")
        with override_settings(SOCIAL_PROVIDERS={"google": PROVIDERS["google"], "github": ("", "")}):
            self.assertEqual(self.disconnect(user, "google").status_code, 400)

    def test_connections_need_a_session(self):
        for method in ("get", "post", "delete"):
            path = "/api/auth/v1/social/connections/" + ("" if method == "get" else "google/")
            self.assertEqual(getattr(self.client, method)(path).status_code, 401)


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


class CookieFlagTests(Fixtures):
    """Spec debug-off-by-default: the flow cookie follows SESSION_COOKIE_SECURE."""

    def test_the_flow_cookie_is_secure_when_the_address_is_https(self):
        for secure in (True, False):
            with self.subTest(secure=secure), override_settings(SESSION_COOKIE_SECURE=secure, CSRF_COOKIE_SECURE=secure):
                self.client.cookies.clear()
                self.start()
                self.assertEqual(bool(self.client.cookies[FLOW_COOKIE]["secure"]), secure)
