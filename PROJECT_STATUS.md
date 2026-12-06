# PropForge project status

Updated 2026-12-06 (Europe/Zurich).

## v0.2.0 release candidate

Ready for publication approval. The local branch is `codex/v0.2.0-rc`. GitHub `main` is at `f7d3536` and v0.1.0 is the only published release. The candidate is prepared locally.

- Preserved the inherited implementation at `c09b3b3` and in `tests/_output/recovery/`. The prototype hash matches its baseline.
- The final full Blender 5.3.0 run passed 32 prototype tests and 146 extension tests with zero failures, errors or skips.
- The repeatable release gate passed 14 additional automation regressions. Its latest complete run verified clean code commit `bb09984`; subsequent handoff changes are documentation only. See `tests/_output/release-gate/run-w15nlhk1/result.json`.
- Blender validated the ZIP. The installed copy passed the offline restart, OptiX render, export, registration and sidebar checks. All three presets passed Blender re-import checks.
- The installable package is `dist/propforge-0.2.0.zip`. Its companion checksum is `dist/propforge-0.2.0.zip.sha256`.

## Automation and API status

`tools/release_candidate.ps1 -RequireGpu` executes the complete local gate, saves fresh evidence and promotes only a verified package. No schedule or paid background agent was created. The assistant can run the workflow directly. See [automation](AUTOMATION.md).

Anthropic model requests remain blocked: the authenticated Claude Max session does not verify promotional API eligibility, and the remaining balance and limits could not be inspected through the available browser. No model request was made in this takeover run, no credits were purchased, and no billing settings changed. Local development and release preparation do not depend on this blocker.

## Publication handoff

After approval, verify GitHub `main` still matches the release base and that the `v0.2.0` tag is available. Publish the reviewed source commit, tag it `v0.2.0`, and attach the verified ZIP and checksum to the GitHub release. Use [the prepared release body](RELEASE_NOTES_v0.2.0.md). The proposed release is a pre-release, matching the project's existing release convention and reflecting the tested platform scope. Verify the published tag, commit, assets and digest after publication.

See [the development report](DEVELOPMENT_REPORT.md) for evidence, [the changelog](CHANGELOG.md) for changes and [the roadmap](ROADMAP.md) for the next work.
