# SpaLink for Bestway

Independent Home Assistant custom integration for Bestway smart spas. Cloud compatibility with the Bestway Connect account gateway (V01 and V02), plus experimental local Gizwits LAN control on the validated Hydrojet Pro model.

[![Open HACS repository](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Estcool9&repository=SpaLink&category=integration)
[![Validation](https://github.com/Estcool9/SpaLink/actions/workflows/validate.yml/badge.svg)](https://github.com/Estcool9/SpaLink/actions/workflows/validate.yml)

## Features

- Bestway Connect email/password and legacy visitor-ID setup.
- Cloud V01/V02 mapping inherited from upstream 1.5.2.
- Opt-in local LAN for an exact Hydrojet Pro product identifier; other models stay cloud-only.
- Local status retries with bounded backoff and rediscovery; optional firmware metadata is non-blocking.
- Local writes require ACK and status read-back. Uncertain writes are never automatically replayed.
- Thermostat, target temperature, water temperature, filtration, heating, bubbles, Hydrojet and supported diagnostic entities.
- French and English configuration.

## Installation (HACS custom repository)

1. Open HACS > Integrations > Custom repositories. Add `https://github.com/Estcool9/SpaLink` as an Integration, then download SpaLink for Bestway (enable prereleases for beta builds).
2. Restart Home Assistant, then Settings > Devices & services > Add integration > SpaLink for Bestway.
3. Sign in, choose the spa, and enable local LAN in Configure only for the supported Hydrojet Pro.
4. Check the connection type and verify status before operating equipment.

This is not yet a default HACS catalog listing or a Home Assistant Core integration. Availability requires independent review. This beta is not a replacement for the manufacturer's safety controls.

## Migration from New Bestway Spa

The new domain is `spalink_bestway`. Do not run both integrations against the same spa simultaneously. Back up Home Assistant, disable the old config entry, configure SpaLink separately and update dashboards/automations for new entity IDs. Keep the old integration disabled until validation is complete; rollback by disabling SpaLink and re-enabling the old entry. No registry editing or credential copying is required.

## Compatibility and safety

Local protocol support has been observed on one Hydrojet Pro controller (packet version 4); it is not guaranteed for all revisions. Cloud fallback is at setup only; cloud values can lag behind LAN. No dynamic failover or automatic write replay is implemented. Do not bypass physical safety interlocks; check the spa display and manual if faults occur. Never share credentials, MAC addresses, private IPs or raw packets in issues.

## Credits and license

Derived from [M1R4G376/New_bestway_spa](https://github.com/M1R4G376/New_bestway_spa) under MIT. Credits to the upstream contributors and referenced protocol projects, including cdpuk/ha-bestway and jimsawinner/ha-bestway. SpaLink is an independent community project, not affiliated with Bestway or Home Assistant. See LICENSE.
