# Contributing to SpaLink

Welcome! Start with [AGENTS.md](AGENTS.md), the [roadmap](ROADMAP.md) and the [architecture map](docs/ARCHITECTURE.md). Contributions should be focused, reproducible, and preserve supported installations. English is the canonical developer documentation language; user-facing changes must also be translated into French.

## Develop and test

Clone the repository, use Python 3.13 (the current CI baseline), and run from its root:

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install aiohttp
python -m unittest discover -s tests -v
python -m compileall -q custom_components/spalink_bestway
git diff --check
python scripts/check_distribution.py
```

Outside the HA runtime the HA-dependent tests are intentionally skipped. Do not count skips as passing. For the full v0.2.0 runtime baseline, use Docker with the repository mounted read-only:

```bash
docker run --rm -v "$PWD:/repo:ro" -w /repo --entrypoint python \
  ghcr.io/home-assistant/home-assistant:2026.12.0 \
  -m unittest discover -s tests -v
```

Check the actual minimum version in hacs.json and current workflows in .github/workflows/. The validation matrix covers 2026.11.0 (minimum) and 2026.12.0; keep it aligned with the declared minimum and a current stable version. Run the full suite on supported versions when changing HA APIs. GitHub Actions currently validates unit tests, HA runtime, Hassfest and HACS. Test cases must use synthetic fixtures, mocks or isolated local fake servers; public CI must never need a real spa or private credentials.

See [test plan](docs/TEST_PLAN.md) for what is and is not validated. Hardware tests require separate authorization and safe operating conditions.

## Make a pull request

1. Check issues, PRs and main; choose a roadmap item or create a scoped issue.
2. Branch from main (e.g. fix/lan-deadline or feat/model-capabilities). Avoid direct main pushes, unrelated cleanup and gratuitous dependency changes.
3. Add a regression test that fails before the fix. Keep entity IDs, config-entry identity, compatibility and physical safety invariants.
4. Update translations/en.json and translations/fr.json together, with identical keys and placeholders. Update English/French README, user guide and changelog for user-facing behavior. Update protocol docs only for verified observations.
5. Run tests and inspect the diff for regressions and secrets. State which checks actually ran, skipped or failed. Fill out the PR template, link an issue, describe rollback and note hardware evidence limitations.
6. Merge after authorization, green CI and review. Respect confirmation gates and preserve concurrent commits.

## Release process

Documentation-only PRs do not change the manifest version. For a release, update manifest.json and CHANGELOG.md together. Use patch versions for fixes, minor versions for additive features, and a documented migration for breaking changes. Use `X.Y.Z-beta.N` only for planned prereleases. Do not modify previous published tags.

After a versioned PR is merged and main validation succeeds, a maintainer can run **Actions → Publish validated release → Run workflow → main**. The workflow revalidates the code before creating the matching release and refuses to overwrite an existing release. Verify the actual tag, manifest, latest/prerelease flag, exact target commit and completed workflow. Report the resulting URL. Do not trigger an automatic private installation; installation is a separate owner decision. Rollback uses an earlier verified release and a user-controlled HA backup.

## Reporting problems

Use the GitHub issue templates, the [user guide](docs/USER_GUIDE.md), and [security guidance](SECURITY.md). Do not post passwords, tokens, device MACs, private URLs, private IPs or raw captures. Provide only a sanitized diagnostic export and minimal reproduction. The local protocol is not cryptographic device authentication; no internet port forwarding or safety bypass.
