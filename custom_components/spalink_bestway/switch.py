import logging

from homeassistant.components.switch import SwitchEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .coordinator import controls_available
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

SWITCH_TYPES = [
    ("power_state", "Spa Power"),
    ("filter_state", "Filter"),
    ("hydrojet_state", "Hydrojet"),
]


async def async_setup_entry(hass, entry, async_add_entities):
    data = hass.data[DOMAIN][entry.entry_id]
    coordinator = data["coordinator"]
    api = data["api"]
    device_id = entry.entry_id
    async_add_entities([
        BestwaySpaSwitch(coordinator, api, key, name, entry.title, device_id)
        for key, name in SWITCH_TYPES
    ])


class BestwaySpaSwitch(CoordinatorEntity, SwitchEntity):
    has_entity_name = True

    def __init__(self, coordinator, api, key, name, title, device_id):
        super().__init__(coordinator)
        self._api = api
        self._key = key
        self._attr_translation_key = key
        self._attr_translation_placeholders = {"name": f"{title} {name}"}
        self._attr_unique_id = f"{device_id}_{key}"
        self._device_id = device_id
        self._attr_icon = {"power_state": "mdi:power", "filter_state": "mdi:filter-variant", "hydrojet_state": "mdi:water-pump"}[key]

    @property
    def device_info(self):
        return self.hass.data[DOMAIN][self._device_id]["device_info"]

    @property
    def is_on(self):
        state = (self.coordinator.data or {}).get(self._key)
        if state is None:
            return None
        try:
            return bool(int(state))
        except (TypeError, ValueError):
            return None

    @property
    def available(self):
        return super().available and controls_available(self.coordinator) and (self.coordinator.data or {}).get(self._key) is not None

    async def _set_switch_state(self, requested: int) -> None:
        await self.coordinator.async_command(self._key, requested)

    async def async_turn_on(self):
        await self._set_switch_state(1)

    async def async_turn_off(self):
        await self._set_switch_state(0)
