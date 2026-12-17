"""OpenID Connect sign-in: issuer checks, discovery, PKCE flow state and ID token checks.

Spec oidc-single-sign-on. Every request to a provider goes over HTTPS to a public address,
without redirects, with a short timeout and a size cap, so an owner-entered issuer cannot
make the server reach the internal network. Provider tokens are checked and dropped.
"""

from __future__ import annotations

import base64
import hashlib
import ipaddress
import json
import secrets
import socket
import time
import urllib.error
import urllib.parse
import urllib.request

import jwt
from django.conf import settings
from django.core.cache import cache

TIMEOUT_SECONDS = 5
RESPONSE_MAX_BYTES = 256 * 1024
DISCOVERY_TTL = 3600
FLOW_TTL = 600
IAT_MAX_AGE_SECONDS = 300
LEEWAY_SECONDS = 60
ALGORITHMS = ["RS256", "ES256", "PS256"]
FLOW_CACHE_PREFIX = "sso-flow:"


class SsoError(Exception):
    """The code is what the login page shows (``?sso_error=<code>``) and the audit records."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


# --- client secret storage ---------------------------------------------------------------

def _fernet():
    from cryptography.fernet import Fernet, MultiFernet

    keys = [item.strip() for item in (settings.SSO_KEY or "").split(",") if item.strip()]
    if not keys:
        raise SsoError("sso_unavailable")
    try:
        return MultiFernet([Fernet(key.encode()) for key in keys])
    except (ValueError, TypeError) as error:
        raise SsoError("sso_unavailable") from error


def encrypt_secret(value: str) -> str:
    return _fernet().encrypt(value.encode()).decode()


def decrypt_secret(token: str) -> str:
    from cryptography.fernet import InvalidToken

    try:
        return _fernet().decrypt(token.encode()).decode()
    except InvalidToken as error:
        raise SsoError("sso_unavailable") from error


# --- outbound requests ------------------------------------------------------------------

def check_public_https(url: str) -> None:
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
        raise SsoError("sso_issuer_invalid")
    if settings.SSO_ALLOW_PRIVATE_ISSUER:
        return
    try:
        addresses = {info[4][0] for info in socket.getaddrinfo(parts.hostname, parts.port or 443, proto=socket.IPPROTO_TCP)}
    except OSError as error:
        raise SsoError("sso_issuer_invalid") from error
    if not addresses or any(not ipaddress.ip_address(address.split("%")[0]).is_global for address in addresses):
        raise SsoError("sso_issuer_invalid")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def send(url: str, *, method: str = "GET", data: bytes | None = None, headers: dict | None = None) -> bytes:
    """One request to a provider, under the limits described at the top of this module."""

    check_public_https(url)
    request = urllib.request.Request(url, data=data, method=method, headers={
        "Accept": "application/json", "User-Agent": "SentinelAI-SSO/1", **(headers or {}),
    })
    try:
        with _opener.open(request, timeout=TIMEOUT_SECONDS) as response:
            body = response.read(RESPONSE_MAX_BYTES + 1)
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise SsoError("sso_provider_error") from error
    if len(body) > RESPONSE_MAX_BYTES:
        raise SsoError("sso_provider_error")
    return body


def http_json(url: str, form: dict | None = None, *, bearer: str = "", expect: type = dict):
    """GET (or form POST) a JSON document from a provider."""

    headers = {"Authorization": f"Bearer {bearer}"} if bearer else {}
    if form is None:
        body = send(url, headers=headers)
    else:
        body = send(url, method="POST", data=urllib.parse.urlencode(form).encode(),
                    headers={**headers, "Content-Type": "application/x-www-form-urlencoded"})
    try:
        document = json.loads(body)
    except ValueError as error:
        raise SsoError("sso_provider_error") from error
    if not isinstance(document, expect):
        raise SsoError("sso_provider_error")
    return document


def normalise_issuer(value) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > 512:
        raise SsoError("sso_issuer_invalid")
    return value.strip().rstrip("/")


def discover(issuer: str, *, fresh: bool = False) -> dict:
    """The provider's discovery document, checked and cached for an hour."""

    key = f"sso-discovery:{hashlib.sha256(issuer.encode()).hexdigest()}"
    if not fresh and (cached := cache.get(key)):
        return cached
    document = http_json(f"{issuer}/.well-known/openid-configuration")
    if str(document.get("issuer", "")).rstrip("/") != issuer:
        raise SsoError("sso_issuer_invalid")
    endpoints = {name: document.get(name) for name in ("authorization_endpoint", "token_endpoint", "jwks_uri")}
    if not all(isinstance(value, str) for value in endpoints.values()):
        raise SsoError("sso_issuer_invalid")
    for value in endpoints.values():
        check_public_https(value)
    methods = document.get("code_challenge_methods_supported")
    if methods is not None and "S256" not in methods:
        raise SsoError("sso_issuer_invalid")
    result = {"issuer": issuer, **endpoints}
    cache.set(key, result, DISCOVERY_TTL)
    return result


def _jwks(jwks_uri: str, *, fresh: bool = False) -> dict:
    key = f"sso-jwks:{hashlib.sha256(jwks_uri.encode()).hexdigest()}"
    if not fresh and (cached := cache.get(key)):
        return cached
    document = http_json(jwks_uri)
    cache.set(key, document, DISCOVERY_TTL)
    return document


