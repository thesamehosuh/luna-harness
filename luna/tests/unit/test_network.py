"""Unit tests for luna_core.network loopback host classification."""

from __future__ import annotations

import pytest

from luna_core.network import is_loopback_host, is_loopback_url


@pytest.mark.parametrize("host", ["localhost", "LOCALHOST", "127.0.0.1", "::1", "[::1]", " localhost "])
def test_strict_loopback_hosts(host: str) -> None:
    assert is_loopback_host(host) is True


@pytest.mark.parametrize("host", [None, "", "example.com", "10.0.0.1", "host.docker.internal", "0.0.0.0"])
def test_strict_loopback_rejects_non_loopback(host: str | None) -> None:
    assert is_loopback_host(host) is False


def test_opt_in_docker_and_wildcard_hosts() -> None:
    assert is_loopback_host("host.docker.internal", include_docker=True) is True
    assert is_loopback_host("host.docker.internal", include_wildcard=True) is False
    assert is_loopback_host("0.0.0.0", include_wildcard=True) is True
    assert is_loopback_host("0.0.0.0", include_docker=True) is False


def test_is_loopback_url() -> None:
    assert is_loopback_url("http://127.0.0.1:8000/v1") is True
    assert is_loopback_url("http://localhost:11434") is True
    assert is_loopback_url("http://[::1]:8080/health") is True
    assert is_loopback_url("https://api.openai.com/v1") is False
    assert is_loopback_url("http://host.docker.internal:8000") is False
    assert is_loopback_url("http://host.docker.internal:8000", include_docker=True) is True
    assert is_loopback_url("http://0.0.0.0:8080", include_wildcard=True) is True
    assert is_loopback_url("") is False
