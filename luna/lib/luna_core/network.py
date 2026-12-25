"""Shared network host classification helpers for Luna."""

from __future__ import annotations

from urllib.parse import urlsplit

LOOPBACK_HOSTS: frozenset[str] = frozenset({"localhost", "127.0.0.1", "::1"})
DOCKER_HOST_NAMES: frozenset[str] = frozenset({"host.docker.internal"})
WILDCARD_HOSTS: frozenset[str] = frozenset({"0.0.0.0"})


def is_loopback_host(
    host: str | None,
    *,
    include_docker: bool = False,
    include_wildcard: bool = False,
) -> bool:
    """Return True when ``host`` names the local machine.

    Callers opt in to container bridge names (``host.docker.internal``) and
    wildcard bind addresses (``0.0.0.0``) explicitly so each boundary keeps
    its intended strictness.
    """
    if not host:
        return False
    normalized = host.strip().lower().strip("[]")
    if normalized in LOOPBACK_HOSTS:
        return True
    if include_docker and normalized in DOCKER_HOST_NAMES:
        return True
    if include_wildcard and normalized in WILDCARD_HOSTS:
        return True
    return False


def is_loopback_url(
    url: str,
    *,
    include_docker: bool = False,
    include_wildcard: bool = False,
) -> bool:
    """Return True when ``url``'s hostname satisfies :func:`is_loopback_host`."""
    if not url:
        return False
    return is_loopback_host(
        urlsplit(url).hostname,
        include_docker=include_docker,
        include_wildcard=include_wildcard,
    )
