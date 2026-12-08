# Architecture and code map

Reviewed at v0.2.0; check current main before editing. The integration domain is spalink_bestway. Configuration, transports, normalization, coordination and entities are deliberately separate.

## Flow

```mermaid
flowchart TD
    F[config_flow: local / account / legacy] --> E[HA config entry]
    E --> S[__init__: setup and model gate]
    S --> L[BestwayLocalAPI]
    S --> A[PreferredLanAPI]
    S --> C[Cloud API]
    A --> L
    A -->|read-only fallback| C
    L --> D[Normalized status]
    C --> D
    D --> Q[SpaLinkCoordinator]
    Q --> P[Climate / switches / select]
    Q --> T[Diagnostics / refresh]
    P -->|confirmed command| Q
```

- Local-only: discovery and LAN client; no cloud session.
- Account + LAN: identity-verified local reads/control, optional read-only cloud fallback, automatic recovery; no cloud writes while this mode is selected.
- Account cloud-only and legacy: separate clients, compatible device-specific vocabulary and confirmed reads.
- The coordinator owns polling and serializes I/O and commands; entities consume normalized status instead of independently polling. The refresh button requests a read only.

## Where to make changes

| File | Responsibility |
| --- | --- |
| manifest.json / hacs.json | version, integration metadata and minimum HA version |
| const.py | config keys, supported model gate, poll interval |
| config_flow.py | UI setup, duplicate prevention, reconfigure/reauth/options |
| __init__.py | select transport, setup/unload, registry migration, stable device information |
| discovery.py | private IPv4 validation, MAC normalization, enabled-adapter broadcasts, discovery response parser |
| local_api.py | Gizwits LAN session, validated Hydrojet Pro layout, retries/confirmation |
| spa_api.py | cloud and legacy API, account login, V01/V02 normalization |
| adaptive_api.py | LAN preference, read-only cloud fallback and recovery |
| coordinator.py | normalized status, telemetry, availability and command serialization |
| climate.py | thermostat with current/setpoint temperature, heating |
| switch.py / select.py | power/filter/Hydrojet and one bubble level selector |
| sensor.py / button.py | diagnostic states and manual refresh |
| diagnostics.py | sanitized opt-in diagnostic download |
| translations/en.json and fr.json | paired names, states, config screens and exceptions |
| icons.json / brand/ | translated-state icons and integration visual assets |
| number.py | obsolete unregistered platform; review migration before removal |
| tests/ | protocol, discovery, resilience and HA runtime tests |
| .github/workflows/ | validation, release, brand assets |

Paths for the integration files above are under custom_components/spalink_bestway/ except root hacs.json. See [protocol notes](PROTOCOL.md) and [LAN guide](HYDROJET_PRO_LAN.md) for known hardware evidence.

## Compatibility contracts

The config entry currently has schema version 3. The registered device identifier is (domain, entry_id); existing entities use entry-based unique IDs. Migration removes historical duplicates without renaming survivors. A mode or IP change must preserve the same config entry. Avoid changing these contracts unless an explicit migration is tested.

- Bubble raw options: off, medium, high. Local levels: 0, 40, 100 on the validated model. Legacy step-based semantics are different; do not merge them blindly.
- Temperature is native Celsius/Fahrenheit; the known local model stores whole-degree target values.
- Connection diagnostic raw enum: reachable, unreachable, device_offline, lan_unavailable. Transport currently uses display strings; changing these can affect automations.
- A successful status request records latency and last successful poll. A cloud response is not proof of fresh physical state; see roadmap REL-02.
- The single climate entity owns water and target temperature. Do not reintroduce a redundant number or temperature sensor by default.
- All uncertain writes raise an error, must not be replayed automatically, and require fresh status before further controls. Actual controls remain subject to manufacturer's safety interlocks.
- The model identifier is a public product-family identifier, not a specific device identity. MAC + model checking is not cryptographic authentication.

## Extension strategy

Implement a model-specific capability/codec layer in small steps before adding new hardware. Keep cloud vocabulary distinct from LAN frame layouts. Use synthetic fixtures with missing fields and unsupported capabilities. Do not infer firmware behavior or add controls from one packet capture alone.

Keep API calls outside the HA event loop; enforce cancellation and absolute deadlines as part of REL-01. Prefer HA-native config flow, coordinator, device/entity registry and diagnostics patterns instead of building parallel infrastructure. Use the roadmap to select one task at a time.
