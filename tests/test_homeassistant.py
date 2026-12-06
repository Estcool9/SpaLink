"""Registry and entity regression checks using Home Assistant's actual API."""
import importlib.util
import unittest
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, Mock, patch

HAS_HA = importlib.util.find_spec('homeassistant') is not None
if HAS_HA:
    import custom_components.spalink_bestway as integration
    from custom_components.spalink_bestway.climate import BestwaySpaThermostat
    from custom_components.spalink_bestway.config_flow import ConfigFlow
    from custom_components.spalink_bestway.const import HYDROJET_PRO_PRODUCT_KEY
    from homeassistant.components.climate.const import HVACAction, HVACMode


@unittest.skipUnless(HAS_HA, 'Requires the Home Assistant runtime')
class HomeAssistantTests(unittest.IsolatedAsyncioTestCase):
    async def test_merge_and_remove_reminders(self):
        entry = NS(entry_id='entry', title='Spa test', data={}, version=1)
        target = NS(id='target', area_id=None, name_by_user=None)
        old = NS(id='old', config_entries={'entry'}, area_id=None, name_by_user=None)
        entities = [
            NS(platform=integration.DOMAIN, domain='sensor', translation_key='water_temperature', entity_id='sensor.water', device_id='old'),
            NS(platform=integration.DOMAIN, domain='button', translation_key='chlorine_last_add', entity_id='button.chlorine', device_id='old'),
            NS(platform=integration.DOMAIN, domain='switch', translation_key='filter_state', entity_id='switch.filter', device_id='target'),
        ]
        registry = Mock()
        registry.async_get_entity_id.return_value = None
        devices = Mock()
        devices.async_get_or_create.return_value = target
        devices.async_get.return_value = old
        hass = Mock()
        with patch.object(integration.er, 'async_get', return_value=registry), patch.object(integration.dr, 'async_get', return_value=devices), patch.object(integration.er, 'async_entries_for_config_entry', return_value=entities), patch.object(integration.er, 'async_entries_for_device', return_value=[]):
            self.assertTrue(await integration.async_migrate_entry(hass, entry))
        registry.async_update_entity.assert_any_call('sensor.water', device_id='target', new_unique_id='entry_water_temperature')
        registry.async_remove.assert_called_once_with('button.chlorine')
        devices.async_remove_device.assert_called_once_with('old')
        hass.config_entries.async_update_entry.assert_called_once_with(entry, version=2)

    async def test_common_device(self):
        entry = NS(entry_id='entry', title='Spa test', data={'product_key': HYDROJET_PRO_PRODUCT_KEY})
        self.assertEqual(ConfigFlow.VERSION, 2)
        self.assertNotIn('button', integration.PLATFORMS)
        device = integration._device_info(entry, '0.1.0-beta.2')
        self.assertEqual(device['name'], 'Spa test')
        self.assertEqual(device['identifiers'], {(integration.DOMAIN, 'entry')})
        self.assertEqual(device['model'], 'Hydrojet Pro')
        self.assertNotIn('translation_key', device)

    async def test_cloud_heat_refresh_and_idle(self):
        api = Mock(is_local=False, v01=True)
        api.set_state = AsyncMock(return_value={'code': 200})
        coord = Mock(data={'heater_state': 4, 'power_state': 1})
        coord.async_request_refresh = AsyncMock()
        climate = BestwaySpaThermostat(coord, api, 'Test', 'entry', Mock())
        self.assertEqual(climate.hvac_action, HVACAction.IDLE)
        with patch('custom_components.spalink_bestway.climate.asyncio.sleep', new_callable=AsyncMock):
            await climate.async_set_hvac_mode(HVACMode.HEAT)
        api.set_state.assert_awaited_once_with('heater_state', 1)
        coord.async_request_refresh.assert_awaited_once()
