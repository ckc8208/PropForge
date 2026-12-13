# PropForge verification

## Field radio Godot import check - 2026-12-12

On Debian GNU/Linux 12 (x86_64), Blender 5.3.1 (build `6dba84d904e6`) exported the field radio through the PropForge Godot preset operator in background mode (`--background --factory-startup --offline-mode --python-exit-code 1`), with the extension loaded from this repository's source by file path (the same loading method as the extension tests), from a writable copy of `FieldRadio.blend`. The operator returned `FINISHED` and wrote `export/Godot/FieldRadio.glb` (1,345,284 bytes, SHA-256 `3f3c48b2f2193d1a880319bd615273361fd3f198d7542654ba1141006a30a905`). The source object dimensions and location were unchanged after export. A direct parse of the GLB (generator `Khronos glTF Blender I/O v5.3.43`) found 1 mesh, 9 primitives and materials, 21,280 triangles, no textures, and POSITION bounds of 0.3625 x 0.29915 x 0.16145 m (glTF X, Y, Z) with minimum Y of 0.

A clean Godot project (minimal `project.godot`, the GLB copied in, no import edits before the first import) was imported with Godot 4.8.stable.official.6b1d9928d using `godot --headless --path <project> --import` (exit 0). The generated `FieldRadio.glb.import` defaults are recorded in the [Godot import check](examples/field-radio/GODOT.md). Running `godot --headless --path <project> --script check_field_radio.gd` (exit 0, `RESULT:PASS`) measured the imported PackedScene as-is: root `__PropReview_Temporary__` (Node3D) and child `FieldRadio_Export` (MeshInstance3D), both at the origin with rotation (0, 0, 0) and scale (1, 1, 1); global AABB size (0.36250, 0.29915, 0.16145) m with minimum Y 0.00000 m; 9 surfaces with the Blender material names, per-surface triangle counts summing to 21,280, and metallic/roughness factors matching the GLB; the Tangerine surface reaching the overall top (Y end 0.29915 m) and the Display surface on the +Z (front) face. No manual corrections were made. This was a headless numeric check on Linux only: no editor GUI or screenshot inspection, no other Godot version or platform, no installed-ZIP Blender run, and no texture import (the sample has no textures) were exercised. Evidence logs and the generated GLB and `.import` file are in the ignored `tests/_output/godot-field-radio/` directory of the machine that ran the check. The preset change that accompanies the check was covered by a focused run of `test_ext_08_presets.py` on the same Blender 5.3.1 (16 tests, 0 failures, 0 errors, 0 skips) and by the full extension suite in `--fast` mode on the same Linux Blender (200 tests, 0 failures, 0 errors, 13 skipped by the fast-mode slow/render/build skips); the full Windows release gate was not rerun for this change.

### Checker hardening and negative cases - 2026-12-13

On the same Linux environment, Blender 5.3.1 (build `6dba84d904e6`) re-exported the field radio through the PropForge Godot preset from a writable copy of `FieldRadio.blend` (`--background --factory-startup --offline-mode --python-exit-code 1`), producing a 1,345,284-byte GLB with SHA-256 `3f3c48b2f2193d1a880319bd615273361fd3f198d7542654ba1141006a30a905`, identical to the artifact recorded above. Godot 4.8.stable.official.6b1d9928d imported it headlessly with default settings (`godot --headless --path <project> --import`). The updated `examples/field-radio/check_field_radio.gd` requires exactly one mesh, checks the root and mesh transforms separately, and requires the nine expected material names with their per-material triangle counts summing to 21,280. It was run as `godot --headless --path <project> --script check_field_radio.gd [-- <glb>]`: the field radio sample passed all 32 checks (`RESULT:PASS`, exit 0); a temporary scene-only GLB with no mesh failed 12 of 16 checks (`RESULT:FAIL`, exit 2); the sample with `Display` and `Tangerine` renamed failed 2 of 28 checks (`RESULT:FAIL`, exit 2). The recorded output is in the [Godot import check](examples/field-radio/GODOT.md). The Godot preset note in `propforge/presets.py` was reverted to its generic wording; the sample-specific pivot and +Z facing observations remain in `GODOT.md`. Limitations: Godot 4.8 on Linux headless only, no editor GUI or other platform; the negative GLBs were temporary synthetic variants, not exports of the sample; Blender ran from a downloaded Linux build, not an installed ZIP. No tests were skipped.

