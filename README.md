<p align="center">
  <img src="custom_components/spalink_bestway/brand/icon.png" width="96" alt="SpaLink icon">
</p>

# SpaLink for Bestway

Control your Bestway spa from Home Assistant — no Bestway account needed on supported local models.

[![Open in Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Estcool9&repository=SpaLink&category=integration)
[![Validation](https://github.com/Estcool9/SpaLink/actions/workflows/validate.yml/badge.svg)](https://github.com/Estcool9/SpaLink/actions/workflows/validate.yml)

**English** · [Français](README.fr.md) · [Releases](https://github.com/Estcool9/SpaLink/releases) · [Report an issue](https://github.com/Estcool9/SpaLink/issues)

## Features

| Control | Diagnostics |
| --- | --- |
| Thermostat: current and target temperature, heating | Connection and transport |
| Power, filtration and Hydrojet | Request latency and last successful sync |
| Bubbles: Off / Medium / High | Fault code, refresh and diagnostic export |

- One device per spa, with stable entity IDs and English/French translations.
- Account-free local discovery or manual IP setup for the validated Hydrojet Pro.
- LAN-first, identity-checked reads and writes, automatic reconnection and confirmed commands. No automatic replay of uncertain writes.
- Adjustable polling and optional read-only cloud fallback.

## Compatibility

| Connection | Support |
| --- | --- |
| Local LAN (Gizwits) | Account-free; experimental, validated on one Hydrojet Pro controller |
| Bestway Connect account | Cloud V01/V02; model capabilities vary |
| Legacy visitor configuration | Retained for existing installations |

Home Assistant **2026.11+**. The spa must already be connected to Wi-Fi. Only account-based setup requires Bestway Connect. The integration does not bypass the manufacturer's safety controls.

## Install

1. Open **Settings → Marketplace → Add from link** and enter `https://github.com/Estcool9/SpaLink`. Install the latest stable release.
2. Open **Settings → Devices & services → Add integration → SpaLink for Bestway**.
3. Select **Local network (no Bestway account)** for a supported Hydrojet Pro, or sign in with Bestway Connect for cloud-compatible devices.
4. Discover the spa or enter its private IPv4 address, then confirm the detected device.

For HACS, add the same URL as a custom integration repository. Default catalog inclusion is pending.

## Configure

Open the integration's **Configure** dialog to change the polling interval (15–120 s for LAN; 30–120 s for cloud) or the connection settings. The default is 30 s LAN / 60 s cloud. With LAN selected, the spa automatically reconnects; optional cloud fallback is read-only and controls stay unavailable until local communication recovers. Account-free mode never creates a cloud session. Existing compatible entries can switch via **Reconfigure** after explicit confirmation; this keeps their entity IDs but removes cloud credentials from the active entry. Latency measures a full status request, not network ping. Refresh spa status requests a read only. A matching local state avoids a redundant actuator command.

## Development

[Roadmap](ROADMAP.md) · [Contributing](CONTRIBUTING.md) · [Agent instructions](AGENTS.md) · [Architecture](docs/ARCHITECTURE.md) · [HACS / Core readiness](docs/SUBMISSION_READINESS.md)

## Help

- [Troubleshooting and migration](docs/USER_GUIDE.md)
- [LAN protocol notes](docs/HYDROJET_PRO_LAN.md)
- [Changelog](CHANGELOG.md)

Independent community project, not affiliated with Bestway or Home Assistant. MIT license. Based on [New_bestway_spa](https://github.com/M1R4G376/New_bestway_spa), with protocol work credited to [cdpuk/ha-bestway](https://github.com/cdpuk/ha-bestway) and [jimsawinner/ha-bestway](https://github.com/jimsawinner/ha-bestway).
