# PropForge

A one-file Blender sidebar tool for static game props (`blender_prop_review_updated.py`). Operates on the active mesh:

- **Review Renders** – four shaded views, binary silhouette, matte clay, plus `info.txt` (dimensions, triangles, materials, white-clipping check).
- **UV Check** – audits UV0 (overlaps, out-of-0-1 islands, collapsed faces, texel-density outliers) and selects problem faces.
- **Export to Unreal** – non-destructive static-mesh FBX.

Target Blender version: **5.3**. No network, add-ons or extra Python packages are needed.

## Use the tool
1. Save your `.blend`.
2. Scripting workspace > Text > Open `blender_prop_review_updated.py` > Run Script.
3. 3D Viewport > `N` > **Review** tab. Outputs go to `//review/<object>/` and `//export/`.

The original prototype is kept unchanged; see `blender_prop_review_updated.py` docstring for full conventions and limits.

## Automated baseline tests
Headless Blender runs `unittest` suites in `tests/blender_baseline/`:

| File | What it covers | Speed |
|---|---|---|
| `test_01_environment.py` | Blender is 5.3, prototype unchanged (SHA-256), Cycles/AgX/FBX available | fast |
| `test_02_register.py` | register / re-register / unregister, scene props | fast |
| `test_03_pure_logic.py` | name sanitising, UV geometry, island and density maths | fast |
| `test_04_uv_audit.py` | UV audit on a cube + `uv_check` operator | fast |
| `test_05_render_export.py` | full review render (Cycles CPU, 1024px) and FBX export | slow |

Run (PowerShell, from `E:\PropForge`):

```powershell
.\tests\run_tests.ps1 -Blender "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
.\tests\run_tests.ps1 -Blender <path> -Fast     # skip render/export
```

`BLENDER_EXE` or `blender` on `PATH` also works. The process exit code is 0 only when every test passes. Use `-AllowOtherVersion` to run on a Blender other than 5.3. Generated files land in `tests/_output/` (git-ignored).

> Status: these tests were written but have **not been executed yet** (no Blender was accessible when they were created). Expect to adjust assertions after the first real run on 5.3.
