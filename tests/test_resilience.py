import importlib.util
import socket
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

BASE = Path(__file__).parents[1] / 'custom_components/spalink_bestway'
def load(name):
    spec = importlib.util.spec_from_file_location(name, BASE / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

local = load('local_api')
const = load('const')
try:
    import aiohttp
except ImportError:
    sys.modules['aiohttp'] = types.ModuleType('aiohttp')
    sys.modules['aiohttp'].ClientSession = object
cloud = load('spa_api')

class RegressionTests(unittest.TestCase):
    def test_exact_model_gate(self):
        self.assertTrue(const.supports_local_lan(const.HYDROJET_PRO_PRODUCT_KEY))
        self.assertFalse(const.supports_local_lan('other'))
        self.assertFalse(const.supports_local_lan(None))

    def test_cloud_v01(self):
        data = cloud.normalize_shadow({'power':1,'heat':0,'filter':2,'Tnow':34,'Tset':36,'Tunit':1})
        self.assertEqual(data['water_temperature'], 34)
        self.assertEqual(data['filter_state'], 2)
        self.assertEqual(cloud._to_v01_command('heater_state',1), ('heat',3))
        self.assertEqual(cloud._to_v01_command('filter_state',0), ('filter',0))

    def test_transient_read_retry(self):
        api = local.BestwayLocalAPI({'mac':'001122334455'})
        sock = Mock()
        api._connect_and_login = Mock(side_effect=[socket.timeout(), sock])
        api._read_info = Mock()
        api._read_raw_status = Mock(return_value=bytes(45))
        with patch.object(local.time,'sleep'):
            self.assertTrue(api._get_status_sync()['is_online'])
        self.assertEqual(api._connect_and_login.call_count,2)
        sock.close.assert_called_once()

    def test_retry_limit(self):
        api = local.BestwayLocalAPI({'mac':'001122334455'})
        api._connect_and_login = Mock(side_effect=socket.timeout())
        with patch.object(local.time,'sleep'), self.assertRaises(local.BestwayLocalError):
            api._get_status_sync()
        self.assertEqual(api._connect_and_login.call_count,3)

    def test_write_never_replayed(self):
        api = local.BestwayLocalAPI({'mac':'001122334455'})
        api._connect_and_login = Mock(side_effect=socket.timeout())
        with self.assertRaises(TimeoutError):
            api._set_state_sync('filter_state',0)
        self.assertEqual(api._connect_and_login.call_count,1)

    def test_desired_is_not_reported(self):
        data=cloud.normalize_shadow({'state':{'desired':{'power_state':1}}})
        self.assertIsNone(data['power_state'])
        self.assertIsNone(cloud.normalize_shadow({'state':None})['power_state'])

    def test_v01_fault_information(self):
        self.assertIsNone(cloud.normalize_shadow({'Tnow':34})['error_code'])
        self.assertEqual(cloud.normalize_shadow({'Tnow':34,'E08':0})['error_code'],0)
        self.assertEqual(cloud.normalize_shadow({'Tnow':34,'E08':1})['error_code'],'E08')

    def test_missing_lan_value_is_not_confirmation(self):
        self.assertFalse(local.BestwayLocalAPI._verify('filter_state',0,{}))
        self.assertFalse(local.BestwayLocalAPI._verify('heater_state',0,{'heater_state':None}))

    def test_poll_interval_bounds(self):
        self.assertEqual(const.poll_interval({},True),30)
        self.assertEqual(const.poll_interval({},False),60)
        self.assertEqual(const.poll_interval({'scan_interval':5},True),15)
        self.assertEqual(const.poll_interval({'scan_interval':15},False),30)
        self.assertEqual(const.poll_interval({'scan_interval':300},True),120)
        self.assertEqual(const.poll_interval({'scan_interval':None},True),30)

    def test_optional_metadata_attempted_once(self):
        api=local.BestwayLocalAPI({'mac':'001122334455'})
        api._connect_and_login=Mock(side_effect=[Mock(),Mock(),Mock()])
        api._read_info=Mock(side_effect=socket.timeout())
        api._read_raw_status=Mock(return_value=bytes(45))
        self.assertTrue(api._get_status_sync()['is_online'])
        self.assertTrue(api._get_status_sync()['is_online'])
        api._read_info.assert_called_once()
        self.assertEqual(api._connect_and_login.call_count,3)

    def test_explicit_cloud_offline_and_unknown(self):
        for value in (False,0,"0","offline","false"):
            self.assertIs(cloud.normalize_shadow({"power_state":1,"is_online":value})["is_online"],False)
            self.assertIs(cloud.normalize_shadow({"Tnow":34,"is_online":value})["is_online"],False)
        self.assertIsNone(cloud.normalize_shadow({"Tnow":34})["is_online"])
        self.assertIsNone(cloud.normalize_shadow({"power_state":1,"ConnectType":"wifi"})["is_online"])
