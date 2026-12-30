"""Sensor platform for Speedtest.net NG."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfDataRate,
    UnitOfTime,
)
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import build_device_info
from .const import (
    ATTR_BYTES_RECEIVED,
    ATTR_BYTES_SENT,
    ATTR_PROTOCOL,
    ATTR_SERVER_COUNTRY,
    ATTR_SERVER_DISTANCE,
    ATTR_SERVER_ID,
    ATTR_SERVER_NAME,
    ATTR_SERVER_SPONSOR,
    ATTRIBUTION,
)
from .coordinator import SpeedtestNGConfigEntry, SpeedtestNGCoordinator

if TYPE_CHECKING:
    from collections.abc import Callable

    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
    from homeassistant.helpers.typing import StateType
    from speedtest_ng import ResultDict

PARALLEL_UPDATES = 0


def _server_attrs(data: ResultDict) -> dict[str, Any]:
    """Extract common server metadata attributes from coordinator data."""
    server = data.get("server", {})
    return {
        ATTR_SERVER_NAME: server.get("name"),
        ATTR_SERVER_COUNTRY: server.get("country"),
        ATTR_SERVER_ID: server.get("id"),
        ATTR_SERVER_SPONSOR: server.get("sponsor"),
    }


def _round_mbps(bps: float) -> float:
    """Convert bits per second into rounded megabits per second."""
    return round(bps / 10**6, 2)


def _round_optional(value: float | None, digits: int = 2) -> float | None:
    """Round an optional float value while preserving None."""
    if value is None:
        return None
    return round(value, digits)


def _format_server(data: ResultDict) -> StateType:
    """Format selected Speedtest server label."""
    server = data.get("server", {})
    sponsor = server.get("sponsor")
    name = server.get("name")
    if sponsor and name:
        return f"{sponsor} ({name})"
    return str(sponsor or name) if (sponsor or name) else None


@dataclass(frozen=True, kw_only=True)
class SpeedtestNGSensorEntityDescription(SensorEntityDescription):
    """Describes a Speedtest.net NG sensor entity."""

    value_fn: Callable[[ResultDict], StateType]
    attrs_fn: Callable[[ResultDict], dict[str, Any]] | None = None


SENSOR_DESCRIPTIONS: tuple[SpeedtestNGSensorEntityDescription, ...] = (
    SpeedtestNGSensorEntityDescription(
        key="download",
        translation_key="download",
        native_unit_of_measurement=UnitOfDataRate.MEGABITS_PER_SECOND,
        device_class=SensorDeviceClass.DATA_RATE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda data: _round_mbps(data["download"]),
        attrs_fn=lambda data: {
            **_server_attrs(data),
            ATTR_BYTES_RECEIVED: data["bytes_received"],
            ATTR_PROTOCOL: data["protocol"],
        },
    ),
    SpeedtestNGSensorEntityDescription(
        key="upload",
        translation_key="upload",
        native_unit_of_measurement=UnitOfDataRate.MEGABITS_PER_SECOND,
        device_class=SensorDeviceClass.DATA_RATE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda data: _round_mbps(data["upload"]),
        attrs_fn=lambda data: {
            **_server_attrs(data),
            ATTR_BYTES_SENT: data["bytes_sent"],
            ATTR_PROTOCOL: data["protocol"],
        },
    ),
    SpeedtestNGSensorEntityDescription(
        key="ping",
        translation_key="ping",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda data: round(data["ping"], 2),
        attrs_fn=lambda data: {
            **_server_attrs(data),
            ATTR_SERVER_DISTANCE: _round_optional(data.get("server", {}).get("d")),
            ATTR_PROTOCOL: data["protocol"],
        },
    ),
    SpeedtestNGSensorEntityDescription(
        key="jitter",
        translation_key="jitter",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda data: _round_optional(data["jitter"], 2),
    ),
    SpeedtestNGSensorEntityDescription(
        key="loaded_ping_download",
        translation_key="loaded_ping_download",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        suggested_display_precision=2,
        value_fn=lambda data: _round_optional(data["loaded_ping_download"], 2),
    ),
    SpeedtestNGSensorEntityDescription(
        key="loaded_ping_upload",
        translation_key="loaded_ping_upload",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        suggested_display_precision=2,
        value_fn=lambda data: _round_optional(data["loaded_ping_upload"], 2),
    ),
    SpeedtestNGSensorEntityDescription(
        key="packet_loss",
        translation_key="packet_loss",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        suggested_display_precision=1,
        value_fn=lambda data: _round_optional(data["packet_loss"], 1),
    ),
    SpeedtestNGSensorEntityDescription(
        key="protocol",
        translation_key="protocol",
        device_class=SensorDeviceClass.ENUM,
        options=["tcp", "http"],
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: data["protocol"],
    ),
    SpeedtestNGSensorEntityDescription(
        key="server",
        translation_key="server",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=_format_server,
        attrs_fn=lambda data: {
            **_server_attrs(data),
            ATTR_SERVER_DISTANCE: _round_optional(data.get("server", {}).get("d")),
        },
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001
    config_entry: SpeedtestNGConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up Speedtest.net NG sensor entities."""
    coordinator = config_entry.runtime_data
    async_add_entities(
        SpeedtestNGSensor(coordinator, description)
        for description in SENSOR_DESCRIPTIONS
    )


class SpeedtestNGSensor(CoordinatorEntity[SpeedtestNGCoordinator], SensorEntity):
    """Representation of a Speedtest.net NG sensor."""

    entity_description: SpeedtestNGSensorEntityDescription
    _attr_attribution = ATTRIBUTION
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: SpeedtestNGCoordinator,
        description: SpeedtestNGSensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        entry_id = coordinator.config_entry.entry_id
        self._attr_unique_id = f"{entry_id}_{description.key}"
        self._attr_device_info = build_device_info(entry_id)

    @property
    def native_value(self) -> StateType:
        """Return the current sensor state."""
        data: ResultDict | None = self.coordinator.data
        if not data:
            return None
        return self.entity_description.value_fn(data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return additional state attributes for this sensor."""
        data: ResultDict | None = self.coordinator.data
        if not data or self.entity_description.attrs_fn is None:
            return None
        return self.entity_description.attrs_fn(data)
