# Field radio walkthrough

[Download FieldRadio.blend](https://github.com/ckc8208/PropForge/raw/refs/heads/main/examples/field-radio/FieldRadio.blend) · [Get PropForge v1.0.1](https://github.com/ckc8208/PropForge/releases/tag/v1.0.1) · [Installation steps](../../README.md#install)

Save your current work first. Put the sample in its own writable folder and open it in Blender 5.3 or newer. It contains a single static mesh, nine materials and one UV map. It needs no external textures or scripts. If the sidebar is hidden, press `N` in the 3D Viewport and choose **PropForge**. Select **FieldRadio** in Object Mode.

| Front | Back | Top |
| :---: | :---: | :---: |
| ![Speaker grille and tuning dial](01_front.png) | ![Back vents and battery cover](02_back.png) | ![Handle and controls from above](04_top.png) |

## 1. Check the triangle count

Set **Topology → Triangle budget** to **10000**. Keep the other settings at their defaults and click **Topology Check**. The [reference report](topology_report.txt) shows **PASS** with a warning. The evaluated mesh has **21,280 triangles**, which exceeds this example budget by 11,280. The budget is an advisory for the artist.

Set the budget to **0** and run the check again. Only the budget warning should disappear. This disables the limit and leaves the mesh unchanged. Run checks again after any edit.

## 2. Inspect UV0

Run **UV Check** with a 2048 px texture and 25% tolerance. In the [reference audit](uv_report.txt) the check selected zero faces and estimated **75.48%** coverage of the first tile. The estimate uses a sampling grid. It cannot tell you whether your texture has enough padding.

To see a finding on a disposable copy, open the UV Editing workspace, select all faces in Edit Mode, then select all UVs in the UV Editor. Move them one tile to the right with `G`, `X`, `1`, `Enter` in the UV Editor. Run **UV Check** again. Expect **672 outside islands** and **9,848 selected faces**. Reopen the unmodified sample before continuing.

## 3. Make a review set

In Object Mode, choose **Review Render → Review Renders**. For a quick preview, start at 256 px and 8 samples. The reference run used 1024 px and 64 samples with OptiX on Windows, Blender 5.3.1. CPU works too. Rendering can take a while.

| Three-quarter | Silhouette | Clay |
| :---: | :---: | :---: |
| ![Shaded radio](03_three_quarter.png) | ![Binary silhouette](05_silhouette.png) | ![Clay override](06_clay_three_quarter.png) |

Look beside the saved file in `review/FieldRadio/` for all six images, [info.txt](info.txt) and the reports. Running the same operation again replaces its files.

## 4. Try an engine preset

Choose **Export → Engine → Godot**, then **Export**. Find `export/Godot/FieldRadio.glb` beside the saved file. The mesh has its origin at the base and faces Blender −Y. Its world bounds in Blender are approximately **36.25 cm wide × 16.145 cm deep × 29.915 cm high**. The front has the dial and grille. The orange grip is on top.

In a headless Godot 4.8 import on Windows, the radio measured 36.25 × 29.915 × 16.145 cm in X/Y/Z order, with its base at Y = 0 and its display facing +Z. The imported mesh retained nine materials and 21,280 triangles. A contributor reported that a default Godot 4.8 import on Debian 12 matched the Blender reference in size, base pivot, top handle, front facing and nine materials with no manual corrections. See the [Godot import check](GODOT.md) for the repeatable steps, recorded import settings and limits. If you try an import on another engine, version or platform, please [check existing issues](https://github.com/ckc8208/PropForge/issues) and share the versions, settings and measurements. Describe how the asset appears before making any manual adjustments.

## Share a result

[Choose a platform or engine check](../../CONTRIBUTING.md#try-one-check-and-share-the-result) and paste your measurements into the matching issue. If the results differ, include the original settings and what changed after any adjustment. You can use the radio for the whole report.

The original sample mesh and reference outputs are provided under [GPL-3.0-or-later](../../LICENSE).
