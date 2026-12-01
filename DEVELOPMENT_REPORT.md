# PropForge v0.2.0 – Development Report

## Status: implemented, NOT yet executed
In this session the harness refused every command that would run code: the test launcher, Blender directly, plain Python (even `compileall`) and `Compress-Archive`. Therefore:

- **No test has been run.** There is no `ran=… -> OK/FAILED` line to quote, and nothing here should be read as "tests pass".
- **No syntax check has been run.** The code was reviewed by reading only.
- **No ZIP was built.** `dist/propforge-0.2.0.zip` does not exist. I did not hand-roll one with an archive tool, because an unvalidated zip is not a trustworthy "installable" artifact.

The README's old "78 passing" claim was removed because it no longer describes this code.

## What to run first
```powershell
$b = "C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe"
.\tests\run_tests.ps1 -Blender $b -Suite all          # full baseline + extension suites
.\tools\build_extension.ps1 -Blender $b               # validate + build dist\propforge-0.2.0.zip
```
Expect some first-run failures: the code could not be exercised. See "Unverified assumptions".

## Implemented
| Feature | Code | Tests |
|---|---|---|
| Configurable device / resolution / samples | `settings.py` (pure), `render.py` (`_render_device`, `_setup_render_scene`, `_format_render_settings`), `properties.py` | `test_ext_06_render_settings.py` |
| Topology validation | `topology_geometry.py` (pure), `topology.py`, `propforge.topology_check` | `test_ext_07_topology.py` |
| Unreal / Unity / Godot presets | `presets.py` (pure), `export.py` (`_export_asset`), `propforge.export_preset` | `test_ext_08_presets.py` |
| Batch processing | `batch.py` (pure), `propforge.batch` | `test_ext_09_batch.py` |
| Improved sidebar | `ui.py`: main panel + 5 collapsible sections | `test_ext_10_ui.py` |
| Packaging | manifest 0.2.0, `tools/build_extension.ps1` | existing validate/build test (now version-aware) |
| Docs | `README.md`, `CHANGELOG.md`, this report | – |

Test counts (written, not run): 06 → 14 test methods, 07 → 18, 08 → 16, 09 → 18, 10 → 7 (73 in total), plus edits to existing tests 01/02/03/05.

## Preservation of existing behaviour
- `blender_prop_review_updated.py` and the baseline suite were not touched (SHA-256 test still applies).
- `propforge.render`, `.uv_check`, `.export` keep ids and labels; `propforge.export` still exports Unreal FBX to `//export/<name>.fbx`. A test pins the Unreal preset arguments to the exact v0.1.0 dict.
- Defaults reproduce 0.1.0 rendering (CPU, 1024, 64). `_format_review_info` output is unchanged unless render info is supplied, so the prototype parity test should still hold.
- `_folder('review', None)` now returns the shared `//review` root (used for the batch summary); other calls are unchanged.

## Test changes to existing files (deliberate)
- Manifest test: version is now `C.VERSION = "0.2.0"`; build test globs that version.
- Register test: the three v0.1.0 operators are still checked for exact id/label; the three new ids are asserted separately.
- Structure test: "uv_geometry is pure" generalised to all pure modules (`C.PURE_MODULES`).
- `EXPECTED_MODULES` gained the five new modules.

## Unverified assumptions (most likely first-run failures)
1. **GPU enumeration API** (`prefs.get_devices_for_type`, `prefs.devices`, setting `compute_device_type` per back-end) is written from memory of Blender 4.x/5.x and is wrapped in try/except, which would degrade to a CPU fallback rather than crash; the GPU test accepts either outcome.
2. **glTF exporter argument names** (`export_format`, `export_yup`, `export_apply`, `use_selection`) and that `io_scene_gltf2` is available in 5.3 factory-startup. `ExporterSettingsExistTests` checks the names against the live exporter.
3. **Unity FBX settings** (`-Z`/`Y`, `FBX_SCALE_ALL`) follow common guidance; nothing was imported into Unity. The Godot GLB was not imported into Godot.
4. Panel icon names (`MESH_DATA`, `OBJECT_DATA`, `PLAY`) and `draw()` code cannot be exercised headlessly; the UI tests check structure only.
5. Test expectations that depend on Blender behaviour: `from_pydata` keeping degenerate/non-manifold faces, object-scale handling in the topology metres test, batch selection restore.
6. Topology duplicate detection is a distance test, not a full weld.

## Design notes
- Pure-Python cores keep the new logic unit-testable without Blender; Blender-facing code is thin.
- GPU requests change Cycles preferences only for the render and restore them in a `finally`; CPU requests never touch preferences.
- Batch runs the same internal functions as the single-object buttons, per-step exception capture, selection/active object restored afterwards. UV batch does not select faces or enter Edit Mode.
- Nothing was committed or published; no credentials were accessed; all work is inside `E:\PropForge`.
