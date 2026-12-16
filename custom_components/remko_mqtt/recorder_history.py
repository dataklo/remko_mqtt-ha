"""Rebuild the recent REMKO measurement windows from Home Assistant Recorder."""

from collections.abc import Callable, Iterable
from datetime import datetime, timedelta
from itertools import pairwise
import logging
from math import isfinite
from time import monotonic

from homeassistant.const import ATTR_UNIT_OF_MEASUREMENT, UnitOfEnergy
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.recorder import get_instance
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import EnergyConverter

from .const import DOMAIN
from .efficiency import (
    EFFICIENCY_WINDOWS,
    EfficiencyHistory,
    PowerEfficiencyHistory,
    state_power_watts,
)
from .thermal_power import POWER_MAX_GAP_SECONDS, ThermalPowerHistory

_LOGGER = logging.getLogger(__name__)
_MAX_GAP = timedelta(seconds=POWER_MAX_GAP_SECONDS)
_LOOKBACK = timedelta(minutes=max(EFFICIENCY_WINDOWS)) + _MAX_GAP


def _load_states(
    hass: HomeAssistant, start: datetime, end: datetime, entity_ids: list[str]
) -> dict[str, list[State]]:
    """Read the Recorder states after the most recent long stop or unclean shutdown."""
    from sqlalchemy import or_, select

    from homeassistant.components.recorder.db_schema import RecorderRuns
    from homeassistant.components.recorder.history import get_significant_states_with_session
    from homeassistant.helpers.recorder import session_scope

    requested_start = start
    with session_scope(hass=hass, read_only=True) as session:
        runs = session.execute(
            select(RecorderRuns.start, RecorderRuns.end, RecorderRuns.closed_incorrect)
            .where(
                RecorderRuns.start <= end,
                or_(RecorderRuns.end.is_(None), RecorderRuns.end >= start),
            )
            .order_by(RecorderRuns.start)
        ).all()
        if runs:
            first = runs[0].start
            start = max(start, first.replace(tzinfo=first.tzinfo or dt_util.UTC))
        for previous, current in pairwise(runs):
            current_start = current.start.replace(
                tzinfo=current.start.tzinfo or dt_util.UTC
            )
            previous_end = previous.end
            if (
                previous.closed_incorrect
                or previous_end is None
                or current_start - previous_end.replace(
                    tzinfo=previous_end.tzinfo or dt_util.UTC
                ) > _MAX_GAP
            ):
                start = max(start, current_start)

        return get_significant_states_with_session(
            hass,
            session,
            start,
            end,
            entity_ids,
            include_start_time_state=(start == requested_start),
            significant_changes_only=False,
        )


def _counter_kwh(state: State) -> float | None:
    """Read a recorded REMKO counter in kWh."""
    unit = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
    if unit not in EnergyConverter.VALID_UNITS:
        return None
    try:
        value = EnergyConverter.convert(
            float(state.state), unit, UnitOfEnergy.KILO_WATT_HOUR
        )
    except (TypeError, ValueError):
        return None
    return value if isfinite(value) and value >= 0 else None


def _valid_tail(
    states: Iterable[State],
    convert: Callable[[State], float | None],
    end: datetime,
    monotonic_end: float,
) -> list[tuple[float, float]]:
    """Return timed changes after the last gap longer than the live timeout."""
    changes: list[tuple[float, float]] = []
    missing_since = None
    for state in states:
        timestamp = monotonic_end - (end - state.last_updated).total_seconds()
        value = convert(state)
        if value is None:
            if missing_since is None:
                missing_since = timestamp
            continue

        if (
            missing_since is not None
            and timestamp - missing_since > POWER_MAX_GAP_SECONDS
        ):
            changes.clear()
        changes.append((timestamp, value))
        missing_since = None

    if (
        missing_since is not None
        and monotonic_end - missing_since > POWER_MAX_GAP_SECONDS
    ):
        changes.clear()
    return changes


async def async_restore_recorded_history(
    hass: HomeAssistant,
    heatpump_id: str,
    thermal_power: ThermalPowerHistory,
    efficiency: EfficiencyHistory | PowerEfficiencyHistory,
    external_power: str | None,
) -> None:
    """Start the rolling sensors with earlier readings when Recorder has them."""
    if "recorder" not in hass.config.components:
        return

    registry = er.async_get(hass)
    keys = (
        ("th_consumption",)
        if external_power
        else ("th_consumption", "energy_electric", "energy_thermal")
    )
    entities = {
        key: registry.async_get_entity_id("sensor", DOMAIN, f"{heatpump_id}_{key}")
        for key in keys
    }
    entity_ids = [entity_id for entity_id in entities.values() if entity_id is not None]
    if external_power:
        entity_ids.append(external_power)
    if not entity_ids:
        return

    end = dt_util.utcnow()
    monotonic_end = monotonic()
    try:
        states_by_entity = await get_instance(hass).async_add_executor_job(
            _load_states, hass, end - _LOOKBACK, end, entity_ids
        )
    except Exception as err:
        _LOGGER.warning("[%s] Could not restore REMKO history: %s", heatpump_id, err)
        return

    heat = _valid_tail(
        states_by_entity.get(entities["th_consumption"], ()),
        state_power_watts,
        end,
        monotonic_end,
    )
    thermal_power.restore(heat, monotonic_end)
    if isinstance(efficiency, PowerEfficiencyHistory):
        electricity = _valid_tail(
            states_by_entity.get(external_power, ()),
            state_power_watts,
            end,
            monotonic_end,
        )
        efficiency.restore(electricity, heat, monotonic_end)
    else:
        electricity = _valid_tail(
            states_by_entity.get(entities["energy_electric"], ()),
            _counter_kwh,
            end,
            monotonic_end,
        )
        thermal_energy = _valid_tail(
            states_by_entity.get(entities["energy_thermal"], ()),
            _counter_kwh,
            end,
            monotonic_end,
        )
        efficiency.restore(electricity, thermal_energy, monotonic_end)
