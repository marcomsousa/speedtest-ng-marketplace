"""Diagnostics support for Speedtest.net NG."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.components.diagnostics import async_redact_data
import speedtest_ng

from .const import DEFAULT_SERVER

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .coordinator import SpeedtestNGConfigEntry

TO_REDACT: set[str] = {"ip", "isp", "lat", "lon"}
RESULT_KEYS: tuple[str, ...] = (
    "download",
    "upload",
    "ping",
    "jitter",
    "loaded_ping_download",
    "loaded_ping_upload",
    "packet_loss",
    "protocol",
    "bytes_sent",
    "bytes_received",
    "timestamp",
)
SERVER_KEYS: tuple[str, ...] = (
    "id",
    "sponsor",
    "name",
    "country",
    "cc",
    "d",
    "latency",
)


def _json_safe(value: Any) -> Any:
    """Recursively convert tuples to lists so async_redact_data traverses them."""
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return value


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,  # noqa: ARG001
    entry: SpeedtestNGConfigEntry,
) -> dict[str, Any]:
    """Return privacy-safe diagnostics for a Speedtest.net NG config entry."""
    coordinator = entry.runtime_data
    results: dict[str, Any] | None = None
    if data := coordinator.data:
        results = {key: data.get(key) for key in RESULT_KEYS if key in data}
        results["server"] = {
            key: value
            for key, value in data.get("server", {}).items()
            if key in SERVER_KEYS
        }

    raw_data: dict[str, Any] = {
        "library_version": speedtest_ng.__version__,
        "options": dict(entry.options),
        "last_update_success": coordinator.last_update_success,
        "known_servers": len(coordinator.servers.keys() - {DEFAULT_SERVER}),
        "results": results,
    }
    return dict(async_redact_data(_json_safe(raw_data), TO_REDACT))
