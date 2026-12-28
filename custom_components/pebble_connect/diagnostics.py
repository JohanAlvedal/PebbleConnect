"""Diagnostics without Bluetooth addresses, names or payloads."""

from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict:
    coordinator = entry.runtime_data
    state = coordinator.data
    info = bluetooth.async_last_service_info(
        hass, coordinator.address, connectable=False
    )
    return {
        "scanners_available": state.scanners_available,
        "recently_advertising": state.recently_advertising,
        "last_seen": state.last_seen.isoformat() if state.last_seen else None,
        "rssi": state.rssi,
        # No raw advertisements, scanner identity, MAC or service payload.
        "advertisement": {
            "manufacturer_data_present": bool(info.manufacturer_data),
            "service_data_present": bool(info.service_data),
            "service_uuid_count": len(info.service_uuids),
            "connectable": info.connectable,
        } if info is not None else None,
    }
