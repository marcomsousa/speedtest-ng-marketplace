"""Tests for Speedtest.net NG sensor entities and coordinator errors."""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import AsyncMock

from pytest_homeassistant_custom_component.common import MockConfigEntry
from speedtest_ng import NoMatchedServers, SpeedtestException

from custom_components.speedtest_ng.const import (
    ATTR_BYTES_RECEIVED,
    ATTR_BYTES_SENT,
    ATTR_PROTOCOL,
    ATTR_SERVER_DISTANCE,
    ATTR_SERVER_ID,
    ATTR_SERVER_NAME,
    ATTR_SERVER_SPONSOR,
    CONF_MANUAL,
    CONF_SERVER_ID,
    DOMAIN,
)
from homeassistant.core import CoreState, HomeAssistant
from homeassistant.helpers import entity_registry as er
from tests.conftest import make_result_dict

if TYPE_CHECKING:
    from unittest.mock import MagicMock


async def test_all_sensors_values_and_attributes(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_async_speedtest: MagicMock,
) -> None:
    """Verify all 9 sensors expose expected values, units, and attributes."""
    _ = mock_async_speedtest
    mock_config_entry.add_to_hass(hass)
    hass.set_state(CoreState.running)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    # Enable disabled-by-default diagnostic sensors and reload entry.
    ent_reg = er.async_get(hass)
    for key in ("packet_loss", "server"):
        entity_id = ent_reg.async_get_entity_id(
            "sensor", DOMAIN, f"{mock_config_entry.entry_id}_{key}"
        )
        assert entity_id is not None
        entry = ent_reg.async_get(entity_id)
        assert entry is not None
        assert entry.disabled_by is er.RegistryEntryDisabler.INTEGRATION
        ent_reg.async_update_entity(entity_id, disabled_by=None)

    assert await hass.config_entries.async_reload(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    dl = hass.states.get("sensor.speedtest_net_ng_download")
    assert dl is not None
    assert dl.state == "950.12"
    assert dl.attributes[ATTR_BYTES_RECEIVED] == 120_000_000
    assert dl.attributes[ATTR_SERVER_ID] == "1234"
    assert dl.attributes[ATTR_SERVER_NAME] == "Barcelona"
    assert dl.attributes[ATTR_SERVER_SPONSOR] == "FiberISP"
    assert dl.attributes[ATTR_PROTOCOL] == "tcp"

    ul = hass.states.get("sensor.speedtest_net_ng_upload")
    assert ul is not None
    assert ul.state == "480.65"
    assert ul.attributes[ATTR_BYTES_SENT] == 60_000_000

    ping = hass.states.get("sensor.speedtest_net_ng_ping")
    assert ping is not None
    assert ping.state == "12.35"
    assert ping.attributes[ATTR_SERVER_DISTANCE] == 3.46

    jitter = hass.states.get("sensor.speedtest_net_ng_jitter")
    assert jitter is not None
    assert jitter.state == "1.23"

    lp_dl = hass.states.get("sensor.speedtest_net_ng_loaded_ping_download")
    assert lp_dl is not None
    assert lp_dl.state == "22.57"

    lp_ul = hass.states.get("sensor.speedtest_net_ng_loaded_ping_upload")
    assert lp_ul is not None
    assert lp_ul.state == "31.89"

    loss = hass.states.get("sensor.speedtest_net_ng_packet_loss")
    assert loss is not None
    assert loss.state == "0.0"

    proto = hass.states.get("sensor.speedtest_net_ng_protocol")
    assert proto is not None
    assert proto.state == "tcp"

    srv = hass.states.get("sensor.speedtest_net_ng_server")
    assert srv is not None
    assert srv.state == "FiberISP (Barcelona)"
    assert srv.attributes[ATTR_SERVER_DISTANCE] == 3.46


async def test_sensors_before_data_and_optional_none_fields(
    hass: HomeAssistant,
    mock_async_speedtest: MagicMock,
) -> None:
    """Verify unknown states before data arrives and None optional metrics."""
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

    dl = hass.states.get("sensor.speedtest_net_ng_download")
    assert dl is not None
    assert dl.state == "unknown"

    mock_async_speedtest.fake_client.results.dict.return_value = make_result_dict(
        jitter=None,
        loaded_ping_download=None,
        loaded_ping_upload=None,
        packet_loss=None,
        server={},
    )
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()

    jitter = hass.states.get("sensor.speedtest_net_ng_jitter")
    assert jitter is not None
    assert jitter.state == "unknown"

    from custom_components.speedtest_ng.sensor import _format_server

    assert _format_server(mock_async_speedtest.fake_client.results.dict()) is None
    assert _format_server(make_result_dict(server={"name": "OnlyCity"})) == "OnlyCity"


async def test_coordinator_server_filter_and_error_mapping(
    hass: HomeAssistant,
    mock_async_speedtest: MagicMock,
) -> None:
    """Verify server filtering and UpdateFailed mapping for library exceptions."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Speedtest.net NG",
        data={},
        options={CONF_SERVER_ID: "1234", CONF_MANUAL: True},
    )
    entry.add_to_hass(hass)
    hass.set_state(CoreState.running)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    coordinator = entry.runtime_data
    mock_async_speedtest.fake_client.get_servers.reset_mock()
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    first_ok = coordinator.last_update_success
    assert first_ok is True
    assert mock_async_speedtest.fake_client.get_servers.await_count == 2
    assert mock_async_speedtest.fake_client.get_servers.await_args_list[1].kwargs == {
        "servers": ["1234"]
    }

    mock_async_speedtest.fake_client.get_servers = AsyncMock(
        side_effect=NoMatchedServers("missing")
    )
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    missing_ok = coordinator.last_update_success
    assert missing_ok is False

    mock_async_speedtest.fake_client.get_servers = AsyncMock(
        side_effect=SpeedtestException("boom")
    )
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    error_ok = coordinator.last_update_success
    assert error_ok is False
