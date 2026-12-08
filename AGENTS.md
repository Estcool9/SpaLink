# SpaLink — contributor and agent instructions

Read this file first, then [ROADMAP.md](ROADMAP.md), [CONTRIBUTING.md](CONTRIBUTING.md) and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). These instructions apply to the entire repository. They are guidance for humans and coding agents, not permission to access a user's network or devices.

For HACS and Core contribution preparation, read [submission readiness](docs/SUBMISSION_READINESS.md). Core eligibility is a separate project; do not claim acceptance from HACS validation.

## Mission and baseline

SpaLink for Bestway is an independent, local-first Home Assistant custom integration. The released baseline is v0.2.0 (8 December 2026): 59 automated tests in Home Assistant 2026.12.0, HACS and Hassfest passed, and read-only testing on one Hydrojet Pro. The release tag is the source of truth; check current main, issues, releases and CI before working. Do not treat this dated baseline as the latest version forever.

- Integration domain: `spalink_bestway`; minimum HA version is declared in hacs.json.
- Account-free LAN, account-based LAN with optional read-only cloud fallback, cloud-only and legacy modes are separate supported paths. The exact Hydrojet Pro product identifier gates the known LAN layout.
- Keep the interface small: power, filter, Hydrojet, climate, bubbles and six diagnostic entities including the refresh button. New capabilities should be optional/model-gated and justified by a user need.
- Maintain English and French translations and documentation. Do not force a language globally or rename a user's existing entity IDs.

## Invariants: do not break

1. Preserve domain, config-entry ID, registry device identity, existing entity unique IDs and entity IDs. Any deliberate state/schema change needs a documented migration, compatibility tests and release notes.
2. Never guess a model's writable datapoints or accept a device based on name/IP alone. Match the exact supported identity before LAN traffic that controls a device. Treat UDP identity as non-cryptographic; use a trusted IoT LAN.
3. No blind write retries, optimistic physical state, cloud write fallback or commands while the device is explicitly offline. A successful transport ACK is not sufficient. Confirm state with the controller; skip only a freshly verified no-op.
4. No automatic physical tests, changes to private HA, network scans, Wi-Fi provisioning, factory resets, error clearing, firmware flashing or unsafe actuator operations. Hardware validation requires a separate explicit owner authorization and the manufacturer's operating conditions.
5. Account-free mode must not create a cloud client/session or require credentials. Keep cloud-only and legacy compatibility unless an explicit deprecation plan is approved.
6. Never commit credentials, tokens, passcodes, account identifiers, private addresses, device MACs, HA backups, private server URLs or raw captures containing personal/device secrets. Use synthetic fixtures. Public model identifiers and documented protocol constants are not device credentials.
7. Do not claim compatibility, hardware control, release publication, official HA quality tier or HACS default-catalog acceptance unless verified. Distinguish mocked tests, actual HA runtime tests, read-only hardware tests and supervised physical tests.

## Workflow for the next task

- Inspect current main and open issues/PRs; avoid duplicate work. Pick one bounded roadmap item and its acceptance criteria. Review the relevant code and upstream behavior. Do not bundle unrelated features.
- Create a descriptive branch from current main. Preserve concurrent changes. Implement tests and changes together; update both languages, user-facing docs and changelog where relevant.
- Run the commands in CONTRIBUTING.md. Check formatting/diff and absence of secrets. Test minimum supported HA and current HA when the environment allows; do not imply skipped tests passed.
- Push a focused commit and open a PR with scope, reasoning, test results, compatibility, risks and rollback. Wait for all required checks; respect review and confirmation gates. Never bypass them with a direct push to main.
- Merge only when authorized and green, using the expected head SHA. If publishing is requested, dispatch the validated release workflow from main after version changes are merged. Verify the actual tag, release type, SHA and CI result. Never overwrite an existing release or silently deploy to private HA.
- Update ROADMAP.md/issue progress with evidence. A documentation-only change does not require a new integration version.

## First task for an unfamiliar agent

Start with roadmap item REL-01 (bounded LAN I/O). Reproduce the timeout problem in a deterministic fake socket/controller before changing production code. Do not begin with multi-model support or a full rewrite.
