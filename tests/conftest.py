"""Shared test fixtures for Speedtest.net NG."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.speedtest_ng.const import DOMAIN

if TYPE_CHECKING:
    from speedtest_ng import ResultDict


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(
    enable_custom_integrations: None,
) -> None:
    """Enable loading custom_components in all tests."""


def make_result_dict(
    *,
    download: float = 950_123_456.0,
    upload: float = 480_654_321.0,
    ping: float = 12.345,
    jitter: float | None = 1.234,
    loaded_ping_download: float | None = 22.567,
    loaded_ping_upload: float | None = 31.891,
    packet_loss: float | None = 0.0,
    protocol: str | None = "tcp",
    bytes_sent: int = 60_000_000,
    bytes_received: int = 120_000_000,
    server: dict[str, Any] | None = None,
) -> ResultDict:
    """Build a sample ResultDict matching speedtest-ng."""
    default_server: dict[str, Any] = {
        "id": "1234",
        "sponsor": "FiberISP",
        "name": "Barcelona",
        "country": "Spain",
        "cc": "ES",
        "d": 3.456,
        "latency": ping,
        "host": "speedtest.example.com:8080",
        "lat": "41.39",
        "lon": "2.17",
    }
    return {
        "download": download,
        "upload": upload,
        "ping": ping,
        "server": default_server if server is None else server,
        "timestamp": "2026-12-30T08:00:00Z",
        "bytes_sent": bytes_sent,
        "bytes_received": bytes_received,
        "share": None,
        "client": {
            "ip": "203.0.113.42",
            "isp": "Secret ISP",
            "lat": "41.38",
            "lon": "2.16",
        },
        "jitter": jitter,
        "loaded_ping_download": loaded_ping_download,
        "loaded_ping_upload": loaded_ping_upload,
        "packet_loss": packet_loss,
        "protocol": protocol,
    }


def make_servers_payload() -> dict[float, list[dict[str, Any]]]:
    """Build a sample server discovery dict."""
    return {
        3.5: [
            {
                "id": "1234",
                "sponsor": "FiberISP",
                "name": "Barcelona",
                "country": "Spain",
                "cc": "ES",
                "d": 3.456,
            },
            {
                "id": "5678",
                "sponsor": "FiberISP",
                "name": "Barcelona",
                "country": "Spain",
                "cc": "ES",
                "d": 4.2,
            },
        ],
        20.0: [
            {
                "id": "9012",
                "sponsor": "CloudNet",
                "name": "Madrid",
                "country": "Spain",
                "cc": "ES",
                "d": 20.0,
            }
        ],
    }


def make_fake_client(
    *,
    result: ResultDict | None = None,
    servers: dict[float, list[dict[str, Any]]] | None = None,
) -> MagicMock:
    """Create an AsyncSpeedtest mock matching speedtest_ng's async API."""
    client = MagicMock()
    client.closest = []
    client.get_config = AsyncMock(return_value={"client": {"isp": "Secret ISP"}})
    client.get_servers = AsyncMock(
        return_value=make_servers_payload() if servers is None else servers
    )
    resolved_result = make_result_dict() if result is None else result
    client.get_best_server = AsyncMock(return_value=resolved_result["server"])
    client.download = AsyncMock(return_value=resolved_result["download"])
    client.upload = AsyncMock(return_value=resolved_result["upload"])
    client.results = MagicMock()
    client.results.dict.return_value = resolved_result
    return client


@pytest.fixture
def mock_config_entry() -> MockConfigEntry:
    """Return a default Speedtest.net NG MockConfigEntry."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="Speedtest.net NG",
        data={},
        options={},
    )


@pytest.fixture
def mock_async_speedtest() -> Any:
    """Patch AsyncSpeedtest in the integration init module."""
    fake_client = make_fake_client()
    with patch(
        "custom_components.speedtest_ng.AsyncSpeedtest",
        return_value=fake_client,
    ) as patched:
        patched.fake_client = fake_client
        yield patched
