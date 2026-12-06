# PropForge engineering instructions

## Scope and invariants
- Work within this repository. Keep PropForge free, offline, dependency-free and GPL-3.0-or-later.
- Never modify `blender_prop_review_updated.py` or its baseline hash. It is the preserved original prototype.
- Preserve existing work before changes. Use local `codex/` branches and meaningful commits. Do not reset, clean, or discard user work.
- Do not expose credentials, read unrelated personal files, install paid services, incur additional charges, or fabricate activity or validation results. Existing promotional API credits alone are authorized; follow `AUTOMATION.md` and verify balance, eligibility and limits before any request. Use secure configured authentication through its intended client without printing or committing secrets.
- Public publication, destructive operations, expenses and major product-direction decisions need the user's approval. Routine fixes, testing, packaging and local commits are authorized.

## Architecture
- `propforge/`: Blender extension; never import the prototype at runtime.
- Pure Python modules: `uv_geometry`, `settings`, `topology_geometry`, `presets`, `batch`.
- Blender-facing code must restore scene, selection, mode and preferences on success and failure; remove temporary datablocks and protect source objects.
- Static meshes only. Retain existing operator identifiers and legacy Unreal export behavior.
- `tests/blender_baseline/`: immutable-prototype behavior tests. `tests/extension/`: extension regressions.
- `tests/_output/`: ignored test evidence and recovery archive. `dist/`: ignored release artifacts.

## Verification
- Run `./tools/release_candidate.ps1 -RequireGpu` for the complete repeatable release gate on this workstation. See `AUTOMATION.md` for fresh evidence and failure handling. Do not treat a prior PASS, RUNNING status or a skipped suite as release approval.
- Supported local executable: `C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe` (5.3.0).
- Full suite: `./tests/run_tests.ps1 -Blender <executable> -Suite all -VerboseTests`.
- Use `--background --factory-startup --python-exit-code 1` for standalone Blender scripts. Never touch the user's active Blender scene or preference profile.
- Run focused regressions while fixing, then the full suite and actual GPU render/export/install smoke tests for release.
- Do not weaken tests to pass. Record exact executed totals, skips, Blender version, command, log path and limitations in `DEVELOPMENT_REPORT.md`.
- Validate and build with Blender's extension CLI, then install the resulting ZIP in an isolated temporary Blender profile and verify registration.
- No claims of engine import, UI, platform, or version testing without direct evidence.

## Coordination and release
- Up to two subagents are authorized: Builder for fixes and Reviewer for independent QA. Assign non-overlapping file ownership and coordinate Blender jobs to avoid competing benchmarks.
- Root engineer owns integration, release docs, package validation and commits; agents report findings and evidence.
- Keep `ROADMAP.md`, `PROJECT_STATUS.md`, `CHANGELOG.md` and `DEVELOPMENT_REPORT.md` current.
- Prepare release notes and checksums locally. Public pushes and publication require user approval for the relevant release. v0.2.0 was approved and published on 2026-12-06; that approval does not authorize future releases.
