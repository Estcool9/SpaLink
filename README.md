# SpaLink for Bestway

<p align="center"><img src="custom_components/spalink_bestway/brand/icon.png" alt="SpaLink" width="120"></p>

Independent Home Assistant custom integration for Bestway smart spas. Cloud compatibility with the Bestway Connect account gateway (V01 and V02), plus experimental local Gizwits LAN control on the validated Hydrojet Pro model.

<!-- MARKDOWN FOR GITHUB -->
[![Open in Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Estcool9&repository=SpaLink&category=integration)
[![Validation](https://github.com/Estcool9/SpaLink/actions/workflows/validate.yml/badge.svg)](https://github.com/Estcool9/SpaLink/actions/workflows/validate.yml)

## Features

- Bestway Connect email/password and legacy visitor-ID setup.
- Cloud V01/V02 mapping inherited from upstream 1.5.2.
- Use local LAN by default on newly configured, validated Hydrojet Pro models; cloud-only for other models. If LAN is enabled, Home Assistant retries transient failures without silently switching to the cloud. Disable LAN in Configure to explicitly use the cloud.
- Local status retries with bounded backoff and rediscovery; optional firmware metadata is non-blocking.
- Local writes require ACK and status read-back. Uncertain writes are never automatically replayed.
- Thermostat (water temperature, target and heating), power, filtration, Hydrojet and a single bubble-level selector.
- Useful diagnostics: transport, status request latency (milliseconds, not a ping), last successful sync, fault code and API reachability. A read-only refresh button and redacted diagnostic download.
- Cloud commands require a matching reported status, with bounded read-only verification; no uncertain write replay.
- French and English configuration.
- One Home Assistant device per spa, with stable entity identifiers and grouped diagnostic sensors.
- No filter or chlorine reminder entities; use Home Assistant automations if desired.

## Installation — Home Assistant Marketplace (2026.11+)

1. In Home Assistant, open **Settings → Marketplace** and select **Add from link**. Connect GitHub if prompted.
2. Enter `https://github.com/Estcool9/SpaLink`, choose Integration if asked, then open SpaLink for Bestway and select Install. Choose the current published version.
3. Follow the setup prompt or open Settings → Devices & services → Add integration → SpaLink for Bestway. Restart only if Home Assistant requests it.
4. Sign in, choose the spa, and check the local LAN preference in Configure for the supported Hydrojet Pro.
5. Check the connection type and verify status before operating equipment.

SpaLink is an independent community integration, an early 0.x community release. LAN control remains experimental. It is not yet listed by default in the Marketplace catalog; you can add it from its link. It is not built into Core, audited or supported by the Home Assistant project. Older HACS installs can use the custom repository route if their Home Assistant version meets the manifest requirements. This integration is not a replacement for the manufacturer's safety controls.

## Installation en français

Dans Home Assistant 2026.11 ou supérieur : **Paramètres → Marketplace → Ajouter depuis un lien**. Saisissez `https://github.com/Estcool9/SpaLink`, ouvrez la fiche SpaLink et installez la version bêta si souhaité. Configurez votre compte Bestway dans Appareils et services. Le LAN est privilégié automatiquement pour le Hydrojet Pro compatible ; vérifiez ce réglage dans Configurer. Ne laissez pas l'ancienne intégration piloter le même spa simultanément.

## Updating to 0.1.1

The bubbles selector now shows translated Off / Medium / High (Arrêt / Moyen / Fort). If you have automations, templates or scripts referencing the old select options `Off`, `L1`, or `L2`, replace them with `off`, `medium`, or `high` respectively. The entity ID and physical protocol values are unchanged. If LAN is unreachable, Home Assistant retries setup and polling; switch to cloud explicitly only if necessary. A successful cloud read does not prove that the reported state is current.

## Updating from SpaLink betas

Beta.2 merged duplicate devices and removed reminders. Version 0.1.0 removes redundant heater and bubbles switches, target-temperature number, duplicate water temperature and Hydrojet sensors, and optional firmware/OTA sensor clutter. The thermostat is the single source for water and target temperatures and heating. Use the existing climate entity and bubble selector in automations. Remaining IDs are preserved. The latency reflects the duration of a successful status request, and the cloud may still expose stale shadow data. Update from the Marketplace and restart if requested.

## Migration from New Bestway Spa

The new domain is `spalink_bestway`. Do not run both integrations against the same spa simultaneously. Back up Home Assistant, disable the old config entry, configure SpaLink separately and update dashboards/automations for new entity IDs. Keep the old integration disabled until validation is complete; rollback by disabling SpaLink and re-enabling the old entry. No registry editing or credential copying is required.

## Compatibility and safety

Local protocol support has been observed on one Hydrojet Pro controller (packet version 4); it is not guaranteed for all revisions. When LAN is selected, Home Assistant retries local setup and polling instead of silently falling back to potentially stale cloud values. Cloud remains available as an explicit configuration choice. No automatic write replay is implemented. Do not bypass physical safety interlocks; check the spa display and manual if faults occur. Never share credentials, MAC addresses, private IPs or raw packets in issues.

## Credits and license

Derived from [M1R4G376/New_bestway_spa](https://github.com/M1R4G376/New_bestway_spa) under MIT. Credits to the upstream contributors and referenced protocol projects, including cdpuk/ha-bestway and jimsawinner/ha-bestway. SpaLink is an independent community project, not affiliated with Bestway or Home Assistant. See LICENSE.
