# PropForge

Check a static game prop for mesh and UV problems, render six review images and export to FBX or GLB from one Blender sidebar. PropForge runs offline in **Blender 5.3+** with no extra packages. [GPL-3.0-or-later](LICENSE)

**[Download v1.0.1 for Blender](https://github.com/ckc8208/PropForge/releases/download/v1.0.1/propforge-1.0.1.zip)** · [Try the field radio](examples/field-radio/) · [Report a problem](https://github.com/ckc8208/PropForge/issues/new/choose) · [Contribute](CONTRIBUTING.md)

| Shaded view | Silhouette | Clay |
| :---: | :---: | :---: |
| ![Teal field radio with an orange handle](examples/field-radio/03_three_quarter.png) | ![Radio silhouette showing the opening under the handle](examples/field-radio/05_silhouette.png) | ![Clay view of the speaker grille and controls](examples/field-radio/06_clay_three_quarter.png) |

These images came from one **Review Renders** run. Inspect the [triangle budget warning](examples/field-radio/topology_report.txt), [UV audit](examples/field-radio/uv_report.txt) and [render measurements](examples/field-radio/info.txt).

## Install

1. Download `propforge-1.0.1.zip` from the [release assets](https://github.com/ckc8208/PropForge/releases/tag/v1.0.1). Leave it zipped. The GitHub source archives are for development.
2. In Blender, open **Edit > Preferences > Get Extensions**. Use the top-right menu to choose **Install from Disk…**, then select the ZIP.
3. Enable **PropForge**. In the 3D Viewport, press `N` and open the **PropForge** tab.

## First check

Open [FieldRadio.blend](https://github.com/ckc8208/PropForge/raw/refs/heads/main/examples/field-radio/FieldRadio.blend) in a writable folder. With the radio selected, set **Topology → Triangle budget** to **10000** and run **Topology Check**. Look for a warning about 21,280 triangles. A mesh can pass the geometry checks and still exceed your budget.

The [walkthrough](examples/field-radio/) covers UVs, rendering and GLB export. You can also select your own meshes and choose **Batch → Process Selected** to run topology and UV checks together.

**Trying the radio on Linux, macOS or in a game engine?** [Pick one check and share what you see](CONTRIBUTING.md#try-one-check-and-share-the-result). You can use the sample without sharing your own models.

## Use PropForge

Save your `.blend` file before rendering or exporting. Paths beginning with `//` are relative to that file. Running an operation again replaces outputs at the same path.

- **Review Render** creates four shaded views, a binary silhouette, a matte clay image and an `info.txt` report in `//review/<object>/`. The report includes dimensions, triangle count, materials, white clipping and the device used. Choose CPU or GPU, a square resolution of 64–8192 px and 1–4096 samples. The defaults are CPU, 1024 px and 64 samples. The silhouette mask uses 16 samples.
- Review outputs are staged before replacement. If a replacement fails, PropForge attempts to restore the prior set. If restoration also fails, the error identifies a `.review-recovery_...` folder containing backups; retain it and restore the affected files manually. An interrupted process or power failure may also require manual recovery from that folder.
- **GPU rendering** uses your preferred Cycles backend if available, then tries OptiX, CUDA, HIP, Metal and oneAPI in that order. If Blender finds no supported GPU, PropForge uses the CPU and records the fallback in the report. It restores your device settings after rendering.
- **Topology** checks the evaluated mesh with modifiers applied. Non-manifold edges with three or more incident faces, degenerate faces, repeated vertices within a face, duplicate faces, inconsistent winding and zero-length edges fail the check. Isolated vertices, loose edges and vertices within the merge distance in metres are warnings. Set the triangle budget to a positive number to warn when the evaluated mesh exceeds it; zero disables the budget. The report includes evaluated dimensions and transform warnings. Turn off **Allow N-gons** or **Allow open boundaries** to report those warnings too. Read `topology_report.txt` in the object's review folder or open the report in the Text Editor.
- **UV Check** audits UV0 of the original editable mesh for overlaps, islands outside 0–1, collapsed faces and texel-density outliers. It selects affected faces in Edit Mode. The report distinguishes errors from advisory findings, lists summed UV triangle area, and estimates unique coverage of the 0–1 tile using a 256 × 256 sample grid. Small or thin islands can be missed or overestimated; the estimate does not cover UDIMs or padding. Read `uv_report.txt` in the object's review folder or open the report in the Text Editor. Topology and UV checks can run with an unsaved file.
- A UV check can write its report before selecting faces. If selection later fails and the check is canceled, the Text Editor report or `uv_report.txt` may already contain the new audit; selection and cached sidebar status are restored.
- **Export** bakes the evaluated mesh and transforms, converts scene units to metres and places the pivot at the origin while preserving the source object. Pick a preset in the sidebar.

| Preset | Format | Axes and scaling | Output |
| --- | --- | --- | --- |
| Unreal Engine | FBX | −Y forward, +Z up, `FBX_SCALE_UNITS` | `//export/<name>.fbx` |
| Unity | FBX | −Z forward, +Y up, `FBX_SCALE_ALL` | `//export/Unity/<name>.fbx` |
| Godot | GLB (glTF 2.0) | +Y up | `//export/Godot/<name>.glb` |

- **Batch** runs the selected steps for every selected mesh. A failed step is recorded and processing continues. Batch restores the active object, selection and mode and reports UV findings without changing face selection. Any UV finding, including an advisory such as an intentional overlap, marks that batch step as failed so it is visible for review. Read `//review/batch_summary.txt` or the **PropForge Batch** text block. If two objects in a saved batch map to the same output name, rename one before starting the batch.
- Batch collision checks compare selected meshes with other meshes in the current scene. Separate runs can still overwrite prior files when objects have been renamed or deleted, or when another `.blend` uses the same output directory; use distinct output names or preserve previous outputs before another run. Single-object export retains its existing overwrite behavior.

The scripting operators are `bpy.ops.propforge.render`, `uv_check`, `topology_check`, `export_preset`, `batch` and the legacy `export`. The legacy operator continues to use the Unreal FBX preset.

## Tested scope and limits

- Windows with Blender 5.3.0 and 5.3.1 was used for validation. Other platforms and Blender versions remain unverified beyond the scoped Godot checks below.
- All three presets were round-tripped through Blender's importers. The field radio GLB was also checked in Godot 4.8 headless on Windows. A contributor reported matching dimensions, pivot, facing and materials on Debian 12. See the [field radio Godot check](examples/field-radio/GODOT.md) and [test limits](DEVELOPMENT_REPORT.md). Native Unreal and Unity imports remain unverified, as do other Godot versions and platforms. The tools target static meshes. Realize Geometry Nodes instances before review or export.
- **Using v1.0.0?** Update to v1.0.1 before exporting GLB files from scenes with multiple objects. The patch fixes a Blender crash by limiting the exporter to PropForge’s temporary scene.
- Topology checks do not weld or select geometry, detect self-intersections, or detect non-manifold fans connected only by a vertex. UV auditing covers UV0 only.
- Batch runs synchronously and long renders can keep Blender busy. GPU rendering depends on the installed drivers. PropForge enables the non-CPU devices of its chosen backend for the duration of the render.

## Develop and verify

For the complete local workflow, run `./tools/release_candidate.ps1 -RequireGpu`. It finds the existing Steam Blender installation, runs every test with no skips, builds and installs the ZIP in a disposable profile, and saves logs and checksums. See [automation](AUTOMATION.md) for evidence locations and the development loop. Individual stages are also available:

```powershell
$blender = "C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe"
.\tests\run_tests.ps1 -Blender $blender -Suite all -VerboseTests
.\tools\build_extension.ps1 -Blender $blender
& $blender --background --factory-startup --offline-mode --python-exit-code 1 --python tools/verify_release.py -- --zip dist/propforge-1.0.1.zip
```

The test runner accepts `-Suite baseline|extension|all`. Use `-Fast` to skip the slow render, export and packaging tests or `-AllowOtherVersion` to test a different Blender version. The PowerShell scripts accept `BLENDER_EXE` or `blender` on `PATH`. The build writes the validated ZIP and SHA-256 checksum to `dist/`. The smoke test runs from the installed ZIP in a disposable offline Blender profile and writes evidence to `tests/_output/`. See [the development report](DEVELOPMENT_REPORT.md) and [changelog](CHANGELOG.md).

The original single-file prototype is preserved as `blender_prop_review_updated.py`. Run it from Blender's Scripting workspace to open the original **Review** sidebar. Its `prop_review.*` operator IDs allow it to coexist with the extension.

## Contribute

Try the sample on another platform or import its export in a game engine. Include versions and settings with your results so someone else can repeat the check. See [open tasks](https://github.com/ckc8208/PropForge/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22help%20wanted%22) and the [contributor guide](CONTRIBUTING.md).
