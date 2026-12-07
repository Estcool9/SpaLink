"""Regression tests for the read-only discovery parser."""
import importlib.util
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

base = Path(__file__).parents[1] / "custom_components/spalink_bestway"
spec = importlib.util.spec_from_file_location("discovery", base / "discovery.py")
discovery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(discovery)
KEY = "3d718ac2d47f45778e591614ced793da"
MAC = "001122334455"


def packet(mac=bytes.fromhex(MAC), product=KEY.encode(), command=4, trailer=b""):
    fields = (b"example", mac, b"", product)
    body = bytes((0, 0, command)) + b"".join(len(x).to_bytes(2, "big") + x for x in fields) + trailer
    size = len(body)
    length = bytes((size,)) if size < 128 else bytes((128 | (size >> 8), size & 255))
    return discovery.REQUEST[:4] + length + body


class DiscoveryTests(unittest.TestCase):
    def test_exact_identity(self):
        self.assertEqual(discovery.parse_response(packet(), "192.168.10.2"),
                         {"mac": MAC, "product_key": KEY, "local_ip": "192.168.10.2"})

    def test_two_byte_length(self):
        self.assertEqual(discovery.parse_response(packet(trailer=b"x"*150), "192.168.10.2")["mac"], MAC)

    def test_malformed_and_non_discovery(self):
        for data in (b"", packet()[:-1], packet(command=5), packet(mac=b"abc"), packet(product=b"bad"), packet(mac=bytes(6))):
            self.assertIsNone(discovery.parse_response(data, "192.168.10.2"))
        self.assertIsNone(discovery.parse_response(packet(), "8.8.8.8"))

    def test_private_hosts_and_mac(self):
        for host in ("127.0.0.1", "8.8.8.8", "192.168.0.0", "224.1.1.1", "localhost", "::1"):
            self.assertIsNone(discovery.local_address(host))
        self.assertEqual(discovery.local_address(" 10.1.2.3 "), "10.1.2.3")
        self.assertEqual(discovery.normalize_mac("00:11:22:33:44:55"), MAC)
        self.assertIsNone(discovery.normalize_mac("not-a-mac"))

    def test_enabled_adapters_only(self):
        self.assertEqual(set(discovery.broadcast_targets([
            {"enabled": True, "ipv4": [{"address": "10.2.3.4", "network_prefix": 24}]},
            {"enabled": False, "ipv4": [{"address": "192.168.4.1", "network_prefix": 24}]},
        ])), {"10.2.3.255", "255.255.255.255"})

    def test_discovery_ignores_wrong_model_and_host(self):
        sock = MagicMock()
        sock.__enter__.return_value = sock
        sock.recvfrom.side_effect = [(packet(product=b"0"*32), ("192.168.10.2", 12415)), (packet(), ("192.168.10.3", 12415)), (packet(), ("192.168.10.2", 12415))]
        with patch.object(discovery.socket, "socket", return_value=sock):
            devices = discovery.discover_devices(["255.255.255.255"], host="192.168.10.2", product_key=KEY)
        self.assertEqual(devices, [{"mac": MAC, "product_key": KEY, "local_ip": "192.168.10.2"}])
        self.assertEqual(sock.recvfrom.call_count, 3)
