# PropForge project status

## PropForge v1.0.1 — 2026-12-13

The [v1.0.1 patch](RELEASE_NOTES_v1.0.1.md) fixes a crash during GLB export with other objects in the source scene. See the [verification report](DEVELOPMENT_REPORT.md) for the Windows checks and the [Blender Extensions queue](https://extensions.blender.org/approval-queue/propforge/) for moderation status.

GitHub main merged the UV tests in [#4](https://github.com/ckc8208/PropForge/pull/4). The overlapping #7 was closed. The [Debian workflow report](https://github.com/ckc8208/PropForge/pull/5) still needs reproduction evidence. The [Godot checker](examples/field-radio/GODOT.md) from [#6](https://github.com/ckc8208/PropForge/pull/6) now has a Windows regression test for the original and seven altered copies. It runs separately from the extension.

## Public release and contributor readiness — 2026-12-12

GitHub lists [v1.0.0](https://github.com/ckc8208/PropForge/releases/tag/v1.0.0) as a public release published on 2026-12-11 at 15:32 UTC, pointing to `0cb7960`. The earlier local candidate notes below are historical. The extension source matches v1.0.0. The [field radio walkthrough](examples/field-radio/) includes a Blender file, six reference renders and three reports. Independent platform and native engine tests are welcome. See [contributor guidance](CONTRIBUTING.md) for how to report results.

## Local v1.0 development — 2026-12-11

The local v1.0.0 candidate on `codex/local-v1` passed the full Blender 5.3.1 GPU release gate and the installed upgrade check from the published v0.2.0 ZIP. It has not been published. Readiness diagnostics, UV report improvements, review-output rollback, export preflight, usability and UV performance work are included. The candidate has documented limitations around estimated UV coverage, canceled UV report publication and cross-run output ownership. No Claude API was used. See the development report for actual test evidence and scope.

Updated 2026-12-06 (Europe/Zurich).

## v0.2.0 published prerelease

Published with the user's approval on 2026-12-06 at 21:30 Europe/Zurich. [PropForge v0.2.0](https://github.com/ckc8208/PropForge/releases/tag/v0.2.0) is a public prerelease. The annotated `v0.2.0` tag resolves to the approved commit `6adf8356cda6e54a984acf0ec15620fd288bfa9f`. At publication, GitHub `main` contained the release source and subsequent publication-status documentation; the local working branch was `codex/v0.2.0-rc`.

- Preserved the inherited implementation at `c09b3b3` and in `tests/_output/recovery/`. The prototype hash matches its baseline.
- The final full Blender 5.3.0 run passed 32 prototype tests and 146 extension tests with zero failures, errors or skips.
- The repeatable release gate passed 14 additional automation regressions. Its latest complete run verified clean code commit `bb09984`; subsequent handoff changes are documentation only. See `tests/_output/release-gate/run-w15nlhk1/result.json`.
- Blender validated the ZIP. The installed copy passed the offline restart, OptiX render, export, registration and sidebar checks. All three presets passed Blender re-import checks.
- The installable package is `dist/propforge-0.2.0.zip`. Its companion checksum is `dist/propforge-0.2.0.zip.sha256`.

## Automation and API status

`tools/release_candidate.ps1 -RequireGpu` executes the complete local gate, saves fresh evidence and promotes only a verified package. No schedule or paid background agent was created. The assistant can run the workflow directly. See [automation](AUTOMATION.md).

On December 6, promotional API eligibility, remaining balance and limits could not be verified in the available browser. No model request was made in that takeover run. Later manually recorded billing evidence is described in `AUTOMATION.md`; the local v1.0 work did not use the Claude API.

## Publication verification

GitHub `main` matched the expected `f7d3536` base before the source and annotated tag were pushed atomically. Both assets were uploaded and their GitHub digests checked while the release was a draft, then release `471513641` was made public with `prerelease=true`. An independent release read confirmed the public state. Both public asset downloads were then hashed and matched the approved local files.

- `propforge-0.2.0.zip`: 45,555 bytes; SHA-256 `a96527c935a74c6aa4a6ad001b10a2c14dab365b14ba358af1bc4437b81e6df3`.
- `propforge-0.2.0.zip.sha256`: 87 bytes; includes the ZIP checksum above.
- The tag resolves to `6adf835`; v0.1.0 remains available. Publication evidence is retained locally in `tests/_output/publication/`.

Future public releases still require approval. Use [the published release body](RELEASE_NOTES_v0.2.0.md) and the verified local release workflow for reference.

See [the development report](DEVELOPMENT_REPORT.md) for evidence, [the changelog](CHANGELOG.md) for changes and [the roadmap](ROADMAP.md) for the next work.
