"""The browser origins and host name that follow ``SENTINEL_PUBLIC_URL``."""

import ipaddress
import re
from typing import NamedTuple

from django.core.exceptions import ImproperlyConfigured

# Docker Desktop serves the local dashboard on both names, so either may be opened.
LOCAL_ORIGINS = ("http://localhost:5174", "http://127.0.0.1:5174")
LOCAL_HOSTS = {"localhost", "127.0.0.1", "[::1]"}
DEFAULT_PORTS = {"http": 80, "https": 443}

_LABEL = r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?"
_ADDRESS = re.compile(rf"(https?)://({_LABEL}(?:\.{_LABEL})*|\[[0-9a-f:.]+\])(?::([0-9]{{1,5}}))?", re.ASCII)


class PublicAddress(NamedTuple):
    host: str
    origins: list[str]


def public_address(url: str) -> PublicAddress:
    """Return the host and allowed origins for the dashboard address, or stop startup.

    Origins have the form a browser sends: small letters and no default port. The two local
    addresses are added only when the dashboard address is itself local.
    """

    match = _ADDRESS.fullmatch(url.lower()) if url.isascii() else None
    if match is None:
        raise _invalid()
    scheme, host, port = match[1], match[2], int(match[3] or DEFAULT_PORTS[match[1]])
    if not 1 <= port <= 65535:
        raise _invalid()
    if host.startswith("["):
        try:
            host = f"[{ipaddress.IPv6Address(host[1:-1]).compressed}]"
        except ValueError:
            raise _invalid() from None
    origin = f"{scheme}://{host}" + ("" if port == DEFAULT_PORTS[scheme] else f":{port}")
    origins = [origin]
    if host in LOCAL_HOSTS:
        origins += [local for local in LOCAL_ORIGINS if local != origin]
    return PublicAddress(host, origins)


def _invalid() -> ImproperlyConfigured:
    # The value is left out: a mistaken one may hold a user name and password.
    return ImproperlyConfigured(
        "SENTINEL_PUBLIC_URL must be the dashboard address only, such as https://sentinel.example.com: "
        "http or https, a host name and an optional port, without a path."
    )
