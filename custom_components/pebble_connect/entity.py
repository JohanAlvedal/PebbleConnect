"""Shared entity metadata for one experimental candidate."""

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import PebbleCoordinator


class PebbleEntity(CoordinatorEntity[PebbleCoordinator]):
    """Do not label unverified hardware as a specific Pebble model."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: PebbleCoordinator, entry: ConfigEntry, key: str
    ) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name=entry.title
        )
