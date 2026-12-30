"""Tests for Speedtest.net NG config and options flows."""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import AsyncMock

from pytest_homeassistant_custom_component.common import MockConfigEntry
from speedtest_ng import ServersRetrievalError

from custom_components.speedtest_ng.const import (
    CONF_MANUAL,
    CONF_PROTOCOL,
    CONF_SCAN_INTERVAL,
    CONF_SERVER_ID,
    CONF_SERVER_NAME,
    DEFAULT_SERVER,
    DOMAIN,
)
from homeassistant import config_entries
from homeassistant.core import CoreState, HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

if TYPE_CHECKING:
    from unittest.mock import MagicMock


async def test_user_config_flow(
    hass: HomeAssistant,
    mock_async_speedtest: MagicMock,
) -> None:
    """Verify initial user setup creates a config entry."""
    _ = mock_async_speedtest
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"

    result2 = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input={}
    )
    assert result2["type"] is FlowResultType.CREATE_ENTRY
    assert result2["title"] == "Speedtest.net NG"
    assert result2["data"] == {}


async def test_options_flow_select_server_and_auto_detect(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_async_speedtest: MagicMock,
) -> None:
    """Verify selecting a specific server stores server_id and switching resets it."""
    mock_config_entry.add_to_hass(hass)
    hass.set_state(CoreState.running)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(mock_config_entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"

    result2 = await hass.config_entries.options.async_configure(
        result["flow_id"],
        user_input={
            CONF_SERVER_NAME: "Spain - FiberISP - Barcelona",
            CONF_PROTOCOL: "tcp",
            CONF_SCAN_INTERVAL: 120,
            CONF_MANUAL: True,
        },
    )
    assert result2["type"] is FlowResultType.CREATE_ENTRY
    assert result2["data"][CONF_SERVER_ID] == "1234"
    assert result2["data"][CONF_PROTOCOL] == "tcp"
    assert result2["data"][CONF_SCAN_INTERVAL] == 120
    assert result2["data"][CONF_MANUAL] is True
    await hass.async_block_till_done()

    # Re-open options with invalid saved server/protocol values and reset to auto.
    hass.config_entries.async_update_entry(
        mock_config_entry,
        options={
            CONF_SERVER_NAME: "Nonexistent Server",
            CONF_SERVER_ID: "99999",
            CONF_PROTOCOL: "bad",
            CONF_SCAN_INTERVAL: 60,
            CONF_MANUAL: False,
        },
    )
    await hass.async_block_till_done()

    mock_async_speedtest.fake_client.get_servers = AsyncMock(
        side_effect=ServersRetrievalError("down")
    )
    result3 = await hass.config_entries.options.async_init(mock_config_entry.entry_id)
    assert result3["type"] is FlowResultType.FORM

    # Restore healthy server discovery before submit triggers OptionsFlowWithReload.
    mock_async_speedtest.fake_client.get_servers = AsyncMock(
        return_value={
            1.0: [
                {
                    "id": "1234",
                    "sponsor": "FiberISP",
                    "name": "Barcelona",
                    "country": "Spain",
                    "cc": "ES",
                    "d": 3.456,
                }
            ]
        }
    )
    result4 = await hass.config_entries.options.async_configure(
        result3["flow_id"],
        user_input={
            CONF_SERVER_NAME: DEFAULT_SERVER,
            CONF_PROTOCOL: "auto",
            CONF_SCAN_INTERVAL: 60,
            CONF_MANUAL: False,
        },
    )
    assert result4["type"] is FlowResultType.CREATE_ENTRY
    assert result4["data"][CONF_SERVER_ID] is None
    await hass.async_block_till_done()


async def test_options_flow_refreshes_servers_when_cache_empty(
    hass: HomeAssistant,
    mock_async_speedtest: MagicMock,
) -> None:
    """Verify options flow fetches servers lazily when coordinator cache is empty."""
    _ = mock_async_speedtest
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Speedtest.net NG",
        data={},
        options={CONF_MANUAL: True},
    )
    entry.add_to_hass(hass)
    hass.set_state(CoreState.running)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    entry.runtime_data.servers = {DEFAULT_SERVER: {}}
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert len(entry.runtime_data.servers) > 1
