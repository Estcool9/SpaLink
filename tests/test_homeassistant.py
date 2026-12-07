"""Registry, telemetry and control regression checks on the real HA runtime."""
import asyncio
import importlib.util
import unittest
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, Mock, patch, call

HAS_HA = importlib.util.find_spec('homeassistant') is not None
if HAS_HA:
    import custom_components.spalink_bestway as integration
    from custom_components.spalink_bestway.climate import BestwaySpaThermostat
    from custom_components.spalink_bestway.config_flow import ConfigFlow
    from custom_components.spalink_bestway.const import HYDROJET_PRO_PRODUCT_KEY
    from custom_components.spalink_bestway.coordinator import SpaLinkCoordinator, matches_state
    from custom_components.spalink_bestway.select import BestwaySpaBubbleSelect
    from custom_components.spalink_bestway.sensor import SpaLinkDiagnosticSensor
    from custom_components.spalink_bestway.diagnostics import async_get_config_entry_diagnostics
    from homeassistant.components.climate.const import HVACAction, HVACMode
    from homeassistant.exceptions import HomeAssistantError

@unittest.skipUnless(HAS_HA, 'Requires the Home Assistant runtime')
class HomeAssistantTests(unittest.IsolatedAsyncioTestCase):
    async def test_merge_and_remove_redundant_entities(self):
        entry = NS(entry_id='entry', title='Spa test', data={}, version=1)
        target = NS(id='target', area_id=None, name_by_user=None)
        old = NS(id='old', config_entry_id='entry', area_id=None, name_by_user=None)
        def ent(domain, key, eid, did):
            return NS(platform=integration.DOMAIN, domain=domain, translation_key=key, entity_id=eid, device_id=did)
        entities = [ent('sensor','error_code','sensor.error','old'), ent('sensor','water_temperature','sensor.water','old'), ent('button','chlorine_last_add','button.chlorine','old'), ent('switch','heater_state','switch.heater','target'), ent('switch','filter_state','switch.filter','target')]
        registry = Mock(); registry.async_get_entity_id.return_value = None
        devices = Mock(); devices.async_get_or_create.return_value = target; devices.async_get.return_value = old
        hass = Mock()
        with patch.object(integration.er,'async_get',return_value=registry), patch.object(integration.dr,'async_get',return_value=devices), patch.object(integration.er,'async_entries_for_config_entry',return_value=entities), patch.object(integration.er,'async_entries_for_device',return_value=[]):
            self.assertTrue(await integration.async_migrate_entry(hass,entry))
        registry.async_update_entity.assert_any_call('sensor.error',device_id='target',new_unique_id='entry_error_code')
        registry.async_update_entity.assert_any_call('switch.filter',device_id='target')
        self.assertEqual(registry.async_remove.call_args_list,[call('sensor.water'),call('button.chlorine'),call('switch.heater')])
        devices.async_remove_device.assert_called_once_with('old')
        devices.async_update_device.assert_called_once_with('target',sw_version=None)
        hass.config_entries.async_update_entry.assert_called_once_with(entry,version=3)

    async def test_schema2_migration_does_not_reassign_same_unique_id(self):
        entry = NS(entry_id='entry',title='Spa test',data={},version=2)
        target = NS(id='target',area_id=None,name_by_user=None)
        entity = NS(platform=integration.DOMAIN,domain='sensor',translation_key='error_code',entity_id='sensor.error',device_id='target')
        registry = Mock(); registry.async_get_entity_id.return_value='sensor.error'
        devices = Mock(); devices.async_get_or_create.return_value=target
        hass=Mock()
        with patch.object(integration.er,'async_get',return_value=registry), patch.object(integration.dr,'async_get',return_value=devices), patch.object(integration.er,'async_entries_for_config_entry',return_value=[entity]):
            self.assertTrue(await integration.async_migrate_entry(hass,entry))
        registry.async_update_entity.assert_called_once_with('sensor.error',device_id='target')
        hass.config_entries.async_update_entry.assert_called_once_with(entry,version=3)

    async def test_common_device(self):
        entry = NS(entry_id='entry',title='Spa test',data={'product_key':HYDROJET_PRO_PRODUCT_KEY})
        self.assertEqual(ConfigFlow.VERSION,3)
        self.assertNotIn('number',integration.PLATFORMS)
        device=integration._device_info(entry,{})
        self.assertEqual(device['name'],'Spa test');self.assertEqual(device['identifiers'],{(integration.DOMAIN,'entry')});self.assertEqual(device['model'],'Hydrojet Pro')
        self.assertNotIn('translation_key',device);self.assertNotIn('sw_version',device)
        self.assertEqual(integration._device_info(entry,{'mcu_version':'1.2'})['sw_version'],'1.2')

    async def test_climate_and_solar_actions(self):
        api=Mock(is_local=False,v01=True)
        coord=Mock(data={'heater_state':4,'power_state':1,'temperature_unit':1});coord.async_command=AsyncMock()
        climate=BestwaySpaThermostat(coord,api,'Test','entry',Mock())
        self.assertEqual(climate.hvac_action,HVACAction.IDLE)
        await climate.async_turn_on();await climate.async_turn_off();await climate.async_set_temperature(temperature=36)
        self.assertEqual(coord.async_command.await_args_list,[call('heater_state',1),call('heater_state',0),call('temperature_setting',36)])
        with self.assertRaises(HomeAssistantError):await climate.async_set_temperature(temperature=41)

    async def test_bubble_levels(self):
        api=Mock(is_local=False,v01=True,product_key=HYDROJET_PRO_PRODUCT_KEY)
        coord=Mock(data={'wave_state':40});coord.async_command=AsyncMock()
        entity=BestwaySpaBubbleSelect(coord,api,'Test','entry')
        self.assertEqual(entity.current_option,'medium');await entity.async_select_option('high')
        coord.async_command.assert_awaited_once_with('wave_state',100)

    async def test_lan_setup_does_not_fall_back_on_timeout(self):
        from homeassistant.exceptions import ConfigEntryNotReady
        entry=NS(data={'auth_method':integration.AUTH_ACCOUNT,'product_key':HYDROJET_PRO_PRODUCT_KEY,'mac':'001122334455'},options={'use_local_lan':True})
        api=Mock();coord=Mock();coord.async_config_entry_first_refresh=AsyncMock(side_effect=ConfigEntryNotReady('LAN unavailable'))
        with patch.object(integration,'async_get_clientsession',return_value=Mock()), patch.object(integration,'BestwayLocalAPI',return_value=api), patch.object(integration,'BestwayAccountAPI') as cloud, patch.object(integration,'SpaLinkCoordinator',return_value=coord) as factory:
            with self.assertRaises(ConfigEntryNotReady):
                await integration.async_setup_entry(Mock(),entry)
        cloud.assert_not_called();api.get_status.assert_not_called();factory.assert_called_once()

    async def test_explicit_cloud_choice(self):
        from homeassistant.exceptions import ConfigEntryNotReady
        entry=NS(data={'auth_method':integration.AUTH_ACCOUNT,'product_key':HYDROJET_PRO_PRODUCT_KEY,'mac':'001122334455'},options={'use_local_lan':False})
        api=Mock();api.login=AsyncMock();coord=Mock();coord.async_config_entry_first_refresh=AsyncMock(side_effect=ConfigEntryNotReady('test stop'))
        with patch.object(integration,'async_get_clientsession',return_value=Mock()), patch.object(integration,'BestwayLocalAPI') as local, patch.object(integration,'BestwayAccountAPI',return_value=api), patch.object(integration,'SpaLinkCoordinator',return_value=coord):
            with self.assertRaises(ConfigEntryNotReady):await integration.async_setup_entry(Mock(),entry)
        local.assert_not_called();api.login.assert_awaited_once()

    async def test_bubble_options_and_unknown_state(self):
        api=Mock(is_local=True);coord=Mock(data={'wave_state':0});coord.async_command=AsyncMock()
        entity=BestwaySpaBubbleSelect(coord,api,'Test','entry')
        self.assertEqual(entity.options,['off','medium','high'])
        for value,option in ((0,'off'),(40,'medium'),(100,'high'),(None,None),(-1,None),(101,None)):
            coord.data={'wave_state':value};self.assertEqual(entity.current_option,option)
        for option,value in (('off',0),('medium',40),('high',100)):
            await entity.async_select_option(option);coord.async_command.assert_awaited_with('wave_state',value)

    async def test_unknown_not_confirmed(self):
        self.assertFalse(matches_state('filter_state',0,{}))
        self.assertFalse(matches_state('heater_state',0,{'heater_state':None}))
        self.assertTrue(matches_state('filter_state',1,{'filter_state':2}))

    async def test_cloud_confirm_and_no_replay(self):
        api=Mock(is_local=False);api.set_state=AsyncMock(return_value={'code':200})
        coord=NS(api=api, data={'filter_state':2},last_update_success=True)
        coord.async_refresh=AsyncMock()
        with patch('custom_components.spalink_bestway.coordinator.asyncio.sleep',new_callable=AsyncMock):
            with self.assertRaises(HomeAssistantError):await SpaLinkCoordinator._async_command_locked(coord,'filter_state',0)
        api.set_state.assert_awaited_once_with('filter_state',0);self.assertEqual(coord.async_refresh.await_count,3)
        api.set_state.reset_mock();coord.async_refresh.reset_mock();coord.data={'filter_state':0}
        with patch('custom_components.spalink_bestway.coordinator.asyncio.sleep',new_callable=AsyncMock):
            await SpaLinkCoordinator._async_command_locked(coord,'filter_state',0)
        api.set_state.assert_awaited_once();coord.async_refresh.assert_awaited_once()

    async def test_local_metrics_preserved(self):
        api=Mock(is_local=True);api.set_state=AsyncMock(return_value={'filter_state':0})
        c=NS(api=api,data={'latency_ms':43,'last_successful_poll':'stamp'},transport='LAN (Gizwits)',async_set_updated_data=Mock())
        await SpaLinkCoordinator._async_command_locked(c,'filter_state',0)
        c.async_set_updated_data.assert_called_once_with({'filter_state':0,'latency_ms':43,'last_successful_poll':'stamp','connect_type':'LAN (Gizwits)'})

    async def test_poll_and_diagnostics(self):
        api=Mock();api.get_status=AsyncMock(return_value={'power_state':1,'error_code':0,'mac':'private','token':'private'})
        c=NS(api=api,transport='Cloud (Bestway Connect)')
        data=await SpaLinkCoordinator._async_update_data(c)
        self.assertGreaterEqual(data['latency_ms'],0);self.assertIsNotNone(data['last_successful_poll'])
        coord=Mock(data=data,last_update_success=True,transport=c.transport)
        sensor=SpaLinkDiagnosticSensor(coord,'entry','is_online')
        self.assertEqual(sensor.native_value,'reachable');coord.last_update_success=False;self.assertEqual(sensor.native_value,'unreachable');self.assertTrue(sensor.available)
        hass=NS(data={integration.DOMAIN:{'entry':{'coordinator':coord}}})
        diag=await async_get_config_entry_diagnostics(hass,NS(entry_id='entry'))
        self.assertNotIn('token',str(diag));self.assertNotIn('mac',diag['status'])
