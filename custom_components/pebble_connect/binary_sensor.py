"""Recent-advertising signal; not proof of home/away presence."""

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import PebbleEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([
        PebbleAdvertising(entry.runtime_data, entry, "recently_advertising")
    ])


class PebbleAdvertising(PebbleEntity, BinarySensorEntity):
    """Off means no recent cached packet, not that the wearer left home."""

    @property
    def available(self) -> bool:
        return super().available and self.coordinator.data.scanners_available

    @property
    def is_on(self) -> bool | None:
        return self.coordinator.data.recently_advertising
