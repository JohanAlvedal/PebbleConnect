"""Diagnostic sensors for a user-confirmed BLE address."""

from datetime import datetime

from homeassistant.components.sensor import (
    SensorDeviceClass, SensorEntity, SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import PebbleEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Register sensors for each candidate."""
    coordinator = entry.runtime_data
    async_add_entities([
        PebbleRssi(coordinator, entry, "rssi"),
        PebbleLastSeen(coordinator, entry, "last_seen"),
        PebbleSource(coordinator, entry, "source"),
    ])


class PebbleRssi(PebbleEntity, SensorEntity):
    """Reported RSSI, never an inferred room location."""

    _attr_device_class = SensorDeviceClass.SIGNAL_STRENGTH
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = "dBm"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self) -> int | None:
        return self.coordinator.data.rssi


class PebbleLastSeen(PebbleEntity, SensorEntity):
    """Historical last-seen timestamp (not persisted across HA restarts)."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self) -> datetime | None:
        return self.coordinator.data.last_seen


class PebbleSource(PebbleEntity, SensorEntity):
    """Identifier of HA-selected receiving scanner, not a room estimate."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self) -> str | None:
        return self.coordinator.data.source