def _signing_key(jwks_uri: str, token: str):
    try:
        kid = jwt.get_unverified_header(token).get("kid")
    except jwt.PyJWTError as error:
        raise SsoError("sso_token_invalid") from error
    for fresh in (False, True):  # A key rotation at the provider: fetch once more.
        try:
            keys = jwt.PyJWKSet.from_dict(_jwks(jwks_uri, fresh=fresh)).keys
        except jwt.PyJWTError as error:
            raise SsoError("sso_token_invalid") from error
        match = [item for item in keys if kid is None or item.key_id == kid]
        if len(match) == 1 or (kid is None and match):
            return match[0].key
    raise SsoError("sso_token_invalid")


# --- the flow ---------------------------------------------------------------------------

def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def redirect_uri() -> str:
    return f"{settings.PUBLIC_URL}/api/auth/v1/sso/callback/"


def store_flow(prefix: str, **fields) -> tuple[str, dict]:
    """Keep a new one-time flow server-side; return (flow ID for the cookie, flow)."""

    flow_id, state, nonce, verifier = (secrets.token_urlsafe(32) for _ in range(4))
    flow = {**fields, "state": state, "nonce": nonce, "verifier": verifier, "created": time.time()}
    cache.set(prefix + flow_id, flow, FLOW_TTL)
    return flow_id, flow


def authorization_url(endpoint: str, flow: dict, *, client_id: str, redirect_to: str, scopes: str, **extra) -> str:
    query = urllib.parse.urlencode({
        "response_type": "code", "client_id": client_id, "redirect_uri": redirect_to, "scope": scopes, "state": flow["state"],
        "code_challenge": _b64(hashlib.sha256(flow["verifier"].encode()).digest()), "code_challenge_method": "S256", **extra,
    })
    return f"{endpoint}{'&' if '?' in endpoint else '?'}{query}"


def begin(provider, *, mode: str = "sign_in", user_id: int | None = None) -> tuple[str, str]:
    """Store the flow state server-side; return (flow ID for the cookie, provider URL)."""

    config = discover(provider.issuer)
    flow_id, flow = store_flow(FLOW_CACHE_PREFIX, provider=str(provider.pk), mode=mode, user_id=user_id)
    return flow_id, authorization_url(config["authorization_endpoint"], flow, client_id=provider.client_id,
                                      redirect_to=redirect_uri(), scopes="openid email profile", nonce=flow["nonce"])


def take_flow(flow_id: str | None, prefix: str = FLOW_CACHE_PREFIX) -> dict:
    """The stored flow, removed on read so it cannot be replayed."""

    if not flow_id or len(flow_id) > 128:
        raise SsoError("sso_state_invalid")
    flow = cache.get(prefix + flow_id)
    cache.delete(prefix + flow_id)
    if not flow:
        raise SsoError("sso_state_invalid")
    return flow


def callback_code(flow: dict, params) -> str:
    """The authorization code of a callback that belongs to this flow."""

    if not secrets.compare_digest(str(params.get("state", "")).encode(), flow["state"].encode()):
        raise SsoError("sso_state_invalid")
    if params.get("error"):
        raise SsoError("sso_provider_error")
    code = params.get("code")
    if not code or len(code) > 4096:
        raise SsoError("sso_state_invalid")
    return code


def checked_claims(issuer: str, flow: dict, code: str, *, client_id: str, client_secret: str, redirect_to: str) -> dict:
    """Exchange the code and return the claims of the ID token once every check has passed."""

    config = discover(issuer)
    tokens = http_json(config["token_endpoint"], {
        "grant_type": "authorization_code", "code": code, "redirect_uri": redirect_to,
        "client_id": client_id, "client_secret": client_secret,
        "code_verifier": flow["verifier"],
    })
    id_token = tokens.get("id_token")
    if not isinstance(id_token, str):
        raise SsoError("sso_token_invalid")
    try:
        claims = jwt.decode(
            id_token, _signing_key(config["jwks_uri"], id_token), algorithms=ALGORITHMS,
            audience=client_id, issuer=issuer, leeway=LEEWAY_SECONDS,
            options={"require": ["exp", "iat", "iss", "aud", "sub"]},
        )
    except jwt.PyJWTError as error:
        raise SsoError("sso_token_invalid") from error
    if not secrets.compare_digest(str(claims.get("nonce", "")).encode(), flow["nonce"].encode()):
        raise SsoError("sso_token_invalid")
    if claims.get("azp") not in (None, client_id):
        raise SsoError("sso_token_invalid")
    if time.time() - float(claims["iat"]) > IAT_MAX_AGE_SECONDS + LEEWAY_SECONDS:
        raise SsoError("sso_token_invalid")
    if not str(claims["sub"]) or len(str(claims["sub"])) > 255:
        raise SsoError("sso_token_invalid")
    return claims


def finish(provider, flow: dict, params) -> dict:
    """Check the callback, exchange the code and return the checked identity claims."""

    claims = checked_claims(provider.issuer, flow, callback_code(flow, params), client_id=provider.client_id,
                            client_secret=decrypt_secret(provider.client_secret_encrypted), redirect_to=redirect_uri())
    email = claims.get("email") or (claims.get("preferred_username") if "@" in str(claims.get("preferred_username", "")) else None)
    if not isinstance(email, str) or "@" not in email or len(email) > 254 or claims.get("email_verified") is False:
        raise SsoError("sso_email_missing")
    groups = claims.get(provider.group_claim) if provider.group_claim else None
    groups = [item for item in groups if isinstance(item, str)][:500] if isinstance(groups, list) else []
    return {"sub": str(claims["sub"]), "email": email.strip().lower(), "groups": groups, "name": str(claims.get("name", ""))[:150]}
