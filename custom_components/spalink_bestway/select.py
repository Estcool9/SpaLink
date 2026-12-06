import logging

from homeassistant.components.select import SelectEntity
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .const import DOMAIN, supports_local_lan

_LOGGER = logging.getLogger(__name__)
OPTIONS = ["Off", "L1", "L2"]


async def async_setup_entry(hass, entry, async_add_entities):
    data = hass.data[DOMAIN][entry.entry_id]
    coordinator = data["coordinator"]
    api = data["api"]
    device_id = entry.entry_id
    async_add_entities([BestwaySpaBubbleSelect(coordinator, api, entry.title, device_id)])


class BestwaySpaBubbleSelect(CoordinatorEntity, SelectEntity):
    has_entity_name = True
    _attr_options = OPTIONS
    _attr_icon = "mdi:chart-bubble"

    def __init__(self, coordinator, api, title, device_id):
        super().__init__(coordinator)
        self._api = api
        self._attr_translation_key = "bubble_mode"
        self._attr_translation_placeholders = {"name": f"{title} Bubbles"}
        self._attr_unique_id = f"{device_id}_bubble_mode"
        self._device_id = device_id

    @property
    def device_info(self):
        return self.hass.data[DOMAIN][self._device_id]["device_info"]

    def _direct_levels(self):
        return getattr(self._api, "is_local", False) or (getattr(self._api, "v01", False) and supports_local_lan(getattr(self._api, "product_key", None)))

    def _option(self, status):
        value = status.get("wave_state")
        if value is None:
            return None
        try:
            value = int(value)
        except (TypeError, ValueError):
            return None
        if value == 0:
            return "Off"
        if self._direct_levels():
            return "L1" if value <= 40 else "L2"
        return "L1" if value == 100 else "L2"

    @property
    def current_option(self):
        return self._option(self.coordinator.data or {})

    async def async_select_option(self, option: str):
        if option not in OPTIONS:
            raise HomeAssistantError("Unsupported bubble mode")
        if self._direct_levels():
            await self.coordinator.async_command("wave_state", {"Off": 0, "L1": 40, "L2": 100}[option])
            return
        # Legacy step-based controller: confirm each transition before the next.
        async with self.coordinator.command_lock:
            if self.current_option == option:
                return
            if self.current_option != "Off":
                await self.coordinator._async_command_locked("wave_state", 0, verify=lambda d: self._option(d) == "Off")
            if option != "Off":
                await self.coordinator._async_command_locked("wave_state", 1, verify=lambda d: self._option(d) == "L1")
            if option == "L2":
                await self.coordinator._async_command_locked("wave_state", 1, verify=lambda d: self._option(d) == "L2")
