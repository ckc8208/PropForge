# Field radio in Godot: import check

This records a native Godot import of the GLB produced by the [field radio walkthrough](README.md) step 4, with the PropForge **Godot** preset. It complements the earlier Blender re-import checks: the measurements below were taken inside Godot, not in Blender.

## Versions tested

| Component | Version |
| --- | --- |
| PropForge | v1.0.0 extension code from this repository (sample and code at commit `b01b120`, before this documentation change) |
| Blender | 5.3.1 (build `6dba84d904e6`), Linux x86_64 |
| Godot | 4.8.stable.official.6b1d9928d, Linux x86_64, headless mode |
| Operating system | Debian GNU/Linux 12 (bookworm), x86_64 |

Other Godot versions and platforms were not tested. See [Limits](#limits) below.

## Export the GLB from Blender

1. Copy `FieldRadio.blend` into a writable folder of your own (the `export/` folder next to a `.blend` file is generated output and is gitignored in this repository).
2. Open the copy in Blender, select **FieldRadio** in Object Mode, and press `N` to open the PropForge sidebar if it is hidden.
3. Set **Export > Engine** to **Godot** and click **Export**. The file is written to `export/Godot/FieldRadio.glb` beside the saved `.blend` file.

The GLB measured for this check (1,345,284 bytes) was produced by Blender's bundled exporter (`Khronos glTF Blender I/O v5.3.43`, glTF 2.0) through the PropForge Godot preset (`export_yup=True`). Before importing it into Godot, its structure was read directly: 1 mesh with 9 primitives, 9 materials, 21,280 triangles, and no textures or images (the sample uses flat material colors only).

## Import into Godot with default settings

In the editor, create a new project, copy `FieldRadio.glb` into the project folder, and wait for the import to finish. The file imports as a `PackedScene`; instance it (or drag it into the scene) to see the radio. Leave the Import dock at its defaults for the first import.

For a headless repeat, a minimal `project.godot` plus the GLB is enough:

```ini
; Engine configuration file.
config_version=5

[application]
config/name="FieldRadioGodotCheck"
config/features=PackedStringArray("4.8", "GL Compatibility")
```

Then run:

```text
godot --headless --path <project> --import
godot --headless --path <project> --script check_field_radio.gd
```

[`check_field_radio.gd`](check_field_radio.gd) in this folder is the measurement script used for the results below. It instantiates the imported scene as-is, prints node transforms, the mesh AABB, and per-surface materials, triangle counts and AABBs, then exits 0 on PASS and 2 on FAIL. It requires exactly one mesh, all nine expected material names with their per-material triangle counts (21,280 in total), the expected size, global minimum corner and base pivot, and identity root and mesh transforms. The global minimum corner catches an offset applied by a parent: the mesh's local transform and overall size stay unchanged while the whole model moves. An optional GLB path after `--` checks a variant of the sample instead of `res://FieldRadio.glb`.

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

## Checker self-test

The checker was also run against three negative GLBs with the same Godot 4.8 headless setup: a scene with empty nodes and no mesh, the sample with only the `Display` and `Tangerine` material names changed, and the sample with an inserted parent translated 0.10 m along X. The negative GLBs are temporary test variants, not part of the sample. Local project paths are omitted. All four transcripts below were re-run on 2026-12-13 on Debian GNU/Linux 12 x86_64: Blender 5.3.1 (`6dba84d904e6`) exported the sample through the PropForge Godot preset, and Godot 4.8.stable.official.6b1d9928d imported it headlessly with default settings.

Positive, field radio sample (`godot --headless --path <project> --script check_field_radio.gd`), exit code 0:

```text
CHECK glb_loads_as_packed_scene: PASS
CHECK root_position_at_origin: PASS
CHECK root_rotation_identity: PASS
CHECK root_scale_identity: PASS
CHECK size_matches_blender_reference: PASS
CHECK global_min_matches_reference: PASS
CHECK pivot_at_base_min_y_is_zero: PASS
CHECK mesh_position_at_origin: PASS
CHECK mesh_rotation_identity: PASS
CHECK mesh_scale_identity: PASS
CHECK exactly_one_mesh: PASS
CHECK material_count: PASS
CHECK total_triangles: PASS
CHECK material_Lagoon enamel_present: PASS
CHECK triangles_Lagoon enamel: PASS
CHECK material_Brass_present: PASS
CHECK triangles_Brass: PASS
CHECK material_Ivory_present: PASS
CHECK triangles_Ivory: PASS
CHECK material_Graphite_present: PASS
CHECK triangles_Graphite: PASS
CHECK material_Rubber_present: PASS
CHECK triangles_Rubber: PASS
CHECK material_Display_present: PASS
CHECK triangles_Display: PASS
CHECK material_Sea glass_present: PASS
CHECK triangles_Sea glass: PASS
CHECK material_Tangerine_present: PASS
CHECK triangles_Tangerine: PASS
CHECK material_Steel_present: PASS
CHECK triangles_Steel: PASS
CHECK tangerine_grip_reaches_top: PASS
CHECK display_on_front_positive_z: PASS
RESULT:PASS
```

Negative, scene without a mesh (`... --script check_field_radio.gd -- res://NoMesh.glb`), exit code 2:

```text
CHECK glb_loads_as_packed_scene: PASS
CHECK root_position_at_origin: PASS
CHECK root_rotation_identity: PASS
CHECK root_scale_identity: PASS
CHECK exactly_one_mesh: FAIL
CHECK material_count: FAIL
CHECK total_triangles: FAIL
CHECK material_Lagoon enamel_present: FAIL
CHECK material_Brass_present: FAIL
CHECK material_Ivory_present: FAIL
CHECK material_Graphite_present: FAIL
CHECK material_Rubber_present: FAIL
CHECK material_Display_present: FAIL
CHECK material_Sea glass_present: FAIL
CHECK material_Tangerine_present: FAIL
CHECK material_Steel_present: FAIL
RESULT:FAIL ["exactly_one_mesh", "material_count", "total_triangles", "material_Lagoon enamel_present", "material_Brass_present", "material_Ivory_present", "material_Graphite_present", "material_Rubber_present", "material_Display_present", "material_Sea glass_present", "material_Tangerine_present", "material_Steel_present"]
```

Negative, `Display` and `Tangerine` renamed (`... --script check_field_radio.gd -- res://RenamedMaterials.glb`), exit code 2:

```text
CHECK glb_loads_as_packed_scene: PASS
CHECK root_position_at_origin: PASS
CHECK root_rotation_identity: PASS
CHECK root_scale_identity: PASS
CHECK size_matches_blender_reference: PASS
CHECK global_min_matches_reference: PASS
CHECK pivot_at_base_min_y_is_zero: PASS
CHECK mesh_position_at_origin: PASS
CHECK mesh_rotation_identity: PASS
CHECK mesh_scale_identity: PASS
CHECK exactly_one_mesh: PASS
CHECK material_count: PASS
CHECK total_triangles: PASS
CHECK material_Lagoon enamel_present: PASS
CHECK triangles_Lagoon enamel: PASS
CHECK material_Brass_present: PASS
CHECK triangles_Brass: PASS
CHECK material_Ivory_present: PASS
CHECK triangles_Ivory: PASS
CHECK material_Graphite_present: PASS
CHECK triangles_Graphite: PASS
CHECK material_Rubber_present: PASS
CHECK triangles_Rubber: PASS
CHECK material_Display_present: FAIL
CHECK material_Sea glass_present: PASS
CHECK triangles_Sea glass: PASS
CHECK material_Tangerine_present: FAIL
CHECK material_Steel_present: PASS
CHECK triangles_Steel: PASS
RESULT:FAIL ["material_Display_present", "material_Tangerine_present"]
```

Negative, parent inserted between the root and the mesh and translated 0.10 m along X (`... --script check_field_radio.gd -- res://TranslatedParent.glb`), exit code 2:

```text
CHECK glb_loads_as_packed_scene: PASS
CHECK root_position_at_origin: PASS
CHECK root_rotation_identity: PASS
CHECK root_scale_identity: PASS
CHECK size_matches_blender_reference: PASS
CHECK global_min_matches_reference: FAIL
CHECK pivot_at_base_min_y_is_zero: PASS
CHECK mesh_position_at_origin: PASS
CHECK mesh_rotation_identity: PASS
CHECK mesh_scale_identity: PASS
CHECK exactly_one_mesh: PASS
CHECK material_count: PASS
CHECK total_triangles: PASS
CHECK material_Lagoon enamel_present: PASS
CHECK triangles_Lagoon enamel: PASS
CHECK material_Brass_present: PASS
CHECK triangles_Brass: PASS
CHECK material_Ivory_present: PASS
CHECK triangles_Ivory: PASS
CHECK material_Graphite_present: PASS
CHECK triangles_Graphite: PASS
CHECK material_Rubber_present: PASS
CHECK triangles_Rubber: PASS
CHECK material_Display_present: PASS
CHECK triangles_Display: PASS
CHECK material_Sea glass_present: PASS
CHECK triangles_Sea glass: PASS
CHECK material_Tangerine_present: PASS
CHECK triangles_Tangerine: PASS
CHECK material_Steel_present: PASS
CHECK triangles_Steel: PASS
CHECK tangerine_grip_reaches_top: PASS
CHECK display_on_front_positive_z: PASS
RESULT:FAIL ["global_min_matches_reference"]
```

The parent moves the mesh's global minimum X from -18.125 cm to -8.125 cm while the mesh's local transform and the overall size stay unchanged, so only the global-minimum check catches it.

The `NODE`, `MESH_AABB` and `SURFACE` detail lines are omitted from the positive excerpt above; the full run prints them.

## Limits

- This was a headless numeric check on Linux: node transforms, AABBs, triangle counts and material values were measured by script. No editor screenshot or visual orbit inspection was captured, and the Godot editor GUI on Windows or macOS was not exercised.
- Blender ran in background mode with the extension loaded from this repository's source, not from an installed ZIP. The export call was the same PropForge Godot preset operator used by the sidebar.
- The sample has no textures, so Godot texture import settings were not exercised.
- Only the default import above was tested. Extracting materials, generating a mesh library, or changing root scale are untested variations.

Found a difference on your system? Please report the Godot and Blender versions, the import settings (the generated `.glb.import` file is enough), and the measured AABB, following [CONTRIBUTING.md](../../CONTRIBUTING.md).
