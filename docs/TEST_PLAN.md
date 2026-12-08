# SpaLink validation plan

Reviewed against v0.2.0 (2026-12-08). This document separates test evidence from proposed hardware checks. See [contributing](../CONTRIBUTING.md) for runnable commands.

## Automated release gates

- Protocol and discovery parser tests: valid and malformed frames, exact product identity, input validation, ACK/read-back behavior.
- Resilience tests: bounded read attempts, uncertain writes not replayed, no-op control packets avoided, cloud state normalization.
- HA runtime tests: config-entry conversion with synthetic credentials, migration and stable identity, polling/command coordination, availability, fallback/recovery, translation parity, diagnostics.
- Compile and validate via Hassfest and HACS. Run the entire suite in the real HA runtime; HA-dependent skips outside HA are not full validation.

## Evidence at the v0.2.0 release

| Check | Evidence |
| --- | --- |
| Automated runtime tests | 59 passed in HA 2026.12.0; see [release validation](https://github.com/Estcool9/SpaLink/actions/runs/48013159490) |
| HACS / Hassfest | Passed in the same release workflow |
| Real Hydrojet Pro discovery and status reads | 5/5 read-only requests, 626/828/984/832/830 ms; one controller; median 830 ms |
| Account-free setup | Real local reads without a cloud client; HA config-entry conversion exercised in an isolated synthetic entry test |
| Production account-to-local conversion | Not independently verified for v0.2.0 |
| Physical commands on hardware | Not independently revalidated for v0.2.0; simulated command tests passed |
| Internet interruption, DHCP change, multiple spa hardware | Simulated where covered; real network/multi-device verification outstanding |
| Other models/firmware | Not established by this release |

Historical controller reports are not proof for a new build. Do not mark future release checks complete by copying this table.

## Optional owner-supervised hardware checklist

Only with explicit owner authorization, a correctly installed/filled spa, and the manufacturer's operating conditions. Never automate live actuator testing in public CI or use private user data as fixtures. Prefer read-only verification; stop immediately on fault/unexpected behavior. Record release/commit, model and firmware, result and sanitized evidence. Do not expose private addresses, MACs, passcodes or raw captures.

- [ ] Discover the exact supported model; verify a read-only status, climate water/setpoint temperatures, connection, error code and last sync.
- [ ] Verify manual refresh is a read, not an actuator operation. Check EN/FR labels and the single device with the expected supported entities.
- [ ] Separately verify an approved account-free setup or reconfigure on a backup/test installation; retain entry/device/entity identity. Verify no cloud requests from local-only mode.
- [ ] If explicitly authorized, observe recovery after a controlled network interruption and address change; verify no blind write or cloud write fallback.
- [ ] If explicitly authorized and safe, verify each supported physical control individually (power, filtration, Hydrojet, bubbles off/medium/high, heating and target temperature), with matching controller read-back. Do not run all actuators together or override safety limits. Restore prior state only when safe and approved.
- [ ] Observe visual state synchronization and whole-degree thermostat increments on the validated model; no redundant Number entity.
- [ ] Test a second model or firmware only through the capability/model validation process in [ROADMAP.md](../ROADMAP.md).

## Required PR evidence

Include test commands, actual pass/fail/skip counts, runtime versions, CI link, hardware versus simulated evidence, migration impact and rollback. For timing changes include repeatable latency/failure measurements (sample count, min/median/p95/max); do not infer a benchmark from one sample.
