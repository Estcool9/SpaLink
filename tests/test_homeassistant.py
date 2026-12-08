"""Registry, telemetry and control regression checks on the real HA runtime."""
import asyncio
import importlib.util
import unittest
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, Mock, patch, call

HAS_HA = importlib.util.find_spec('homeassistant') is not None
if HAS_HA:
    import custom_components.spalink_bestway as integration
    from custom_components.spalink_bestway.adaptive_api import PreferredLanAPI
    from custom_components.spalink_bestway.local_api import BestwayLocalError
    from custom_components.spalink_bestway.spa_api import BestwayAuthError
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

    async def test_unknown_not_confirmed(self):
        self.assertFalse(matches_state('filter_state',0,{}))
        self.assertFalse(matches_state('heater_state',0,{'heater_state':None}))
        self.assertTrue(matches_state('filter_state',1,{'filter_state':2}))

    async def test_cloud_confirm_and_no_replay(self):
        api=Mock(is_local=False);api.set_state=AsyncMock(return_value={'code':200})
        coord=NS(api=api, data={'filter_state':2},last_update_success=True,io_lock=asyncio.Lock(),_mark_command_uncertain=Mock())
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
        c=NS(api=api,data={'latency_ms':43,'last_successful_poll':'stamp'},transport='LAN (Gizwits)',async_set_updated_data=Mock(),io_lock=asyncio.Lock(),last_update_success=True)
        await SpaLinkCoordinator._async_command_locked(c,'filter_state',0)
        c.async_set_updated_data.assert_called_once_with({'filter_state':0,'latency_ms':43,'last_successful_poll':'stamp','connect_type':'LAN (Gizwits)'})

    async def test_poll_and_diagnostics(self):
        api=Mock();api.get_status=AsyncMock(return_value={'power_state':1,'error_code':0,'mac':'private','token':'private'})
        c=NS(api=api,transport='Cloud (Bestway Connect)')
        data=await SpaLinkCoordinator._async_poll_locked(c)
        self.assertGreaterEqual(data['latency_ms'],0);self.assertIsNotNone(data['last_successful_poll'])
        coord=Mock(data=data,last_update_success=True,transport=c.transport)
        sensor=SpaLinkDiagnosticSensor(coord,'entry','is_online')
        self.assertEqual(sensor.native_value,'reachable');coord.last_update_success=False;self.assertEqual(sensor.native_value,'unreachable');self.assertTrue(sensor.available)
        hass=NS(data={integration.DOMAIN:{'entry':{'coordinator':coord}}})
        diag=await async_get_config_entry_diagnostics(hass,NS(entry_id='entry'))
        self.assertNotIn('token',str(diag));self.assertNotIn('mac',diag['status'])

    async def test_preferred_lan_recovers_after_startup_failure(self):
        local=Mock(get_status=AsyncMock(side_effect=[BestwayLocalError('discovery failed'), {'power_state':1}]),set_state=AsyncMock(return_value={'filter_state':0}))
        cloud=Mock(product_key=HYDROJET_PRO_PRODUCT_KEY,get_status=AsyncMock(return_value={'power_state':0}),set_state=AsyncMock())
        api=PreferredLanAPI(local,cloud)
        self.assertEqual(await api.get_status(),{'power_state':0})
        self.assertFalse(api.control_available)
        self.assertIn('read-only',api.transport)
        with self.assertRaises(BestwayLocalError):await api.set_state('filter_state',0)
        local.set_state.assert_not_awaited();cloud.set_state.assert_not_awaited()
        self.assertEqual(await api.get_status(),{'power_state':1})
        self.assertTrue(api.control_available);self.assertEqual(api.transport,'LAN (Gizwits)')
        self.assertEqual(await api.set_state('filter_state',0),{'filter_state':0})
        cloud.get_status.assert_awaited_once();cloud.set_state.assert_not_awaited()

    async def test_lan_recovery_when_cloud_auth_fails(self):
        local=Mock(get_status=AsyncMock(side_effect=[BestwayLocalError('offline'),{'power_state':1}]))
        cloud=Mock(product_key=HYDROJET_PRO_PRODUCT_KEY,get_status=AsyncMock(side_effect=BestwayAuthError('expired')))
        api=PreferredLanAPI(local,cloud)
        with self.assertRaises(BestwayLocalError):await api.get_status()
        self.assertFalse(api.control_available);self.assertEqual(api.transport,'LAN unavailable')
        self.assertEqual(await api.get_status(),{'power_state':1})
        self.assertTrue(api.control_available)

    async def test_uncertain_local_command_never_uses_cloud(self):
        local=Mock(get_status=AsyncMock(return_value={'power_state':1}),set_state=AsyncMock(side_effect=BestwayLocalError('timeout')))
        cloud=Mock(product_key=HYDROJET_PRO_PRODUCT_KEY,get_status=AsyncMock(),set_state=AsyncMock())
        api=PreferredLanAPI(local,cloud);await api.get_status()
        with self.assertRaises(BestwayLocalError):await api.set_state('heater_state',0)
        local.set_state.assert_awaited_once_with('heater_state',0);cloud.set_state.assert_not_awaited()
        self.assertFalse(api.control_available)
        await api.get_status();self.assertTrue(api.control_available);cloud.get_status.assert_not_awaited()

    async def test_bubble_options_and_translations(self):
        import json
        from pathlib import Path
        from custom_components.spalink_bestway.select import OPTIONS
        self.assertEqual(OPTIONS,['off','medium','high'])
        base=Path(integration.__file__).parent
        for lang in ('fr','en'):
            tr=json.loads((base/'translations'/f'{lang}.json').read_text())
            self.assertEqual(set(tr['entity']['select']['bubble_mode']['state']),set(OPTIONS))
        api=Mock(is_local=True);coord=Mock(data={'wave_state':0});coord.async_command=AsyncMock()
        ent=BestwaySpaBubbleSelect(coord,api,'Test','entry')
        for mode,level in zip(OPTIONS,(0,40,100)):
            await ent.async_select_option(mode);coord.async_command.assert_awaited_with('wave_state',level)
        self.assertIsNone(ent._option({'wave_state':None}));self.assertIsNone(ent._option({'wave_state':-1}))

    async def test_lan_only_never_contacts_cloud(self):
        local=Mock(get_status=AsyncMock(side_effect=[BestwayLocalError('offline'),{'power_state':1}]))
        cloud=Mock(product_key=HYDROJET_PRO_PRODUCT_KEY,get_status=AsyncMock())
        api=PreferredLanAPI(local,cloud,allow_cloud_fallback=False)
        with self.assertRaises(BestwayLocalError):await api.get_status()
        self.assertFalse(api.control_available)
        self.assertEqual(await api.get_status(),{'power_state':1})
        cloud.get_status.assert_not_awaited()

    async def test_cloud_failure_cooldown_does_not_prevent_lan_recovery(self):
        local=Mock(get_status=AsyncMock(side_effect=[BestwayLocalError('offline'),BestwayLocalError('offline'),{'power_state':1}]))
        cloud=Mock(product_key=HYDROJET_PRO_PRODUCT_KEY,get_status=AsyncMock(side_effect=BestwayAuthError('expired')))
        api=PreferredLanAPI(local,cloud)
        with self.assertRaises(BestwayLocalError):await api.get_status()
        with self.assertRaises(BestwayLocalError):await api.get_status()
        cloud.get_status.assert_awaited_once()
        self.assertEqual(await api.get_status(),{'power_state':1})

    async def test_options_preserve_existing_preferences(self):
        from custom_components.spalink_bestway.config_flow import BestwaySpaOptionsFlow
        from unittest.mock import PropertyMock
        entry=NS(data={'product_key':HYDROJET_PRO_PRODUCT_KEY,'mac':'001122334455'},options={'use_local_lan':True,'unrelated':True})
        flow=BestwaySpaOptionsFlow();flow.async_create_entry=Mock(side_effect=lambda **k:k);flow.async_show_form=Mock(side_effect=lambda **k:k)
        with patch.object(BestwaySpaOptionsFlow,'config_entry',new_callable=PropertyMock,return_value=entry):
            form=await flow.async_step_init();self.assertEqual({str(k) for k in form['data_schema'].schema},{'scan_interval','use_local_lan','cloud_read_only_fallback'})
            result=await flow.async_step_init({'scan_interval':15,'cloud_read_only_fallback':False})
        self.assertEqual(result['data'],{'use_local_lan':True,'unrelated':True,'scan_interval':15,'cloud_read_only_fallback':False})

    async def test_reauth_rejects_different_spa(self):
        flow=ConfigFlow();entry=NS(data={'email':'user@example.invalid','region':'EU','mac':'001122334455','product_key':HYDROJET_PRO_PRODUCT_KEY})
        flow._get_reauth_entry=Mock(return_value=entry);flow._login_and_list=AsyncMock(return_value=([{'mac':'556677889900','product_key':HYDROJET_PRO_PRODUCT_KEY}],None))
        flow.async_show_form=Mock(side_effect=lambda **k:k);flow.async_update_reload_and_abort=Mock()
        result=await flow.async_step_reauth_confirm({'password':'test-only'})
        self.assertEqual(result['errors'],{'base':'spa_not_found'});flow.async_update_reload_and_abort.assert_not_called()
        flow._login_and_list.return_value=([{'mac':'001122334455','product_key':HYDROJET_PRO_PRODUCT_KEY}],None)
        await flow.async_step_reauth_confirm({'password':'test-only'});flow.async_update_reload_and_abort.assert_called_once()

    async def test_translation_parity(self):
        import json,string
        from pathlib import Path
        base=Path(integration.__file__).parent/'translations'
        def leaves(d,prefix=()):
            return {k:v for key,value in d.items() for k,v in (leaves(value,prefix+(key,)).items() if isinstance(value,dict) else [(prefix+(key,),value)])}
        en,fr=(leaves(json.loads((base/f'{lang}.json').read_text())) for lang in ('en','fr'))
        self.assertEqual(en.keys(),fr.keys())
        for k in en:
            self.assertTrue(en[k] and fr[k],k)
            self.assertEqual({v for _,v,_,_ in string.Formatter().parse(en[k]) if v},{v for _,v,_,_ in string.Formatter().parse(fr[k]) if v},k)

    async def test_local_setup_without_cloud(self):
        from homeassistant.exceptions import ConfigEntryNotReady
        entry=NS(data={'auth_method':'local','mac':'001122334455','product_key':HYDROJET_PRO_PRODUCT_KEY,'local_ip':'192.168.10.2'},options={})
        api=Mock();coord=Mock();coord.async_config_entry_first_refresh=AsyncMock(side_effect=ConfigEntryNotReady('test stop'))
        with patch.object(integration.network,'async_get_adapters',new_callable=AsyncMock,return_value=[]), patch.object(integration,'async_get_clientsession') as session, patch.object(integration,'BestwayAccountAPI') as cloud, patch.object(integration,'authenticate',new_callable=AsyncMock) as legacy, patch.object(integration,'BestwayLocalAPI',return_value=api) as local, patch.object(integration,'SpaLinkCoordinator',return_value=coord):
            with self.assertRaises(ConfigEntryNotReady):await integration.async_setup_entry(Mock(),entry)
        session.assert_not_called();cloud.assert_not_called();legacy.assert_not_awaited()
        local.assert_called_once_with(entry.data,broadcasts=['255.255.255.255'],require_identity=True)

    async def test_local_flow_creates_credential_free_entry(self):
        flow=ConfigFlow();device={'mac':'001122334455','product_key':HYDROJET_PRO_PRODUCT_KEY,'local_ip':'192.168.10.2'}
        flow._discover_local=AsyncMock(return_value=[device]);flow._verify_local=AsyncMock();flow._async_current_entries=Mock(return_value=[])
        flow.async_show_form=Mock(side_effect=lambda **k:k);flow.async_set_unique_id=AsyncMock();flow._abort_if_unique_id_configured=Mock();flow.async_create_entry=Mock(side_effect=lambda **k:k)
        result=await flow.async_step_local({});self.assertEqual(result['step_id'],'local_device')
        result=await flow.async_step_local_device({'mac':device['mac'],'device_name':'Spa test'})
        self.assertEqual(result['data'],{'auth_method':'local',**device,'use_local_lan':True});flow._verify_local.assert_awaited_once_with(device);flow.async_set_unique_id.assert_awaited_once_with(device['mac'])

    async def test_local_flow_rejects_duplicate_account_entry(self):
        flow=ConfigFlow();device={'mac':'001122334455','product_key':HYDROJET_PRO_PRODUCT_KEY,'local_ip':'192.168.10.2'};flow._local_devices=[device]
        flow._async_current_entries=Mock(return_value=[NS(data={'mac':'00:11:22:33:44:55'},unique_id='00:11:22:33:44:55')]);flow._verify_local=AsyncMock()
        flow.async_abort=Mock(side_effect=lambda **k:k)
        self.assertEqual((await flow.async_step_local_device({'mac':device['mac'],'device_name':'Spa'}))['reason'],'already_configured')
        flow._verify_local.assert_not_awaited()

    async def test_reconfigure_only_same_spa(self):
        flow=ConfigFlow();device={'mac':'001122334455','product_key':HYDROJET_PRO_PRODUCT_KEY,'local_ip':'192.168.10.2'}
        entry=NS(data={'auth_method':'account','mac':device['mac'],'product_key':device['product_key'],'region':'EU'},options={'scan_interval':30},unique_id=device['mac'])
        flow._get_reconfigure_entry=Mock(return_value=entry);flow._discover_local=AsyncMock(return_value=[{**device,'mac':'aabbccddeeff'}]);flow._verify_local=AsyncMock()
        flow.async_show_form=Mock(side_effect=lambda **k:k);flow.async_update_reload_and_abort=Mock(side_effect=lambda *a,**k:k)
        flow.async_set_unique_id=AsyncMock();flow._abort_if_unique_id_mismatch=Mock()
        self.assertEqual((await flow.async_step_reconfigure({'confirm_local_only':True}))['errors']['base'],'same_spa_not_found')
        flow.async_update_reload_and_abort.assert_not_called()
        flow._discover_local.return_value=[device]
        self.assertEqual((await flow.async_step_reconfigure({'confirm_local_only':False}))['errors']['base'],'local_confirmation_required')
        result=await flow.async_step_reconfigure({'confirm_local_only':True})
        self.assertEqual(result['data'],{'auth_method':'local',**device,'use_local_lan':True})
        self.assertEqual(result['options'],{'scan_interval':30,'use_local_lan':True,'cloud_read_only_fallback':False})
        flow.async_update_reload_and_abort.assert_called_once()

    async def test_local_only_options(self):
        from custom_components.spalink_bestway.config_flow import BestwaySpaOptionsFlow
        from unittest.mock import PropertyMock
        entry=NS(data={'auth_method':'local','product_key':HYDROJET_PRO_PRODUCT_KEY,'mac':'001122334455'},options={})
        flow=BestwaySpaOptionsFlow();flow.async_create_entry=Mock(side_effect=lambda **k:k);flow.async_show_form=Mock(side_effect=lambda **k:k)
        with patch.object(BestwaySpaOptionsFlow,'config_entry',new_callable=PropertyMock,return_value=entry):
            form=await flow.async_step_init()
            self.assertEqual({str(k) for k in form['data_schema'].schema},{'scan_interval'})
            result=await flow.async_step_init({'scan_interval':15,'use_local_lan':False,'cloud_read_only_fallback':True})
        self.assertEqual(result['data'],{'scan_interval':15,'use_local_lan':True,'cloud_read_only_fallback':False})

    async def test_control_error_blocks_next_write_until_poll(self):
        api=Mock(is_local=True,prefers_lan=False,control_available=True)
        api.set_state=AsyncMock(return_value=False)
        coord=NS(api=api,io_lock=asyncio.Lock(),last_update_success=True)
        coord._mark_command_uncertain=lambda:SpaLinkCoordinator._mark_command_uncertain(coord)
        coord.async_set_update_error=Mock(side_effect=lambda err:setattr(coord,'last_update_success',False))
        with self.assertRaises(HomeAssistantError):await SpaLinkCoordinator._async_command_locked(coord,'filter_state',1)
        self.assertFalse(coord.last_update_success)
        with self.assertRaises(HomeAssistantError):await SpaLinkCoordinator._async_command_locked(coord,'filter_state',1)
        api.set_state.assert_awaited_once()

    async def test_unconfirmed_adaptive_write_disables_control(self):
        local=Mock(get_status=AsyncMock(return_value={'power_state':1}),set_state=AsyncMock(return_value=False))
        cloud=Mock(product_key=HYDROJET_PRO_PRODUCT_KEY,get_status=AsyncMock(),set_state=AsyncMock())
        api=PreferredLanAPI(local,cloud);await api.get_status()
        self.assertFalse(await api.set_state('filter_state',1));self.assertFalse(api.control_available)
        with self.assertRaises(BestwayLocalError):await api.set_state('filter_state',1)
        local.set_state.assert_awaited_once();cloud.set_state.assert_not_awaited()
        await api.get_status();self.assertTrue(api.control_available)

    async def test_poll_cannot_overlap_write(self):
        api=Mock(is_local=True,prefers_lan=False,control_available=True)
        started=asyncio.Event();resume=asyncio.Event()
        async def write(*args):
            started.set();await resume.wait();return {'filter_state':1}
        api.set_state=AsyncMock(side_effect=write);api.get_status=AsyncMock(return_value={'power_state':1,'filter_state':1})
        coord=NS(api=api,io_lock=asyncio.Lock(),last_update_success=True,data={},transport='LAN (Gizwits)',async_set_updated_data=Mock())
        coord._async_poll_locked=lambda:SpaLinkCoordinator._async_poll_locked(coord)
        task=asyncio.create_task(SpaLinkCoordinator._async_command_locked(coord,'filter_state',1))
        await started.wait();poll=asyncio.create_task(SpaLinkCoordinator._async_update_data(coord));await asyncio.sleep(0)
        api.get_status.assert_not_awaited();resume.set();await task;await poll
        api.get_status.assert_awaited_once()

    async def test_account_lan_uses_exact_identity(self):
        from homeassistant.exceptions import ConfigEntryNotReady
        entry=NS(data={'auth_method':'account','mac':'001122334455','product_key':HYDROJET_PRO_PRODUCT_KEY},options={'use_local_lan':True})
        coord=Mock();coord.async_config_entry_first_refresh=AsyncMock(side_effect=ConfigEntryNotReady('test stop'))
        with patch.object(integration.network,'async_get_adapters',new_callable=AsyncMock,return_value=[]), patch.object(integration,'async_get_clientsession',return_value=Mock()), patch.object(integration,'BestwayAccountAPI',return_value=Mock(product_key=HYDROJET_PRO_PRODUCT_KEY)), patch.object(integration,'BestwayLocalAPI') as local, patch.object(integration,'SpaLinkCoordinator',return_value=coord):
            with self.assertRaises(ConfigEntryNotReady):await integration.async_setup_entry(Mock(),entry)
        local.assert_called_once_with(entry.data,broadcasts=['255.255.255.255'],require_identity=True)

    async def test_local_reconfigure_without_credential_confirmation(self):
        flow=ConfigFlow();device={'mac':'001122334455','product_key':HYDROJET_PRO_PRODUCT_KEY,'local_ip':'192.168.10.3'}
        entry=NS(data={'auth_method':'local',**device,'local_ip':'192.168.10.2'},options={},unique_id=device['mac'])
        flow._get_reconfigure_entry=Mock(return_value=entry);flow._discover_local=AsyncMock(return_value=[device]);flow._verify_local=AsyncMock()
        flow.async_show_form=Mock(side_effect=lambda **k:k);flow.async_update_reload_and_abort=Mock(side_effect=lambda *a,**k:k)
        flow.async_set_unique_id=AsyncMock();flow._abort_if_unique_id_mismatch=Mock()
        form=await flow.async_step_reconfigure();self.assertEqual(form['step_id'],'reconfigure_local')
        self.assertEqual({str(k) for k in form['data_schema'].schema},{'local_ip'})
        result=await flow.async_step_reconfigure_local({'local_ip':'192.168.10.3'});self.assertEqual(result['data']['local_ip'],'192.168.10.3')

    async def test_real_config_entry_conversion(self):
        """Run HA's actual reconfigure helper, with a temporary entry and no real credentials."""
        from homeassistant.core import HomeAssistant
        from homeassistant import config_entries
        from types import MappingProxyType
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as directory:
            hass=HomeAssistant(directory)
            hass.config_entries=config_entries.ConfigEntries(hass,{})
            mac='001122334455';device={'mac':mac,'product_key':HYDROJET_PRO_PRODUCT_KEY,'local_ip':'192.168.10.2'}
            entry=config_entries.ConfigEntry(domain=integration.DOMAIN,data={'auth_method':'account','email':'test@example.invalid','password':'test-only','region':'EU',**device},options={'scan_interval':30},source='user',title='Spa test',unique_id=mac,version=3,minor_version=1,discovery_keys=MappingProxyType({}),subentries_data=None,pref_disable_new_entities=False,pref_disable_polling=False)
            hass.config_entries._entries[entry.entry_id]=entry
            entry_id=entry.entry_id
            flow=ConfigFlow();flow.hass=hass;flow.handler=integration.DOMAIN;flow.flow_id='test-flow';flow.context={'source':'reconfigure','entry_id':entry_id}
            flow._discover_local=AsyncMock(return_value=[device]);flow._verify_local=AsyncMock()
            with patch.object(hass.config_entries,'async_schedule_reload') as reload, patch.object(hass.config_entries,'_async_schedule_save'):
                result=await flow.async_step_reconfigure({'confirm_local_only':True})
            self.assertEqual(result['type'],'abort');self.assertEqual(result['reason'],'reconfigure_successful')
            self.assertEqual(entry.entry_id,entry_id);self.assertEqual(entry.unique_id,mac)
            self.assertEqual(dict(entry.data),{'auth_method':'local',**device,'use_local_lan':True})
            self.assertEqual(dict(entry.options),{'scan_interval':30,'use_local_lan':True,'cloud_read_only_fallback':False})
            reload.assert_called_once_with(entry_id)

    async def test_explicit_offline_prevents_cloud_write(self):
        from custom_components.spalink_bestway.coordinator import controls_available
        api=Mock(is_local=False,control_available=True)
        api.set_state=AsyncMock()
        coord=NS(api=api,io_lock=asyncio.Lock(),last_update_success=True,data={"is_online":False,"filter_state":0})
        self.assertFalse(controls_available(coord))
        with self.assertRaises(HomeAssistantError):await SpaLinkCoordinator._async_command_locked(coord,"filter_state",1)
        api.set_state.assert_not_awaited()
        coord.data["is_online"]=None
        self.assertTrue(controls_available(coord))
