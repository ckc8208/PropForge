# PropForge roadmap

## Local development toward v1.0.0

The detailed planned milestones are in `tools/agent_pipeline/product_roadmap.json`; local engineering does not require the agent pipeline or its API. Initial work on readiness diagnostics, UV reporting, review output recovery, batch collision checks and UV island performance is underway. A v1.0.0 candidate still requires completion and review of the roadmap, fresh release verification, and an installed upgrade test from the published v0.2.0 ZIP. No future publication is authorized by the v0.2.0 approval.

## v0.2.0 — published prerelease

- Preserved and audited the inherited implementation.
- Fixed geometry precision, batch state restoration, output collisions and validation defects.
- Passed the complete Blender 5.3 suite, installed ZIP verification, OptiX render, three Blender export roundtrips and an installed sidebar smoke check.
- Prepared the candidate ZIP, checksum and GitHub release notes locally. See [project status](PROJECT_STATUS.md).
- Reverified on December 6 with the repeatable local release gate: 178 product tests plus 14 gate regressions, no skips. Promotional API delegation awaits verifiable account and spending evidence; the local workflow is ready.
- Published on December 6 after user approval. The public ZIP and checksum were downloaded and verified against the approved artifacts. See the [GitHub prerelease](https://github.com/ckc8208/PropForge/releases/tag/v0.2.0).

## After publication

- Collect reproducible bug reports and workflow feedback from game developers and environment artists. Prioritize fixes that improve repeated production use.
- Check representative exported assets in native Unreal, Unity and Godot projects. Document engine import settings from those checks.
- Broaden platform and Blender-version coverage as test environments become available.
- Measure time and memory on real large props and scenes. Use those results to guide batch progress, cancellation and performance work.

## Product boundaries

PropForge focuses on static game props and environment assets. It runs offline with no paid services, telemetry, external dependencies, rigs or animation workflows.
