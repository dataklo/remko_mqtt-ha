"""Module for Remko MQTT sensor integration."""

from dataclasses import dataclass
from datetime import timedelta
import logging
from typing import Any

from homeassistant.components.sensor import (
    RestoreSensor,
    SensorDeviceClass,
    SensorEntity,
    SensorExtraStoredData,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory, UnitOfPower, UnitOfTemperature, UnitOfTime
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceEntryType
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_time_interval

from .const import CONF_ID, CONF_NAME, CONF_VER, DOMAIN
from .duo_readings import DUO_READINGS, DuoReading, duo_reading_key
from .efficiency import EFFICIENCY_WINDOWS
from .heatpump import HeatPump
from .remko_regs import (
    FIELD_ACTIVE,
    FIELD_REGID,
    FIELD_REGTYPE,
    FIELD_UNIT,
    WKF_120_DUO,
    WKF_120_DUO_SENSOR_NAMES,
    get_remko_regs,
    remko_reg_translation,
)
from .runtime import RUNTIME_REGISTERS
from .thermal_power import THERMAL_POWER_ENTITY_KEY
from .timeprogram_converter import RemkoTimeProgramConverter

_LOGGER = logging.getLogger(__name__)

# Constants
_SENSOR_TYPES = {
    "sensor",
    "sensor_counter",
    "sensor_el",
    "sensor_en",
    "sensor_freq",
    "sensor_input",
    "sensor_mode",
    "sensor_num",
    "sensor_num_signed",
    "sensor_temp",
    "timeprogram",
}

_STATE_CLASS_MAPPING = {
    "sensor_counter": SensorStateClass.TOTAL_INCREASING,
    "sensor_en": SensorStateClass.TOTAL_INCREASING,
}

_ICON_MAPPING = {
    "sensor_temp": "mdi:temperature-celsius",
    "sensor_en": "mdi:lightning-bolt",
    "sensor_counter": "mdi:counter",
    "sensor_num": "mdi:numeric",
    "sensor_num_signed": "mdi:numeric",
    "timeprogram": "mdi:calendar-clock",
}

_UNIT_MAPPING = {
    "sensor_temp": UnitOfTemperature.CELSIUS,
}

_DEFAULT_ICON = "mdi:gauge"

_UNIT_TO_DEVICE_CLASS: dict[str, SensorDeviceClass] = {
    "°C": SensorDeviceClass.TEMPERATURE,
    "kWh": SensorDeviceClass.ENERGY,
    "W": SensorDeviceClass.POWER,
}


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
    discovery_info: dict[str, Any] | None = None,
) -> None:
    """Set up sensor platform from config entry.

    Called by the HA framework after async_setup_platforms has been called
    during initialization of a new integration.
    """
    heatpump = hass.data[DOMAIN].get_heatpump(config_entry.data[CONF_ID])
    entities = []

    # Register-Map für das spezifische Wärmepumpen-Modell abrufen
    registers = get_remko_regs(heatpump.model)
    sensor_names = remko_reg_translation
    if heatpump.model == WKF_120_DUO:
        sensor_names = sensor_names | WKF_120_DUO_SENSOR_NAMES
        rolling_sensors = [
            HeatPumpEfficiencySensor(heatpump, config_entry, minutes)
            for minutes in EFFICIENCY_WINDOWS
        ]
        thermal_average = HeatPumpAverageThermalPowerSensor(heatpump, config_entry)
        _async_migrate_thermal_average_unit(hass, thermal_average.unique_id)
        async_add_entities([*rolling_sensors, thermal_average], update_before_add=True)
        entities.extend(
            HeatPumpCompressorRuntimeSensor(heatpump, config_entry, pump_number)
            for pump_number in RUNTIME_REGISTERS
        )
        entities.extend(
            HeatPumpDuoReadingSensor(heatpump, config_entry, code, reading)
            for code, reading in DUO_READINGS.items()
            if reading.entity_type == "duo_reading"
        )

    for reg_name, reg_data in registers.items():
        reg_type = reg_data[FIELD_REGTYPE]
        reg_id = reg_data[FIELD_REGID]
        active = reg_data.get(FIELD_ACTIVE, True)

        # Only create sensors for supported types that are available
        if reg_type not in _SENSOR_TYPES:
            continue

        # Get friendly name from translation (list indexed by language)
        friendly_name = None
        if reg_name in sensor_names:
            try:
                friendly_name = sensor_names[reg_name][heatpump.langid]
            except (IndexError, KeyError):
                _LOGGER.warning(
                    "Could not get translation for %s at language index %s",
                    reg_name,
                    heatpump.langid,
                )

        entities.append(
            HeatPumpSensor(
                hass=hass,
                heatpump=heatpump,
                config_entry=config_entry,
                reg_name=reg_name,
                reg_id=reg_id,
                active=active,
                reg_type=reg_type,
                reg_unit=reg_data.get(FIELD_UNIT),
                friendly_name=friendly_name,
            )
        )

    async_add_entities(entities)


