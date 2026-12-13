# Check the field radio in Godot

Use the [field radio walkthrough](README.md) to export a copy of the sample. In a default Godot 4.8 import, look for the orange grip at the top, the display facing +Z and a base pivot at Y = 0. PropForge preserves each model’s own pivot. These landmarks belong to this radio.

| Source | Environment | What was measured |
| --- | --- | --- |
| [Contributor report #6](https://github.com/ckc8208/PropForge/pull/6) | Debian 12 x86_64, Blender 5.3.1, PropForge v1.0.0 source at `b01b120`, Godot 4.8 headless | Default settings, transforms, dimensions and materials below |
| [Maintainer check](../../DEVELOPMENT_REPORT.md) | Windows, Blender 5.3.1, PropForge v1.0.1 ZIP contents, Godot 4.8 headless | Reference GLB and seven altered copies |

Both used Blender build `6dba84d904e6` and Godot `6b1d9928d`. The Linux results are contributor-reported. Use [v1.0.1](https://github.com/ckc8208/PropForge/releases/tag/v1.0.1) or newer for new exports.

## Export the GLB from Blender

1. Copy `FieldRadio.blend` into a writable folder of your own.
2. Open the copy in Blender, select **FieldRadio** in Object Mode, and press `N` to open the PropForge sidebar if it is hidden.
3. Set **Export > Engine** to **Godot** and click **Export**. The file is written to `export/Godot/FieldRadio.glb` beside the saved `.blend` file.

The GLB in the Debian report (1,345,284 bytes) was produced by Blender's bundled exporter (`Khronos glTF Blender I/O v5.3.43`, glTF 2.0) through the PropForge Godot preset (`export_yup=True`). Before importing it into Godot, its structure was read directly: 1 mesh with 9 primitives, 9 materials, 21,280 triangles, and no textures or images (the sample uses flat material colors only).

## Import into Godot with default settings

In the editor, create a new project, copy `FieldRadio.glb` into the project folder, and wait for the import to finish. The file imports as a `PackedScene`; instance it (or drag it into the scene) to see the radio. Leave the Import dock at its defaults for the first import.

For a headless check, copy [check_field_radio.gd](check_field_radio.gd) and `FieldRadio.glb` into a new folder. Save the following as `project.godot` in the same folder.

```ini
; Engine configuration file.
config_version=5

[application]
config/name="FieldRadioGodotCheck"
config/features=PackedStringArray("4.8", "GL Compatibility")
```

Open a terminal in that folder and run these commands with the Godot executable on your path. On Windows use the console executable.

```text
godot --headless --path . --import
godot --headless --path . --script res://check_field_radio.gd
```

[`check_field_radio.gd`](check_field_radio.gd) in this folder is the measurement script used for the results below. It instantiates the imported scene as-is, prints node transforms, the mesh AABB, and per-surface materials, triangle counts and AABBs, then exits 0 on PASS and 2 on FAIL. It requires exactly one mesh, all nine expected material names with their per-material triangle counts (21,280 in total), the expected size and base pivot, and identity root and mesh transforms. An optional GLB path after `--` checks a variant of the sample instead of `res://FieldRadio.glb`.

Defaults recorded on first import (generated `FieldRadio.glb.import`, `[params]` section, none edited before measuring):

| Setting | Default value |
| --- | --- |
| `nodes/root_scale` (with `nodes/apply_root_scale=true`) | 1.0 |
| `nodes/root_type`, `nodes/root_name` | empty (no root override) |
| `meshes/ensure_tangents`, `meshes/generate_lods`, `meshes/create_shadow_meshes` | true |
| `meshes/light_baking` | 1 |
| `array_mesh/deduplicate_surfaces` | true |
| `materials/extract` | 0 (materials stay embedded in the scene) |
| `gltf/naming_version`, `gltf/embedded_image_handling`, `gltf/texture_map_mode` | 2, 1, 1 |

Godot uses 1 unit = 1 metre by default, so a size of 0.3625 units below is 36.25 cm.

## Measured result

| Check | Blender reference | Godot (default import) |
| --- | --- | --- |
| Size | 36.25 cm wide, 16.145 cm deep, 29.915 cm high | AABB size (36.25000, 29.91500, 16.14500) cm in Godot (X, Y, Z) order |
| Pivot | Origin at the base | Root and mesh instance at (0, 0, 0); AABB min Y = 0.00000 m, so the base sits on the pivot plane |
| Bounds position | X -18.125 to 18.125 cm, height 0 to 29.915 cm | AABB min (-18.12500, 0.00000, -6.72500) cm, max (18.12500, 29.91500, 9.42000) cm |
| Rotation and scale | Exported transforms baked, +Y up | Node rotation (0, 0, 0) degrees, scale (1, 1, 1); no correction applied |

Layout in Godot space:

- **Handle on top.** The topmost point of the whole mesh (Y end 0.29915 m) belongs to the **Tangerine** surface, the orange grip material. The next highest surface, Graphite, ends at 0.29620 m.
- **Front face.** The Blender front (which faces -Y in Blender and carries the display, dial and grille in the reference renders) maps to the **+Z** face in Godot. The Display surface sits at Z 0.07265 to 0.07775 m and the Ivory front panel reaches Z 0.09250 m, while the back of the mesh is at Z -0.06725 m. View the radio from +Z to see its front. The imported node needs no rotation to be viewed this way; rotating an instance to face a particular camera or doorway is scene placement, not an asset correction.
- **Materials.** All 9 surfaces keep their Blender names and per-surface triangle counts (21,280 in total, as in Blender):

| Surface (in order) | Triangles | Metallic | Roughness |
| --- | --- | --- | --- |
| Lagoon enamel | 1,700 | 0.130 | 0.340 |
| Brass | 4,320 | 0.600 | 0.340 |
| Ivory | 3,408 | 0.000 | 0.340 |
| Graphite | 3,952 | 0.000 | 0.340 |
| Rubber | 3,128 | 0.000 | 0.600 |
| Display | 108 | 0.250 | 0.220 |
| Sea glass | 1,188 | 0.100 | 0.340 |
| Tangerine | 1,096 | 0.080 | 0.340 |
| Steel | 2,380 | 0.700 | 0.340 |

Metallic and roughness match the GLB material factors exactly. Godot stores the imported albedo colors in sRGB in `StandardMaterial3D.albedo_color` (for example Lagoon enamel shows approximately (0.1997, 0.6614, 0.6576)), which is the importer's conversion of the GLB linear base color, not a color error to fix.

- **Manual corrections: none.** No import settings were changed and no transforms were edited before measuring. Everything above was read from the scene exactly as imported.

One naming quirk, unrelated to geometry: the imported root node is named `__PropReview_Temporary__` (the name of the temporary scene PropForge exports from, stored in the GLB), with a single child `MeshInstance3D` named `FieldRadio_Export`. Rename the root in your own scene if you prefer; renaming does not affect transforms.

## Check the checker

With Python 3 and Godot 4.8, run this from the repository root. Supply the path to an unmodified export from the walkthrough.

```sh
python tests/check_radio_import.py "path/to/export/Godot/FieldRadio.glb" --godot godot
```

The [test](../../tests/check_radio_import.py) copies the export into a temporary Godot project. It checks the original and seven synthetic variants. It expects exit code 0 for the original and 2 for every variant, with a specific failed check in each case.

| Variant | What the checker catches |
| --- | --- |
| Empty scene or duplicate mesh | The sample needs exactly one mesh. |
| Renamed Display and Tangerine | The two materials used to check orientation must be present. |
| Mesh moved 10 cm along X | Its local origin moved. |
| Mesh turned 180° around Y | The display faces away from +Z. |
| One triangle removed | The count differs from 21,280. |
| Parent moved 10 cm along X | The global minimum corner moved even though the local mesh transform and overall size stayed the same. |

## Limits

These are numeric checks of one untextured sample at default settings. The checker prints material values for comparison and verifies names and triangle counts. It does not verify visual appearance, texture handling or every material property. The Windows and Linux results came from headless runs. Other engine versions, platforms and custom import settings remain open for testing.

[Share a result](../../CONTRIBUTING.md#try-one-check-and-share-the-result) with versions, settings and the measured bounds before any corrections.
