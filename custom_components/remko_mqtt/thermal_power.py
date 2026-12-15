"""Time-weighted mean of the REMKO instantaneous thermal-power register."""

from collections import deque
from collections.abc import Mapping
from itertools import islice
import re
from time import monotonic

THERMAL_POWER_REGISTER = "5321"
THERMAL_POWER_ENTITY_KEY = "thermal_power_average_180"

_WINDOW_SECONDS = 3 * 60 * 60
_MAX_GAP_SECONDS = 5 * 60
_MAX_CHANGES = 32_768
_POWER_VALUE = re.compile(r"[0-9a-fA-F]{1,4}")


class ThermalPowerHistory:
    """Track three hours of thermal power, with each reading held until the next."""

    def __init__(self) -> None:
        self._changes: deque[tuple[float, int]] = deque(maxlen=_MAX_CHANGES)
        self._last_seen: float | None = None

    def record(self, values: Mapping[str, str]) -> None:
        """Record a valid reading in tenths of a kilowatt."""
        raw = values.get(THERMAL_POWER_REGISTER)
        if not isinstance(raw, str) or not _POWER_VALUE.fullmatch(raw):
            return

        power = int(raw, 16)
        if power > 9999:
            return

        now = monotonic()
        changes = self._changes
        if self._last_seen is not None and now - self._last_seen > _MAX_GAP_SECONDS:
            changes.clear()
        self._last_seen = now

        if changes and changes[-1][0] == now:
            changes.pop()
        if not changes or changes[-1][1] != power:
            changes.append((now, power))

        # Retain the reading that covers the beginning of the window.
        cutoff = now - _WINDOW_SECONDS
        while len(changes) > 1 and changes[1][0] <= cutoff:
            changes.popleft()

    def value(self) -> float | None:
        """Return the rolling mean in kW once a complete, fresh window exists."""
        now = monotonic()
        if self._last_seen is None or now - self._last_seen > _MAX_GAP_SECONDS:
            return None

        cutoff = now - _WINDOW_SECONDS
        first_timestamp, power = self._changes[0]
        if first_timestamp > cutoff:
            return None

        segment_start = cutoff
        total = 0.0
        for timestamp, next_power in islice(self._changes, 1, None):
            if timestamp > cutoff:
                total += (timestamp - segment_start) * power
                segment_start = timestamp
            power = next_power

        total += (now - segment_start) * power
        return round(total / _WINDOW_SECONDS / 10, 2)
