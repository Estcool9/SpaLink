# Changelog

## 0.2.0 — stable account-free LAN setup

- Promote account-free setup from beta after regression and live read-only testing.
- Verify exact MAC and model before every local status read and control, for account-based and account-free entries.
- Use native HA options reload; avoid duplicate reloads during reconfiguration. Allow LAN-only address changes without asking to remove credentials again.
- Serialize polling and command transactions; block control after uncertain writes until fresh data arrives, and when the spa is explicitly offline. Skip redundant local writes when fresh status already matches.
- Coalesce manual refresh requests; preserve all entity IDs and both languages.
- Correct outdated protocol documentation and keep model limitations explicit.

## 0.2.0-beta.1 — account-free LAN setup

- New local setup without a Bestway account, with automatic discovery or private IPv4 address.
- Strict discovery response parsing and exact Hydrojet Pro product identity; only enabled HA network adapters used for broadcast targets.
- Local-only runtime does not create an HTTP session, cloud client or token.
- Revalidate MAC/product identity before local-only writes, rediscover after address changes or read failures.
- Reconfigure an existing compatible entry in place, with explicit credential-removal confirmation and duplicate prevention.
- English/French setup and error translations, documentation and regression tests.
- Wi-Fi onboarding and additional device families are not implemented. Existing account-based entries remain unchanged.

## 0.1.2

- Configurable polling interval, with conservative cloud and LAN limits.
- Optional LAN-only operation; read-only cloud fallback can be disabled. Back off failed fallback calls while continuing local recovery.
- Password fields are masked; verify device identity during reauthentication and handle repeated token rejection correctly.
- Avoid repeatedly requesting optional firmware metadata after an unsupported response.
- Bilingual translated action errors, options, state icons and complete user guides.
- Existing settings and entity IDs retained.

## 0.1.1

- Recover preferred LAN automatically after startup/network outages; cloud fallback is read-only to avoid stale-shadow control.
- Rename bubble select states to translated Off / Medium / High, using stable lowercase option IDs.
- Preserve the existing entity IDs, device, and configured backend preference.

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
