"""Button platform for Speedtest.net NG."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.button import ButtonEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import build_device_info
from .coordinator import SpeedtestNGConfigEntry, SpeedtestNGCoordinator

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001
    config_entry: SpeedtestNGConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Speedtest.net NG button platform."""
    coordinator = config_entry.runtime_data
    async_add_entities([SpeedtestNGRunButton(coordinator)])


class SpeedtestNGRunButton(CoordinatorEntity[SpeedtestNGCoordinator], ButtonEntity):
    """Button triggering an immediate Speedtest.net NG measurement."""

    _attr_has_entity_name = True
    _attr_translation_key = "run_speedtest"

    def __init__(self, coordinator: SpeedtestNGCoordinator) -> None:
        """Initialize the run speed test button."""
        super().__init__(coordinator)
        entry_id = coordinator.config_entry.entry_id
        self._attr_unique_id = f"{entry_id}_run_speedtest"
        self._attr_device_info = build_device_info(entry_id)

    async def async_press(self) -> None:
        """Trigger an immediate speed test refresh."""
        await self.coordinator.async_request_refresh()
