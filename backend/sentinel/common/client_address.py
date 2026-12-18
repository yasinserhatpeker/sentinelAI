"""The visitor's address, for limits that count per client (spec client-address-behind-proxy).

``REMOTE_ADDR`` is the address that opened the connection. Behind a proxy that is the proxy, so
``X-Forwarded-For`` is read, but only from a proxy listed in ``TRUSTED_PROXIES`` and only from the
right: each proxy adds the address it sees there, and a visitor can only write further left.
"""

import ipaddress

from django.conf import settings

IPV6_GROUP = 64  # One connection usually has a whole /64, so it counts as one visitor.


def client_address(request) -> str:
    """The address to count this request under: an IPv4 address or an IPv6 /64 network."""

    remote = request.META.get("REMOTE_ADDR", "")
    address = _parse(remote)
    if address is None:
        return remote  # Not expected from a server; counted as given, as before.
    trusted = settings.TRUSTED_PROXIES
    if _is_trusted(address, trusted):
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
        for entry in reversed(forwarded.split(",")) if forwarded else ():
            hop = _parse(entry.strip())
            if hop is None:
                break  # Unreadable: count the last trusted proxy, never a value we cannot check.
            address = hop
            if not _is_trusted(hop, trusted):
                break
    return _counted(address)


def _parse(value: str):
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        return None
    mapped = getattr(address, "ipv4_mapped", None)
    return mapped or address


def _is_trusted(address, trusted) -> bool:
    return any(address in network for network in trusted)


def _counted(address) -> str:
    if address.version == 6:
        return str(ipaddress.ip_network(f"{address}/{IPV6_GROUP}", strict=False))
    return str(address)
