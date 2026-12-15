"""Elapsed runtime of each WKF 120 Duo compressor cycle."""

from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass
import re
from time import time

RUNTIME_REGISTERS = {1: ("5625", "5822"), 2: ("5165", "5825")}
_OBSERVATION_TIMEOUT = 120
_COUNTER_MASK = 0xFFFF
_HEX_VALUE = re.compile(r"[0-9a-fA-F]{1,8}")


@dataclass(frozen=True)
class _Reading:
    timestamp: float
    running: bool
    starts: int | None


@dataclass
class _Cycle:
    reading: _Reading
    started: float | None = None
    finished_seconds: float | None = None
    estimated: bool = False
    awaiting_counter: bool = False


def _register_value(raw: object) -> int | None:
    if isinstance(raw, str) and _HEX_VALUE.fullmatch(raw):
        number = int(raw, 16)
        if number <= _COUNTER_MASK:
            return number
    return None


def _saved_number(value: object, maximum: float) -> float | None:
    if isinstance(value, (float, int)) and not isinstance(value, bool):
        if 0 <= value <= maximum:
            return float(value)
    return None


class CompressorRuntime:
    """Track starts and stops from MQTT and recover verified cycles after restart."""

    def __init__(self) -> None:
        self._cycles: dict[int, _Cycle] = {}
        self._observed: set[int] = set()
        # MQTT can deliver its first readings before the HA entities restore.
        self._startup: dict[int, deque[_Reading]] = {
            pump: deque(maxlen=32) for pump in RUNTIME_REGISTERS
        }

    def record(self, values: Mapping[str, str]) -> None:
        """Consume the two compressor statuses, with start counts when present."""
        now = time()
        for pump, (status_id, starts_id) in RUNTIME_REGISTERS.items():
            status = _register_value(values.get(status_id))
            if status not in (0, 1):
                continue
            reading = _Reading(now, bool(status), _register_value(values.get(starts_id)))
            if pump in self._startup:
                self._startup[pump].append(reading)
            else:
                self._update(pump, reading)

    def restore(self, pump: int, data: Mapping | None) -> None:
        """Restore the saved cycle, then process messages that arrived at setup."""
        if pump not in self._startup:
            return
        if data and (saved := self._restore_cycle(data)) is not None:
            self._cycles[pump] = saved
        for reading in self._startup.pop(pump):
            self._update(pump, reading)

    def snapshot(self, pump: int) -> dict:
        """Return the last observed state for Home Assistant's restore storage."""
        cycle = self._cycles.get(pump)
        if cycle is None:
            return {}
        return {
            "timestamp": cycle.reading.timestamp,
            "running": cycle.reading.running,
            "starts": cycle.reading.starts,
            "started": cycle.started,
            "finished_seconds": cycle.finished_seconds,
            "estimated": cycle.estimated,
        }

    def reading(self, pump: int) -> tuple[int | None, bool | None, bool]:
        """Get whole minutes, compressor state and whether timing is estimated."""
        cycle = self._cycles.get(pump)
        now = time()
        if (
            pump not in self._observed
            or cycle is None
            or not 0 <= now - cycle.reading.timestamp <= _OBSERVATION_TIMEOUT
        ):
            return None, None, False
        seconds = now - cycle.started if cycle.started is not None else cycle.finished_seconds
        minutes = int(seconds // 60) if seconds is not None else None
        return minutes, cycle.reading.running, cycle.estimated

    @staticmethod
    def _restore_cycle(data: Mapping) -> _Cycle | None:
        timestamp = _saved_number(data.get("timestamp"), time())
        running = data.get("running")
        if timestamp is None or not isinstance(running, bool):
            return None
        starts = data.get("starts")
        if type(starts) is not int or not 0 <= starts <= _COUNTER_MASK:
            starts = None
        started = _saved_number(data.get("started"), timestamp) if running else None
        finished = _saved_number(data.get("finished_seconds"), timestamp) if not running else None
        return _Cycle(
            _Reading(timestamp, running, starts),
            started=started,
            finished_seconds=finished,
            estimated=data.get("estimated") is not False,
        )

    def _update(self, pump: int, current: _Reading) -> None:
        previous = self._cycles.get(pump)
        first_live = pump not in self._observed
        self._observed.add(pump)
        if previous is None or current.timestamp < previous.reading.timestamp:
            self._cycles[pump] = self._new_cycle(current)
            return

        last = previous.reading
        continuous = not first_live and current.timestamp - last.timestamp <= _OBSERVATION_TIMEOUT
        have_counts = last.starts is not None and current.starts is not None
        same_count = have_counts and current.starts == last.starts
        changed_count = have_counts and not same_count
        delayed_count = (
            continuous
            and previous.awaiting_counter
            and previous.started is not None
            and last.starts is not None
            and current.starts == ((last.starts + 1) & _COUNTER_MASK)
            and current.timestamp - previous.started <= _OBSERVATION_TIMEOUT
        )
        same_cycle = same_count or (continuous and (not changed_count or delayed_count))

        if current.running:
            if last.running and same_cycle and previous.started is not None:
                self._cycles[pump] = _Cycle(
                    current,
                    started=previous.started,
                    estimated=previous.estimated,
                    awaiting_counter=previous.awaiting_counter and not delayed_count,
                )
            else:
                observed_start = continuous and not last.running
                self._cycles[pump] = self._new_cycle(
                    current,
                    observed_start=observed_start,
                    awaiting_counter=observed_start and same_count,
                )
        elif not same_cycle:
            self._cycles[pump] = _Cycle(current)
        elif previous.started is not None:
            # Across a gap, the last running packet is the known lower bound.
            stopped = current.timestamp if continuous else last.timestamp
            self._cycles[pump] = _Cycle(
                current,
                finished_seconds=stopped - previous.started,
                estimated=previous.estimated or not continuous,
            )
        else:
            self._cycles[pump] = _Cycle(
                current, finished_seconds=previous.finished_seconds, estimated=previous.estimated
            )

    @staticmethod
    def _new_cycle(
        reading: _Reading, observed_start: bool = False, awaiting_counter: bool = False
    ) -> _Cycle:
        if not reading.running:
            return _Cycle(reading)
        return _Cycle(
            reading, started=reading.timestamp, estimated=not observed_start,
            awaiting_counter=awaiting_counter,
        )
