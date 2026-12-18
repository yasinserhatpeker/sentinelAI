"""The proxies whose ``X-Forwarded-For`` is believed, from ``SENTINEL_TRUSTED_PROXIES``."""

import ipaddress

from django.core.exceptions import ImproperlyConfigured

Network = ipaddress.IPv4Network | ipaddress.IPv6Network


def trusted_proxies(value: str) -> tuple[Network, ...]:
    """Return the networks in a comma-separated list of addresses and networks, or stop startup.

    Empty means no proxy is trusted. A network that contains every address is refused: anyone
    could then choose the address they are counted under.
    """

    networks = []
    for entry in value.split(","):
        entry = entry.strip()
        if not entry and not value.strip():
            continue
        try:
            network = ipaddress.ip_network(entry, strict=False)
        except ValueError:
            raise _invalid() from None
        network = _unmapped(network)
        if network.prefixlen == 0:
            raise _invalid()
        networks.append(network)
    return tuple(networks)


def _unmapped(network: Network) -> Network:
    """An IPv4 network written as IPv6 (``::ffff:10.0.0.1``) as plain IPv4."""

    mapped = getattr(network.network_address, "ipv4_mapped", None)
    if mapped is None or network.prefixlen < 96:
        return network
    return ipaddress.ip_network(f"{mapped}/{network.prefixlen - 96}")


def _invalid() -> ImproperlyConfigured:
    # The value is left out of the message, like SENTINEL_PUBLIC_URL's.
    return ImproperlyConfigured(
        "SENTINEL_TRUSTED_PROXIES must be a comma-separated list of proxy addresses or networks, "
        "such as 172.20.0.5 or 10.0.3.0/28, and must not trust every address."
    )
