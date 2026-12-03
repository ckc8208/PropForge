# PropForge v0.2.0 verification

Release gate completed on 2026-12-03 (Europe/Zurich). The candidate was tested on Windows with Blender 5.3.0 (build `02f0899d78e3`), a Ryzen 9 7950X3D and an NVIDIA GeForce RTX 4080 SUPER. The release artifacts are in `dist/`.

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