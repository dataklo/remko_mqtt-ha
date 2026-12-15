"""Rolling performance factors from paired REMKO energy counters."""

from collections import deque
from collections.abc import Mapping
import re
from time import monotonic
from typing import NamedTuple

EFFICIENCY_REGISTERS = ("5105", "5119")
EFFICIENCY_WINDOWS = (60, 120, 180)

_SAMPLE_INTERVAL = 30
_MAX_GAP = 300
_COUNTER_LIMIT = 1_000_000_000
_COUNTER_VALUE = re.compile(r"[0-9a-fA-F]{1,8}")


class _EnergySample(NamedTuple):
    timestamp: float
    electricity: int
    heat: int


class EfficiencyHistory:
    """Track complete windows of unbroken, paired readings in memory."""

    def __init__(self) -> None:
        self._samples: deque[_EnergySample] = deque()
        self._latest: _EnergySample | None = None

    def record(self, values: Mapping[str, str]) -> None:
        """Record both counters from the same message in whole kWh."""
        electric_raw, heat_raw = (values.get(reg) for reg in EFFICIENCY_REGISTERS)
        if not (
            isinstance(electric_raw, str)
            and _COUNTER_VALUE.fullmatch(electric_raw)
            and isinstance(heat_raw, str)
            and _COUNTER_VALUE.fullmatch(heat_raw)
        ):
            return

        electricity, heat = int(electric_raw, 16), int(heat_raw, 16)
        if max(electricity, heat) > _COUNTER_LIMIT:
            return

        current = _EnergySample(monotonic(), electricity, heat)
        previous = self._latest
        if previous is not None and (
            current.timestamp - previous.timestamp > _MAX_GAP
            or current.electricity < previous.electricity
            or current.heat < previous.heat
        ):
            self._samples.clear()

        self._latest = current
        samples = self._samples
        if not samples or current.timestamp - samples[-1].timestamp >= _SAMPLE_INTERVAL:
            samples.append(current)

        # Keep the last reading before the longest window as its baseline.
        cutoff = current.timestamp - max(EFFICIENCY_WINDOWS) * 60
        while len(samples) > 1 and samples[1].timestamp <= cutoff:
            samples.popleft()

    def value(self, minutes: int) -> float | None:
        """Return the ratio of energy increments over a complete, fresh window."""
        current = self._latest
        if current is None or monotonic() - current.timestamp > _MAX_GAP:
            return None

        cutoff = current.timestamp - minutes * 60
        baseline = next(
            (sample for sample in reversed(self._samples) if sample.timestamp <= cutoff),
            None,
        )
        if baseline is None:
            return None

        electricity = current.electricity - baseline.electricity
        if electricity <= 0:
            return None
        return round((current.heat - baseline.heat) / electricity, 2)
