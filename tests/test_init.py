"""Tests for Speedtest.net NG setup, startup refresh, manual mode, and unload."""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import AsyncMock

from pytest_homeassistant_custom_component.common import MockConfigEntry
from speedtest_ng import ConfigRetrievalError, ServersRetrievalError

from custom_components.speedtest_ng.const import (
    CONF_MANUAL,
    CONF_PROTOCOL,
    CONF_SCAN_INTERVAL,
    DOMAIN,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import CoreState, HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

if TYPE_CHECKING:
    from unittest.mock import MagicMock


async def test_setup_unload_and_session_injection(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_async_speedtest: MagicMock,
) -> None:
    """Verify HA injects its shared ClientSession and triggers startup refresh."""
    mock_config_entry.add_to_hass(hass)
    hass.set_state(CoreState.running)

    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_config_entry.state is ConfigEntryState.LOADED
    expected_session = async_get_clientsession(hass)
    mock_async_speedtest.assert_called_once()
    call_kwargs = mock_async_speedtest.call_args.kwargs
    assert call_kwargs["session"] is expected_session
    assert call_kwargs["protocol"] == "auto"
    assert call_kwargs["secure"] is True

    fake_client = mock_async_speedtest.fake_client
    fake_client.get_config.assert_awaited_once()
    fake_client.download.assert_awaited_once()
    fake_client.upload.assert_awaited_once()
    assert not expected_session.closed

    assert await hass.config_entries.async_unload(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    reloaded_entry = hass.config_entries.async_get_entry(mock_config_entry.entry_id)
    assert reloaded_entry is not None
    assert reloaded_entry.state is ConfigEntryState.NOT_LOADED
    assert not expected_session.closed


async def test_setup_retries_on_config_error(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_async_speedtest: MagicMock,
) -> None:
    """Verify ConfigRetrievalError puts the config entry into SETUP_RETRY."""
    mock_async_speedtest.fake_client.get_config = AsyncMock(
        side_effect=ConfigRetrievalError("offline")
    )
    mock_config_entry.add_to_hass(hass)

    assert not await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert mock_config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_setup_manual_mode_skips_auto_test(
    hass: HomeAssistant,
    mock_async_speedtest: MagicMock,
) -> None:
    """Verify manual mode populates servers without executing a speed test."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Speedtest.net NG",
        data={},
        options={
            CONF_MANUAL: True,
            CONF_PROTOCOL: "invalid-proto",
            CONF_SCAN_INTERVAL: 30,
        },
    )
    entry.add_to_hass(hass)
    hass.set_state(CoreState.running)

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert mock_async_speedtest.call_args.kwargs["protocol"] == "auto"
    assert entry.runtime_data.update_interval is None
    mock_async_speedtest.fake_client.get_servers.assert_awaited_once()
    mock_async_speedtest.fake_client.download.assert_not_awaited()
    assert len(entry.runtime_data.servers) == 4  # *Auto Detect + 3 servers (deduped)


async def test_setup_manual_mode_handles_server_discovery_error(
    hass: HomeAssistant,
    mock_async_speedtest: MagicMock,
) -> None:
    """Verify manual mode tolerates transient server discovery errors on boot."""
    mock_async_speedtest.fake_client.get_servers = AsyncMock(
        side_effect=ServersRetrievalError("temporary outage")
    )
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Speedtest.net NG",
        data={},
        options={CONF_MANUAL: True, CONF_PROTOCOL: "http"},
    )
    entry.add_to_hass(hass)
    hass.set_state(CoreState.running)

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert mock_async_speedtest.call_args.kwargs["protocol"] == "http"
    assert list(entry.runtime_data.servers.keys()) == ["*Auto Detect"]


async def test_startup_callback_runs_first_refresh_while_starting(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_async_speedtest: MagicMock,
) -> None:
    """Verify startup callback refreshes cleanly when HA finishes booting."""
    mock_config_entry.add_to_hass(hass)
    hass.set_state(CoreState.starting)

    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    mock_async_speedtest.fake_client.download.assert_not_awaited()

    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await hass.async_block_till_done()
    mock_async_speedtest.fake_client.download.assert_awaited_once()
