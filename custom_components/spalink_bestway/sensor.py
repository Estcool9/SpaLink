"""Only useful diagnostic sensors; temperature belongs to the thermostat."""
from homeassistant.const import EntityCategory, UnitOfTime
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .const import DOMAIN

SENSOR_TYPES = {
    "is_online": "mdi:lan-connect",
    "error_code": "mdi:alert-circle-outline",
    "connect_type": "mdi:lan",
    "latency_ms": "mdi:timer-outline",
    "last_successful_poll": "mdi:clock-check-outline",
}

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities([SpaLinkDiagnosticSensor(coordinator, entry.entry_id, key) for key in SENSOR_TYPES])

class SpaLinkDiagnosticSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator, device_id, key):
        super().__init__(coordinator)
        self._key = key
        self._device_id = device_id
        self._attr_translation_key = key
        self._attr_unique_id = f"{device_id}_{key}"
        self._attr_icon = SENSOR_TYPES[key]
        if key == "is_online":
            self._attr_device_class = SensorDeviceClass.ENUM
            self._attr_options = ["reachable", "unreachable", "device_offline", "lan_unavailable"]
        elif key == "latency_ms":
            self._attr_device_class = SensorDeviceClass.DURATION
            self._attr_native_unit_of_measurement = UnitOfTime.MILLISECONDS
            self._attr_state_class = SensorStateClass.MEASUREMENT
        elif key == "last_successful_poll":
            self._attr_device_class = SensorDeviceClass.TIMESTAMP

    @property
    def device_info(self):
        return self.hass.data[DOMAIN][self._device_id]["device_info"]

    @property
    def available(self):
        # Show communication failure rather than making its indicator disappear.
        if self._key in ("is_online", "connect_type", "last_successful_poll", "latency_ms"):
            return True
        return super().available

    @property
    def native_value(self):
        data = self.coordinator.data or {}
        if self._key == "is_online":
            if not self.coordinator.last_update_success:
                return "unreachable"
            if getattr(self.coordinator.api, "prefers_lan", False) is True and not self.coordinator.api.is_local:
                return "lan_unavailable"
            if data.get("is_online") is False:
                return "device_offline"
            return "reachable"
        if self._key == "connect_type":
            return self.coordinator.transport
        return data.get(self._key)

    @property
    def extra_state_attributes(self):
        if self._key == "error_code":
            warning = (self.coordinator.data or {}).get("warning")
            return {"warning": warning} if warning not in (None, "", 0, False) else {}
        return {}