class HeatPumpDuoReadingSensor(SensorEntity):
    """Expose optional WKF 120 Duo registers as read-only measurements."""

    _attr_has_entity_name = False
    _attr_should_poll = False
    _attr_available = False

    def __init__(
        self, heatpump: HeatPump, config_entry: ConfigEntry, code: str, reading: DuoReading
    ) -> None:
        self._heatpump = heatpump
        self._code = code
        self._reported_value = None
        self._attr_unique_id = f"{heatpump.id}_{duo_reading_key(code)}"
        self._attr_name = (reading.english, reading.german)[heatpump.langid]
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, heatpump.id)},
            name=config_entry.data.get(CONF_NAME, "Remko Wärmepumpe"),
            manufacturer="Remko",
            model=config_entry.data.get(CONF_VER, "WKF"),
            entry_type=DeviceEntryType.SERVICE,
        )
        self._attr_entity_registry_enabled_default = reading.enabled
        if not reading.enabled:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        self._attr_extra_state_attributes = {"remko_code": code}

        fmt = reading.format
        self._attr_native_unit_of_measurement = fmt.unit
        self._attr_device_class = _UNIT_TO_DEVICE_CLASS.get(fmt.unit)
        if fmt.unit == "kW":
            self._attr_device_class = SensorDeviceClass.POWER
        elif fmt.unit == "K":
            self._attr_device_class = getattr(SensorDeviceClass, "TEMPERATURE_DELTA", None)
        elif fmt.kind == "date":
            self._attr_device_class = SensorDeviceClass.DATE

        if fmt.kind == "energy_total":
            self._attr_state_class = SensorStateClass.TOTAL_INCREASING
        elif fmt.kind == "number" and fmt.unit:
            self._attr_state_class = SensorStateClass.MEASUREMENT

    async def async_added_to_hass(self) -> None:
        """Publish the latest reply and listen for subsequent register changes."""
        self.async_on_remove(
            self.hass.bus.async_listen(
                f"{DOMAIN}_{self._heatpump.id}_msg_rec_event", self._handle_reading
            )
        )
        self._handle_reading(None)

    @callback
    def _handle_reading(self, _event) -> None:
        value = self._heatpump.get_value(self._code)
        if value == self._reported_value:
            return
        self._reported_value = value
        attributes = {"remko_code": self._code}
        self._attr_available = value not in (None, "unknown")
        if isinstance(value, dict):
            attributes["timeprogram"] = value
            value = "loaded"
        elif isinstance(value, tuple):
            attributes["message_codes"] = list(value)
            value = len(value)
        self._attr_native_value = value if self._attr_available else None
        self._attr_extra_state_attributes = attributes
        self.async_write_ha_state()


