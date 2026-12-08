# SpaLink roadmap

Last reviewed: 2026-12-08, against the released v0.2.0 tree.

This is a prioritized, living backlog. Version labels below are proposed targets, not promises or dates. Each item should be one focused PR, with tests and release notes where applicable. Open/claim a GitHub issue before implementing an item; link its ID here and avoid parallel duplicate work. Do not mark an item done without evidence. [Agent instructions](AGENTS.md) · [Contributing](CONTRIBUTING.md) · [Architecture](docs/ARCHITECTURE.md).

## Current strengths and gaps

Already shipped: UI configuration without an account on the verified Hydrojet Pro, exact model-gated LAN discovery, optional read-only cloud fallback, stable entity identities, verified local command read-back, EN/FR translations, diagnostics and validated release workflow. The 59-test v0.2.0 suite is a baseline, not a coverage percentage or proof of every device/firmware. Only one Hydrojet Pro controller has current live read-only evidence. Physical switching for 0.2.0 has not been independently revalidated.

Current engineering findings:

| Finding | Evidence in v0.2.0 | Risk |
| --- | --- | --- |
| Per-operation timeouts are not a transaction deadline | local_api.py: sequential discovery/login/status reads and retry loops; recv_exact may continue while partial bytes arrive | High: stalled polls and actions |
| Discovery repeats on each LAN read | local_api.py + discovery.py: shared discovery lock and UDP exchange | Medium: overhead and multiple-device contention |
| Older permissive discovery branch remains | local_api.py: require_identity=False legacy path, although runtime LAN setup passes True | Medium: accidental unsafe use or code drift |
| Read-only cloud shadow and live controller state need clearer distinction | adaptive_api.py, coordinator.py, sensor.py: fallback updates freshness/transport | High: interpreting stale cloud data as a live reading |
| Reconfigure cannot switch back to account mode in place | config_flow.py: account-to-local and local IP update, no reverse account flow | Medium: avoidable re-add and entity churn |
| Capability and codec logic is distributed | local_api.py, spa_api.py, climate.py, select.py, switch.py | High for expanding hardware support |
| Transport is a display string, not a translated enum | coordinator.py and sensor.py: literal English transport labels | Medium: localization and automation compatibility |
| Diagnostic allowlist still allows arbitrary upstream strings | diagnostics.py: selected primitive fields, warning and firmware values | Medium: privacy and robustness; no known leak claimed |
| Test coverage unmeasured; CI runtime pinned to one HA version | tests/, validate.yml: mocks and real runtime; no coverage gate/matrix | High: regressions at supported-version boundaries |
| Obsolete implementation remains | number.py exists but is not forwarded as a platform | Low: confusing contributors; migration must still recognize old records |

## Next: 0.2.x — reliability first

### REL-01 — Absolute LAN deadlines (P0; 0.2.1)

**Goal:** Bound total wall-clock latency of reads and writes, including fragmented frames, lock wait and retries. Do not merely wrap a blocking thread in asyncio.wait_for and leave its socket running.

- [ ] Introduce a monotonic per-transaction deadline shared by discovery, connect, receive and read-back; cap socket timeout to remaining budget, close sockets on every exit.
- [ ] Retain read-only retries within the budget. Never retry a write with an uncertain result. Ensure a cancelled/unloaded request cannot start a second overlapping write.
- [ ] Add fake-controller tests for partial frames, delayed/absent ACK, connection loss, malformed lengths and bounded retries. Use synthetic addresses/fixtures.
- [ ] Measure baseline and new p50/p95 on read-only hardware if separately authorized; report sample size and failure count. Do not promise faster performance without measurement.

**Acceptance:** deterministic tests prove total budget and cleanup, no duplicate actuator packet, all previous tests pass. Relevant files: local_api.py, discovery.py, adaptive_api.py, tests/test_local_api.py, tests/test_resilience.py.

### REL-02 — Freshness, recovery and availability (P0; 0.2.1)

