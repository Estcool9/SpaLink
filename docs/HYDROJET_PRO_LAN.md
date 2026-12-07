# Hydrojet Pro: local LAN backend

## Scope

The fork retains the existing integration domain (`spalink_bestway`), account-based Bestway Connect login, legacy visitor-ID configuration, and cloud backend. It adds a local Gizwits GAgent client for Hydrojet Pro. The account flow provides the spa's MAC address; the local backend uses that value for LAN discovery and does not send account credentials to the local controller.

The local backend is selected first for account-based entries when a MAC is present and an initial LAN status request succeeds. If local discovery or login fails during setup, the existing Bestway cloud account backend is used as a fallback. Once the local backend is selected, polling and writes use the LAN protocol.

## Install the prerelease

The fork's default branch contains this implementation and prerelease `v1.6.0-beta.4` is published.

- **Marketplace:** open **Settings → Marketplace → Add from link**, enter `https://github.com/Estcool9/New_bestway_spa`, and enable prereleases when the option is available.
- **Manual installation:** download [New_bestway_spa.zip](https://github.com/Estcool9/New_bestway_spa/releases/download/v1.6.0-beta.4/New_bestway_spa.zip), back up the existing integration directory, replace `custom_components/spalink_bestway`, and restart Home Assistant.

Do not leave a second copy of the `spalink_bestway` integration installed alongside the fork. Existing upstream installations should be backed up and replaced, not duplicated.

## Compatibility proven so far

| Item | Observed value |
|---|---|
| Product/model | Bestway Hydrojet Pro |
| LAN protocol | Gizwits GAgent |
| Discovery | UDP 12414 |
| Control/status | TCP 12416 |
| Wi-Fi firmware | `04X3000B` |
| MCU firmware | `D3071011` |
| TRD hardware/firmware ID | `P3A30005` |
| Datapoint payload | packet version 4 |

This table describes one tested controller, not a guarantee for every Hydrojet Pro hardware revision or related Bestway model.

## Network setup

1. Keep the spa paired to the Bestway Connect account used by the existing integration.
2. Make sure Home Assistant and the spa are on the same reachable LAN/VLAN.
3. Ensure UDP broadcast traffic on port `12414` and TCP traffic on port `12416` are not blocked between Home Assistant and the spa.
4. After restarting Home Assistant, check the integration connection-type sensor. When local selection succeeds, it reports `LAN (Gizwits)`.

No local IP address or device MAC should be hard-coded in this repository. The backend discovers the controller from the MAC stored in the user's config entry.

## Entity coverage

- Spa power
- Heater state
- Filter state
- Bubble/wave level (`Off`, `L1`, `L2`)
- Hydrojet state
- Target temperature
- Water temperature and controller diagnostic sensors already exposed by the integration

For local Hydrojet Pro, target temperature is stored as a whole-degree datapoint. Both the Number entity and Climate entity therefore expose a 1 °C step. The cloud path retains the original 0.5 °C step where supported.

The physical meaning and safety interlocks for each control remain governed by the spa controller. Do not start a heater or pump unless the spa is correctly filled and installed according to Bestway's instructions.

## State synchronization and the visual flicker

A local command is considered confirmed only when it receives the matching command ACK and the requested state subsequently appears in a status read-back. If an ACK arrives but the state does not, the entity service raises a Home Assistant error and a warning is logged.

When a command is confirmed, the exact full status snapshot that confirmed it is sent to the Home Assistant coordinator. The entity does not immediately issue another status request, which could briefly return an older shadow value. This is intended to remove the visual ON → OFF → ON flicker without optimistically forcing a state that the controller has not confirmed.

The owner reports that physical commands operate correctly. The final UI result after this fix still needs confirmation on the dashboard.

## Climate API

The Climate entity uses Home Assistant's native temperature properties (`native_current_temperature`, `native_target_temperature`, `native_temperature_unit`) to avoid deprecated Climate API members. For local Hydrojet Pro its `target_temperature_step` is 1 degree.

## Debug logging

Temporarily add this to `configuration.yaml`:

```yaml
logger:
  logs:
    custom_components.spalink_bestway: debug
```

Restart Home Assistant, reproduce one control change, then remove debug logging when finished. Before publishing logs, redact account details, tokens, MAC addresses, and private IP addresses.


## Account-free discovery (0.2.0)

Read-only discovery parses the length-prefixed identity fields in the documented [Gizwits discovery response](https://github.com/spinrag/node-gizwits/blob/main/PROTOCOL.md#0304-discovery-udp). Only the MAC and model product identifier are retained. The exact validated product identifier is required; no guessing from device names or IP addresses. Home Assistant’s enabled adapter configuration is used for broadcasts, with an optional private IPv4 target. This does not provision Wi-Fi or authenticate network peers cryptographically; use a trusted IoT LAN.
