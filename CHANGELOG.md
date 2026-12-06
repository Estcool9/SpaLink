# Changelog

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
