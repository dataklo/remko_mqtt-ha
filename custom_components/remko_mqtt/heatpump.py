"""Remko MQTT heat pump main code."""

import asyncio
from collections.abc import Callable
from datetime import timedelta
import json
import logging
import time
from typing import Any

from homeassistant.components import mqtt
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_time_interval

from .const import (
    AVAILABLE_LANGUAGES,
    CONF_FREQ,
    CONF_ID,
    CONF_LANGUAGE,
    CONF_MODEL,
    CONF_MQTT_NODE,
    DOMAIN,
)
from .curve import (
    CURVE_LIVE_REGISTERS,
    CURVE_REFERENCE_IDS,
    TemperatureCurve,
    curve_point_key,
)
from .duo_readings import DUO_READINGS, decode_duo_reading, duo_reading_key
from .efficiency import (
    EFFICIENCY_WINDOWS,
    EfficiencyHistory,
    PowerEfficiencyHistory,
    external_power_sensor,
)
from .recorder_history import async_restore_recorded_history
from .registers_wkf_120_duo import (
    WKF_120_DUO_ROOM_MODE_BY_FLAG,
    WKF_120_DUO_ROOM_MODE_FLAG,
    WKF_120_DUO_ROOM_MODE_MAX,
)
from .remko_regs import (
    FIELD_FACTOR,
    FIELD_MAXVALUE,
    FIELD_MINVALUE,
    FIELD_REGID,
    FIELD_REGTYPE,
    WKF_120_DUO,
    WKF_120_DUO_MODE_VALUES,
    get_remko_regs,
    remko_reg_translation,
)
from .runtime import RUNTIME_REGISTERS, CompressorRuntime
from .thermal_power import (
    THERMAL_POWER_ENTITY_KEY,
    THERMAL_POWER_REGISTER,
    ThermalPowerHistory,
)
from .timeprogram_converter import (
    HK1_TIMEPROGRAM_REGISTERS,
    HK1_WIRE_WEEKDAYS,
    RemkoTimeProgramConverter,
)

_LOGGER = logging.getLogger(__name__)

# Constants
_KEEP_ALIVE_INTERVAL = 30  # seconds
_WATCHDOG_TIMEOUT = 300  # 5 minutes
_WATCHDOG_CHECK_INTERVAL = timedelta(minutes=1)
_MQTT_SLEEP_DURATION = 5  # seconds
_REGISTER_WRITE_TIMEOUT = 12  # seconds
_HC1_MODE_NAMES = {"hc1_heating_control_mode", "hc1_cooling_control_mode"}
_HC1_SETTING_NAMES = _HC1_MODE_NAMES | {
    "fixed_temp_req",
    "hc1_cooling_fixed_temp",
    "hc1_room_temperature_influence",
}
_HC1_MODE_VALUES = {0: "curve", 1: "fixed"}
_DUO_ROOM_MODE_REGISTERS = (*WKF_120_DUO_ROOM_MODE_MAX, WKF_120_DUO_ROOM_MODE_FLAG)


