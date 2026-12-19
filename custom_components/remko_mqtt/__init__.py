"""Remko MQTT custom integration."""

import logging
from pathlib import Path
from typing import Any

from aiohttp import web
import voluptuous as vol

from homeassistant.auth.permissions.const import POLICY_CONTROL
from homeassistant.components.http import HomeAssistantView
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import Event, HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError, Unauthorized
from homeassistant.helpers import config_validation as cv, entity_registry as er

from .const import CONF_ID, DOMAIN
from .duo_readings import duo_reading_key
from .heatpump import HeatPump
from .remko_regs import FIELD_REGTYPE, get_remko_regs
from .timeprogram_converter import HK1_TIMEPROGRAM_REGISTERS

_LOGGER = logging.getLogger(__name__)


PLATFORMS = [
    "binary_sensor",
    "button",
    "number",
    "select",
    "sensor",
    "switch",
]


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Set up Remko-MQTT integration."""
    _LOGGER.info("Set up Remko-MQTT integration")
    if hass.http is not None:
        hass.http.register_view(RemkoCurveCardView)
        hass.http.register_view(RemkoTimeprogramCardView)
    hass.data.setdefault(DOMAIN, RemkoWorker(hass))

    async def handle_update_timeprogram(call: ServiceCall) -> None:
        await _async_update_timeprogram(hass, call)

    hass.services.async_register(
        DOMAIN,
        "update_timeprogram",
        handle_update_timeprogram,
        schema=vol.Schema(
            {vol.Required("entity_id"): cv.entity_id, vol.Required("timeprogram"): dict}
        ),
    )
    return True


class RemkoCardView(HomeAssistantView):
    """Serve a bundled dashboard module at a fixed URL."""

    requires_auth = False

    async def get(self, _request: web.Request) -> web.FileResponse:
        """Return the installed dashboard module."""
        return web.FileResponse(
            Path(__file__).with_name(self.url.rsplit("/", 1)[-1]),
            headers={"Cache-Control": "no-store", "Content-Type": "text/javascript"},
        )


class RemkoCurveCardView(RemkoCardView):
    """Serve the curve editor."""

    url = f"/{DOMAIN}/remko_curve_card.js"
    name = f"{DOMAIN}:curve-card"


class RemkoTimeprogramCardView(RemkoCardView):
    """Serve the time program editor."""

    url = f"/{DOMAIN}/remko_timeprogram_card.js"
    name = f"{DOMAIN}:timeprogram-card"


async def _async_update_timeprogram(hass: HomeAssistant, call: ServiceCall) -> None:
    """Dispatch an edit to the integration entry that owns the selected sensor."""
    entity_id = call.data["entity_id"]
    entity = hass.states.get(entity_id)
    registry = er.async_get(hass)
    entry = registry.async_get(entity_id)
    if entity is None or entry is None or entry.platform != DOMAIN or entry.disabled:
        raise HomeAssistantError("Select an enabled REMKO time program sensor.")

    if call.context.user_id is not None:
        user = await hass.auth.async_get_user(call.context.user_id)
        if user is None or not user.permissions.check_entity(entity_id, POLICY_CONTROL):
            raise Unauthorized(
                context=call.context, entity_id=entity_id, permission=POLICY_CONTROL
            )

    config = (
        hass.config_entries.async_get_entry(entry.config_entry_id)
        if entry.config_entry_id
        else None
    )
    worker = hass.data.get(DOMAIN)
    heatpump = worker.get_heatpump(config.data[CONF_ID]) if config and worker else None
    if heatpump is None:
        raise HomeAssistantError("The REMKO integration entry is not loaded.")

    program = call.data["timeprogram"]
    for code in HK1_TIMEPROGRAM_REGISTERS:
        if entry.unique_id == f"{heatpump.id}_{duo_reading_key(code)}":
            await heatpump.async_set_hc1_timeprogram(code, program)
            return

    # Existing DHW and unmixed-circuit sensors still use the original service event.
    if not any(
        entry.unique_id == f"{heatpump.id}_{name}" and data[FIELD_REGTYPE] == "timeprogram"
        for name, data in get_remko_regs(heatpump.model).items()
    ):
        raise HomeAssistantError("Select an enabled REMKO time program sensor.")
    hass.bus.async_fire(
        f"{DOMAIN}_timeprogram_updated",
        {
            "entity_id": entity_id,
            "timeprogram": program,
            "attributes": {**entity.attributes, "timeprogram": program},
        },
    )


async def async_migrate_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> bool:
    """Migrate configuration entry if needed."""
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up component from a config entry."""
    _LOGGER.info("Set up Remko-MQTT integration entry %s", entry.data[CONF_ID])

    # One common RemkoWorker serves all HeatPump objects
    worker = hass.data.setdefault(DOMAIN, RemkoWorker(hass))

    # add new heatpump to worker
    heatpump = await worker.add_entry(entry)

    # Register update listener and ensure it is cleaned up on unload
    unload_update_listener = entry.add_update_listener(reload_entry)
    entry.async_on_unload(unload_update_listener)

    async def handle_hass_started(_event: Event) -> None:
        await hass.async_create_task(heatpump.setup_mqtt())

    # Load the platforms for heatpump
    hass.async_create_task(
        hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    )

    if hass.is_running:
        # Immediately start MQTT setup if HA already running
        await hass.async_create_task(heatpump.setup_mqtt())
    else:
        # Wait for hass to start and then setup mqtt
        entry.async_on_unload(
            hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, handle_hass_started)
        )

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        worker: RemkoWorker = hass.data[DOMAIN]
        await worker.remove_entry(entry)
        if worker.is_idle():
            # also remove worker if not used by any entry any more
            hass.data.pop(DOMAIN, None)

    return unload_ok


