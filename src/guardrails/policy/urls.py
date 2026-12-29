"""Conservative canonical HTTP subset for synthetic lab fixtures."""

import re
from ipaddress import IPv6Address, ip_address
from urllib.parse import urljoin, urlsplit

import idna


def hostname(raw: str) -> str:
    # 253 is the DNS name limit. Check it before IDNA, whose cost grows with length.
    if not raw or len(raw) > 253 or raw.endswith(".") or "%" in raw:
        raise ValueError("invalid host")
    try:
        return str(ip_address(raw))
    except ValueError:
        pass
    name = idna.encode(raw.lower(), strict=True, std3_rules=True).decode("ascii")
    if re.fullmatch(r"(?:[0-9]+|0x[0-9a-f]*)", name.split(".")[-1]):
        raise ValueError("numeric host ambiguity")
    return name


def path_only(path: str) -> str:
    if (
        not re.fullmatch(r"/[a-zA-Z0-9._~/-]*", path)
        or "//" in path
        or any(p in {".", ".."} for p in path.split("/"))
    ):
        raise ValueError("ambiguous path")
    return path


def canonical(raw: str, base: str | None = None) -> str:
    if (
        not raw
        or raw.startswith("//")
        or any(c in "\\?#%@" or c.isspace() or not c.isprintable() for c in raw)
    ):
        raise ValueError("unsupported URL")
    parts = urlsplit(raw)
    if base and not parts.scheme:
        path_only("/" + raw.lstrip("/"))
        return canonical(urljoin(base, raw))
    if parts.scheme != "http" or not parts.hostname:
        raise ValueError("unsupported origin")
    host = hostname(parts.hostname)
    authority = parts.netloc.split("]")[0] + "]" if ":" in host else parts.netloc.split(":")[0]
    if ":" in host:
        if not authority.startswith("[") or IPv6Address(authority[1:-1]) != ip_address(host):
            raise ValueError("invalid IPv6 literal")
        host = f"[{host}]"
    elif authority.lower() != parts.hostname:
        raise ValueError("invalid authority")
    port = parts.port
    if port == 0 or parts.netloc != authority + ("" if port is None else f":{port}"):
        raise ValueError("invalid port")
    return f"http://{host}:{port or 80}{path_only(parts.path or '/')}"
