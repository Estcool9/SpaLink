import logging

from homeassistant.components.climate import ClimateEntity
from homeassistant.components.climate.const import ClimateEntityFeature, HVACAction, HVACMode
from homeassistant.const import UnitOfTemperature
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.loader import async_get_integration

from .coordinator import controls_available
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass, entry, async_add_entities):
    data = hass.data[DOMAIN][entry.entry_id]
    coordinator = data["coordinator"]
    api = data["api"]

    if "manifest_version" not in hass.data[DOMAIN]:
        integration = await async_get_integration(hass, DOMAIN)
        hass.data[DOMAIN]["manifest_version"] = integration.version

    device_id = entry.entry_id
    async_add_entities(
        [BestwaySpaThermostat(coordinator, api, entry.title, device_id, hass)]
    )


class BestwaySpaThermostat(CoordinatorEntity, ClimateEntity):
    has_entity_name = True
    _attr_hvac_modes = [HVACMode.OFF, HVACMode.HEAT]
    _attr_supported_features = (ClimateEntityFeature.TARGET_TEMPERATURE | ClimateEntityFeature.TURN_ON | ClimateEntityFeature.TURN_OFF)
    _attr_icon = "mdi:hot-tub"

    def __init__(self, coordinator, api, title, device_id, hass):
        super().__init__(coordinator)
        self._api = api
        self._attr_translation_key = "thermostat"
        self._attr_translation_placeholders = {"name": f"{title} Thermostat"}
        self._attr_unique_id = f"{device_id}_thermostat"
        self._device_id = device_id
        self.hass = hass
        # The local Hydrojet Pro datapoint stores whole degrees only.
        # Keep the original cloud API granularity for non-local entries.
        self._attr_target_temperature_step = 1

    @property
    def available(self):
        return super().available and controls_available(self.coordinator)

    @property
    def device_info(self):
        return self.hass.data[DOMAIN][self._device_id]["device_info"]

    @property
    def native_current_temperature(self):
        return (self.coordinator.data or {}).get("water_temperature")

    @property
    def native_target_temperature(self):
        return (self.coordinator.data or {}).get("temperature_setting")

    @property
    def native_temperature_unit(self):
        unit_code = (self.coordinator.data or {}).get("temperature_unit", 1)
        return (
            UnitOfTemperature.FAHRENHEIT
            if unit_code == 0
            else UnitOfTemperature.CELSIUS
        )

    @property
    def min_temp(self):
        unit_code = (self.coordinator.data or {}).get("temperature_unit", 1)
        return 68 if unit_code == 0 else 20

    @property
    def max_temp(self):
        unit_code = (self.coordinator.data or {}).get("temperature_unit", 1)
        return 104 if unit_code == 0 else 40

    @property
    def hvac_mode(self):
        heater_state = (self.coordinator.data or {}).get("heater_state")
        power_state = (self.coordinator.data or {}).get("power_state")
        _LOGGER.debug("Heater state: %s, Power state: %s", heater_state, power_state)

        if heater_state is None or power_state is None:
            return None
        if power_state != 1:
            return HVACMode.OFF

        is_heating = heater_state != 0
        _LOGGER.debug(
            "Heater is actively heating (state %s): %s", heater_state, is_heating
        )
        return HVACMode.HEAT if is_heating else HVACMode.OFF

    @property
    def hvac_action(self):
        """Expose target-reached separately from active heating."""
        mode = self.hvac_mode
        state = (self.coordinator.data or {}).get("heater_state")
        if mode is None:
            return None
        if mode == HVACMode.OFF:
            return HVACAction.OFF
        if state == 4:
            return HVACAction.IDLE
        if state == 3:
            return HVACAction.HEATING
        return None  # other controller phases are not independently validated

    async def async_set_temperature(self, **kwargs):
        temperature = kwargs.get("temperature")
        if temperature is not None:
            value = int(round(temperature))
            if not self.min_temp <= value <= self.max_temp:
                raise HomeAssistantError(translation_domain=DOMAIN, translation_key="temperature_out_of_range")
            await self.coordinator.async_command("temperature_setting", value)
        if kwargs.get("hvac_mode") is not None:
            await self.async_set_hvac_mode(kwargs["hvac_mode"])

    async def async_set_hvac_mode(self, hvac_mode):
        if hvac_mode not in self.hvac_modes:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="unsupported_hvac_mode")
        await self.coordinator.async_command("heater_state", int(hvac_mode == HVACMode.HEAT))

    async def async_turn_on(self):
        await self.async_set_hvac_mode(HVACMode.HEAT)

    async def async_turn_off(self):
        await self.async_set_hvac_mode(HVACMode.OFF)