async def reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload config entry when options change."""
    if DOMAIN in hass.data:
        await hass.config_entries.async_reload(entry.entry_id)


class RemkoWorker:
    """Worker object. Stored in hass.data."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialize the instance."""
        self._hass = hass
        self._heatpumps: dict[str, Any] = {}
        self._worker = True

    @property
    def worker(self) -> bool:
        """Return worker status."""
        return self._worker

    @property
    def heatpumps(self) -> dict:
        """Return all heat pump instances."""
        return self._heatpumps

    def get_heatpump(self, heatpump_id: str) -> HeatPump | None:
        """Return heat pump instance by ID."""
        return self._heatpumps.get(heatpump_id)

    async def add_entry(self, config_entry: ConfigEntry) -> HeatPump:
        """Add entry and create HeatPump instance."""
        heatpump = HeatPump(self._hass, config_entry)
        await heatpump.update_config(config_entry)
        self._heatpumps[config_entry.data[CONF_ID]] = heatpump
        self._hass.bus.fire(
            f"{DOMAIN}_changed",
            {"action": "add", "heatpump": config_entry.data[CONF_ID]},
        )
        return heatpump

    async def remove_entry(self, config_entry: ConfigEntry) -> None:
        """Remove the heat pump and its subscriptions."""
        heatpump_id = config_entry.data[CONF_ID]
        heatpump = self._heatpumps.pop(heatpump_id, None)
        if heatpump is not None:
            await heatpump.remove_mqtt()
        self._hass.bus.fire(
            f"{DOMAIN}_changed",
            {"action": "remove", "heatpump": heatpump_id},
        )

    async def update_heatpump_entry(self, config_entry: ConfigEntry) -> None:
        """Update heatpump configuration and restart MQTT setup."""
        hp = self._heatpumps.get(config_entry.data[CONF_ID])
        if not hp:
            return
        await hp.update_config(config_entry)
        await self._hass.async_create_task(hp.setup_mqtt())

    def is_idle(self) -> bool:
        """Return whether the worker has no active heat pumps."""
        return not bool(self._heatpumps)