- [ ] Distinguish last successful local read, last cloud response and last confirmed command. Never label cloud shadow as live LAN telemetry.
- [ ] Define offline, unreachable, read-only and stale state semantics; test missing, malformed and partial data, fallback failure, repeated outages and automatic recovery.
- [ ] Keep existing diagnostic entity IDs/raw values compatible or explicitly migrate them. Keep new counters in opt-in diagnostics initially, not a dozen extra entities.
- [ ] Add explicit platform parallel-update limits and prove poll/refresh/action ordering, including cancellation and reload. Confirm refresh remains read-only.

**Acceptance:** offline/unconfirmed control is rejected without sending any command; fallback never writes; restored LAN enables controls only after valid status; existing automations remain compatible. Relevant files: coordinator.py, adaptive_api.py, sensor.py, button.py and platform files.

### REL-03 — Measured discovery optimization (P1; 0.2.1 or later)

- [ ] Benchmark discovery/login/read individually and test two simulated spas concurrently; remove obsolete permissive discovery after confirming no callers.
- [ ] Consider sharing discovery results for one short bounded window and reducing unnecessary broadcasts. Do not weaken identity verification for commands; assess DHCP reassignment explicitly.
- [ ] Preserve manual private IPv4 input and rediscovery on failure. Avoid subnet scans and arbitrary public destinations.

**Acceptance:** wrong-MAC/model responses are rejected; DHCP change/reuse and multiple-device tests pass; no regression in end-to-end latency/failure rate. Split from REL-01.

### UX-01 — Reversible setup and repair flows (P1; 0.2.2)

- [ ] Add clear LAN address editing for account-based LAN without forcing deletion of credentials; retain mode and settings. Add local-to-account reconfiguration only after verifying the same model/device and obtaining explicit credentials/consent.
- [ ] Use HA-native validation/reauth/reconfigure/repair patterns. Keep unique entry/device identity and all entities across transitions. Fail atomically on mismatch or unreachable target.
- [ ] Add translated recovery hints for unavailable LAN, expired account and blocked discovery; avoid repeated repair spam.

**Acceptance:** tests exercise real config-entry lifecycle with synthetic account data, unchanged entry/unique IDs, rollback on failure, no duplicate reload; account-free path still makes zero cloud requests.

### UX-02 — Diagnostic and localization polish (P1; 0.2.2)

- [ ] Redact untrusted diagnostic strings or constrain them to known formats. Test nested unexpected values, absent timestamps, offline transport and export with synthetic secrets.
- [ ] Consider translated transport enum/state labels; document migration/automation compatibility before changing raw state values. Do not hard-code display names to English/French on installed systems.
- [ ] Expose connection health details (failure count, recent recovery, latency distribution) in downloadable diagnostics or optional disabled-by-default entities only if needed. Avoid redundant temperature/maintenance sensors.
- [ ] Add a practical troubleshooting guide for routers/VLANs, IP reservation and cloud-only versus LAN-only.

**Acceptance:** EN/FR keys and placeholders match; diagnostics contain no account/device secrets; user-visible labels work in both languages and existing raw-state automations are accounted for.

### ENG-01 — Reproducible CI and contributor confidence (P0; independent small PR)

- [ ] Record real per-module test coverage and target improvement toward >95% in the HA quality-scale sense; do not claim the target prematurely. Add full config-flow/entity/service tests through HA lifecycle rather than only direct method calls.
- [ ] Test the minimum HA version declared in hacs.json and a current stable version. Add a non-blocking scheduled compatibility check for a newer HA version only if maintainers want it.
- [ ] Introduce Ruff/typing incrementally, baseline existing issues rather than mass reformatting; pin/maintain dependencies and Actions safely.
- [ ] Keep release workflow permissions minimal, validate exact commit, generate focused release notes, and verify tag/manifest/prerelease status. No publishing or deploying from unreviewed PRs.

**Acceptance:** documented local test commands, coverage report, supported version matrix, all required CI green, no secret-dependent public CI. Use the HA quality-scale checklist as an internal benchmark, not an official tier claim.

## 0.3.x — expand supported devices, one family at a time

### MODEL-01 — Capability registry and typed transport contract (P1)

