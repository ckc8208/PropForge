# PropForge

Blender tooling for reviewing and exporting **static game props**: review renders, UV0 and topology checks, batch processing, and non-destructive static-mesh export for Unreal Engine, Unity and Godot.

- **Version:** 0.2.0 (see [CHANGELOG.md](CHANGELOG.md))
- **Blender:** **5.3 or newer** (minimum enforced by the extension manifest and at registration)
- **License:** GPL-3.0-or-later (see [LICENSE](LICENSE))
- **Tests:** see [DEVELOPMENT_REPORT.md](DEVELOPMENT_REPORT.md) for what has and has not been executed for 0.2.0.

No network access, other add-ons or extra Python packages are needed.

## Features
The panel is in 3D Viewport > `N` > **PropForge**, with collapsible sections.

- **Review Render** – four shaded views, a binary silhouette and a matte clay render, plus `info.txt` (dimensions, triangle count, materials, white-clipping check, render settings). Output: `//review/<object>/`.
  - **Device:** CPU (default) or GPU. GPU picks the best Cycles back-end found (OptiX, CUDA, HIP, Metal, oneAPI); with none available it renders on CPU and says so. Your Preferences are restored afterwards.
  - **Resolution:** 64-8192 px, square (default 1024). **Samples:** 1-4096 (default 64). The silhouette mask always uses 16 samples.
- **Topology** – validates the evaluated mesh (modifiers applied). Errors fail the check: non-manifold edges, degenerate/zero-area faces, faces repeating a vertex, inconsistent winding, zero-length edges. Warnings: loose vertices/edges, duplicate vertices within the merge distance (metres). *Allow N-gons* and *Allow open boundaries* (both on by default) hide those two warnings. Report: `//review/<object>/topology_report.txt`.
- **UV Check** – audits UV0 for overlaps, islands outside 0-1, collapsed faces and texel-density outliers, and selects the problem faces.
- **Export** – pick an engine, then Export. Output is a static mesh with transforms baked, pivot at the origin and scene units converted to metres; the original object is never changed.

  | Engine | Format | Axes / scale | Output |
  |---|---|---|---|
  | Unreal Engine (default) | FBX | -Y forward, Z up, `FBX_SCALE_UNITS` | `//export/<name>.fbx` |
  | Unity | FBX | -Z forward, Y up, `FBX_SCALE_ALL` | `//export/Unity/<name>.fbx` |
  | Godot | GLB (glTF 2.0) | Y up | `//export/Godot/<name>.glb` |
- **Batch** – tick Topology / UV / Review renders / Export and press *Process Selected* to run them on every selected mesh object. A failing object is recorded and the rest continue. Summary: `//review/batch_summary.txt` (or the `PropForge Batch` text block in an unsaved file). Batch UV checks report problem faces but do not change your selection or enter Edit Mode.

Scripting: `bpy.ops.propforge.render / uv_check / topology_check / export / export_preset / batch`. `propforge.export` keeps its 0.1.0 behaviour (always Unreal).

Save your `.blend` first for renders, export and saved reports; outputs go next to it. Topology and UV checks work on unsaved files and show their report in a Text block.

## Installation

### Extension (recommended)
1. Build the zip (offline; nothing is installed):
   ```powershell
   .\tools\build_extension.ps1 -Blender "C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe"
   ```
   This validates and builds `dist\propforge-0.2.0.zip`. Equivalent: `blender --command extension build --source-dir propforge --output-dir dist`.
2. In Blender 5.3+: Preferences > Get Extensions > top-right menu > **Install from Disk…** and pick the zip.
3. Enable **PropForge**.

### Original single-file prototype
`blender_prop_review_updated.py` is kept unchanged. Scripting workspace > Text > Open > Run Script; the panel is in `N` > **Review**. Its identifiers (`prop_review.*`) differ from the extension's (`propforge.*`), so both can be loaded side by side.

## Known limitations
- Requires Blender 5.3 or newer.
- Review renders use Cycles and can be slow on weak hardware. GPU rendering depends on your drivers; a GPU request enables every non-CPU device of the chosen back-end for that render only.
- Topology merge-distance detection is a distance test, not a full welding algorithm. The topology check does not select problem geometry.
- Only UV0 is audited. Other UV maps are ignored.
- Export targets static meshes only (no rigs, animation or skeletal meshes). Unity and Godot presets rely on Blender's bundled FBX and glTF exporters; the Unity/Godot import settings are not verified inside those engines.
- Tested on Windows with Blender 5.3 only; other platforms and 5.4+ are unverified.

## Development and tests
Extension code lives in `propforge/`. Pure-Python modules (no `bpy`): `uv_geometry`, `settings`, `topology_geometry`, `presets`, `batch`. Blender-facing modules: `render`, `export`, `topology`, `operators`, `properties`, `ui`, `stage`, `utils`. The extension never imports the prototype.

Headless Blender runs the `unittest` suites in `tests/blender_baseline/` (prototype behaviour, including a SHA-256 check that the prototype is unmodified) and `tests/extension/` (manifest, structure, registration, parity, render settings, topology, presets, batch, UI, build/integration).

```powershell
.\tests\run_tests.ps1 -Blender "C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe" -Suite all
.\tests\run_tests.ps1 -Blender <path> -Suite extension
.\tests\run_tests.ps1 -Blender <path> -Fast      # skip Cycles renders, FBX/GLB export and build
```

`BLENDER_EXE` or `blender` on `PATH` also works. The exit code is 0 only when every test passes. `-AllowOtherVersion` runs on a Blender other than 5.3. Generated files land in `tests/_output/` (git-ignored); built zips go to `dist/` (all `*.zip` are git-ignored).
