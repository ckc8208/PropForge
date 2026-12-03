# PropForge project status

Updated 2026-12-03 (Europe/Zurich).

## v0.2.0 release candidate

Ready for publication approval. The local branch is `codex/v0.2.0-rc`. GitHub `main` is at `f7d3536` and v0.1.0 is the only published release. The candidate is prepared locally.

- Preserved the inherited implementation at `c09b3b3` and in `tests/_output/recovery/`. The prototype hash matches its baseline.
- The final full Blender 5.3.0 run passed 32 prototype tests and 146 extension tests with zero failures, errors or skips.
- Blender validated the ZIP. The installed copy passed the offline restart, OptiX render, export, registration and sidebar checks. All three presets passed Blender re-import checks.
- The installable package is `dist/propforge-0.2.0.zip`. Its companion checksum is `dist/propforge-0.2.0.zip.sha256`.

## Publication handoff

After approval, verify GitHub `main` still matches the release base and that the `v0.2.0` tag is available. Publish the reviewed source commit, tag it `v0.2.0`, and attach the verified ZIP and checksum to the GitHub release. Use [the prepared release body](RELEASE_NOTES_v0.2.0.md). The proposed release is a pre-release, matching the project's existing release convention and reflecting the tested platform scope. Verify the published tag, commit, assets and digest after publication.

See [the development report](DEVELOPMENT_REPORT.md) for evidence, [the changelog](CHANGELOG.md) for changes and [the roadmap](ROADMAP.md) for the next work.
