# Hydrojet Pro — local connection

This technical note describes SpaLink's supported local transport. For setup instructions see the [English/French user guide](USER_GUIDE.md).

## Scope

SpaLink supports account-free local setup and account-based LAN preference for a single validated Hydrojet Pro product identifier. The spa must already be connected to Wi-Fi. Other models remain cloud-only unless independently validated. A stable release is not a certification of all spa hardware.

| Item | Tested configuration |
| --- | --- |
| Protocol | Gizwits GAgent |
| Discovery | UDP 12414 |
| Status and control | TCP 12416 |
| Wi-Fi firmware | 04X3000B |
| MCU firmware | D3071011 |
| TRD identifier | P3A30005 |
| Datapoint payload | Version 4 |

## Discovery and recovery

The [Gizwits discovery protocol](https://github.com/spinrag/node-gizwits/blob/main/PROTOCOL.md#0304-discovery-udp) provides length-prefixed identity fields. SpaLink accepts only the expected MAC and validated product identifier. Discovery uses enabled Home Assistant IPv4 adapters and a last known private address. The address is not the device identity; it can change.

Use a trusted IoT LAN. Discovery is not cryptographic device authentication. Do not forward the controller's ports to the Internet. On routed networks, use a reachable private address if broadcast traffic cannot cross the router. No Wi-Fi provisioning or firmware flashing is implemented.

## Command confirmation

A local request reads the current state before sending a control packet. If the requested state is already present, no actuator packet is sent. Otherwise, a matching acknowledgement and a matching status read-back are required. No uncertain write is replayed automatically. The confirmed snapshot updates the coordinator; polling and command transactions are serialized. A failed or uncertain local write disables controls until a new successful read. An explicitly offline cloud device cannot be commanded.

Account-free mode creates no Bestway cloud client or session. For an account-based LAN entry, optional cloud fallback is explicitly read-only; it does not permit control while LAN is unavailable. Cloud-only entries are supported separately, but their reported shadow may lag the physical controller.

## Entities

One thermostat exposes water and target temperatures and heating, with a whole-degree target step. Power, filtration and Hydrojet have switches; bubbles use a single translated Off/Medium/High selector. Diagnostics include connection, transport, error code, request latency, last sync and a read-only refresh button. No duplicate temperature or maintenance entities.

The manufacturer's instructions and safety interlocks remain essential. Do not operate a heater or pump unless the spa is correctly filled and installed.

## Validation and support

Automated tests cover frame handling, model identity, retries, command confirmation, uncertain writes, HA configuration, registry migration and bilingual translations. Live testing has verified discovery and status reads on one Hydrojet Pro controller. Physical switching has not been independently revalidated for this release. Additional hardware revisions require separate testing.

Download diagnostics from Home Assistant's integration menu when reporting an issue. Review the export and redact credentials, MAC addresses, private addresses and raw packet captures before sharing.