### Inherited parent offset on Debian - 2026-12-13

On Debian GNU/Linux 12 x86_64, Blender 5.3.1 (`6dba84d904e6`) exported `FieldRadio.blend` through the PropForge Godot preset in background mode (`--background --factory-startup --offline-mode --python-exit-code 1`), writing a 1,345,264-byte GLB with SHA-256 `09e572d47290fa0fcd6be5978e8cab65d36dd54b197ed44b87a9b30f9947b599`. Godot 4.8.stable.official.6b1d9928d imported it headlessly with default settings. `examples/field-radio/check_field_radio.gd` now also compares the full global AABB minimum corner (-0.18125, 0, -0.06725 m) within 1.5 mm, which catches an offset applied by an inserted parent. A local regression harness built eight GLB variants from that export (original, no mesh, renamed materials, translated mesh, 180° turn, duplicate mesh, shortened index buffer and translated parent) and all eight behaved as expected: the original exited 0 and each variant exited 2 with the intended failed check, including `global_min_matches_reference` for a parent translated 0.10 m along X (global minimum X moved from -18.125 cm to -8.125 cm while the local mesh transform and overall size stayed unchanged). The harness is the one from #10 and is not part of this branch. Recorded transcripts are in the [Godot import check](examples/field-radio/GODOT.md). The generic Godot preset note in `propforge/presets.py` matches v1.0.1 again. Limitations: Godot 4.8 on Linux headless only, no editor GUI or other platform; the negative GLBs were synthetic variants; Blender ran from a downloaded Linux build, not an installed ZIP. No tests were skipped.

## v1.0.1 release verification — 2026-12-13

On Windows with Blender 5.3.1 (build `6dba84d904e6`), the clean candidate at `3e3f5ec` passed `./tools/release_candidate.ps1 -RequireGpu`. All 249 tests passed (14 gate, 32 baseline, 203 extension) with zero failures, errors or skips. Blender validated the source, built the ZIP, and verified a fresh offline install, restart, registration, six OptiX renders, all three exports and disable/re-enable. The ZIP SHA-256 is `97e86cc72a3078825b6e9a4424c98a978376ceb93e5c167c52300edc5fdda03b`. The subsequent release record changes only documentation.

Gate logs are under `tests/_output/release-gate/run-h988hje0/` in the isolated release checkout (`tests/_output/rc101/` in the primary repository). The preliminary version check ran eight manifest tests with zero failures, errors or skips using `blender --background --factory-startup --offline-mode --python-exit-code 1 --python tests/extension/run_extension.py -- --pattern test_ext_01_manifest.py -v` (primary log `tests/_output/pr-review-20261213/101-manifest.log`).

The initial v1.0.0 upgrade fixture failed before upgrading because the v0.2.0 settings list lacked the triangle budget. The corrected fixture saves a nonzero budget for v1.0.0 and checks the new default for v0.2.0. Both final runs passed all seven steps, including GLB and legacy FBX exports, settings across two scenes (38 values from v1.0.0 and 36 from v0.2.0), unchanged saved-file hashes and removal. In the release checkout, run the following for each old version with the original ZIP in the primary repository. See `tests/_output/upgrade/from-1.0.0.json` and `from-0.2.0.json` there for commands, file hashes and logs.

```powershell
foreach ($v in '1.0.0', '0.2.0') {
    & $blender --background --factory-startup --offline-mode --python-exit-code 1 --python tools/verify_upgrade.py -- --from-zip "$project/dist/propforge-$v.zip" --to-zip dist/propforge-1.0.1.zip --report "tests/_output/upgrade/from-$v.json"
}
```

Additional checks used the verified ZIP contents in the primary repository's ignored `tests/_output/pr-review-20261213/` directory. `blender --background --factory-startup --offline-mode --python-exit-code 1 --python verify_101.py` passed the field radio topology and UV checks, six CPU renders at 256 px, the GLB export and the separate cube export with both objects present. In `101-original/`, `godot --headless --path . --import` followed by `godot --headless --path . --script check_field_radio.gd` used Godot 4.8 stable (`6b1d9928d`). The output confirmed the reference dimensions, base pivot, display and grip positions. Direct inspection of the nine surface records gave 21,280 triangles. See `101-sample.log`, `101-original-import.log` and `101-original-check.log`. The script from #6 has the limitations below and is not bundled. No interactive UI, Linux, macOS, native Unity or Unreal testing was performed for this patch.

