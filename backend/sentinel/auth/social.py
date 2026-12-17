"""Google and GitHub sign-in: where to send the person and who came back.

Spec social-sign-in. Google is OpenID Connect and uses the checks in ``oidc``. GitHub returns
no ID token, so its API is asked once and the token is revoked. Neither token is ever stored.
"""

from __future__ import annotations

import base64
import json
import logging
from dataclasses import dataclass

from django.conf import settings

from . import oidc
from .oidc import SsoError

logger = logging.getLogger(__name__)

FLOW_CACHE_PREFIX = "social-flow:"
GOOGLE_ISSUER = "https://accounts.google.com"
GITHUB_AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
GITHUB_TOKEN_URL = "https://github.com/login/oauth/access_token"
GITHUB_API = "https://api.github.com"


@dataclass(frozen=True)
class Provider:
    name: str
    client_id: str
    client_secret: str

    @property
    def redirect_uri(self) -> str:
        return f"{settings.PUBLIC_URL}/api/auth/v1/social/{self.name}/callback/"


def configured(name: str) -> Provider | None:
    """The provider when this installation has credentials for it."""

    client_id, client_secret = settings.SOCIAL_PROVIDERS.get(name, ("", ""))
    return Provider(name, client_id, client_secret) if client_id and client_secret else None


def configured_names() -> list[str]:
    return [name for name in settings.SOCIAL_PROVIDERS if configured(name)]


def begin(provider: Provider, **fields) -> tuple[str, str]:
    """Store the flow; return (flow ID for the cookie, provider URL)."""

    google = provider.name == "google"
    endpoint = oidc.discover(GOOGLE_ISSUER)["authorization_endpoint"] if google else GITHUB_AUTHORIZE_URL
    flow_id, flow = oidc.store_flow(FLOW_CACHE_PREFIX, provider=provider.name, **fields)
    return flow_id, oidc.authorization_url(
        endpoint, flow, client_id=provider.client_id, redirect_to=provider.redirect_uri,
        scopes="openid email profile" if google else "user:email", **({"nonce": flow["nonce"]} if google else {}),
    )


def finish(provider: Provider, flow: dict, params) -> dict:
    """The checked identity: permanent ID, verified email and name."""

    code = oidc.callback_code(flow, params)
    subject, email, name = (_google if provider.name == "google" else _github)(provider, flow, code)
    if not isinstance(email, str) or "@" not in email or len(email) > 254:
        raise SsoError("sso_email_missing")
    email = email.strip().lower()
    return {"sub": subject, "email": email, "name": (str(name or "").strip() or email.split("@")[0])[:96]}


def _google(provider: Provider, flow: dict, code: str):
    claims = oidc.checked_claims(GOOGLE_ISSUER, flow, code, client_id=provider.client_id,
                                 client_secret=provider.client_secret, redirect_to=provider.redirect_uri)
    return str(claims["sub"]), claims.get("email") if claims.get("email_verified") is True else None, claims.get("name")


def _github(provider: Provider, flow: dict, code: str):
    token = oidc.http_json(GITHUB_TOKEN_URL, {
        "client_id": provider.client_id, "client_secret": provider.client_secret, "code": code,
        "redirect_uri": provider.redirect_uri, "code_verifier": flow["verifier"],
    }).get("access_token")
    if not isinstance(token, str) or not token:
        raise SsoError("sso_token_invalid")
    try:
        person = oidc.http_json(f"{GITHUB_API}/user", bearer=token)
        emails = oidc.http_json(f"{GITHUB_API}/user/emails?per_page=100", bearer=token, expect=list)
    finally:
        _revoke(provider, token)
    if type(person.get("id")) is not int:
        raise SsoError("sso_token_invalid")
    email = next((item.get("email") for item in emails if isinstance(item, dict)
                  and item.get("primary") is True and item.get("verified") is True), None)
    return str(person["id"]), email, person.get("name") or person.get("login")


def _revoke(provider: Provider, token: str) -> None:
    credentials = base64.b64encode(f"{provider.client_id}:{provider.client_secret}".encode()).decode()
    try:
        oidc.send(f"{GITHUB_API}/applications/{provider.client_id}/token", method="DELETE",
                  data=json.dumps({"access_token": token}).encode(),
                  headers={"Authorization": f"Basic {credentials}", "Content-Type": "application/json"})
    except SsoError:
        logger.warning("social_token_revoke_failed provider=github")
