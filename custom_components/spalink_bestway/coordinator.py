"""One coordinator for polling, telemetry and confirmed commands."""
from datetime import timedelta
import asyncio
import logging
import time

from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .spa_api import BestwayAccountAPI, BestwayAuthError
from .const import DOMAIN, poll_interval

_LOGGER = logging.getLogger(__name__)
STATUS_KEYS = ("power_state", "heater_state", "filter_state", "wave_state", "hydrojet_state", "water_temperature", "temperature_setting")
METRIC_KEYS = ("latency_ms", "last_successful_poll")


def matches_state(key, requested, status):
    """Never interpret missing or malformed data as a confirmed OFF."""
    actual = status.get(key)
    if actual is None:
        return False
    try:
        if key in ("heater_state", "filter_state", "power_state", "hydrojet_state"):
            return bool(int(actual)) == bool(int(requested))
        return float(actual) == float(requested)
    except (TypeError, ValueError):
        return False


def controls_available(coordinator):
    """Do not offer or send commands to an explicitly offline spa."""
    return (
        coordinator.last_update_success
        and (getattr(coordinator, "data", None) or {}).get("is_online") is not False
        and getattr(coordinator.api, "control_available", True) is not False
    )


class SpaLinkCoordinator(DataUpdateCoordinator):
    """Measure successful status requests and serialize actuator commands."""

    def __init__(self, hass, entry, api):
        self.api = api
        self.command_lock = asyncio.Lock()
        self.io_lock = asyncio.Lock()
        self.transport = api.transport if getattr(api, "prefers_lan", False) is True else ("LAN (Gizwits)" if getattr(api, "is_local", False) else ("Cloud (Bestway Connect)" if isinstance(api, BestwayAccountAPI) else "Cloud (legacy)"))
        super().__init__(hass, _LOGGER, config_entry=entry, name="SpaLink", update_interval=timedelta(seconds=poll_interval(entry.options, getattr(api, "is_local", False) is True or getattr(api, "prefers_lan", False) is True)))

    async def _async_update_data(self):
        async with self.io_lock:
            return await self._async_poll_locked()

    async def _async_poll_locked(self):
        start = time.monotonic()
        try:
            status = await self.api.get_status()
            if getattr(self.api, "prefers_lan", False) is True:
                self.transport = self.api.transport
            if not isinstance(status, dict) or not any(status.get(k) is not None for k in STATUS_KEYS):
                raise UpdateFailed("No usable spa status was returned")
            return {**status, "connect_type": self.transport, "latency_ms": round((time.monotonic()-start)*1000), "last_successful_poll": dt_util.utcnow()}
        except BestwayAuthError as err:
            raise ConfigEntryAuthFailed("Bestway account authentication failed") from err
        except UpdateFailed:
            raise
        except Exception as err:
            if getattr(self.api, "prefers_lan", False) is True:
                self.transport = self.api.transport
            raise UpdateFailed(f"SpaLink status request failed ({type(err).__name__})") from err

    async def async_command(self, key, value, *, verify=None):
        """Send a single command and confirm it; never retry an uncertain write."""
        async with self.command_lock:
            await self._async_command_locked(key, value, verify=verify)

    async def _async_command_locked(self, key, value, *, verify=None):
        check = verify or (lambda data: matches_state(key, value, data))
        async with self.io_lock:
            if not controls_available(self):
                raise HomeAssistantError(translation_domain=DOMAIN, translation_key="control_unavailable")
            try:
                result = await self.api.set_state(key, value)
            except Exception as err:
                self._mark_command_uncertain()
                raise HomeAssistantError(translation_domain=DOMAIN, translation_key="command_failed", translation_placeholders={"command": key}) from err
            if result is False or result is None:
                self._mark_command_uncertain()
                raise HomeAssistantError(translation_domain=DOMAIN, translation_key="command_unconfirmed", translation_placeholders={"command": key})
            if getattr(self.api, "writes_are_local", False) is True or getattr(self.api, "is_local", False):
                if not isinstance(result, dict) or not check(result):
                    self._mark_command_uncertain()
                    raise HomeAssistantError(translation_domain=DOMAIN, translation_key="command_unconfirmed", translation_placeholders={"command": key})
                metrics = {k: self.data[k] for k in METRIC_KEYS if self.data and k in self.data}
                if getattr(self.api, "prefers_lan", False) is True:
                    self.transport = self.api.transport
                self.async_set_updated_data({**result, **metrics, "connect_type": self.transport})
                return
        # Cloud may lag. Only retry status reads, never the command itself.
        for delay in (1, 2, 4):
            await asyncio.sleep(delay)
            await self.async_refresh()
            if self.last_update_success and check(self.data or {}):
                return
        raise HomeAssistantError(translation_domain=DOMAIN, translation_key="command_unconfirmed", translation_placeholders={"command": key})

    def _mark_command_uncertain(self):
        """Disable controls until a new successful poll verifies connectivity."""
        if getattr(self.api, "prefers_lan", False) is True:
            self.transport = self.api.transport
        self.async_set_update_error(UpdateFailed("Command outcome uncertain; awaiting fresh status"))
