"""Pure, deliberately conservative processing of BLE observations."""

from dataclasses import dataclass
from datetime import datetime, timedelta
import math
import re

from .const import RECENT_SECONDS

_ADDRESS = re.compile(r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}")


def normalize_address(value: str) -> str:
    """Validate a Bluetooth address, without guessing device identity."""
    if not isinstance(value, str):
        raise ValueError("Invalid Bluetooth address")
    address = value.strip().upper()
    if not _ADDRESS.fullmatch(address):
        raise ValueError("Invalid Bluetooth address")
    return address


def is_pebble_candidate(name: str | None) -> bool:
    """An experimental name hint, NOT proof of Pebble hardware identity."""
    return isinstance(name, str) and name.startswith("Pebble")


@dataclass(frozen=True)
class Observation:
    """One HA-selected BLE advertisement, with a monotonic timestamp."""

    timestamp: float
    rssi: int | None
    source: str | None


@dataclass(frozen=True)
class Snapshot:
    """Latest observation and recent-advertising state."""

    scanners_available: bool
    recently_advertising: bool | None
    last_seen: datetime | None
    rssi: int | None
    source: str | None


class ObservationTracker:
    """Never refresh a sighting just because a cached packet was read again."""

    def __init__(self) -> None:
        self._observation: Observation | None = None
        self._last_seen: datetime | None = None

    def update(
        self,
        observation: Observation | None,
        *,
        monotonic_now: float,
        utc_now: datetime,
        scanners_available: bool,
    ) -> Snapshot:
        """Create a snapshot using monotonic age; retain historical last_seen."""
        previous = self._observation
        valid = (
            observation is not None
            and math.isfinite(observation.timestamp)
            and 0 <= observation.timestamp <= monotonic_now
        )
        if (
            valid
            and observation is not None
            and (previous is None or observation.timestamp >= previous.timestamp)
        ):
            if previous is None or observation.timestamp > previous.timestamp:
                self._last_seen = utc_now - timedelta(
                    seconds=monotonic_now - observation.timestamp
                )
            self._observation = observation

        latest = self._observation
        # A cached historical observation can never establish recent reachability
        # after HA has removed its corresponding advertisement.
        recent = bool(
            valid
            and latest is not None
            and 0 <= monotonic_now - latest.timestamp <= RECENT_SECONDS
        )
        if not scanners_available:
            return Snapshot(False, None, self._last_seen, None, None)
        if not recent or latest is None:
            return Snapshot(True, False, self._last_seen, None, None)
        rssi = latest.rssi
        if type(rssi) is not int or not -127 <= rssi <= 20:
            rssi = None
        return Snapshot(True, True, self._last_seen, rssi, latest.source)
