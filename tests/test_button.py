"""Tests for the Speedtest.net NG Run speed test button."""

from __future__ import annotations

from typing import TYPE_CHECKING

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.speedtest_ng.const import CONF_MANUAL, DOMAIN
from homeassistant.components.button import DOMAIN as BUTTON_DOMAIN, SERVICE_PRESS
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import CoreState, HomeAssistant

if TYPE_CHECKING:
    from unittest.mock import MagicMock


async def test_run_speedtest_button_triggers_refresh(
    hass: HomeAssistant,
    mock_async_speedtest: MagicMock,
) -> None:
    """Verify pressing the Run speed test button runs a new measurement."""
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

    mock_async_speedtest.fake_client.download.assert_not_awaited()
    await hass.services.async_call(
        BUTTON_DOMAIN,
        SERVICE_PRESS,
        {ATTR_ENTITY_ID: "button.speedtest_net_ng_run_speed_test"},
        blocking=True,
    )
    await hass.async_block_till_done()

    mock_async_speedtest.fake_client.download.assert_awaited_once()
    mock_async_speedtest.fake_client.upload.assert_awaited_once()
