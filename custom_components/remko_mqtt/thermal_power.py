"""Time-weighted power samples and the REMKO thermal-power average."""

from collections import deque
from collections.abc import Iterable, Mapping
from itertools import islice
import re
from time import monotonic

THERMAL_POWER_REGISTER = "5321"
THERMAL_POWER_ENTITY_KEY = "thermal_power_average_180"
POWER_MAX_GAP_SECONDS = 5 * 60

_WINDOW_SECONDS = 3 * 60 * 60
_MAX_CHANGES = 32_768
_POWER_VALUE = re.compile(r"[0-9a-fA-F]{1,4}")


def thermal_power_watts(values: Mapping[str, str]) -> int | None:
    """Read the REMKO thermal power in watts."""
    raw = values.get(THERMAL_POWER_REGISTER)
    if not isinstance(raw, str) or not _POWER_VALUE.fullmatch(raw):
        return None

    power = int(raw, 16)
    return power * 100 if power <= 9999 else None


class PowerHistory:
    """Integrate power over a complete window, holding each sample until the next."""

    def __init__(self) -> None:
        self._changes: deque[tuple[float, float]] = deque(maxlen=_MAX_CHANGES)
        self.last_seen: float | None = None

    def clear(self) -> None:
        """Start a new window after a missing sample or source change."""
        self._changes.clear()
        self.last_seen = None

    def restore(self, changes: Iterable[tuple[float, float]], end: float) -> None:
        """Restore the continuous tail of recorded power states."""
        self._changes.clear()
        self._changes.extend(changes)
        self.last_seen = end if self._changes else None

    def record(self, power: float, now: float) -> None:
        """Record a power reading in watts at a monotonic timestamp."""
        changes = self._changes
        if self.last_seen is not None and now - self.last_seen > POWER_MAX_GAP_SECONDS:
            changes.clear()
        self.last_seen = now

        if changes and changes[-1][0] == now:
            changes.pop()
        if not changes or changes[-1][1] != power:
            changes.append((now, power))

        # Keep the reading in force at the beginning of the longest window.
        cutoff = now - _WINDOW_SECONDS
        while len(changes) > 1 and changes[1][0] <= cutoff:
            changes.popleft()

    def energy(self, seconds: int, now: float) -> float | None:
        """Return watt-seconds in a complete, fresh window."""
        if self.last_seen is None or now - self.last_seen > POWER_MAX_GAP_SECONDS:
            return None

        cutoff = now - seconds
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

        return total + (now - segment_start) * power


class ThermalPowerHistory:
    """Track the rolling three-hour average of REMKO thermal power."""

    def __init__(self) -> None:
        self._history = PowerHistory()

    def record(self, values: Mapping[str, str]) -> None:
        """Record a valid thermal power reading."""
        if (power := thermal_power_watts(values)) is not None:
            self._history.record(power, monotonic())

    def restore(self, changes: Iterable[tuple[float, float]], end: float) -> None:
        """Seed the window from previously recorded thermal power."""
        self._history.restore(changes, end)

    def value(self) -> int | None:
        """Return the rolling mean in watts once a complete, fresh window exists."""
        energy = self._history.energy(_WINDOW_SECONDS, monotonic())
        return None if energy is None else round(energy / _WINDOW_SECONDS)