## Contribution review and Godot export checks — 2026-12-13

All maintainer checks below ran on Windows with Blender 5.3.1 (build `6dba84d904e6`) in isolated copies and profiles. Paths below are relative to the ignored `tests/_output/pr-review-20261213/` folder in the primary checkout.

- [#4](https://github.com/ckc8208/PropForge/pull/4) at `6b6cd7a` and [#7](https://github.com/ckc8208/PropForge/pull/7) at `bca4607` each passed six UV tests. [#6](https://github.com/ckc8208/PropForge/pull/6) at `3c21f54` passed 16 preset tests. Each run had zero failures, errors or skips. The command was `blender --background --factory-startup --offline-mode --python-exit-code 1 --python tests/extension/run_extension.py -- --pattern test_ext_15_uv_coverage.py -v`, replacing the pattern with `test_ext_08_presets.py` for #6. See `focus4.log`, `focus7.log` and `focus6.log`.
- In `pr4/`, `./tools/release_candidate.ps1 -RequireGpu` passed 14 gate, 32 baseline and 202 extension tests (248 total, no failures, errors or skips), including both new tests. Source validation, ZIP build, isolated installation, restart, OptiX render, export and re-registration passed. See `gate4.log` and `pr4/tests/_output/release-gate/run-ot1hvuna/`. Merge `66f9940` has the same tree. The two UV proposals overlapped, so only #4 was merged.
- [#5](https://github.com/ckc8208/PropForge/pull/5) at `297073d` changes documentation only. The published ZIP contents matched its extension source. On a copy of the sample, `blender --background --factory-startup --offline-mode --python-exit-code 1 --python verify_radio.py` reproduced the topology and UV reports, zero-budget pass, six 256 px CPU renders at eight shaded samples, GLB export and 672 shifted islands with 9,848 selected faces. See `radio.log`. The first local harness expected the console wording in the report. The corrected check asserts the actual written message. No Linux environment was available, so Linux results remain contributor-reported.
- With the script from #6 in a clean project, `godot --headless --path . --import` and `godot --headless --path . --script check_field_radio.gd` ran on Windows in Godot 4.8 stable (`6b1d9928d`). The default import measured 36.25 × 29.915 × 16.145 cm in X/Y/Z order, nine named surfaces, 21,280 triangles, a base pivot, display facing +Z and grip at the top. See `original-import.log` and `original-check.log`. The script also returned success for an empty scene and for renamed Display and Tangerine materials. See `empty-check.log` and `renamed-check.log`. The author was asked to correct both false positives and scope the guidance to the sample. No interactive editor, Linux, macOS, Unity or Unreal verification was performed.

### Local crash fix

The published v1.0.0 ZIP crashed Blender when exporting a newly added cube with the field radio still in the scene. The same failure occurred after adding a second cube in the default scene. A cube in an otherwise empty scene and the direct Blender exporter both succeeded. See `pivot.log`, `two.log`, `first-crash.txt`, `fresh.log` and `native.log`. Use disposable background processes only. The sample-only export completed successfully.

The local Godot preset now limits Blender's glTF exporter to the temporary scene. Using the same background command with `fix_pivot.py`, `fix_two.py` and `fix_sample.py` passed all three reproductions. See `fix-pivot.log`, `fix-two.log` and `fix-sample.log`. The centered cube retained its own pivot with Y bounds of −1 to +1 m. Godot repeated the original numeric results with the fixed GLB (`fixed-original-import.log` and `fixed-original-check.log`). All 17 focused preset tests passed with no skips (`fix-presets.log`).

In `fix/` at `09f5649`, `./tools/release_candidate.ps1 -RequireGpu` passed 14 gate, 32 baseline and 203 extension tests (249 total, zero failures, errors or skips). Source validation, ZIP build, isolated install, restart, OptiX rendering, export and re-registration passed. See `gate-fix.log` and `fix/tests/_output/release-gate/run-vf971p9o/`. The build is a local test artifact only. The public ZIP and Blender submission remain at v1.0.0.

## Field radio and v1.0.0 source verification — 2026-12-12

On Windows, `./tools/release_candidate.ps1 -RequireGpu` passed with Blender 5.3.1 (build `6dba84d904e6`) at `95209f2` with unrelated local automation changes present. The run covered 14 gate regressions, 32 baseline tests and 200 extension tests with zero failures, errors or skips. Blender validated and built the package. The isolated install, restart, registration, OptiX render and three export smoke checks passed. The ZIP SHA-256 `4911152cd1d5b55c34595a2fd6d47dde2d43936f678c9ec59f6e871c5ca0a337` matches the GitHub v1.0.0 ZIP digest. Logs are in `tests/_output/community-demo/release-gate.log` and `tests/_output/release-gate/run-kb0393dl/`. The extension code is unchanged from tag v1.0.0. The walkthrough and reference files were added after this gate.

Separate background checks used `blender --background --factory-startup --offline-mode --disable-autoexec --python-exit-code 1 --python tests/_output/community-demo/check.py` and the same command with `validate.py`. These local scripts and their logs (`check.log`, `validate.log`) are in the ignored evidence directory. The [walkthrough](examples/field-radio/) describes the equivalent checks in Blender. With a 10,000 triangle budget the sample produced one warning for 21,280 triangles. With the budget disabled it passed without warnings. UV0 selected zero faces initially and all 9,848 faces after shifting UVs one tile right. The run wrote six 1024 px PNGs using OptiX. The GLB contained one mesh, nine materials and 21,280 triangles. Both scripts completed without skipped steps. These checks used the source extension and did not test interactive UI actions, native game engines or other platforms.

## Contributor documentation — 2026-12-12

GitHub's public release listing and API show v1.0.0 published on 2026-12-11 at 15:32 UTC and associated with commit `0cb7960`. This observation updates the publication status in the earlier candidate records below; it does not establish approval history. Contributor documentation was prepared locally. No Blender tests or release gate were run for this documentation-only change; the earlier gate evidence applies only to the code it tested, not to a new release.

## Local v1.0.0 candidate — 2026-12-11

`./tools/release_candidate.ps1 -RequireGpu` passed on Windows with Blender 5.3.1 (build `6dba84d904e6`). It ran 14 release-gate regressions, 32 prototype baseline tests and 200 extension tests: zero failures, errors or skips. Blender validated and built the ZIP; the installed extension passed the isolated offline install/restart, registration, GPU render and export smoke checks. The render used OptiX. Command log: `tests/_output/logs/local-v100-gate.log`; per-stage evidence: `tests/_output/release-gate/run-4bydp_j7/`. That run tested the uncommitted candidate at base commit `6a5e4d8`; only release documentation changed afterward. The local `dist/propforge-1.0.0.zip` SHA-256 is `4911152cd1d5b55c34595a2fd6d47dde2d43936f678c9ec59f6e871c5ca0a337`.

The same `./tools/release_candidate.ps1 -RequireGpu` command was rerun after committing the candidate at `c5b2dda`. On Blender 5.3.1 it again passed 14 release-gate regressions, 32 baseline and 200 extension tests, with zero failures, errors or skips, and the installed OptiX render/export smoke. Log: `tests/_output/logs/local-v100-committed-gate.log`; evidence: `tests/_output/release-gate/run-_lp5c2dg/`. The ZIP hash was unchanged. The only subsequent repository change is this evidence record; inherited automation work remained uncommitted throughout.

The separate installed upgrade check passed using the hash-pinned published v0.2.0 ZIP and the v1.0.0 candidate. Command: `blender --background --factory-startup --offline-mode --python-exit-code 1 --python tools/verify_upgrade.py -- --from-zip dist/propforge-0.2.0.zip --to-zip dist/propforge-1.0.0.zip --report tests/_output/upgrade/v100-local-result.json`. Log: `tests/_output/logs/local-v100-upgrade.log`; evidence: `tests/_output/upgrade/verify-mx7c3zzn/`. The test checked 36 old settings across two scenes, user data, legacy export, disable/re-enable and removal. The source `.blend` remained unchanged.

The local roadmap work was integrated out of version order: the v0.8 performance and v0.9 hardening changes were included in earlier development candidates rather than released as separately numbered packages. No Claude API was used. This is a local candidate, not a public release. Native Unreal, Unity and Godot imports, other platforms and other Blender versions were not tested in this run. UV coverage is an estimate; canceled UV checks may update a report, and cross-run output ownership cannot always be determined. See README for details.

## Local v1.0 development — 2026-12-11

Local work started on `codex/local-v1`, without Claude API calls. An integration run on Blender 5.3.1 (build `6dba84d904e6`) completed 32 baseline and 156 extension tests with zero failures, errors or skips. Command: `./tests/run_tests.ps1 -Blender 'C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe' -Suite all -VerboseTests`. Log: `tests/_output/logs/local-v1-integration.log`. This run preceded the later UV-island and batch-collision changes and the version bump and is not final release evidence.

The subsequent local v0.3.0 gate passed on Blender 5.3.1 with `./tools/release_candidate.ps1 -RequireGpu`: 32 baseline and 163 extension tests, zero failures, errors or skips, plus package validation, installation and GPU smoke checks. Logs: `tests/_output/logs/local-v030-gate.log` and `tests/_output/release-gate/run-z25q34v3/`. The local ZIP SHA-256 is `c620cabff41fe90baf6dcf0cff8a1bf41be90d2deb97bbc4592136cff9f1d308`. This is an intermediate candidate, not v1.0.0 release evidence.

The local v0.4.0 gate then passed on Blender 5.3.1 with `./tools/release_candidate.ps1 -RequireGpu`: 14 gate regressions, 32 baseline and 174 extension tests, all with zero failures, errors or skips. The installed ZIP smoke used GPU (OptiX). Evidence: `tests/_output/release-gate/run-x61r741x/` and `tests/_output/logs/local-v040-gate.log`. ZIP SHA-256: `c6b0f75867ef8650345e90c02804e9f678fd9ec95b4fd6e527be82959ea7e6d8`. Later changes require fresh verification.

The local v0.5.0 gate passed on Blender 5.3.1 with the same `./tools/release_candidate.ps1 -RequireGpu` command: 14 gate regressions, 32 baseline and 185 extension tests, with zero failures, errors or skips, and installed OptiX smoke. Evidence: `tests/_output/release-gate/run-t_k1zzx4/` and `tests/_output/logs/local-v050-gate.log`. ZIP SHA-256: `52aa7c998057c68b0cc62bdcb3ec61859f2eb648f8c4c365f888fe4cbebdff16`. This remains intermediate evidence, not a v1.0.0 release decision.

The local v0.6.0 gate passed on Blender 5.3.1 with `./tools/release_candidate.ps1 -RequireGpu`: 14 gate regressions, 32 baseline and 189 extension tests, with zero failures, errors or skips, and installed OptiX smoke. Evidence: `tests/_output/release-gate/run-ku02rh3x/` and `tests/_output/logs/local-v060-gate.log`. ZIP SHA-256: `2a1a860deab72b53db5328fb8e5fec7aa4609b9996ecb6143e3b0905c4bc2771`. Independent review subsequently identified an additional UV selection failure-path issue to resolve before final verification.

The local v0.7.0 gate passed on Blender 5.3.1 with `./tools/release_candidate.ps1 -RequireGpu`: 14 gate regressions, 32 baseline and 194 extension tests, with zero failures, errors or skips, and installed OptiX smoke. Evidence: `tests/_output/release-gate/run-e1z4ingn/` and `tests/_output/logs/local-v070-gate.log`. ZIP SHA-256: `b23d70fcbd625959c67295c67f1117e58377c4b433acf83b4492114714716811`. The UV recovery tests include object and multi-object Edit Mode, selection histories and cached status. Canceled checks may still update a Text Editor or disk UV report; see README.

Focused Blender 5.3.1 runs covered review publication rollback (3 tests, `tests/_output/logs/review-publication-focused.log`), reserved batch output paths (3 tests, `tests/_output/logs/batch-reserved-path-focused.log`), and UV island connectivity and a 20,000-face stack (4 tests, `tests/_output/uv-island-focused.log`), all with zero failures, errors or skips. These earlier runs preceded the final gate and upgrade evidence above. Review file rollback handles ordinary failures but cannot guarantee atomic recovery after a process or power failure.

The v0.2.0 release gate completed on 2026-12-06 at 21:25 Europe/Zurich. That candidate was tested on Windows with Blender 5.3.0 (build `02f0899d78e3`), a Ryzen 9 7950X3D and an NVIDIA GeForce RTX 4080 SUPER. The release artifacts are in `dist/`.

## 2026-12-06 autonomous takeover and repeatable gate

The checkout was already clean at `e90b064` on `codex/v0.2.0-rc`; no uncommitted user work needed moving or discarding. The earlier inherited implementation remains at `c09b3b3` and in the recovery ZIP. The prototype hash still matches its baseline. GitHub was checked directly: `main` remains `f7d3536`, with v0.1.0 the only published release (a prerelease). No remote writes were made.

Added `tools/release_candidate.ps1` and `tools/release_gate.py` to automate the complete offline release workflow. The independent code review found two verification gaps: inherited environment flags could skip checks, and a failed ZIP verification could leave prior successful evidence. Both are fixed in the new gate. It requires complete suites with no skips, creates unique evidence, verifies the package checksum and source identity, isolates profiles, preserves previous artifacts and refuses concurrent runs. Timeout handling terminates the owned process tree before unlocking; an unconfirmed cleanup retains the lock. `--require-gpu` now accepts any supported Cycles GPU backend rather than OptiX alone.

Executed `./tools/release_candidate.ps1 -RequireGpu` on clean commit `bb099844d3ecfc71331962e41b0a70088e982160`. The launcher returned exit code 0. All 14 automation regressions passed, followed by:

```text
[PropForge tests] ran=32 failures=0 errors=0 skipped=0 -> OK
[PropForge ext tests] ran=146 failures=0 errors=0 skipped=0 -> OK
[Release gate] PASS: E:\PropForge\dist\propforge-0.2.0.zip
```

The run completed in approximately 57 seconds. The fresh installed ZIP passed validation, offline installation/restart, operator registration, topology, six review renders, three exports, source preservation and disable/re-enable checks. The recorded render device was `Requested device: GPU | Used: GPU (OPTIX)`; the six 256 px images took 4.505 seconds with 16 shaded samples. The shaded, silhouette and clay images were visually inspected. This run did not repeat the prior GUI/sidebar interaction check.

Evidence: `tests/_output/release-gate/run-w15nlhk1/result.json`, with per-stage logs and `source-files.json` beside it. Installed smoke artifacts are in `tests/_output/release/verify-5ezbkc9d/`. The new ZIP is byte-identical to the previous candidate: 45,555 bytes, SHA-256 `a96527c935a74c6aa4a6ad001b10a2c14dab365b14ba358af1bc4437b81e6df3`. Subsequent handoff edits affect documentation only.

Claude Code 2.1.332 was found authenticated to a Max subscription, but the promotional balance, expiry and limits could not be verified. The available Windows browser was blocked from automated inspection because URL-policy enforcement was unsupported. No Anthropic API key, auth token or base URL was present in process/user/machine environment variables. No Anthropic model request was made by this takeover run; no claim is made about account-wide spending by other sessions. Credit-funded delegation remains blocked as described in `AUTOMATION.md`; local engineering and verification are complete.

## Publication on 2026-12-06

After explicit user approval, the verified source commit `6adf8356cda6e54a984acf0ec15620fd288bfa9f` and annotated tag `v0.2.0` were pushed atomically to GitHub. The remote base was checked before pushing. The release was first created as a draft; its ZIP and checksum were uploaded and checked against GitHub's SHA-256 digests before publication.

[Release 471513641](https://github.com/ckc8208/PropForge/releases/tag/v0.2.0) was published at 21:30 Europe/Zurich as a prerelease. An independent GitHub read confirmed `draft=false`, `prerelease=true` and the intended tag and source commit. Unauthenticated downloads of both public assets matched their local SHA-256 hashes. The release ZIP is unchanged from the verified candidate. Local publication evidence is in `tests/_output/publication/`; the tag remains at the approved source commit while the branch receives this documentation update. No Anthropic model calls or billing changes were involved.

## Earlier verification on 2026-12-03

The following records describe the prior release preparation, including GUI and performance checks not repeated on December 6.

## Full suite

```text
[PropForge tests] ran=32 failures=0 errors=0 skipped=0 -> OK
[PropForge ext tests] ran=146 failures=0 errors=0 skipped=0 -> OK
```

Executed `./tests/run_tests.ps1 -Blender $blender -Suite all -VerboseTests` with the Steam Blender executable listed below. The launcher returned exit code 0. The complete log is `tests/_output/logs/rc-full.log`. The previous inherited run had one extension test failure (119 extension tests) caused by the sidebar test interpreting the dynamic `propforge_batch_` prefix as a registered property. The replacement exercises actual panel draw calls and checks complete property names, operators and icons against Blender RNA.

The Builder added export and resource tests, including FBX and GLB re-imports with a mirrored, non-uniformly scaled mesh, an evaluated modifier, non-default scene units and a material override. The tests assert positions, pivot, triangle count, winding and source preservation. Failure tests cover staging cleanup, output preservation and state restoration. The independent Reviewer reproduced eight failures before the fixes and verified the final behavior, including batch mode/selection restoration, output collision checks, UV failure recovery and topology at a distant world location. Targeted logs are kept in `tests/_output/logs/`.

## Package and installed workflows

```powershell
$blender = "C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe"
.\tests\run_tests.ps1 -Blender $blender -Suite all -VerboseTests
.\tools\build_extension.ps1 -Blender $blender
& $blender --background --factory-startup --offline-mode --python-exit-code 1 --python tools/verify_release.py -- --zip dist/propforge-0.2.0.zip --require-gpu
```

- Blender's CLI validated the source and built ZIP. Package verification checked all 18 archive members byte-for-byte against the source, confirmed archive integrity and checked the bundled GPL license. The ZIP is 45,555 bytes.
- SHA-256: `a96527c935a74c6aa4a6ad001b10a2c14dab365b14ba358af1bc4437b81e6df3`.
- The verifier added a local repository in a disposable profile, installed and enabled the ZIP, and launched a new Blender process. The installed module registered all six operators, ran topology, produced six 256 px review PNGs, wrote three exports and passed disable/re-enable checks. The source mesh and scene were retained.
- The installed render reported `Requested device: GPU | Used: GPU (OPTIX)` and took 10.612 s for all six images on the RTX 4080 SUPER. The run used 16 samples for the shaded views. This is a smoke measurement for a bevelled prop, not a general render-speed benchmark. CPU renders and the default 1024 px review are exercised by the full suite. The shaded, silhouette and clay smoke images were visually inspected.
- A disposable Blender GUI session displayed the installed sidebar and all five sections, including an expanded Batch section. A click on **Topology Check** reported PASS and wrote the report. See `sidebar.png`, `sidebar-topology.png` and `sidebar-final-stdout.log` in the verification directory.

Build log: `tests/_output/logs/rc-build.log`. Install and smoke log: `tests/_output/logs/rc-package.log`. Evidence index: `tests/_output/release/latest.json`. The disposable run directory on this workstation is `tests/_output/release/verify-zrp2gso3/`.

## Topology performance

The independent Reviewer ran `tools/benchmark_topology.py` under Blender. These single-run observations exclude fixture creation and cover the pure analysis and evaluated Blender snapshot.

| Case | Pure analysis | Evaluated check |
| --- | ---: | ---: |
| 10,000 vertices, 9,801 quads | 0.125 s | 0.191 s |
| 100,489 vertices, 99,856 quads | 2.121 s | 2.675 s |

The 5,000-point case of two coincident stacks in one grid cell fell from 0.535 s to 0.0012 s after exact-coordinate deduplication, with identical finding counts. Distinct nearby points remain eligible for distance checks. Scene unit conversion, rotation and distant placement preserved the tested topology classifications. See `tests/_output/performance/topology-benchmark.json` and `topology-benchmark-initial.json` in the same directory.

## Limits and preservation

Validation was performed on Windows and Blender 5.3.0. The engine presets were round-tripped through Blender, with native engine imports still to be verified. The measured GPU path was OptiX. The sidebar GUI check used the disposable scene at one window size. Batch is synchronous. Topology does not check self-intersection or vertex-only non-manifold fans.

The original prototype SHA-256 is `352d08a89f0c4c9b67e6f01107e82142f65c74bc8f44f4dad4e810fa77d8a550`. The baseline suite verified it. The inherited work is preserved at commit `c09b3b3` and in `tests/_output/recovery/propforge-takeover-2026-12-01.zip`.
