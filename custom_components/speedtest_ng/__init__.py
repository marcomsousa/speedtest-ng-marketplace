"""The Speedtest.net NG integration."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import Platform
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.start import async_at_started
from speedtest_ng import AsyncSpeedtest, ProtocolName, SpeedtestException

from .const import (
    CONF_MANUAL,
    CONF_PROTOCOL,
    DEFAULT_MANUAL,
    DEFAULT_NAME,
    DEFAULT_TIMEOUT,
    DOMAIN,
)
from .coordinator import SpeedtestNGConfigEntry, SpeedtestNGCoordinator

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.BUTTON, Platform.SENSOR]


def build_device_info(entry_id: str) -> DeviceInfo:
    """Build service DeviceInfo shared across Speedtest.net NG entities."""
    return DeviceInfo(
        identifiers={(DOMAIN, entry_id)},
        name=DEFAULT_NAME,
        entry_type=DeviceEntryType.SERVICE,
        configuration_url="https://www.speedtest.net/",
    )


def _resolve_protocol(raw: object) -> ProtocolName:
    """Normalize configured protocol option into a valid ProtocolName literal."""
    if raw == "tcp":
        return "tcp"
    if raw == "http":
        return "http"
    return "auto"


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: SpeedtestNGConfigEntry,
) -> bool:
    """Set up Speedtest.net NG from a config entry."""
    protocol = _resolve_protocol(config_entry.options.get(CONF_PROTOCOL))
    session = async_get_clientsession(hass)
    client = AsyncSpeedtest(
        session=session,
        protocol=protocol,
        timeout=DEFAULT_TIMEOUT,
        secure=True,
    )

    try:
        await client.get_config()
    except SpeedtestException as err:
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="setup_failed",
        ) from err

    coordinator = SpeedtestNGCoordinator(hass, config_entry, client)
    config_entry.runtime_data = coordinator
    manual = bool(config_entry.options.get(CONF_MANUAL, DEFAULT_MANUAL))

    async def _async_finish_startup(_hass: HomeAssistant) -> None:
        """Populate servers or run initial speed test after HA startup completes."""
        if manual:
            try:
                await coordinator.async_update_servers()
            except SpeedtestException as err:
                _LOGGER.debug("Initial server list refresh skipped: %s", err)
            return
        if config_entry.state is ConfigEntryState.LOADED:
            await coordinator.async_refresh()
        else:
            await coordinator.async_config_entry_first_refresh()

    async_at_started(hass, _async_finish_startup)

    await hass.config_entries.async_forward_entry_setups(config_entry, PLATFORMS)
    return True


async def async_unload_entry(
    hass: HomeAssistant,
    config_entry: SpeedtestNGConfigEntry,
) -> bool:
    """Unload a Speedtest.net NG config entry."""
    return await hass.config_entries.async_unload_platforms(config_entry, PLATFORMS)
