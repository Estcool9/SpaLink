from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.loader import async_get_integration
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import AUTH_ACCOUNT, AUTH_LEGACY, CONF_AUTH_METHOD, CONF_USE_LOCAL_LAN, DOMAIN, supports_local_lan
from .local_api import BestwayLocalAPI
from .spa_api import (
    BestwayAccountAPI,
    BestwayApiError,
    BestwayAuthError,
    BestwaySpaAPI,
    authenticate,
)

_LOGGER = logging.getLogger(__name__)
PLATFORMS = ["switch", "number", "sensor", "climate", "select"]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Bestway Spa, preferring local Gizwits LAN control when available."""
    session = async_get_clientsession(hass)
    api = None

    if entry.data.get(CONF_AUTH_METHOD, AUTH_LEGACY) == AUTH_ACCOUNT:
        # The account entry already stores the device MAC. Try the local GAgent
        # protocol first: it avoids regional/cloud login failures and keeps
        # working even if Bestway's account gateway is unavailable.
        if entry.options.get(CONF_USE_LOCAL_LAN, entry.data.get(CONF_USE_LOCAL_LAN, False)) and entry.data.get("mac") and supports_local_lan(entry.data.get("product_key")):
            local_api = BestwayLocalAPI(entry.data)
            try:
                await local_api.get_status()
            except Exception as err:
                _LOGGER.debug("Bestway local LAN setup unavailable; trying cloud account: %s", err)
            else:
                api = local_api
                _LOGGER.info("Bestway Hydrojet Pro connected through the local LAN protocol")

        if api is None:
            api = BestwayAccountAPI(session, entry.data)
            try:
                await api.login()
            except BestwayAuthError as err:
                raise ConfigEntryAuthFailed(str(err)) from err
            except BestwayApiError as err:
                raise ConfigEntryNotReady(str(err)) from err
    else:
        token = await authenticate(session, entry.data)
        if not token:
            _LOGGER.error("Authentication failed: no Bestway token returned")
            return False
        api = BestwaySpaAPI(session, {**entry.data, "token": token})

    async def async_update_data():
        try:
            status = await api.get_status()
            if not getattr(api, "is_local", False):
                status["connect_type"] = "Cloud (Bestway Connect)" if isinstance(api, BestwayAccountAPI) else "Cloud (legacy)"
            return status
        except BestwayAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except Exception as err:
            raise UpdateFailed(f"Error fetching spa data: {err}") from err

    coordinator = DataUpdateCoordinator(
        hass,
        _LOGGER,
        name="Bestway Spa",
        update_method=async_update_data,
        update_interval=timedelta(seconds=30 if getattr(api, "is_local", False) else 60),
    )

    await coordinator.async_config_entry_first_refresh()

    if not coordinator.last_update_success:
        return False

    integration = await async_get_integration(hass, DOMAIN)
    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN]["manifest_version"] = integration.version
    hass.data[DOMAIN][entry.entry_id] = {
        "api": api,
        "coordinator": coordinator,
        "device_info": _device_info(entry, integration.version),
    }

    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload the Bestway Spa entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)
    return unload_ok


async def _async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Apply option changes to the running integration."""
    await hass.config_entries.async_reload(entry.entry_id)


REMINDER_KEYS = {"filter_last_change", "chlorine_last_add"}
SENSOR_KEYS = {"water_temperature", "is_online", "temperature_unit", "warning", "error_code", "hydrojet_state", "connect_type", "wifi_version", "ota_status", "mcu_version", "trd_version"}


def _device_info(entry, version):
    """Use a single device identity for every platform and a stable display name."""
    return {
        "identifiers": {(DOMAIN, entry.entry_id)},
        "name": entry.title,
        "manufacturer": "Bestway",
        "model": "Hydrojet Pro" if supports_local_lan(entry.data.get("product_key")) else "Smart Spa",
        "sw_version": version,
    }


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Merge beta.1's two devices, preserving existing sensor entity IDs."""
    if entry.version > 2:
        return False
    if entry.version == 2:
        return True
    registry = er.async_get(hass)
    devices = dr.async_get(hass)
    entities = er.async_entries_for_config_entry(registry, entry.entry_id)
    old_device_ids = {entity.device_id for entity in entities if entity.device_id}
    target = devices.async_get_or_create(config_entry_id=entry.entry_id, **_device_info(entry, "0.1.0-beta.2"))
    for entity in entities:
        if entity.platform != DOMAIN:
            continue
        key = entity.translation_key
        if key in REMINDER_KEYS and entity.domain in ("sensor", "button"):
            registry.async_remove(entity.entity_id)
            continue
        changes = {"device_id": target.id}
        if entity.domain == "sensor" and key in SENSOR_KEYS:
            uid = f"{entry.entry_id}_{key}"
            existing = registry.async_get_entity_id("sensor", DOMAIN, uid)
            if existing is None or existing == entity.entity_id:
                changes["new_unique_id"] = uid
            else:
                _LOGGER.warning("SpaLink migration found a duplicate sensor; keeping both registry records")
                continue
        registry.async_update_entity(entity.entity_id, **changes)
    for old_id in old_device_ids - {target.id}:
        old = devices.async_get(old_id)
        if not old or er.async_entries_for_device(registry, old_id, include_disabled_entities=True):
            continue
        if set(old.config_entries) != {entry.entry_id}:
            continue
        if target.area_id is None and old.area_id is not None:
            target = devices.async_update_device(target.id, area_id=old.area_id)
        if target.name_by_user is None and old.name_by_user is not None:
            target = devices.async_update_device(target.id, name_by_user=old.name_by_user)
        devices.async_remove_device(old_id)
    hass.config_entries.async_update_entry(entry, version=2)
    return True
