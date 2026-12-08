# Distribution and Home Assistant Core readiness

Audited 2026-12-08 against stable v0.2.0. These are separate processes. Passing HACS validation is not Core acceptance or a quality-scale award. Recheck upstream requirements before a new submission.

## A. HACS default catalog

The released integration is ready for submission as a community custom integration. No runtime changes or version bump are needed just for this listing.

| Requirement | Evidence at audit |
| --- | --- |
| Public, non-archived GitHub repository; issues enabled | Estcool9/SpaLink |
| Description, topics, README and license | Description and six topics verified; MIT |
| One integration in custom_components | spalink_bestway |
| Manifest and HACS metadata | manifest.json, hacs.json; minimum HA 2026.11.0 |
| Local brand images | brand/icon.png 256x256 RGBA and icon@2x.png 512x512 RGBA |
| No identified conflicting Core domain | spalink_bestway manifest absent in Core dev at audit |
| HACS validation without ignore | [Green check](https://github.com/Estcool9/SpaLink/actions/runs/48012844050/job/147294705665) |
| Hassfest | [Green check](https://github.com/Estcool9/SpaLink/actions/runs/48012844050/job/147294705293) |
| Stable release created after validation | [v0.2.0](https://github.com/Estcool9/SpaLink/releases/tag/v0.2.0), [release workflow](https://github.com/Estcool9/SpaLink/actions/runs/48013159490) |

Run `python scripts/check_distribution.py` from the repository root for a repeatable local preflight. It is not a replacement for upstream checks. The preparation branch adds this preflight to CI/release and expands runtime testing to HA 2026.11.0 and 2026.12.0; those additional CI checks must be verified before merge.

### Submit and track

1. Confirm the repository is not already in [hacs/default integration](https://github.com/hacs/default/blob/master/integration) and no equivalent open PR exists.
2. Use the existing fork branch [Estcool9/default:add-spalink](https://github.com/Estcool9/default/tree/add-spalink). At audit it was based on upstream master and added only Estcool9/SpaLink in sorted order. Recheck the diff before submission.
3. [Open the comparison](https://github.com/hacs/default/compare/master...Estcool9:default:add-spalink?expand=1), use the exact current upstream PR checklist and include the links to the stable release and successful HACS/Hassfest runs. Allow maintainer edits. Do not request reviews or merge an upstream catalog PR yourself.
4. Submit under the owner's account; disclose material limitations honestly. Record the PR URL and actual state when created. Review and catalog propagation are controlled by HACS, not this project.

At audit there was no catalog entry or submitted PR from the prepared branch. Update this status once a real PR exists; do not claim inclusion before merge and propagation.

## B. Home Assistant Core (future, not yet ready)

Core eligibility requires an established product available to users, all applicable Bronze rules, a separate communication library, and a small first PR. Plan for a local-only, climate-only initial contribution, subject to maintainer feedback. Do not submit the complete custom integration as a code dump. Keep the existing HACS integration and entity IDs stable until an explicit transition plan exists.

### Bronze gap review

| Rule / area | State | Next work |
| --- | --- | --- |
| action-setup, docs-actions/triggers/conditions | Check applicability | First Core PR uses standard climate actions only; justify genuinely inapplicable rules |
| appropriate-polling | Partial | REL-01/03: bound wall-clock budgets, benchmark and justify polling |
| brands | Partial | Separate PR to home-assistant/brands under core_integrations/<agreed-domain>; use appropriately licensed images; no local brand directory in Core |
| common-modules | Partial | Separate protocol/client from HA entity code; reuse common code |
| config-flow, test-before-configure | Partial | Local read validation exists; choose one minimal Core flow and exercise full HA flow lifecycle |
| config-flow-test-coverage | Open | 100% measured coverage for all initial config flows, including recovery from errors and duplicate setup; existing 59 tests do not establish this |
| dependency-transparency | Open | Reusable Python package, OSI license, source tag, public CI-built PyPI release; pin version in Core manifest |
| docs-high-level-description, docs-installation-instructions, docs-removal-instructions | Partial | Bilingual custom guide exists; prepare matching home-assistant.io integration page in a separate docs PR |
| entity-event-setup | Review | Verify subscriptions and cleanup in HA lifecycle tests |
| entity-unique-id, has-entity-name | Implemented in custom integration | Verify stable identity and entity behavior in new Core adapter |
| runtime-data | Open | Replace integration-specific hass.data storage with typed ConfigEntry.runtime_data; verify unload/reload and diagnostics |
| test-before-setup | Partial | Verify full setup success/failure, ConfigEntryNotReady and proper retries |
| unique-config-entry | Partial | Local/account duplicate MAC logic exists; verify actual flow manager behavior; decide scope of legacy mode |

This is an engineering checklist, not an official quality-scale declaration. No Bronze/Gold/Platinum status is claimed. Silver and higher rules are later enhancements; do not make the first Core PR larger to pursue them.

### Sequence of implementation

- **CORE-01 — communication library:** review attribution/licenses and reuse existing maintained libraries where possible; otherwise extract pure discovery, validated Hydrojet codec and LAN session code into a small HA-independent typed package. Resolve REL-01 deadlines first. Use fake-controller tests, build source/wheel in public CI, verify reproducible artifact/version and publish via authorized PyPI trusted publishing. Do not invent PyPI ownership or add an unpublished requirement to production.
- **CORE-02 — HA adapter:** use typed runtime_data, native config flow/coordinator, stable identity, clear setup errors, full unload/reload, explicit parallel update behavior. Prototype a climate-only local implementation in an isolated Core development checkout. Do not remove cloud/legacy platforms from existing SpaLink.
- **CORE-03 — full test gate:** use HA Core's pytest fixtures and measure 100% config flow coverage, test errors/recovery/duplicates and climate services with mocks. Run applicable formatting, typing, hassfest and tests in current Core checkout; follow current developer workflow. Test supported HA versions for the HACS adapter separately.
- **CORE-04 — documentation and branding:** confirm agreed integration domain and product naming with maintainers; prepare home-assistant.io documentation and brands PR. Include prerequisites, removal, model limits and evidence. Avoid claims of manufacturer endorsement.
- **CORE-05 — submission:** check the current contribution guidelines and any contributor/CLA requirements; disclose material code provenance when required. Provide product context, link to the published library, actual test evidence, issue/PR references and supported model scope. Submit only the minimal initial platform. Do not send unreviewed full repository code into Core.
- **CORE-06 — follow-up:** only after initial acceptance, discuss additional platforms, diagnostics, optional cloud modes and a tested migration path for existing HACS users. HACS does not accept a custom integration overriding a Core domain, so coordinate listing/transition before any conflict is introduced.

Do not automatically operate equipment or access a private HA installation for Core validation. No real device credentials or private network identifiers in source, tests, logs or public CI.

## Primary references

- [HACS publication](https://www.hacs.xyz/docs/publish/start/)
- [HACS inclusion](https://www.hacs.xyz/docs/publish/include/)
- [Contributing an integration to Core](https://developers.home-assistant.io/docs/core/integration/contributing_to_core/)
- [Integration quality scale rules](https://developers.home-assistant.io/docs/core/integration-quality-scale/rules/)
- [Dependency transparency](https://developers.home-assistant.io/docs/core/integration-quality-scale/rules/dependency-transparency/)
- [Config flow test coverage](https://developers.home-assistant.io/docs/core/integration-quality-scale/rules/config-flow-test-coverage/)
- [Runtime data](https://developers.home-assistant.io/docs/core/integration-quality-scale/rules/runtime-data/)
- [Brand images](https://developers.home-assistant.io/docs/core/integration/brand_images/)
