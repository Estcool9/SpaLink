"""A read-only refresh button (no maintenance reminders)."""
from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .const import DOMAIN

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([SpaLinkRefresh(hass.data[DOMAIN][entry.entry_id]["coordinator"], entry.entry_id)])

class SpaLinkRefresh(CoordinatorEntity, ButtonEntity):
    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_translation_key = "refresh"
    _attr_icon = "mdi:refresh"

    def __init__(self, coordinator, entry_id):
        super().__init__(coordinator)
        self._entry_id = entry_id
        self._attr_unique_id = f"{entry_id}_refresh"

    @property
    def device_info(self):
        return self.hass.data[DOMAIN][self._entry_id]["device_info"]

    @property
    def available(self):
        return True

    async def async_press(self):
        await self.coordinator.async_request_refresh()
