# PropForge verification

## Field radio checks on Linux - 2026-12-12

The field radio walkthrough from issue #2 was reproduced on Linux with the published v1.0.0 extension ZIP (SHA-256 `4911152cd1d5b55c34595a2fd6d47dde2d43936f678c9ec59f6e871c5ca0a337`, matching the published checksum file). Platform: Debian GNU/Linux 12 (bookworm), x86_64, Intel Xeon, 2 cores; Blender 5.3.1 linux-x64 (build `6dba84d904e6`, bundled Python 3.13.13). On this minimal system the Blender tarball first needed the `libxfixes3`, `libxi6`, `libxkbcommon0` and `libgl1` apt packages (missing `libXfixes.so.3`, `libXi.so.6`, `libxkbcommon.so.0` and `libGL.so.1`); a desktop install will usually already have them. The primary Blender download host returned HTTP 403 to curl in this environment, so the same tarball was fetched from a public Blender mirror. Blender validated the ZIP (`--command extension validate`) and it was installed and enabled in a disposable offline profile with the headless equivalents of Get Extensions install-from-disk (`extension repo-add` plus `extension install-file --enable`); all six `propforge.*` operators registered in a fresh background process.

Checks ran headlessly (`--background --offline-mode --python-exit-code 1`) on a writable copy of `FieldRadio.blend`, calling the same operators the sidebar buttons call:

- Topology with a 10,000 triangle budget: PASS with the expected warning `Triangle budget exceeded (21,280 / 10,000)`. The written `topology_report.txt` is byte-identical to the Windows reference in `examples/field-radio/`.
- Topology with the budget set to 0: PASS with `No issues found.` The 21,280 triangle warning disappears, as documented.
- UV Check (2048 px, 25% tolerance) on the original: 0 faces selected, 0 outside islands, density min/median/max 1513.8 / 1932.3 / 1933.8 px/m. The written `uv_report.txt` is byte-identical to the reference report, including the 75.48% estimated tile coverage.
- Shifted UV exercise on the copy (all UV0 loop coordinates moved +1.0 in U, the programmatic equivalent of the walkthrough's UV Editor `G`, `X`, `1`, `Enter`): 672 outside 0-1 islands and 9,848 of 9,848 faces selected, matching the walkthrough.
- Review render on CPU at 256 px and 8 samples: all six PNGs (four shaded views, silhouette, clay) written at 256 x 256 plus `info.txt`, which records `Requested device: CPU | Used: CPU`, 21,280 triangles and white clipping PASS (worst 0.000000%). The render operator finished in about 1.8 seconds on this machine.

The regression suites also ran on this Linux Blender: `tests/extension/run_extension.py` reported 200 tests with zero failures, errors or skips, and `tests/blender_baseline/run_baseline.py` reported 32 tests with zero failures, errors or skips.

Not covered by this run: interactive sidebar/GUI clicks (background operator calls were used instead), GPU rendering (no GPU in this environment), the walkthrough's GLB export step, macOS, and native game engine imports. No code changes were needed for Linux; the only platform-specific steps were the shared libraries above and the mirror download.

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