class HeatPumpSensor(SensorEntity):
    """Sensor entity for Remko heat pump registers."""

    _attr_has_entity_name = False
    _attr_available = True

    def __init__(
        self,
        hass: HomeAssistant,
        heatpump: HeatPump,
        config_entry: ConfigEntry,
        reg_name: str,
        reg_id: str,
        active: bool,
        reg_type: str,
        reg_unit: str | None,
        friendly_name: str | None,
    ) -> None:
        """Initialize sensor entity."""
        self.hass = hass
        self._heatpump = heatpump

        # Entity metadata
        self._attr_unique_id = f"{heatpump.id}_{reg_name}"
        self._attr_name = friendly_name
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, heatpump.id)},
            name=config_entry.data.get(CONF_NAME, "Remko Wärmepumpe"),
            manufacturer="Remko",
            model=config_entry.data.get(CONF_VER, "WKF"),
            entry_type=DeviceEntryType.SERVICE,
        )

        # Set entity registry enabled default based on active flag
        self._attr_entity_registry_enabled_default = active

        # Register metadata
        self._reg_name = reg_name
        self._reg_id = reg_id
        self._reg_type = reg_type

        # State
        self._state = None
        self._previous_timeprogram = None

        # Active flag
        self._active = active

        # Configure based on register type
        self._configure_sensor_type(reg_type, reg_unit)

    @property
    def state(self) -> Any:
        """Return the state of the sensor."""
        return self._state

    @property
    def device_class(self) -> SensorDeviceClass | None:
        """Return the device class of this sensor."""
        if self._reg_type == "sensor_num_signed" and self.native_unit_of_measurement == "K":
            return getattr(SensorDeviceClass, "TEMPERATURE_DELTA", None)
        return _UNIT_TO_DEVICE_CLASS.get(self._attr_native_unit_of_measurement)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return entity attributes including reg_id and optional timeprogram."""
        attributes: dict[str, Any] = {
            "remko_code": self._reg_id,
        }

        if self._reg_type == "timeprogram":
            timeprogram = self._heatpump.get_value(self._reg_id)
            if isinstance(timeprogram, dict) and "mon" in timeprogram:
                attributes["timeprogram"] = timeprogram

        return attributes

    def _configure_sensor_type(self, reg_type: str, reg_unit: str | None) -> None:
        """Configure sensor attributes based on register type."""
        # State class
        if reg_type in _STATE_CLASS_MAPPING:
            self._attr_state_class = _STATE_CLASS_MAPPING[reg_type]
        elif reg_type not in ("generated_sensor", "sensor_mode", "timeprogram"):
            self._attr_state_class = SensorStateClass.MEASUREMENT

        # Icon
        self._attr_icon = _ICON_MAPPING.get(reg_type, _DEFAULT_ICON)

        # Unit of measurement
        if reg_type in _UNIT_MAPPING:
            self._attr_native_unit_of_measurement = _UNIT_MAPPING[reg_type]
        else:
            self._attr_native_unit_of_measurement = reg_unit or None

    async def async_added_to_hass(self) -> None:
        """Register event listeners when entity is added to Home Assistant."""

        # MQTT data update listener
        @callback
        def _handle_mqtt_event(event) -> None:
            """Handle MQTT message received event."""
            self.hass.async_create_task(self._async_update_from_event(event))

        mqtt_event = f"{self._heatpump.domain}_{self._heatpump.id}_msg_rec_event"
        mqtt_listener = self.hass.bus.async_listen(mqtt_event, _handle_mqtt_event)
        self.async_on_remove(mqtt_listener)
        _LOGGER.debug("MQTT event listener registered for %s", self.entity_id)

        # Timeprogram update listener (only for timeprogram sensors)
        if self._reg_type == "timeprogram":

            @callback
            def _handle_timeprogram_event(event) -> None:
                """Handle timeprogram update event."""
                self.hass.async_create_task(self._process_timeprogram_event(event))

            event_name = f"{DOMAIN}_timeprogram_updated"
            timeprogram_listener = self.hass.bus.async_listen(
                event_name, _handle_timeprogram_event
            )
            self.async_on_remove(timeprogram_listener)
            _LOGGER.debug(
                "Timeprogram event listener registered for %s", self.entity_id
            )

    async def _async_update_from_event(self, event) -> None:
        """Update state from MQTT event."""
        _LOGGER.debug("MQTT event received for %s", self._reg_name)

        value = self._heatpump.get_value(self._reg_id)

        if value is None:
            _LOGGER.debug("Could not retrieve data for %s", self._reg_name)
            return

        # For timeprogram, set state to "loaded" instead of the dict
        if self._reg_type == "timeprogram":
            if isinstance(value, dict):
                new_state = "loaded"
            else:
                return
        else:
            new_state = value

        if self._state != new_state:
            self._state = new_state
            self.async_write_ha_state()
            _LOGGER.debug("State updated: %s -> %s", self._reg_name, new_state)

    async def _process_timeprogram_event(self, event) -> None:
        """Handle timeprogram update event from service call."""
        event_entity_id = event.data.get("entity_id")
        timeprogram = event.data.get("timeprogram")

        _LOGGER.debug(
            "Timeprogram event for entity %s (self=%s)", event_entity_id, self.entity_id
        )

        # Ignore if not targeted at this entity
        if event_entity_id != self.entity_id:
            return

        # Validate timeprogram data
        if not isinstance(timeprogram, dict):
            _LOGGER.error(
                "Invalid timeprogram data for %s: expected dict, got %s",
                self.entity_id,
                type(timeprogram).__name__,
            )
            return

        # Save locally
        self._previous_timeprogram = timeprogram

        # Convert to device format
        try:
            timeprogram_hex = RemkoTimeProgramConverter.timeprogram_to_hex(timeprogram)
        except Exception:
            _LOGGER.exception("Failed converting timeprogram for %s", self.entity_id)
            return

        # Send to heat pump
        await self._heatpump.send_mqtt_reg(self._reg_name, timeprogram_hex)

        # Notify Home Assistant
        self.async_write_ha_state()
        _LOGGER.debug("Timeprogram sent and state updated for %s", self.entity_id)

    async def async_update(self) -> None:
        """Fetch latest value from heat pump and update state."""
        _LOGGER.debug("Updating sensor state for %s", self._reg_name)

        value = self._heatpump.get_value(self._reg_id)

        if value is None:
            _LOGGER.warning("Could not retrieve value for %s", self._reg_name)
            self._attr_available = False
            return

        self._attr_available = True

        # For timeprogram, set state to "loaded" instead of the dict
        if self._reg_type == "timeprogram":
            if isinstance(value, dict):
                self._state = "loaded"
        else:
            self._state = value


class HeatPumpEfficiencySensor(SensorEntity):
    """Rolling heat output divided by electricity consumed by the heat pump."""

    _attr_has_entity_name = False
    _attr_icon = "mdi:chart-line"
    _attr_native_unit_of_measurement = "kWh/kWh"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 2
    _attr_available = False

    def __init__(
        self, heatpump: HeatPump, config_entry: ConfigEntry, minutes: int
    ) -> None:
        self._heatpump = heatpump
        self._minutes = minutes
        self._attr_unique_id = f"{heatpump.id}_efficiency_{minutes}"
        label = ("Performance factor", "Arbeitszahl")[heatpump.langid]
        self._attr_name = f"{label} ({minutes} min)"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, heatpump.id)},
            name=config_entry.data.get(CONF_NAME, "Remko Wärmepumpe"),
            manufacturer="Remko",
            model=config_entry.data.get(CONF_VER, "WKF"),
            entry_type=DeviceEntryType.SERVICE,
        )

    async def async_update(self) -> None:
        """Poll even without MQTT traffic so stale windows become unavailable."""
        self._attr_native_value = self._heatpump.efficiency.value(self._minutes)
        self._attr_available = self._attr_native_value is not None


@callback
def _async_migrate_thermal_average_unit(
    hass: HomeAssistant, unique_id: str | None
) -> None:
    """Replace the previous kW default while preserving an explicit user unit."""
    registry = er.async_get(hass)
    if unique_id is None or (
        entity_id := registry.async_get_entity_id("sensor", DOMAIN, unique_id)
    ) is None:
        return

    entry = registry.async_get(entity_id)
    if entry is None or "unit_of_measurement" in entry.options.get("sensor", {}):
        return

    private_options = dict(entry.options.get("sensor.private", {}))
    if private_options.get(
        "suggested_unit_of_measurement", entry.unit_of_measurement
    ) != UnitOfPower.KILO_WATT:
        return

    private_options["suggested_unit_of_measurement"] = UnitOfPower.WATT
    registry.async_update_entity_options(entity_id, "sensor.private", private_options)


class HeatPumpAverageThermalPowerSensor(SensorEntity):
    """Time-weighted thermal power across the rolling three-hour window."""

    _attr_has_entity_name = False
    _attr_icon = "mdi:chart-line"
    _attr_device_class = SensorDeviceClass.POWER
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_suggested_unit_of_measurement = UnitOfPower.WATT
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 0
    _attr_available = False

    def __init__(self, heatpump: HeatPump, config_entry: ConfigEntry) -> None:
        self._heatpump = heatpump
        self._attr_unique_id = f"{heatpump.id}_{THERMAL_POWER_ENTITY_KEY}"
        self._attr_name = (
            "Thermal power (3 h average)",
            "Thermische Leistung · 3-Stunden-Mittel",
        )[heatpump.langid]
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, heatpump.id)},
            name=config_entry.data.get(CONF_NAME, "Remko Wärmepumpe"),
            manufacturer="Remko",
            model=config_entry.data.get(CONF_VER, "WKF"),
            entry_type=DeviceEntryType.SERVICE,
        )

    async def async_update(self) -> None:
        """Poll the average and remove it when live data is stale."""
        self._attr_native_value = self._heatpump.thermal_power.value()
        self._attr_available = self._attr_native_value is not None


@dataclass
class _CompressorRuntimeRestoreData(SensorExtraStoredData):
    """Persist the tracking information along with the native sensor state."""

    snapshot: dict[str, Any]

    def as_dict(self) -> dict[str, Any]:
        """Return the runtime data as part of the stored sensor state."""
        return {**super().as_dict(), "runtime": self.snapshot}


class HeatPumpCompressorRuntimeSensor(RestoreSensor):
    """Elapsed time of the current or most recent compressor run."""

    _attr_has_entity_name = False
    _attr_icon = "mdi:timer-outline"
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 0
    _attr_should_poll = False
    _attr_available = False

    def __init__(
        self, heatpump: HeatPump, config_entry: ConfigEntry, pump_number: int
    ) -> None:
        self._heatpump = heatpump
        self._pump_number = pump_number
        self._reading: tuple[int | None, bool | None, bool] | None = None
        prefix, label = (
            ("HP", "Runtime since start"),
            ("WP", "Laufzeit seit Start"),
        )[heatpump.langid]
        self._attr_name = f"{prefix} {pump_number} · {label}"
        self._attr_unique_id = f"{heatpump.id}_compressor_runtime_{pump_number}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, heatpump.id)},
            name=config_entry.data.get(CONF_NAME, "Remko Wärmepumpe"),
            manufacturer="Remko",
            model=config_entry.data.get(CONF_VER, "WKF"),
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def extra_restore_state_data(self) -> SensorExtraStoredData:
        """Read the latest tracking state when Home Assistant saves this entity."""
        return _CompressorRuntimeRestoreData(
            self.native_value,
            self.native_unit_of_measurement,
            self._heatpump.runtime.snapshot(self._pump_number),
        )

    async def async_added_to_hass(self) -> None:
        """Restore the run and follow new MQTT data and elapsed time."""
        await super().async_added_to_hass()
        stored = await self.async_get_last_extra_data()
        snapshot = stored.as_dict().get("runtime") if stored is not None else None
        self._heatpump.runtime.restore(
            self._pump_number, snapshot if isinstance(snapshot, dict) else None
        )

        mqtt_event = f"{self._heatpump.domain}_{self._heatpump.id}_msg_rec_event"
        self.async_on_remove(self.hass.bus.async_listen(mqtt_event, self._refresh))
        self.async_on_remove(
            async_track_time_interval(self.hass, self._refresh, timedelta(seconds=15))
        )
        self._refresh()

    @callback
    def _refresh(self, _event: Any = None) -> None:
        """Write only when the displayed minute or tracking status changes."""
        minutes, running, estimated = self._heatpump.runtime.reading(self._pump_number)
        whole_minutes = int(minutes) if minutes is not None else None
        reading = (whole_minutes, running, estimated)
        if reading == self._reading:
            return

        self._reading = reading
        self._attr_native_value = whole_minutes
        self._attr_available = whole_minutes is not None and running is not None
        self._attr_extra_state_attributes = {"running": running, "estimated": estimated}
        self.async_write_ha_state()
