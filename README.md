# PropForge

Blender tooling for reviewing **static game props**: review renders, a UV0 audit, and a non-destructive static-mesh FBX export for Unreal Engine.

- **Version:** 0.1.0
- **Blender:** **5.3 or newer** (verified on 5.3; minimum is enforced by the extension manifest and at registration)
- **License:** GPL-3.0-or-later (see [LICENSE](LICENSE))
- **Automated tests:** 78 passing (headless Blender 5.3, baseline + extension suites)

No network access, other add-ons or extra Python packages are needed.

## Features
Operates on the active mesh object.

- **Review Renders** – four shaded views, a binary silhouette and a matte clay render, plus `info.txt` (dimensions, triangle count, materials, white-clipping check). Output: `//review/<object>/`.
- **UV Check** – audits UV0 for overlaps, islands outside 0–1, collapsed faces and texel-density outliers, and selects the problem faces.
- **Export to Unreal** – non-destructive static-mesh FBX. Output: `//export/`.

## Installation

### Extension (recommended)
1. Build the zip (offline; this does not install anything):
   ```
   blender --command extension build --source-dir propforge --output-dir tests/_output/extension/build
   ```
2. In Blender 5.3+: Preferences > Get Extensions > top-right menu > **Install from Disk…** and pick the zip.
3. Enable **PropForge**. The panel is in 3D Viewport > `N` > **PropForge**.

Save your `.blend` first; outputs are written next to it.

### Original single-file prototype
`blender_prop_review_updated.py` is kept unchanged. Scripting workspace > Text > Open > Run Script; the panel is in `N` > **Review**. Its identifiers (`prop_review.*`) differ from the extension's (`propforge.*`), so both can be loaded side by side.

## Known limitations
- Requires Blender 5.3 or newer; older versions are not supported.
- Handles one active mesh object at a time; no batch processing.
- Review renders use Cycles and can be slow on weak hardware.
- Only UV0 is audited. Other UV maps are ignored.
- FBX export targets Unreal static meshes only (no rigs, animation or skeletal meshes).
- Files are written next to the `.blend`, so the file must be saved first.
- Tested on Windows with Blender 5.3 only; other platforms and 5.4+ are unverified.
- Version 0.1.0 is an early release: the UI and operator names may change.

## Development and tests
Extension code lives in `propforge/` (modules: `constants`, `utils`, `stage`, `render`, `uv_geometry`, `uv_audit`, `export`, `operators`, `properties`, `ui`). It is derived verbatim from the prototype, which it never imports.

Headless Blender runs the `unittest` suites in `tests/blender_baseline/` (prototype behaviour, including a SHA-256 check that the prototype is unmodified) and `tests/extension/` (manifest, structure, registration, parity, build/integration).

```powershell
.\tests\run_tests.ps1 -Blender "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -Suite all
.\tests\run_tests.ps1 -Blender <path> -Suite extension
.\tests\run_tests.ps1 -Blender <path> -Fast      # skip Cycles renders, FBX export and build
```

`BLENDER_EXE` or `blender` on `PATH` also works. The exit code is 0 only when every test passes. `-AllowOtherVersion` runs on a Blender other than 5.3. Generated files land in `tests/_output/` (git-ignored), as are all `*.zip` builds.
