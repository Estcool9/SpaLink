import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.components import network
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.loader import async_get_integration
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from .coordinator import SpaLinkCoordinator
from .adaptive_api import PreferredLanAPI

from .const import AUTH_ACCOUNT, AUTH_LEGACY, AUTH_LOCAL, CONF_AUTH_METHOD, CONF_USE_LOCAL_LAN, CONF_CLOUD_FALLBACK, DOMAIN, supports_local_lan
from .local_api import BestwayLocalAPI
from .discovery import broadcast_targets
from .spa_api import (
    BestwayAccountAPI,
    BestwayApiError,
    BestwayAuthError,
    BestwaySpaAPI,
    authenticate,
)

_LOGGER = logging.getLogger(__name__)
PLATFORMS = ["switch", "sensor", "climate", "select", "button"]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Bestway Spa, preferring local Gizwits LAN control when available."""
    auth = entry.data.get(CONF_AUTH_METHOD, AUTH_LEGACY)
    if auth == AUTH_LOCAL:
        if not supports_local_lan(entry.data.get("product_key")):
            raise ConfigEntryNotReady("Unsupported local spa model")
        broadcasts = broadcast_targets(await network.async_get_adapters(hass))
        api = BestwayLocalAPI(entry.data, broadcasts=broadcasts, require_identity=True)
    elif auth == AUTH_ACCOUNT:
        session = async_get_clientsession(hass)
        cloud_api = BestwayAccountAPI(session, entry.data)
        if entry.options.get(CONF_USE_LOCAL_LAN, entry.data.get(CONF_USE_LOCAL_LAN, False)) and entry.data.get("mac") and supports_local_lan(entry.data.get("product_key")):
            api = PreferredLanAPI(BestwayLocalAPI(entry.data), cloud_api, allow_cloud_fallback=entry.options.get(CONF_CLOUD_FALLBACK, True))
        else:
            api = cloud_api
            try:
                await api.login()
            except BestwayAuthError as err:
                raise ConfigEntryAuthFailed(str(err)) from err
            except BestwayApiError as err:
                raise ConfigEntryNotReady(str(err)) from err
    else:
        session = async_get_clientsession(hass)
        token = await authenticate(session, entry.data)
        if not token:
            _LOGGER.error("Authentication failed: no Bestway token returned")
            return False
        api = BestwaySpaAPI(session, {**entry.data, "token": token})

    coordinator = SpaLinkCoordinator(hass, entry, api)

    await coordinator.async_config_entry_first_refresh()

    if not coordinator.last_update_success:
        return False

    integration = await async_get_integration(hass, DOMAIN)
    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN]["manifest_version"] = integration.version
    hass.data[DOMAIN][entry.entry_id] = {
        "api": api,
        "coordinator": coordinator,
        "device_info": _device_info(entry, coordinator.data),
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
REMOVED = {("switch", "heater_state"), ("switch", "wave_state"), ("number", "temperature_setting"), *(("sensor", key) for key in ("water_temperature", "hydrojet_state", "temperature_unit", "warning", "wifi_version", "ota_status", "mcu_version", "trd_version"))}
SENSOR_KEYS = {"is_online", "error_code", "connect_type", "latency_ms", "last_successful_poll"}


def _device_info(entry, status=None):
    """Use a single device identity for every platform and a stable display name."""
    info = {
        "identifiers": {(DOMAIN, entry.entry_id)},
        "name": entry.title,
        "manufacturer": "Bestway",
        "model": "Hydrojet Pro" if supports_local_lan(entry.data.get("product_key")) else "Smart Spa",
    }
    if status and status.get("mcu_version"):
        info["sw_version"] = str(status["mcu_version"])
    return info


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Merge old devices and remove redundant entities without renaming survivors."""
    if entry.version > 3:
        return False
    if entry.version == 3:
        return True
    registry = er.async_get(hass)
    devices = dr.async_get(hass)
    entities = er.async_entries_for_config_entry(registry, entry.entry_id)
    old_device_ids = {entity.device_id for entity in entities if entity.device_id}
    target = devices.async_get_or_create(config_entry_id=entry.entry_id, **_device_info(entry))
    for entity in entities:
        if entity.platform != DOMAIN:
            continue
        key = entity.translation_key
        if (key in REMINDER_KEYS and entity.domain in ("sensor", "button")) or (entity.domain, key) in REMOVED:
            registry.async_remove(entity.entity_id)
            continue
        changes = {"device_id": target.id}
        if entity.domain == "sensor" and key in SENSOR_KEYS:
            uid = f"{entry.entry_id}_{key}"
            existing = registry.async_get_entity_id("sensor", DOMAIN, uid)
            if existing is None:
                changes["new_unique_id"] = uid
            elif existing != entity.entity_id:
                _LOGGER.warning("SpaLink migration found a duplicate sensor; keeping both registry records")
                continue
        registry.async_update_entity(entity.entity_id, **changes)
    for old_id in old_device_ids - {target.id}:
        old = devices.async_get(old_id)
        if not old or er.async_entries_for_device(registry, old_id, include_disabled_entities=True):
            continue
        if old.config_entry_id != entry.entry_id:
            continue
        if target.area_id is None and old.area_id is not None:
            target = devices.async_update_device(target.id, area_id=old.area_id)
        if target.name_by_user is None and old.name_by_user is not None:
            target = devices.async_update_device(target.id, name_by_user=old.name_by_user)
        devices.async_remove_device(old_id)
    # beta.2 incorrectly stored the integration release as hardware firmware.
    devices.async_update_device(target.id, sw_version=None)
    hass.config_entries.async_update_entry(entry, version=3)
    return True
