"""Opt-in, allowlisted diagnostics without account data or network identifiers."""
from .const import DOMAIN

SAFE_FIELDS = ("connect_type", "latency_ms", "last_successful_poll", "error_code", "warning", "wifi_version", "mcu_version", "trd_version", "ota_status", "temperature_unit", "heater_state", "filter_state", "wave_state", "is_online")

async def async_get_config_entry_diagnostics(hass, entry):
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    status = coordinator.data or {}
    result = {k: status[k] for k in SAFE_FIELDS if isinstance(status.get(k), (str, int, float, bool)) or k == "last_successful_poll" and status.get(k) is not None}
    if result.get("last_successful_poll"):
        result["last_successful_poll"] = result["last_successful_poll"].isoformat()
    return {"backend": coordinator.transport, "last_update_success": coordinator.last_update_success, "status": result}
