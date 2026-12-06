from homeassistant.const import EntityCategory, UnitOfTemperature
from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .const import DOMAIN

SENSOR_TYPES = [
    ("water_temperature", "Water Temperature"),
    ("is_online", "Connection Status"),
    ("temperature_unit", "Temperature Unit"),
    ("warning", "Warning"),
    ("error_code", "Error Code"),
    ("hydrojet_state", "Hydrojet"),
    ("connect_type", "Connection Type"),
    ("wifi_version", "WiFi Version"),
    ("ota_status", "OTA Status"),
    ("mcu_version", "MCU Version"),
    ("trd_version", "TRD Version")
]

async def async_setup_entry(hass, entry, async_add_entities):
    data = hass.data[DOMAIN][entry.entry_id]
    coordinator = data["coordinator"]
    device_id = entry.entry_id
    sensors = [
        BestwaySpaSensor(coordinator, key, name, entry.title, device_id)
        for key, name in SENSOR_TYPES
    ]
    async_add_entities(sensors)

class BestwaySpaSensor(CoordinatorEntity, SensorEntity):
    has_entity_name = True
    def __init__(self, coordinator, key, name, title, device_id):
        super().__init__(coordinator)
        self._key = key
        self._attr_translation_key = key
        self._attr_translation_placeholders = {"name": f"{title} {name}"}
        self._attr_unique_id = f"{device_id}_{key}"
        self._device_id = device_id

        if self._key not in ("water_temperature", "hydrojet_state"):
            self._attr_entity_category = EntityCategory.DIAGNOSTIC

        # enable long-term statistics for water temperature
        if self._key == "water_temperature":
            self._attr_device_class = "temperature"
            self._attr_state_class = "measurement"

    @property
    def device_info(self):
        return self.hass.data[DOMAIN][self._device_id]["device_info"]

    @property
    def native_value(self):
        if self._key == "temperature_unit":
            raw = self.coordinator.data.get("temperature_unit", 1)
            return UnitOfTemperature.FAHRENHEIT if raw == 0 else UnitOfTemperature.CELSIUS
        return self.coordinator.data.get(self._key)

    @property
    def native_unit_of_measurement(self):
        if self._key == "water_temperature":
            unit_code = self.coordinator.data.get("temperature_unit", 1)
            return UnitOfTemperature.FAHRENHEIT if unit_code == 0 else UnitOfTemperature.CELSIUS
        return None
