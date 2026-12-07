# Changelog

## 0.1.1

- Fix silent LAN-to-cloud fallback after Home Assistant restarts. Let HA retry a temporarily unreachable local spa.
- Eliminate redundant LAN probe during initial setup.
- Native translated bubble modes and state icons: off, medium, high. Existing automations using Off/L1/L2 need updated option values; entity ID unchanged.
- Regression tests for startup retry, explicit cloud choice and bubble mapping.

## 0.1.0 — first public release

- Five primary controls: power, filter, Hydrojet, thermostat and bubbles selector.
- Remove duplicate/unsupported sensors and controls with registry migration, including idempotent upgrades from beta.2.
- Add status latency, last successful sync, connection health and refresh diagnostics.
- Confirm cloud commands against reported status with bounded read-only retries; never replay an uncertain write.
- Fix thermostat turn-on/off actions and model-specific bubble selection.
- Redacted diagnostics export and correct firmware metadata.
- Prefer LAN for new validated Hydrojet Pro entries; preserve existing configuration preferences.
- Avoid optional firmware reads on actuator commands, never confirm absent values, and reduce sensitive logging.
- Simplify Marketplace README badge.

## 0.1.0-beta.2

- Unify all entities under one named spa device; migrate existing sensor registry IDs and remove obsolete reminder entities.
- Remove filter and chlorine reminders and reset buttons.
- Fix cloud thermostat heat refresh, show known heating/idle phases, improve diagnostics.
- Preserve beta.1 settings and existing entity IDs where possible.

## 0.1.0-beta.1

- Independent integration domain and HACS metadata.
- Upstream V01 cloud compatibility and corrected account/options flows.
- Exact model allowlist for experimental LAN control.
- Bounded read retries and rediscovery; optional firmware data no longer blocks polling.
- Stable per-entry identifiers; unknown switch states are not interpreted as on.
- Regression tests and CI workflows. Physical validation and catalog review pending.