class HeatPump:
    """MQTT interface for Remko heat pump systems."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize heat pump instance."""
        # Core HomeAssistant references
        self._hass = hass
        self._entry = entry

        # Device identification
        self._domain = DOMAIN
        self._id = entry.data[CONF_ID]

        # Model setup & Register mapping
        self._model = entry.options.get(CONF_MODEL, entry.data.get(CONF_MODEL, "wkf"))
        self._remko_reg = get_remko_regs(self._model)

        # Configuration
        self._freq = entry.options.get(CONF_FREQ, entry.data[CONF_FREQ])

        # Language setup
        lang = entry.options.get(CONF_LANGUAGE, entry.data[CONF_LANGUAGE])
        self._langid = AVAILABLE_LANGUAGES.index(lang)

        # MQTT configuration
        mqtt_node = entry.options.get(CONF_MQTT_NODE, entry.data[CONF_MQTT_NODE])
        self._mqtt_base = mqtt_node + "/SMTID/"
        self._data_topic = self._mqtt_base + "HOST2CLIENT"
        self._cmd_topic = self._mqtt_base + "CLIENT2HOST"

        # Device state and register mapping
        self._reg_name: dict[str, str] = {}
        self._hpstate: dict[str, Any] = {}
        self._reg_time: dict[str, float] = {}
        self._invalid_registers: set[str] = set()
        self._build_reverse_lookup()

        # Active registries
        self._active_regs = [5001]
        self._register_locks: dict[str, asyncio.Lock] = {}
        self._pending_writes: dict[
            str, tuple[TemperatureCurve | str | float | dict, asyncio.Event]
        ] = {}
        self.efficiency: EfficiencyHistory | PowerEfficiencyHistory = EfficiencyHistory()
        self._efficiency_power_sensor: str | None = None
        self._configure_efficiency(entry)
        self.runtime = CompressorRuntime()
        self.thermal_power = ThermalPowerHistory()

        # MQTT subscriptions
        self._unsub_data: Callable[[], None] | None = None
        self._unsub_cmd: Callable[[], None] | None = None
        self._watchdog_unsub: Callable[[], None] | None = None

        # Timing and counters
        self._last_time = time.time()
        self._keep_alive_delay = time.time() - _KEEP_ALIVE_INTERVAL

    # --- Public Properties ---

    @property
    def id(self) -> str:
        """Return the heat pump unique ID."""
        return self._id

    @property
    def domain(self) -> str:
        """Return the integration domain."""
        return self._domain

    @property
    def model(self) -> str:
        """Return the heat pump model."""
        return self._model

    @property
    def langid(self) -> int:
        """Return the active language index."""
        return self._langid

    @property
    def hpstate(self) -> dict[str, Any]:
        """Return current heat pump state."""
        return self._hpstate

    def is_hc1_setting(self, reg_name: str) -> bool:
        """Return whether this model confirms writes for this HK1 setting."""
        return self._model == WKF_120_DUO and reg_name in _HC1_SETTING_NAMES

    @property
    def duo_room_mode_register(self) -> str | None:
        """Return the live room climate register selected by Smart-Control."""
        if self._model != WKF_120_DUO:
            return None
        flag = self._hpstate.get(WKF_120_DUO_ROOM_MODE_FLAG)
        return WKF_120_DUO_ROOM_MODE_BY_FLAG.get(flag)

    @property
    def duo_room_mode_options(self) -> dict[str, int]:
        """Return the mode labels and values supported by the selected register."""
        register = self.duo_room_mode_register
        if register is None:
            return {}
        return {
            remko_reg_translation[f"mode{code}"][self._langid]: code
            for code in range(1, WKF_120_DUO_ROOM_MODE_MAX[register] + 1)
        }

    # --- Internal & Public Methods ---

    def _build_reverse_lookup(self) -> None:
        """Build reverse lookup dictionary for register mapping."""
        for name, data in self._remko_reg.items():
            self._reg_name[data[0]] = name
            self._hpstate[data[0]] = "unknown"

    async def build_query_list(self, hass: HomeAssistant) -> None:
        """Check entity registry for entity state (enabled/disabled) and build query list."""
        ent_reg = er.async_get(hass)
        active_regs: set[int] = set()
        # Unavailable HA entities omit state attributes until their first reply.
        curve_registers = {
            f"{self._id}_{curve_point_key(name, point)}": data[0]
            for name, data in self._remko_reg.items()
            if data[1] == "curve"
            for point in (0, 1)
        }

        setting_registers = {}
        derived_registers = {}
        duo_registers = {}
        if self._model == WKF_120_DUO:
            duo_registers = {
                f"{self._id}_{duo_reading_key(code)}": code for code in DUO_READINGS
            }
            setting_registers = {
                f"{self._id}_{name}": self._remko_reg[name][FIELD_REGID]
                for name in _HC1_SETTING_NAMES
            }
            derived_registers = {
                f"{self._id}_efficiency_{minutes}": self.efficiency.registers
                for minutes in EFFICIENCY_WINDOWS
            }
            derived_registers.update(
                {
                    f"{self._id}_compressor_runtime_{pump}": registers
                    for pump, registers in RUNTIME_REGISTERS.items()
                }
            )
            derived_registers[f"{self._id}_{THERMAL_POWER_ENTITY_KEY}"] = (
                THERMAL_POWER_REGISTER,
            )
            derived_registers[f"{self._id}_main_mode"] = _DUO_ROOM_MODE_REGISTERS

        entries = er.async_entries_for_config_entry(ent_reg, self._entry.entry_id)
        for entry in entries:
            if entry.disabled:
                continue
            if (curve_id := curve_registers.get(entry.unique_id)) is not None:
                active_regs.add(int(curve_id))
                active_regs.add(int(CURVE_REFERENCE_IDS[curve_id]))
                active_regs.update(map(int, CURVE_LIVE_REGISTERS.values()))
                continue
            if (setting_id := setting_registers.get(entry.unique_id)) is not None:
                active_regs.add(int(setting_id))
                continue
            if (dependencies := derived_registers.get(entry.unique_id)) is not None:
                active_regs.update(map(int, dependencies))
                continue
            if (duo_id := duo_registers.get(entry.unique_id)) is not None:
                active_regs.add(int(duo_id))
                continue
            state_obj = hass.states.get(entry.entity_id)
            if state_obj and (remko_code := state_obj.attributes.get("remko_code")) is not None:
                active_regs.add(int(remko_code))

        current_active_regs = sorted(active_regs)

        if current_active_regs != self._active_regs:
            _LOGGER.info("Build new Remko query list")
            self._active_regs = current_active_regs
            await self.mqtt_keep_alive()

    async def message_received(self, message) -> None:
        """Handle new MQTT messages."""
        _LOGGER.debug("[%s] MQTT message received: topic=%s", self._id, message.topic)
        await self._process_message(message)

    async def _process_message(self, message) -> None:
        """Process MQTT message by topic."""
        # Check for other clients controlling the heat pump
        if message.topic == self._cmd_topic:
            if "CLIENT_ID" in message.payload:
                _LOGGER.debug(
                    "Message from other client, delaying query_list for 30 seconds"
                )
                self._keep_alive_delay = time.time()
                return

        # Process data from heat pump
        if message.topic == self._data_topic:
            try:
                payload = json.loads(message.payload)
            except json.JSONDecodeError as err:
                _LOGGER.warning(
                    "[%s] Ignoring malformed MQTT JSON at line %s, column %s: %s",
                    self._id,
                    err.lineno,
                    err.colno,
                    err.msg,
                )
                return
            except (TypeError, UnicodeDecodeError):
                _LOGGER.warning("[%s] Ignoring unreadable MQTT payload", self._id)
                return
            if not isinstance(payload, dict):
                _LOGGER.warning("[%s] Ignoring MQTT message without a JSON object", self._id)
                return
            json_dict = payload.get("values", {})
            if not isinstance(json_dict, dict):
                _LOGGER.warning(
                    "[%s] Ignoring MQTT message with an invalid values object", self._id
                )
                return

            self._last_time = time.time()
            retained = getattr(message, "retain", False)
            if self._model == WKF_120_DUO:
                if not retained or self._efficiency_power_sensor is None:
                    self.efficiency.record(json_dict)
                if not retained:
                    self.runtime.record(json_dict)
                    self.thermal_power.record(json_dict)

            for register_id, value in json_dict.items():
                if register_id not in self._reg_name:
                    continue
                if retained and register_id in HK1_TIMEPROGRAM_REGISTERS:
                    continue
                if (
                    retained and self._model == WKF_120_DUO
                    and register_id in _DUO_ROOM_MODE_REGISTERS
                ):
                    continue
                try:
                    self._update_hpstate(register_id, value)
                except (IndexError, KeyError, TypeError, ValueError) as err:
                    if register_id not in self._invalid_registers:
                        _LOGGER.warning(
                            "[%s] Ignoring invalid MQTT value for register %s (%s)",
                            self._id,
                            register_id,
                            type(err).__name__,
                        )
                        self._invalid_registers.add(register_id)
                else:
                    self._invalid_registers.discard(register_id)
                    pending = self._pending_writes.get(register_id)
                    if not retained and pending and self._hpstate[register_id] == pending[0]:
                        pending[1].set()

            # Check if all registries have been send. Else resend request.
            active_regs_str = {str(reg) for reg in self._active_regs}
            received_regs_str = set(json_dict.keys())

            if not active_regs_str.issubset(received_regs_str):
                _LOGGER.debug("Missing registries in MQTT message, sending keep-alive")
                await self.mqtt_keep_alive()

            self._hass.bus.fire(f"{self._domain}_{self._id}_msg_rec_event", {})

    def _update_hpstate(self, reg_id: str, value: str) -> None:
        """Update heat pump state with converted register value."""
        _LOGGER.debug("[%s] Register %s: %s", self._id, reg_id, value)
        if self._model == WKF_120_DUO and reg_id in _DUO_ROOM_MODE_REGISTERS:
            raw = int(value, 16) if value != "" else None
            if reg_id == WKF_120_DUO_ROOM_MODE_FLAG:
                self._hpstate[reg_id] = raw if raw in WKF_120_DUO_ROOM_MODE_BY_FLAG else None
            elif raw is not None and 1 <= raw <= WKF_120_DUO_ROOM_MODE_MAX[reg_id]:
                self._hpstate[reg_id] = remko_reg_translation[f"mode{raw}"][self._langid]
            else:
                self._hpstate[reg_id] = None
            return
        if self._model == WKF_120_DUO and reg_id in DUO_READINGS:
            self._hpstate[reg_id] = decode_duo_reading(reg_id, value, self._langid)
            return
        reg_name = self._reg_name[reg_id]
        register = self._remko_reg[reg_name]
        reg_type = register[FIELD_REGTYPE]

        if reg_type == "curve":
            self._hpstate[reg_id] = TemperatureCurve.from_wire(reg_id, value)
        elif reg_type == "switch":
            self._hpstate[reg_id] = int(value, 16) > 0
        elif reg_type == "timeprogram":
            self._hpstate[reg_id] = RemkoTimeProgramConverter.hex_to_timeprogram(value)
        elif reg_type == "sensor_el":
            if (
                reg_id not in self._reg_time
                or time.time() - self._reg_time[reg_id] > self._freq
            ):
                self._hpstate[reg_id] = int(value, 16) * 100
                self._reg_time[reg_id] = time.time()
        elif reg_type in (
            "sensor_en",
            "sensor_counter",
            "sensor_freq",
            "sensor_num",
            "sensor_num_signed",
            "sensor_percent_inp",
        ):
            confirmed_setting = self.is_hc1_setting(reg_name)
            if (
                confirmed_setting
                or reg_id not in self._reg_time
                or time.time() - self._reg_time[reg_id] > self._freq
            ):
                factor = register[FIELD_FACTOR]
                if factor == "" or factor is None:
                    factor = 1
                raw = int(value, 16)
                if reg_type == "sensor_num_signed" and raw >= 0x8000:
                    raw -= 0x10000
                decoded = raw * factor
                if confirmed_setting and not (
                    register[FIELD_MINVALUE] <= decoded <= register[FIELD_MAXVALUE]
                ):
                    raise ValueError("HK1 setting outside its register range")
                self._hpstate[reg_id] = decoded
                self._reg_time[reg_id] = time.time()
        elif reg_type in (
            "sensor_temp", "sensor_temp_inp", "sensor_fixed_temp_inp", "curve_reference"
        ):
            if (
                reg_type == "sensor_fixed_temp_inp"
                or reg_id not in self._reg_time
                or time.time() - self._reg_time[reg_id] > self._freq
            ):
                raw = int(value, 16)
                self._hpstate[reg_id] = (raw - 0x10000 if raw >= 0x8000 else raw) / 10.0
                self._reg_time[reg_id] = time.time()
        elif reg_type == "sensor_mode":
            raw = int(value, 16)
            if self._model == WKF_120_DUO and reg_id in WKF_120_DUO_MODE_VALUES:
                labels = WKF_120_DUO_MODE_VALUES[reg_id].get(raw)
                self._hpstate[reg_id] = labels[self._langid] if labels else raw
            else:
                self._hpstate[reg_id] = remko_reg_translation[f"opmode{raw}"][self._langid]
        elif reg_type == "select_input":
            self._hpstate[reg_id] = self._get_select_mode(reg_name, value)
        elif reg_type == "binary_sensor":
            self._hpstate[reg_id] = f"{int(value, 16):02X}"

    def _get_select_mode(self, reg_id: str, value: str) -> str | None:
        """Get select mode display name from register value."""
        int_value = int(value, 16)
        if reg_id in _HC1_MODE_NAMES:
            return _HC1_MODE_VALUES.get(int_value)

        mode_map = {
            "main_mode": f"mode{int_value}",
            "dhw_opmode": f"dhwopmode{int_value}",
            "timemode": f"timemode{int_value}",
            "user_profile": f"user_profile{int_value}",
        }
        mode = mode_map.get(reg_id, f"mode{int_value}")
        return remko_reg_translation[mode][self._langid]

    async def setup_mqtt(self) -> None:
        """Initialize MQTT subscriptions and watchdog."""
        if self._unsub_data is None or self._unsub_cmd is None:
            await self.remove_mqtt()
            try:
                self._unsub_data = await mqtt.async_subscribe(
                    self._hass, self._data_topic, self.message_received
                )
                self._unsub_cmd = await mqtt.async_subscribe(
                    self._hass, self._cmd_topic, self.message_received
                )
            except (Exception, asyncio.CancelledError):
                await self.remove_mqtt()
                raise
            await self.watchdog()

        await asyncio.sleep(_MQTT_SLEEP_DURATION)
        self._hass.bus.fire(f"{self._domain}_{self._id}_msg_rec_event", {})

    async def remove_mqtt(self) -> None:
        """Remove all MQTT subscriptions."""
        unsubs = [self._unsub_data, self._unsub_cmd, self._watchdog_unsub]
        for unsub in unsubs:
            if unsub is not None:
                try:
                    unsub()
                except (RuntimeError, ValueError) as e:
                    _LOGGER.debug("Error unsubscribing: %s", e)

        self._unsub_data = None
        self._unsub_cmd = None
        self._watchdog_unsub = None

    def _configure_efficiency(self, entry: ConfigEntry) -> None:
        """Start a fresh efficiency window when its electrical source changes."""
        power_sensor = (
            external_power_sensor(self._hass, entry) if self._model == WKF_120_DUO else None
        )
        if power_sensor == self._efficiency_power_sensor:
            return

        self._efficiency_power_sensor = power_sensor
        self.efficiency = (
            PowerEfficiencyHistory(self._hass, power_sensor)
            if power_sensor
            else EfficiencyHistory()
        )

    async def update_config(self, entry: ConfigEntry) -> None:
        """Update configuration from config entry."""
        await self.remove_mqtt()

        lang = entry.options.get(CONF_LANGUAGE, entry.data[CONF_LANGUAGE])
        self._langid = AVAILABLE_LANGUAGES.index(lang)

        mqtt_node = entry.options.get(CONF_MQTT_NODE, entry.data[CONF_MQTT_NODE])
        self._mqtt_base = mqtt_node + "/SMTID/"
        self._data_topic = self._mqtt_base + "HOST2CLIENT"
        self._cmd_topic = self._mqtt_base + "CLIENT2HOST"

        self._freq = entry.options.get(CONF_FREQ, entry.data[CONF_FREQ])

        self._model = entry.options.get(CONF_MODEL, entry.data.get(CONF_MODEL, "wkf"))
        self._remko_reg = get_remko_regs(self._model)
        self._configure_efficiency(entry)

        _LOGGER.debug(
            "Heat pump %s configured with MQTT node: %s, language: %s",
            self._id,
            mqtt_node,
            self._langid,
        )

        if self._model == WKF_120_DUO:
            await async_restore_recorded_history(
                self._hass, self._id, self.thermal_power, self.efficiency,
                self._efficiency_power_sensor,
            )
        await self.setup_mqtt()
        await self.mqtt_keep_alive()

    async def async_reset(self) -> bool:
        """Reset heat pump to default state."""
        return True

    def get_value(self, item: str) -> Any:
        """Get value for sensor."""
        res = self._hpstate.get(item)
        _LOGGER.debug("get_value(%s)=%s", item, res)
        return res

    def update_state(self, command: str, state_command: str) -> None:
        """Send MQTT message to heat pump."""
        _LOGGER.debug("update_state: %s %s", command, state_command)

    async def async_set_curve_point(self, reg_id: str, point: int, value: float) -> None:
        """Write one curve point and wait for the full curve to be echoed."""
        async with self._register_locks.setdefault(reg_id, asyncio.Lock()):
            current = self.get_value(reg_id)
            if not isinstance(current, TemperatureCurve):
                raise HomeAssistantError("Wait for the current curve to arrive from the heat pump.")

            try:
                new_curve = current.with_point(reg_id, point, value)
            except ValueError as err:
                raise HomeAssistantError(str(err)) from err
            old_point = current.start if point == 0 else current.end
            new_point = new_curve.start if point == 0 else new_curve.end
            if old_point == new_point:
                return

            payload = self._build_mqtt_payload(
                reg_id, "curve", self._reg_name[reg_id], new_curve.to_wire()
            )
            await self._async_publish_confirmed(reg_id, payload, new_curve)

    async def async_set_hc1_setting(self, reg_name: str, value: int | float) -> None:
        """Write a first mixed circuit setting with device confirmation."""
        if not self.is_hc1_setting(reg_name):
            raise HomeAssistantError("This setting is only available for the WKF 120 Duo.")

        register = self._remko_reg[reg_name]
        reg_id = register[FIELD_REGID]
        reg_type = register[FIELD_REGTYPE]
        lower, upper = register[FIELD_MINVALUE], register[FIELD_MAXVALUE]
        if not lower <= value <= upper or value % 1:
            raise HomeAssistantError(f"Enter a whole number between {lower:g} and {upper:g}.")
        expected = _HC1_MODE_VALUES[int(value)] if reg_name in _HC1_MODE_NAMES else value
        async with self._register_locks.setdefault(reg_id, asyncio.Lock()):
            current = self.get_value(reg_id)
            if current is None or current == "unknown":
                raise HomeAssistantError("Wait for the setting to arrive from the heat pump.")
            if current == expected:
                return

            payload = self._build_mqtt_payload(reg_id, reg_type, reg_name, value)
            await self._async_publish_confirmed(reg_id, payload, expected)

    async def async_set_duo_room_mode(self, option: str) -> None:
        """Set the WKF 120 Duo operating request and await the active register."""
        async with self._register_locks.setdefault("main_mode", asyncio.Lock()):
            reg_id = self.duo_room_mode_register
            options = self.duo_room_mode_options
            current = self.get_value(reg_id) if reg_id else None
            if reg_id is None or current not in options:
                raise HomeAssistantError("Wait for the current REMKO room climate mode.")
            if option not in options:
                raise HomeAssistantError("The REMKO controller does not offer this mode.")
            if current == option:
                return

            payload = json.dumps({"values": {reg_id: f"{options[option]:02X}"}})
            await self._async_publish_confirmed(
                reg_id, payload, option, invalidate_on_failure=False
            )
            if reg_id != self.duo_room_mode_register:
                raise HomeAssistantError("The REMKO room climate mode register changed. Try again.")

    async def async_set_hc1_timeprogram(self, reg_id: str, changes: dict) -> None:
        """Update selected days of a mixed-circuit schedule and await its reply."""
        if self._model != WKF_120_DUO or reg_id not in HK1_TIMEPROGRAM_REGISTERS:
            raise HomeAssistantError("This register is not an HK1 time program.")

        async with self._register_locks.setdefault(reg_id, asyncio.Lock()):
            current = self.get_value(reg_id)
            if not isinstance(current, dict):
                raise HomeAssistantError("Wait for the time program to arrive from the heat pump.")
            try:
                wire = RemkoTimeProgramConverter.encode_hk1_changes(current, changes)
            except ValueError as err:
                raise HomeAssistantError(str(err)) from err
            expected = RemkoTimeProgramConverter.hex_to_timeprogram(
                wire, weekdays=HK1_WIRE_WEEKDAYS
            )
            if expected == current:
                return

            payload = self._build_mqtt_payload(reg_id, "timeprogram", self._reg_name[reg_id], wire)
            await self._async_publish_confirmed(
                reg_id, payload, expected, invalidate_on_failure=False
            )

    async def _async_publish_confirmed(
        self,
        reg_id: str,
        payload: str,
        expected: TemperatureCurve | str | float | dict,
        *,
        invalidate_on_failure: bool = True,
    ) -> None:
        """Await the heat pump's readback of a serialized register write."""
        confirmed = asyncio.Event()
        self._pending_writes[reg_id] = (expected, confirmed)
        try:
            async with asyncio.timeout(_REGISTER_WRITE_TIMEOUT):
                await mqtt.async_publish(
                    self._hass, self._cmd_topic, payload, qos=2, retain=False
                )
                await confirmed.wait()
        except TimeoutError as err:
            raise HomeAssistantError(
                "The heat pump did not confirm the requested change."
            ) from err
        finally:
            self._pending_writes.pop(reg_id, None)
            if invalidate_on_failure and not confirmed.is_set():
                self._hpstate[reg_id] = None
                self._hass.bus.async_fire(f"{self._domain}_{self._id}_msg_rec_event", {})

    async def send_mqtt_reg(self, reg_name: str, value: Any) -> None:
        """Send register value to heat pump via MQTT."""
        if value is None:
            _LOGGER.error("Cannot send register - value is None: %s", reg_name)
            return

        reg_id = self._remko_reg[reg_name][0]
        reg_type = self._remko_reg[reg_name][1]
        if self._model == WKF_120_DUO and reg_id in DUO_READINGS:
            raise HomeAssistantError("This REMKO register is read-only.")
        if reg_id not in self._reg_name:
            _LOGGER.error("Unknown register: %s", reg_id)
            return

        _LOGGER.debug("Sending register: %s (type: %s)", reg_id, reg_type)

        payload = self._build_mqtt_payload(reg_id, reg_type, reg_name, value)

        _LOGGER.debug("MQTT topic: %s, payload: %s", self._cmd_topic, payload)

        self._hass.async_create_task(
            mqtt.async_publish(
                self._hass, self._cmd_topic, payload, qos=2, retain=False
            )
        )

        await asyncio.sleep(_MQTT_SLEEP_DURATION)
        self._hass.bus.fire(f"{self._domain}_{self._id}_msg_rec_event", {})

    def _build_mqtt_payload(
        self, reg_id: str, reg_type: str, reg_name: str, value: Any
    ) -> str:
        """Build MQTT payload based on reg_type."""
        if reg_type == "timeprogram":
            return json.dumps({"values": {reg_id: value}})
        if reg_type in ("sensor_temp_inp", "sensor_fixed_temp_inp"):
            hex_str = f"{round(value * 10) & 0xFFFF:04X}"
            return json.dumps({"values": {reg_id: hex_str}})
        if reg_type == "sensor_percent_inp":
            hex_str = f"{round(value) & 0xFFFF:04X}"
            return json.dumps({"values": {reg_id: hex_str}})

        if reg_type == "select_input":
            int_value = int(value) + (1 if reg_name == "main_mode" else 0)
            return json.dumps({"values": {reg_id: str(int_value).zfill(2)}})
        if reg_type in ("switch", "action"):
            hex_str = hex(int(value))[2:].zfill(2)
            return json.dumps({"values": {reg_id: hex_str}})

        return json.dumps({"values": {reg_id: value}})

    async def mqtt_keep_alive(self) -> None:
        """Send keep-alive message to heat pump."""
        if time.time() - self._keep_alive_delay < _KEEP_ALIVE_INTERVAL:
            return

        self._keep_alive_delay = time.time()
        query_list = (
            [int(act) for act in self._active_regs] if self._active_regs else []
        )

        payload = json.dumps(
            {
                "FORCE_RESPONSE": True,
                "query_list": query_list,
            }
        )

        _LOGGER.debug("Sending keep-alive message to heat pump")

        self._hass.async_create_task(
            mqtt.async_publish(
                self._hass, self._cmd_topic, payload, qos=2, retain=False
            )
        )

    async def watchdog(self) -> None:
        """Monitor MQTT connection, trigger keep-alive when needed and check for entity registry changes."""

        @callback
        def _check(now) -> None:
            """Check if keep-alive is needed."""
            if time.time() - self._last_time >= _WATCHDOG_TIMEOUT:
                _LOGGER.debug("No MQTT message for 5 minutes, triggering keep-alive")
                self._hass.async_create_task(self.mqtt_keep_alive())

            self._hass.async_create_task(self.build_query_list(self._hass))

        self._watchdog_unsub = async_track_time_interval(
            self._hass, _check, _WATCHDOG_CHECK_INTERVAL
        )
