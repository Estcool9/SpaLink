"""Read-only Gizwits discovery; no cloud, onboarding or network scans."""
from __future__ import annotations

import ipaddress
import re
import socket
import threading
import time

REQUEST = bytes.fromhex("0000000303000003")
PORT = 12414
_DISCOVERY_LOCK = threading.Lock()
_LOCAL_NETWORKS = tuple(ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "169.254.0.0/16"))


def local_address(value):
    """Accept only private/link-local IPv4 unicast hosts."""
    try:
        address = ipaddress.IPv4Address(str(value).strip())
    except ipaddress.AddressValueError:
        return None
    if address.is_multicast or address.is_loopback or address.is_unspecified:
        return None
    if any(address in net and address not in (net.network_address, net.broadcast_address) for net in _LOCAL_NETWORKS):
        return str(address)
    return None


def normalize_mac(value):
    """Canonical identity shared by account and local setup."""
    value = str(value or "").strip().lower().replace(":", "").replace("-", "")
    return value if re.fullmatch(r"[0-9a-f]{12}", value) and value != "000000000000" else None


def broadcast_targets(adapters):
    """Respect enabled Home Assistant adapters, not hardcoded networks."""
    targets = {"255.255.255.255"}
    for adapter in adapters:
        if not adapter.get("enabled"):
            continue
        for ip in adapter.get("ipv4", []):
            try:
                interface = ipaddress.IPv4Interface(f"{ip['address']}/{ip['network_prefix']}")
            except (ValueError, KeyError):
                continue
            if local_address(interface.ip) and 1 <= interface.network.prefixlen <= 30:
                targets.add(str(interface.network.broadcast_address))
    return sorted(targets)


def parse_response(packet, host):
    """Parse length-prefixed device ID, MAC, firmware and product key.

    Only retain the MAC and model identifier; do not retain other payloads.
    Layout documented by spinrag/node-gizwits PROTOCOL.md (03/04 discovery).
    """
    host = local_address(host)
    if not host or len(packet) < 8 or packet[:4] != REQUEST[:4]:
        return None
    offset = 5
    first = packet[4]
    if first & 128:
        if len(packet) < 9:
            return None
        length = ((first & 127) << 8) | packet[5]
        offset += 1
    else:
        length = first
    if length != len(packet) - offset or packet[offset:offset+3] != b"\x00\x00\x04":
        return None
    offset += 3
    fields = []
    for _ in range(4):
        if offset + 2 > len(packet):
            return None
        size = int.from_bytes(packet[offset:offset+2], "big")
        offset += 2
        if offset + size > len(packet):
            return None
        fields.append(packet[offset:offset+size])
        offset += size
    _, mac, _, product = fields
    if len(mac) != 6 or not normalize_mac(mac.hex()):
        return None
    try:
        product_key = product.decode("ascii").lower()
    except UnicodeDecodeError:
        return None
    if not re.fullmatch(r"[0-9a-f]{32}", product_key):
        return None
    return {"mac": mac.hex(), "product_key": product_key, "local_ip": host}


def discover_devices(targets, *, host=None, mac=None, product_key=None, timeout=3.0):
    """Discover compatible candidates using only broadcast or a selected host."""
    found = {}
    if host is not None and not local_address(host):
        return []
    with _DISCOVERY_LOCK, socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("0.0.0.0", PORT))
        sock.settimeout(0.25)
        for target in dict.fromkeys(([host] if host else []) + list(targets)):
            try:
                sock.sendto(REQUEST, (target, PORT))
            except OSError:
                continue
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                packet, address = sock.recvfrom(2048)
            except socket.timeout:
                continue
            candidate = parse_response(packet, address[0])
            if not candidate or (host and candidate["local_ip"] != host):
                continue
            if mac and candidate["mac"] != mac:
                continue
            if product_key and candidate["product_key"] != product_key:
                continue
            found[candidate["mac"]] = candidate
            if mac or host:
                break
    return list(found.values())
