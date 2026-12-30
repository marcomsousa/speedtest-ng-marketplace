"""Config flow for Speedtest.net NG."""

from __future__ import annotations

import contextlib
from typing import TYPE_CHECKING, Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigFlow,
    OptionsFlowWithReload,
)
from homeassistant.core import callback
from speedtest_ng import SpeedtestException

from .const import (
    CONF_MANUAL,
    CONF_PROTOCOL,
    CONF_SCAN_INTERVAL,
    CONF_SERVER_ID,
    CONF_SERVER_NAME,
    DEFAULT_MANUAL,
    DEFAULT_NAME,
    DEFAULT_PROTOCOL,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_SERVER,
    DOMAIN,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
    PROTOCOLS,
)

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigFlowResult

    from .coordinator import SpeedtestNGConfigEntry


class SpeedtestNGConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Speedtest.net NG."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: SpeedtestNGConfigEntry,  # noqa: ARG004
    ) -> SpeedtestNGOptionsFlow:
        """Return the options flow handler."""
        return SpeedtestNGOptionsFlow()

    async def async_step_user(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Handle a flow initialized by the user."""
        if user_input is not None:
            return self.async_create_entry(title=DEFAULT_NAME, data={})

        return self.async_show_form(step_id="user")


class SpeedtestNGOptionsFlow(OptionsFlowWithReload):
    """Handle options for Speedtest.net NG."""

    def __init__(self) -> None:
        """Initialize the options flow."""
        self._servers: dict[str, dict[str, Any]] = {}

    async def async_step_init(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Manage server, protocol, interval, and manual mode options."""
        if user_input is not None:
            data = dict(user_input)
            server_name = data[CONF_SERVER_NAME]
            if server_name != DEFAULT_SERVER and server_name in self._servers:
                data[CONF_SERVER_ID] = self._servers[server_name].get("id")
            else:
                data[CONF_SERVER_ID] = None
            return self.async_create_entry(data=data)

        coordinator = self.config_entry.runtime_data
        if len(coordinator.servers) <= 1:
            # Keep *Auto Detect selectable when server discovery fails transiently.
            with contextlib.suppress(SpeedtestException):
                await coordinator.async_update_servers()

        self._servers = dict(coordinator.servers)
        current_server = str(
            self.config_entry.options.get(CONF_SERVER_NAME, DEFAULT_SERVER)
        )
        if current_server not in self._servers:
            current_server = DEFAULT_SERVER

        current_protocol = str(
            self.config_entry.options.get(CONF_PROTOCOL, DEFAULT_PROTOCOL)
        )
        if current_protocol not in PROTOCOLS:
            current_protocol = DEFAULT_PROTOCOL

        current_interval = int(
            self.config_entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        )
        current_manual = bool(
            self.config_entry.options.get(CONF_MANUAL, DEFAULT_MANUAL)
        )

        schema = vol.Schema(
            {
                vol.Required(CONF_SERVER_NAME, default=current_server): vol.In(
                    list(self._servers.keys())
                ),
                vol.Required(CONF_PROTOCOL, default=current_protocol): vol.In(
                    list(PROTOCOLS)
                ),
                vol.Required(CONF_SCAN_INTERVAL, default=current_interval): vol.All(
                    vol.Coerce(int),
                    vol.Range(min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL),
                ),
                vol.Required(CONF_MANUAL, default=current_manual): bool,
            }
        )
        # HA 2026.10+ aliases voluptuous to probatio at runtime, while 2026.3-2026.9
        # use real voluptuous; keep voluptuous import for cross-version compatibility.
        return self.async_show_form(step_id="init", data_schema=schema)  # type: ignore[arg-type]
