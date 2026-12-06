# PropForge

Blender add-on prototype for reviewing static game props: review renders, UV0 audit, static-mesh FBX export for Unreal.
Target: **Blender 5.3** (the prototype's own docstring says 5.2.x / API 4.2+; the tests verify 5.3). Read `AGENTS.md` and `AUTOMATION.md` for the current extension and release workflow. The full gate is `./tools/release_candidate.ps1 -RequireGpu`.

## Hard rules
- Work only inside `E:\PropForge`.
- **Never modify `blender_prop_review_updated.py`.** It is the original prototype. `tests/blender_baseline/test_01_environment.py` verifies its SHA-256 against `tests/baseline_original.sha256`. If a change is ever intended, make a new file (e.g. `propforge/…`) and update the baseline deliberately with the user's approval.
- Never expose credentials. Use only securely configured authentication for an explicitly authorized and financially verified task. Existing promotional credits alone are authorized, subject to the checks in `AUTOMATION.md`; subscription login is not proof of credit eligibility. Do not install software or publish to GitHub without authorization.
- Do not claim tests passed unless they were actually executed; quote the runner's final `ran=… -> OK/FAILED` line.

## Layout
- `blender_prop_review_updated.py` – single-file prototype (sidebar: N > Review). Operators: `prop_review.render`, `.uv_check`, `.export`.
- `propforge/` – v0.2.0 Blender extension (manifest + modules, GPL-3.0-or-later). Operators `propforge.render/.uv_check/.topology_check/.export/.export_preset/.batch`. Never import the prototype at runtime.
- `tests/extension/` – extension regression tests (`run_extension.py`, `test_ext_*.py`); run with `run_tests.ps1 -Suite extension|all`.
- `tests/run_tests.ps1` – headless test launcher.
- `tests/blender_baseline/` – unittest suites that run inside Blender (`run_baseline.py` is the entry point, `common.py` loads the prototype by path without registering it).
- `tests/_output/` – generated .blend/PNG/FBX files (git-ignored).

## Running tests
```powershell
.\tests\run_tests.ps1 -Blender "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
.\tests\run_tests.ps1 -Fast            # skip Cycles renders + FBX export
```
Equivalent raw command: `blender --background --factory-startup --python tests/blender_baseline/run_baseline.py -- [--fast] [-v]`.
Env vars: `BLENDER_EXE`, `PROPFORGE_ALLOW_OTHER_VERSION=1`, `PROPFORGE_SKIP_RENDER=1`.

## Conventions
- Tests are `test_NN_*.py` in `tests/blender_baseline/`; import `common` for helpers.
- Tests must be deterministic and write only under `tests/_output/`.
- The baseline suite documents *current* behaviour; failures on 5.3 are findings to report (e.g. FBX exporter API changes), not reasons to edit the original file.
