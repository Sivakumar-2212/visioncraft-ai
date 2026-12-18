import ipaddress
import socket
from urllib.parse import urlparse


BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "metadata.google.internal",
    "metadata",
    "169.254.169.254",
    "0.0.0.0",
    "::1",
}


class SSRFError(ValueError):
    """Raised when a URL targets an unsafe or non-public network resource."""


def _is_ip_disallowed(ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    if (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    ):
        return True
    # Explicitly block CGNAT 100.64.0.0/10
    if isinstance(ip_obj, ipaddress.IPv4Address):
        if ip_obj in ipaddress.IPv4Network("100.64.0.0/10"):
            return True
    return False


def validate_public_url(url: str) -> str:
    """Validate that a URL is public HTTP/HTTPS and does not resolve to internal networks."""
    if not url or not isinstance(url, str):
        raise SSRFError("URL must be a non-empty string.")

    cleaned = url.strip()
    parsed = urlparse(cleaned)

    if parsed.scheme not in ("http", "https"):
        raise SSRFError("Only http:// and https:// URLs are supported.")

    if not parsed.netloc or not parsed.hostname:
        raise SSRFError("URL must include a valid hostname.")

    if parsed.username or parsed.password:
        raise SSRFError("URLs containing embedded credentials are not allowed.")

    hostname = parsed.hostname.lower().rstrip(".")
    if hostname in BLOCKED_HOSTNAMES or hostname.endswith(".local") or hostname.endswith(".internal") or hostname.endswith(".localhost"):
        raise SSRFError(f"Hostname '{hostname}' is not permitted for security reasons.")

    # Check if hostname is already an IP literal
    try:
        ip_literal = ipaddress.ip_address(hostname)
    except ValueError:
        ip_literal = None

    if ip_literal is not None:
        if _is_ip_disallowed(ip_literal):
            raise SSRFError("Private, loopback, or metadata IP addresses are blocked.")
        return cleaned

    # Resolve DNS and inspect all returned IP addresses
    try:
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        addr_info = socket.getaddrinfo(hostname, port, proto=socket.IPPROTO_TCP)
    except socket.gaierror as exc:
        raise SSRFError(f"Could not resolve hostname '{hostname}'.") from exc

    if not addr_info:
        raise SSRFError(f"No DNS records found for '{hostname}'.")

    for family, _, _, _, sockaddr in addr_info:
        ip_str = sockaddr[0]
        # Strip IPv6 zone index if present
        ip_str = ip_str.split("%")[0]
        ip_obj = ipaddress.ip_address(ip_str)
        if _is_ip_disallowed(ip_obj):
            raise SSRFError("Resolved IP address belongs to a restricted network range.")

    return cleaned
