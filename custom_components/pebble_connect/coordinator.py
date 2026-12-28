"""Read Home Assistant's shared Bluetooth cache; never connect to the watch."""

from datetime import UTC, datetime, timedelta
import logging
from time import monotonic

from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import DOMAIN, UPDATE_INTERVAL_SECONDS
from .observation import Observation, ObservationTracker, Snapshot

_LOGGER = logging.getLogger(__name__)


class PebbleCoordinator(DataUpdateCoordinator[Snapshot]):
    """Poll the existing shared cache, including advertisement-only proxies."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(seconds=UPDATE_INTERVAL_SECONDS),
            always_update=False,
        )
        self.address = entry.data[CONF_ADDRESS]
        self._tracker = ObservationTracker()

    async def _async_update_data(self) -> Snapshot:
        """Use HA's cache so duplicate BLE packets do not freeze last_seen."""
        info = bluetooth.async_last_service_info(
            self.hass, self.address, connectable=False
        )
        observation = (
            Observation(info.time, info.rssi, info.source)
            if info is not None
            else None
        )
        return self._tracker.update(
            observation,
            monotonic_now=monotonic(),
            utc_now=datetime.now(UTC),
            scanners_available=bluetooth.async_scanner_count(
                self.hass, connectable=False
            ) > 0,
        )
