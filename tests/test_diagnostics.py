"""Tests for Speedtest.net NG diagnostics output and privacy redaction."""

from __future__ import annotations

from typing import TYPE_CHECKING

from pytest_homeassistant_custom_component.common import MockConfigEntry
import speedtest_ng

from custom_components.speedtest_ng.const import CONF_MANUAL, DOMAIN
from custom_components.speedtest_ng.diagnostics import (
    _json_safe,
    async_get_config_entry_diagnostics,
)
from homeassistant.core import CoreState, HomeAssistant

if TYPE_CHECKING:
    from unittest.mock import MagicMock


async def test_diagnostics_with_and_without_data(
    hass: HomeAssistant,
    mock_async_speedtest: MagicMock,
) -> None:
    """Verify diagnostics omit client PII and handle empty coordinator data."""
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

    diag_empty = await async_get_config_entry_diagnostics(hass, entry)
    assert diag_empty["library_version"] == speedtest_ng.__version__
    assert diag_empty["results"] is None
    assert diag_empty["known_servers"] == 3

    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()

    diag = await async_get_config_entry_diagnostics(hass, entry)
    results = diag["results"]
    assert results is not None
    assert "client" not in results
    assert results["download"] == 950_123_456.0
    assert results["protocol"] == "tcp"
    assert results["server"]["id"] == "1234"
    assert "lat" not in results["server"]
    assert "lon" not in results["server"]
    assert "host" not in results["server"]


def test_json_safe_converts_tuples() -> None:
    """Verify nested tuples are converted to lists for redaction traversal."""
    assert _json_safe({"a": (1, {"b": (2, 3)})}) == {"a": [1, {"b": [2, 3]}]}