- [ ] Separate validated model capabilities and codecs from transport. Model registry uses known product identifiers, firmware evidence, feature flags, supported temperature unit/range and bubble mapping.
- [ ] Keep unknown models cloud-only where supported; never choose a LAN codec by device name. Expose only actually supported controls (no Hydrojet on an AirJet-only spa).
- [ ] Define a typed normalized status contract and explicit missing/unknown values; retain compatibility with existing V01/V02 and legacy behavior.
- [ ] Add per-family synthetic fixtures, unsupported-model and disabled-feature tests, and an evidence-based compatibility table.

**Acceptance:** current Hydrojet Pro behavior/registry unchanged, no new model enabled by default without evidence. Refactor and first new model should be separate PRs.

### MODEL-02 — Confirm one additional model/firmware (P2; repeated for each family)

Request a sanitized compatibility report via the issue template: model/generation, firmware, HA/SpaLink version, available controls, read-only discovery status and redacted diagnostics. Use comparison projects for protocol hypotheses; review license/attribution, then independently verify. Start with read-only decoding. A controlled physical test must be authorized and performed under the manufacturer's conditions; no safety interlock bypass. Support status should say reported, read-only validated or physically validated, with release and firmware context. AirJet/V01, newer AirJet/V02, and pool pumps are candidates, not promises. Do not treat one Hydrojet Pro packet layout as universal.

## 0.4.x — useful user-facing features

### AUTO-01 — Optional energy/solar examples (P2)

- [ ] Provide standalone HA blueprints/examples for excess-solar heating, schedule/tariff windows, alerts on fault and lost connection, and manual override. Use user-supplied entities/thresholds, cooldowns and fail-safe behavior; leave automations disabled until explicitly configured.
- [ ] Avoid fake power/energy readings. If a separate measured energy sensor exists, document how to integrate it. Estimated consumption, if ever added, must be opt-in and labeled as estimated.
- [ ] Offer a minimal optional dashboard example using actual supported entities, not hardcoded entity IDs.

**Acceptance:** blueprint inputs validate, unavailable sensor disables automated heating, manual override wins, no automatic changes to a user's dashboard or automation configuration.

## Home Assistant Core contribution track

See [submission readiness](docs/SUBMISSION_READINESS.md) for the HACS checklist, applicable Bronze requirements, external library publication and the minimal single-platform Core contribution sequence (CORE-01 through CORE-06). The Core track must not destabilize the released custom integration.

## Research / later — not committed to a release

### RND-01 — Proactive discovery and local push

Investigate documented discovery events and whether the controller supports reliable status push/session reuse. Measure actual benefit and idle/disconnect handling. Prefer native HA mechanisms if available; do not add persistent connections that increase controller load. Keep polling fallback and correct identity handling.

### RND-02 — Wi-Fi onboarding without app/account

Investigate whether a documented, authorized onboarding protocol exists for specific hardware. This is separate from already-working account-free setup of a spa connected to Wi-Fi. Do not scan unrelated networks, extract credentials, force pairing/reset, flash firmware or promise feasibility. Require owner-controlled test hardware, reviewed design and separate explicit approval.

### RND-03 — Catalog and long-term maintenance

Verify whether SpaLink appears in the default HACS catalog. If absent, track the upstream catalog submission separately, follow current HACS requirements and avoid claiming approval before it is merged and propagated. Consider HA quality-scale gap review, contributor support and eventually packaging a standalone typed transport library only if complexity warrants it.

## References

- [Home Assistant integration quality scale](https://contributors.home-assistant.io/core/quality-scale/) and [rules](https://contributors.home-assistant.io/core/quality-scale/rules/) — internal benchmark, no official certification implied.
- [Home Assistant fetching data](https://contributors.home-assistant.io/core/integrations/fetching-data/) — coordinator, debounced refresh and parallel requests.
- [cdpuk/ha-bestway](https://github.com/cdpuk/ha-bestway) — generation-specific compatibility and contributor workflow.
- [M1R4G376/New_bestway_spa](https://github.com/M1R4G376/New_bestway_spa) and [jimsawinner/ha-bestway](https://github.com/jimsawinner/ha-bestway) — existing cloud implementations and attribution; verify current behavior and license before reusing code.
- [Protocol notes](docs/PROTOCOL.md) — observed local layout, limited to validated hardware.
