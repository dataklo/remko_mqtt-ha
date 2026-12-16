"""Rolling performance factors from REMKO heat and electrical energy."""

from collections import deque
from collections.abc import Iterable, Mapping
from math import isfinite
import re
from time import monotonic
from typing import NamedTuple

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_UNIT_OF_MEASUREMENT, UnitOfPower
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er

from .const import CONF_EFFICIENCY_POWER
from .thermal_power import (
    POWER_MAX_GAP_SECONDS,
    THERMAL_POWER_REGISTER,
    PowerHistory,
    thermal_power_watts,
)

DEFAULT_POWER_SENSOR = "sensor.heizung_leistung"
EFFICIENCY_WINDOWS = (60, 120, 180)

_SAMPLE_INTERVAL = 30
_MAX_GAP = 300
_COUNTER_LIMIT = 1_000_000_000
_COUNTER_VALUE = re.compile(r"[0-9a-fA-F]{1,8}")


class _EnergySample(NamedTuple):
    timestamp: float
    electricity: float
    heat: float


class EfficiencyHistory:
    """Track complete windows of paired REMKO energy counters."""

    registers = ("5105", "5119")

    def __init__(self) -> None:
        self._samples: deque[_EnergySample] = deque()
        self._latest: _EnergySample | None = None

    def restore(
        self,
        electricity: Iterable[tuple[float, float]],
        heat: Iterable[tuple[float, float]],
        end: float,
    ) -> None:
        """Seed synchronized counter samples from previously recorded values."""
        self._samples.clear()
        self._latest = None
        changes = sorted(
            [(time, 0, value) for time, value in electricity]
            + [(time, 1, value) for time, value in heat]
        )
        counters: list[float | None] = [None, None]
        for time, index, value in changes:
            previous = counters[index]
            counters[index] = value
            if previous is not None and value < previous:
                self._samples.clear()
            electric, thermal = counters
            if electric is not None and thermal is not None:
                self._samples.append(_EnergySample(time, electric, thermal))
        electric, thermal = counters
        if electric is not None and thermal is not None:
            self._latest = _EnergySample(end, electric, thermal)

    def record(self, values: Mapping[str, str]) -> None:
        """Record both counters from the same message in whole kWh."""
        electric_raw, heat_raw = (values.get(reg) for reg in self.registers)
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


def external_power_sensor(hass: HomeAssistant, entry: ConfigEntry) -> str | None:
    """Use a configured meter or recognize the default meter on existing installs."""
    configured = entry.options.get(
        CONF_EFFICIENCY_POWER, entry.data.get(CONF_EFFICIENCY_POWER)
    )
    if configured is not None:
        return configured or None

    if hass.states.get(DEFAULT_POWER_SENSOR) is not None:
        return DEFAULT_POWER_SENSOR
    default_entry = er.async_get(hass).async_get(DEFAULT_POWER_SENSOR)
    if default_entry is not None and not default_entry.disabled:
        return DEFAULT_POWER_SENSOR
    return None


def state_power_watts(state: State | None) -> float | None:
    """Read a live or recorded Home Assistant power sensor in watts."""
    if state is None:
        return None
    unit = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
    if unit not in (UnitOfPower.WATT, UnitOfPower.KILO_WATT):
        return None
    try:
        watts = float(state.state) * (1000 if unit == UnitOfPower.KILO_WATT else 1)
    except (TypeError, ValueError):
        return None
    return watts if isfinite(watts) and watts >= 0 else None


class PowerEfficiencyHistory:
    """Integrate REMKO thermal power and the selected electrical meter."""

    registers = (THERMAL_POWER_REGISTER,)

    def __init__(self, hass: HomeAssistant, entity_id: str) -> None:
        self._hass = hass
        self._entity_id = entity_id
        self._electricity = PowerHistory()
        self._heat = PowerHistory()
        self._waiting_for_live = False

    def restore(
        self,
        electricity: Iterable[tuple[float, float]],
        heat: Iterable[tuple[float, float]],
        end: float,
    ) -> None:
        """Seed both power histories from the same Recorder period."""
        self._electricity.restore(electricity, end)
        self._heat.restore(heat, end)
        self._waiting_for_live = (
            self._electricity.last_seen is not None and self._heat.last_seen is not None
        )

    def _electrical_watts(self) -> float | None:
        return state_power_watts(self._hass.states.get(self._entity_id))

    def record(self, values: Mapping[str, str]) -> None:
        """Sample the electrical meter at each valid live thermal reading."""
        if (heat := thermal_power_watts(values)) is None:
            return
        electricity = self._electrical_watts()
        if electricity is None:
            if not self._waiting_for_live:
                self._electricity.clear()
                self._heat.clear()
            return

        self._waiting_for_live = False
        now = monotonic()
        self._electricity.record(electricity, now)
        self._heat.record(heat, now)

    def value(self, minutes: int) -> float | None:
        """Return heat energy divided by electrical energy over the same window."""
        end = self._electricity.last_seen
        if end is None or monotonic() - end > POWER_MAX_GAP_SECONDS:
            return None

        if not self._waiting_for_live and self._electrical_watts() is None:
            self._electricity.clear()
            self._heat.clear()
            return None

        electricity = self._electricity.energy(minutes * 60, end)
        heat = self._heat.energy(minutes * 60, end)
        if heat is None or electricity is None or electricity <= 0:
            return None
        ratio = heat / electricity
        return round(ratio, 2) if isfinite(ratio) else None
