# PropForge roadmap

## Export follow-up — 2026-12-13

- The v1.0.1 patch limits Godot exports to the temporary scene. Check additional multi-object workflows on macOS and Linux.
- Follow up on the Linux workflow evidence in [#5](https://github.com/ckc8208/PropForge/pull/5) and compare the headless radio measurements with the Godot editor. Collect native [Unity](https://github.com/ckc8208/PropForge/issues/8) and [Unreal Engine](https://github.com/ckc8208/PropForge/issues/9) results.

## Contributor readiness — 2026-12-12

Use the [field radio](examples/field-radio/) to reproduce a budget warning and UV findings, compare platforms and check native game-engine imports. Record exact versions, importer options and observed dimensions. Prioritize fixes based on reproducible reports. See [open issues](https://github.com/ckc8208/PropForge/issues) and [how to contribute](CONTRIBUTING.md).

## Local development toward v1.0.0

The v1.0.0 release includes readiness, UV, export, render, usability, performance and hardening work. Performance and hardening work landed in earlier candidates without separate v0.8 and v0.9 packages. The candidate passed a GPU release gate and an installed upgrade from the published v0.2.0 ZIP. See the development report for evidence and README for limits.

## v0.2.0 — published prerelease

- Preserved and audited the inherited implementation.
- Fixed geometry precision, batch state restoration, output collisions and validation defects.
- Passed the complete Blender 5.3 suite, installed ZIP verification, OptiX render, three Blender export roundtrips and an installed sidebar smoke check.
- Prepared the candidate ZIP, checksum and GitHub release notes locally. See [project status](PROJECT_STATUS.md).
- Reverified on December 6 with the repeatable local release gate: 178 product tests plus 14 gate regressions, no skips. Promotional API delegation awaits verifiable account and spending evidence; the local workflow is ready.
- Published on December 6 after user approval. The public ZIP and checksum were downloaded and verified against the approved artifacts. See the [GitHub prerelease](https://github.com/ckc8208/PropForge/releases/tag/v0.2.0).

## After publication

- Collect reproducible bug reports and workflow feedback from game developers and environment artists. Prioritize fixes that improve repeated production use.
- Check representative exported assets in native Unreal and Unity projects. Compare [Godot 4.8 measurements](examples/field-radio/GODOT.md) from Windows and the contributor’s Debian report with other versions and platforms.
- Broaden platform and Blender-version coverage as test environments become available.
- Measure time and memory on real large props and scenes. Use those results to guide batch progress, cancellation and performance work.

## Product boundaries

PropForge focuses on static game props and environment assets. It runs offline with no paid services, telemetry, external dependencies, rigs or animation workflows.
