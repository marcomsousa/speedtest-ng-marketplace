"""Coordinator for the Speedtest.net NG integration."""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from speedtest_ng import (
    AsyncSpeedtest,
    NoMatchedServers,
    ResultDict,
    SpeedtestException,
)

from .const import (
    CONF_MANUAL,
    CONF_SCAN_INTERVAL,
    CONF_SERVER_ID,
    DEFAULT_MANUAL,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_SERVER,
    DOMAIN,
)

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)

type SpeedtestNGConfigEntry = ConfigEntry[SpeedtestNGCoordinator]


class SpeedtestNGCoordinator(DataUpdateCoordinator[ResultDict]):
    """Coordinator managing async Speedtest.net NG measurements."""

    config_entry: SpeedtestNGConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: SpeedtestNGConfigEntry,
        client: AsyncSpeedtest,
    ) -> None:
        """Initialize the Speedtest.net NG coordinator."""
        self.client = client
        self.servers: dict[str, dict[str, Any]] = {DEFAULT_SERVER: {}}

        manual = bool(config_entry.options.get(CONF_MANUAL, DEFAULT_MANUAL))
        scan_interval = int(
            config_entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        )
        update_interval = None if manual else timedelta(minutes=scan_interval)

        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name=DOMAIN,
            update_interval=update_interval,
        )

    async def async_update_servers(self) -> None:
        """Refresh the cached list of Speedtest.net servers."""
        test_servers = await self.client.get_servers()
        flat_servers = [server for group in test_servers.values() for server in group]
        rebuilt: dict[str, dict[str, Any]] = {DEFAULT_SERVER: {}}
        for server in sorted(
            flat_servers,
            key=lambda item: (
                str(item.get("country", "")),
                str(item.get("name", "")),
                str(item.get("sponsor", "")),
            ),
        ):
            label = (
                f"{server.get('country', '')} - "
                f"{server.get('sponsor', '')} - "
                f"{server.get('name', '')}"
            )
            if label in rebuilt:
                label = f"{label} ({server.get('id', '')})"
            rebuilt[label] = server
        self.servers = rebuilt

    async def _async_update_data(self) -> ResultDict:
        """Execute an async speed test and return the latest measurement dict."""
        try:
            await self.async_update_servers()
            self.client.closest.clear()
            server_id = self.config_entry.options.get(CONF_SERVER_ID)
            if server_id:
                await self.client.get_servers(servers=[server_id])

            best_server = await self.client.get_best_server()
            _LOGGER.debug(
                "Executing speedtest_ng test with server_id: %s",
                best_server.get("id"),
            )
            await self.client.download()
            await self.client.upload()
            return self.client.results.dict()
        except NoMatchedServers as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="server_not_found",
            ) from err
        except SpeedtestException as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
            ) from err
