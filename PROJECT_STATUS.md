# PropForge project status

## Local v1.0 development — 2026-12-11

Work has started on `codex/local-v1` without using the Claude API. The local extension version is 0.3.0; it is a development candidate, not a published release. Readiness diagnostics, UV report improvements, review-output rollback, a batch path collision check and a UV island performance improvement are in progress. The complete roadmap and release verification are not yet finished. See the development report for actual test evidence.

Updated 2026-12-06 (Europe/Zurich).

## v0.2.0 published prerelease

Published with the user's approval on 2026-12-06 at 21:30 Europe/Zurich. [PropForge v0.2.0](https://github.com/ckc8208/PropForge/releases/tag/v0.2.0) is a public prerelease. The annotated `v0.2.0` tag resolves to the approved commit `6adf8356cda6e54a984acf0ec15620fd288bfa9f`. GitHub `main` contains the release source and subsequent publication-status documentation. The local working branch remains `codex/v0.2.0-rc`.

- Preserved the inherited implementation at `c09b3b3` and in `tests/_output/recovery/`. The prototype hash matches its baseline.
- The final full Blender 5.3.0 run passed 32 prototype tests and 146 extension tests with zero failures, errors or skips.
- The repeatable release gate passed 14 additional automation regressions. Its latest complete run verified clean code commit `bb09984`; subsequent handoff changes are documentation only. See `tests/_output/release-gate/run-w15nlhk1/result.json`.
- Blender validated the ZIP. The installed copy passed the offline restart, OptiX render, export, registration and sidebar checks. All three presets passed Blender re-import checks.
- The installable package is `dist/propforge-0.2.0.zip`. Its companion checksum is `dist/propforge-0.2.0.zip.sha256`.

## Automation and API status

`tools/release_candidate.ps1 -RequireGpu` executes the complete local gate, saves fresh evidence and promotes only a verified package. No schedule or paid background agent was created. The assistant can run the workflow directly. See [automation](AUTOMATION.md).

Anthropic model requests remain blocked: the authenticated Claude Max session does not verify promotional API eligibility, and the remaining balance and limits could not be inspected through the available browser. No model request was made in this takeover run, no credits were purchased, and no billing settings changed. Local development and release preparation do not depend on this blocker.

## Publication verification

GitHub `main` matched the expected `f7d3536` base before the source and annotated tag were pushed atomically. Both assets were uploaded and their GitHub digests checked while the release was a draft, then release `471513641` was made public with `prerelease=true`. An independent release read confirmed the public state. Both public asset downloads were then hashed and matched the approved local files.

- `propforge-0.2.0.zip`: 45,555 bytes; SHA-256 `a96527c935a74c6aa4a6ad001b10a2c14dab365b14ba358af1bc4437b81e6df3`.
- `propforge-0.2.0.zip.sha256`: 87 bytes; includes the ZIP checksum above.
- The tag resolves to `6adf835`; v0.1.0 remains available. Publication evidence is retained locally in `tests/_output/publication/`.

Future public releases still require approval. Use [the published release body](RELEASE_NOTES_v0.2.0.md) and the verified local release workflow for reference.

See [the development report](DEVELOPMENT_REPORT.md) for evidence, [the changelog](CHANGELOG.md) for changes and [the roadmap](ROADMAP.md) for the next work.
