"""Sign in, sign up and connect with Google and GitHub (spec social-sign-in).

The callback is a browser navigation, so every outcome is a redirect: to the dashboard, or to
the sign-in or Profile page with a fixed error code.
"""

from __future__ import annotations

import logging
import re
from urllib.parse import quote

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.http import HttpResponseRedirect
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import status
from rest_framework.exceptions import APIException, Throttled
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .. import audit
from ..auth import oidc, social
from ..auth.permissions import IsDashboardUser, dashboard_role
from ..models import ExternalIdentity, SocialIdentity
from .auth import PublicAuthAPIView, _assert_same_site, create_account, email_in_use, start_session, take_signup_slot
from .sso import client_limited

logger = logging.getLogger(__name__)

FLOW_COOKIE = "sentinel_social_flow"
FLOW_COOKIE_PATH = "/api/auth/v1/social/"
INVITATION_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,128}$")
NEXT_MAX_CHARS = 512


class SocialRejected(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "social_unavailable"
    default_code = "social_unavailable"


def _code(error: oidc.SsoError) -> str:
    """The shared checks raise ``sso_*`` codes; these pages have their own messages."""

    return "social_provider_error" if error.code == "sso_issuer_invalid" else error.code.replace("sso_", "social_", 1)


def _begin(provider: social.Provider | None, **fields) -> Response:
    if provider is None:
        raise SocialRejected()
    try:
        flow_id, url = social.begin(provider, **fields)
    except oidc.SsoError as error:
        raise SocialRejected(_code(error)) from error
    response = Response({"redirect": url})
    response.set_cookie(FLOW_COOKIE, flow_id, max_age=oidc.FLOW_TTL, path=FLOW_COOKIE_PATH, httponly=True,
                        secure=settings.SESSION_COOKIE_SECURE, samesite="Lax")
    response["Cache-Control"] = "no-store"
    return response


def _redirect(path: str) -> HttpResponseRedirect:
    response = HttpResponseRedirect(f"{settings.PUBLIC_URL}{path}")
    response.delete_cookie(FLOW_COOKIE, path=FLOW_COOKIE_PATH)
    response["Cache-Control"] = "no-store"
    return response


class SocialProvidersView(PublicAuthAPIView):
    def get(self, request):
        return Response({"providers": social.configured_names()})


@method_decorator(csrf_protect, name="dispatch")
class SocialStartView(PublicAuthAPIView):
    def post(self, request, name):
        _assert_same_site(request)
        if client_limited(request):
            raise Throttled(detail="social_rate_limited")
        data = request.data if isinstance(request.data, dict) else {}
        # The sign-in page checks the destination again and accepts dashboard pages only.
        destination, invitation = data.get("next"), data.get("invitation")
        valid_next = isinstance(destination, str) and re.match(r"^/(?![/\\])", destination) and len(destination) <= NEXT_MAX_CHARS
        valid_invitation = isinstance(invitation, str) and INVITATION_PATTERN.match(invitation)
        return _begin(social.configured(name), mode="sign_in", user_id=None, next=destination if valid_next else "",
                      invitation=invitation if valid_invitation else "")


class SocialCallbackView(PublicAuthAPIView):
    def get(self, request, name):
        if client_limited(request):
            return _redirect("/login?social_error=social_rate_limited")
        try:
            flow = oidc.take_flow(request.COOKIES.get(FLOW_COOKIE), social.FLOW_CACHE_PREFIX)
        except oidc.SsoError as error:
            return _redirect(f"/login?social_error={_code(error)}")
        linking = flow["mode"] == "link"
        email = ""
        try:
            provider = social.configured(name)
            if provider is None:
                raise oidc.SsoError("sso_unavailable")
            if flow["provider"] != name:
                raise oidc.SsoError("sso_state_invalid")
            identity = social.finish(provider, flow, request.query_params)
            email = identity["email"]
            if linking:
                _link(name, identity, flow["user_id"])
                return _redirect(f"/profil?social_linked={name}")
            user, created = _account(request, name, identity)
        except oidc.SsoError as error:
            code = _code(error)
            audit.record("account.social_refused", target_type="user",
                         summary={"provider": name, "code": code, "username_hash": audit.username_hash(email) if email else ""})
            if linking:
                return _redirect(f"/profil?social_error={code}")
            # Nothing the person came for is lost: the sign-in page gets it back for another try.
            destination = "/katil" if flow["invitation"] else flow["next"]
            return _redirect(f"/login?social_error={code}" + (f"&next={quote(destination, safe='')}" if destination else "")
                             + (f"#{flow['invitation']}" if flow["invitation"] else ""))
        if flow["invitation"]:
            target = f"/katil#{flow['invitation']}"
        elif flow["next"]:
            target = f"/login?next={quote(flow['next'], safe='')}"
        else:
            target = "/kurulum" if created else "/panel"
        return start_session(_redirect(target), user)


def _touch(connection: SocialIdentity, email: str) -> None:
    connection.email_at_sign_in, connection.last_sign_in_at = email, timezone.now()
    connection.save(update_fields=["email_at_sign_in", "last_sign_in_at"])


def _account(request, name: str, identity: dict):
    """(user, created) for this sign-in; raises SsoError when the rules refuse it."""

    connection = SocialIdentity.objects.select_related("user").filter(provider=name, subject=identity["sub"]).first()
    if connection is not None:
        if dashboard_role(connection.user) is None:
            raise oidc.SsoError("sso_account_disabled")
        _touch(connection, identity["email"])
        audit.record("account.signed_in", actor=connection.user, target=connection.user, target_type="user", summary={"method": name})
        return connection.user, False
    email = identity["email"]
    if email_in_use(email):
        raise oidc.SsoError("sso_link_required")  # Never attach to an existing account by email.
    if not take_signup_slot(request):
        raise oidc.SsoError("sso_signup_throttled")
    candidate = get_user_model()(username=email, email=email, first_name=identity["name"])
    try:
        with transaction.atomic():
            create_account(candidate, password=None, workspace_name=identity["name"], method=name)
            SocialIdentity.objects.create(provider=name, user=candidate, subject=identity["sub"],
                                          email_at_sign_in=email, last_sign_in_at=timezone.now())
    except IntegrityError as error:  # The same person finished twice at once; the first one counts.
        raise oidc.SsoError("sso_state_invalid") from error
    return candidate, True


def _link(name: str, identity: dict, user_id: int) -> None:
    user = get_user_model().objects.filter(pk=user_id, is_active=True).first()
    if user is None:
        raise oidc.SsoError("sso_state_invalid")
    connection = SocialIdentity.objects.filter(provider=name, subject=identity["sub"]).first()
    if connection is not None and connection.user_id == user.pk:
        _touch(connection, identity["email"])
        return
    try:
        if connection is not None:
            raise oidc.SsoError("sso_already_linked")
        with transaction.atomic():
            SocialIdentity.objects.create(provider=name, user=user, subject=identity["sub"], email_at_sign_in=identity["email"])
            audit.record("account.social_linked", actor=user, target=user, target_type="user", summary={"provider": name})
    except IntegrityError as error:
        raise oidc.SsoError("sso_already_linked") from error


# --- the Profile page ---------------------------------------------------------------------

def _can_disconnect(user, connections: list[SocialIdentity], name: str) -> bool:
    """Only while another way to sign in remains."""

    usable = set(social.configured_names())
    return (user.has_usable_password() or any(item.provider != name and item.provider in usable for item in connections)
            or ExternalIdentity.objects.filter(user=user).exists())


class SocialConnectionListView(APIView):
    permission_classes = [IsAuthenticated, IsDashboardUser]

    def get(self, request):
        connections = {item.provider: item for item in SocialIdentity.objects.filter(user=request.user)}
        usable = social.configured_names()
        return Response({"results": [{
            "provider": name, "available": name in usable, "connected": name in connections,
            "email": connections[name].email_at_sign_in if name in connections else "",
            "can_disconnect": name in connections and _can_disconnect(request.user, list(connections.values()), name),
        } for name in settings.SOCIAL_PROVIDERS if name in usable or name in connections]})


class SocialConnectionView(APIView):
    permission_classes = [IsAuthenticated, IsDashboardUser]

    def post(self, request, name):
        if SocialIdentity.objects.filter(user=request.user, provider=name).exists():
            raise SocialRejected("social_already_linked")
        return _begin(social.configured(name), mode="link", user_id=request.user.pk)

    def delete(self, request, name):
        with transaction.atomic():
            # Locked so two requests at once cannot remove the last two ways to sign in.
            user = get_user_model().objects.select_for_update().get(pk=request.user.pk)
            connections = list(SocialIdentity.objects.filter(user=user))
            connection = next((item for item in connections if item.provider == name), None)
            if connection is None:
                return Response(status=status.HTTP_204_NO_CONTENT)
            if not _can_disconnect(user, connections, name):
                raise SocialRejected("social_last_method")
            connection.delete()
            audit.record("account.social_unlinked", actor=user, target=user, target_type="user", summary={"provider": name})
        return Response(status=status.HTTP_204_NO_CONTENT)
