"""PROP REVIEW -- one-file Blender sidebar tool for static game props.

RUN: Save your .blend. Scripting > Text > Open this file > Run Script.
Then: 3D Viewport > N > Review. Run once again after restarting Blender.

Target: Blender 5.2.x; uses APIs also present in Blender 4.2+.
No downloads, network access, paid add-ons, or external Python packages.

CONVENTIONS / LIMITS
- Operates on the ACTIVE selected mesh, not an entire collection/assembly.
- Review front = world -Y, up = world +Z. Silhouette uses the 3/4 view.
- Six review PNGs: four shaded views, binary silhouette, and matte-grey clay.
- Shaded views use AgX, exposure 0, and 25% of the original rig's light power.
- info.txt records evaluated world-axis dimensions in cm, triangles, materials,
  and measured pure-white clipping for each shaded PNG (target <= 0.5%).
- Clipping excludes the background using an opaque geometry coverage mask.
  Like the silhouette, this mask ignores shader transparency/displacement.
  Fixed exposure is retained across assets; failures are reported, not hidden.
- Review/export snapshot the current frame and VIEWPORT-evaluated modifiers.
  Geometry Nodes instances must be realized before review/export.
- UV Check inspects the original editable mesh, UV channel 0. It intentionally
  changes face selection, active UV map, and UV selection sync; it is undoable.
- UV checks assume a single 0-1 square texture, direct UV0 mapping, and the
  texture resolution shown in the panel. Stacking/UDIMs/tiling are flagged.
- Export is STATIC mesh only; no rig, animation, sockets, collision or LODs.
  Original geometry, transforms and materials are not applied/overwritten.
- Export preserves the object's pivot: its origin becomes the FBX origin.
  World rotation/scale and scene units are baked into the temporary mesh.
- With Unit System NONE, one Blender unit is interpreted as one meter.
- FBX uses -Y forward / +Z up, unit metadata, smoothing and triangulation.
  UE: Import Uniform Scale 1; Convert Scene ON; Convert Scene Unit ON;
  Force Front XAxis OFF; Normal Import Method = Import Normals.
  'Front' in a mesh is an artistic convention, not something the tool guesses.
- Blender shader node graphs are not converted into equivalent UE materials.
- Re-running a button replaces its previous output files for this object.

UV tolerances: 1e-6 UV units for welding/bounds, 1e-14 UV area for collapse,
positive intersection area > max(1e-14, smaller triangle area * 1e-8).
Density uses per-triangle area ratios and a surface-area-weighted median.
It measures area density, not directional stretch / anisotropy or padding.

Implementation references (official Blender source and Epic documentation):
https://github.com/blender/blender/tree/main/scripts/addons_core/io_scene_fbx
https://github.com/blender/blender/blob/main/source/blender/makesrna/intern/rna_mesh.cc
https://dev.epicgames.com/documentation/en-us/unreal-engine/fbx-static-mesh-pipeline-in-unreal-engine
https://dev.epicgames.com/documentation/en-us/unreal-engine/fbx-import-options-reference-in-unreal-engine
"""

bl_info = {
    "name": "Prop Review", "author": "OpenAI", "version": (1, 1, 0),
    "blender": (4, 2, 0), "location": "3D Viewport > Sidebar > Review",
    "description": "Consistent review renders, UV0 audit and static-mesh FBX export",
    "category": "Object",
}

import bpy
import bmesh
import math
import os
import re
import zlib
import struct
import hashlib
import tempfile
import traceback
from array import array
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path
from mathutils import Vector, Matrix
from bpy.props import IntProperty, FloatProperty, StringProperty

RENDER_SIZE = 1024
RENDER_SAMPLES = 64
REVIEW_LIGHT_POWER_SCALE = 0.25  # Two stops less light; keep the original ratios.
WHITE_CLIP_LIMIT_PERCENT = 0.5
UV_EPS = 1.0e-6
UV_AREA_EPS = 1.0e-14
OVERLAP_REL_EPS = 1.0e-8
VIEW_DIRECTIONS = (
    ("01_front.png", (0.0, -1.0, 0.0)),
    ("02_back.png", (0.0, 1.0, 0.0)),
    ("03_three_quarter.png", (1.0, -1.0, 0.65)),
    ("04_top.png", (0.0, 0.0, 1.0)),
)


# -------------------------- General utilities --------------------------

def _safe_name(name):
    """Keep normal names; replace Windows-invalid names without collisions."""
    clean = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', name).strip(' .')
    reserved = {"CON", "PRN", "AUX", "NUL"}
    reserved.update(f"{prefix}{i}" for prefix in ("COM", "LPT") for i in range(1, 10))
    if not clean or clean.split('.')[0].upper() in reserved:
        clean = "Prop_" + clean
    if len(clean) > 100:
        clean = clean[:100]
    if clean != name:
        clean += "_" + hashlib.sha256(name.encode('utf-8')).hexdigest()[:8]
    return clean


def _folder(kind, obj, require_saved=True):
    if not bpy.data.filepath:
        if require_saved:
            raise RuntimeError("Save your .blend file first (File > Save As).")
        return None
    folder = Path(bpy.path.abspath("//")) / kind
    if kind == "review":
        folder /= _safe_name(obj.name)
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _active_mesh(context):
    obj = context.active_object
    if obj is None or obj.type != 'MESH' or not obj.select_get():
        raise RuntimeError("Select a mesh object first. Only the active mesh is processed.")
    if context.mode not in {'OBJECT', 'EDIT_MESH'}:
        raise RuntimeError("Switch to Object Mode or Edit Mode first.")
    return obj


def _meters_per_unit(scene):
    value = scene.unit_settings.scale_length if scene.unit_settings.system != 'NONE' else 1.0
    if not math.isfinite(value) or value <= 0.0:
        raise RuntimeError("The scene's unit scale must be a positive number.")
    return value


@contextmanager
def _object_mode(context):
    """Flush edits, but restore the original mode for render/export."""
    old_mode = context.object.mode if context.object else 'OBJECT'
    if old_mode == 'EDIT':
        bpy.ops.object.mode_set(mode='OBJECT')
    try:
        yield
    finally:
        if old_mode == 'EDIT' and context.object and context.object.mode != 'EDIT':
            bpy.ops.object.mode_set(mode='EDIT')


def _message(context, title, lines, icon='INFO'):
    for line in lines:
        print("[Prop Review]", line)
    if context.window and not bpy.app.background:
        saved = tuple(str(line) for line in lines)
        def draw(menu, _context):
            for line in saved:
                menu.layout.label(text=line)
        context.window_manager.popup_menu(draw, title=title, icon=icon)


class _Stage:
    """Own every temporary ID explicitly: never delete objects by name/prefix."""
    def __init__(self, context):
        self.context = context
        self.window = context.window
        self.original_scene = context.scene
        self.original_layer = context.view_layer
        self.owned = []
        self.scene = bpy.data.scenes.new("__PropReview_Temporary__")
        self.layer = self.scene.view_layers[0]
        self.scene.frame_set(self.original_scene.frame_current,
                             subframe=self.original_scene.frame_subframe)

    def own(self, collection, item):
        self.owned.append((collection, item))
        return item

    def object(self, name, data):
        obj = self.own(bpy.data.objects, bpy.data.objects.new(name, data))
        self.scene.collection.objects.link(obj)
        return obj

    def activate(self):
        if self.window:
            self.window.scene = self.scene
            self.window.view_layer = self.layer

    def close(self):
        if self.window and self.window.scene == self.scene:
            self.window.scene = self.original_scene
            self.window.view_layer = self.original_layer
        # Objects must release their meshes/materials before other IDs are freed.
        for collection, item in reversed(self.owned):
            if collection == bpy.data.objects:
                collection.remove(item, do_unlink=True)
        bpy.data.scenes.remove(self.scene, do_unlink=True)
        for collection, item in reversed(self.owned):
            if collection != bpy.data.objects:
                collection.remove(item, do_unlink=True)
        self.owned.clear()


@contextmanager
def _temporary_stage(context):
    stage = _Stage(context)
    try:
        yield stage
    finally:
        stage.close()


def _snapshot(context, src, stage):
    """Copy the displayed result, without changing modifiers on the original."""
    depsgraph = context.evaluated_depsgraph_get()
    # new_from_object does not include unrealized instance-only geometry.
    for instance in depsgraph.object_instances:
        parent = instance.parent
        if instance.is_instance and parent and parent.original == src:
            raise RuntimeError("Realize this object's instances first (Geometry Nodes: Realize Instances).")
    evaluated = src.evaluated_get(depsgraph)
    matrix = evaluated.matrix_world.copy()
    mesh = bpy.data.meshes.new_from_object(
        evaluated, preserve_all_data_layers=True, depsgraph=depsgraph)
    stage.own(bpy.data.meshes, mesh)
    if not mesh.vertices or not mesh.polygons:
        raise RuntimeError("The selected object has no evaluated mesh faces.")
    if any(not all(math.isfinite(c) for c in v.co) for v in mesh.vertices):
        raise RuntimeError("The mesh contains invalid vertex coordinates.")
    obj = stage.object("__PropReview_Model__", mesh)
    obj.matrix_world = matrix
    obj.color = evaluated.color
    obj.pass_index = evaluated.pass_index
    # Preserve object-linked material overrides, without modifying any material.
    for i, slot in enumerate(evaluated.material_slots):
        if i < len(obj.material_slots):
            obj.material_slots[i].link = 'OBJECT'
            obj.material_slots[i].material = slot.material
    return obj, matrix


# ---------------------------- Review renders ----------------------------

def _neutral_material(stage):
    mat = stage.own(bpy.data.materials, bpy.data.materials.new("__Review_Neutral__"))
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    output = nodes.new('ShaderNodeOutputMaterial')
    shader = nodes.new('ShaderNodeBsdfPrincipled')
    shader.inputs['Base Color'].default_value = (0.36, 0.36, 0.36, 1.0)
    shader.inputs['Roughness'].default_value = 0.6
    mat.node_tree.links.new(shader.outputs['BSDF'], output.inputs['Surface'])
    return mat


def _clay_material(stage):
    """Matte, non-metallic 0.5 grey; used only on the temporary view layer."""
    mat = stage.own(bpy.data.materials, bpy.data.materials.new("__Review_Clay__"))
    mat.use_nodes = True
    mat.diffuse_color = (0.5, 0.5, 0.5, 1.0)
    nodes = mat.node_tree.nodes
    nodes.clear()
    output = nodes.new('ShaderNodeOutputMaterial')
    shader = nodes.new('ShaderNodeBsdfPrincipled')
    # The requested 0.5 is the shader's scene-linear base-colour value,
    # not a promise that every shaded pixel will be display RGB 128.
    shader.inputs['Base Color'].default_value = (0.5, 0.5, 0.5, 1.0)
    shader.inputs['Metallic'].default_value = 0.0
    shader.inputs['Roughness'].default_value = 1.0
    shader.inputs['Specular IOR Level'].default_value = 0.0
    mat.node_tree.links.new(shader.outputs['BSDF'], output.inputs['Surface'])
    return mat


def _black_material(stage):
    mat = stage.own(bpy.data.materials, bpy.data.materials.new("__Review_Black__"))
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    output = nodes.new('ShaderNodeOutputMaterial')
    shader = nodes.new('ShaderNodeEmission')
    shader.inputs['Color'].default_value = (0.0, 0.0, 0.0, 1.0)
    shader.inputs['Strength'].default_value = 1.0
    mat.node_tree.links.new(shader.outputs[0], output.inputs['Surface'])
    return mat


def _setup_render_scene(stage):
    scene = stage.scene
    try:
        scene.render.engine = 'CYCLES'
    except Exception as exc:
        raise RuntimeError("Cycles is unavailable in this Blender build.") from exc
    scene.cycles.device = 'CPU'  # No GPU preference changes; works without GPU setup.
    scene.cycles.samples = RENDER_SAMPLES
    scene.cycles.seed = 0
    scene.cycles.use_animated_seed = False
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.max_bounces = 8
    render = scene.render
    render.resolution_x = render.resolution_y = RENDER_SIZE
    render.resolution_percentage = 100
    render.pixel_aspect_x = render.pixel_aspect_y = 1.0
    render.image_settings.file_format = 'PNG'
    render.image_settings.color_mode = 'RGB'
    render.image_settings.color_depth = '8'
    render.image_settings.compression = 35
    render.image_settings.color_management = 'FOLLOW_SCENE'
    render.use_file_extension = True
    render.film_transparent = False
    render.use_compositing = False
    render.use_sequencer = False
    render.use_border = False
    render.use_stamp = False
    if hasattr(render, 'use_motion_blur'):
        render.use_motion_blur = False
    scene.display_settings.display_device = 'sRGB'
    try:
        scene.view_settings.view_transform = 'AgX'
    except Exception as exc:
        raise RuntimeError("AgX is required. Use Blender's standard color-management configuration.") from exc
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
    scene.view_settings.use_curve_mapping = False
    if hasattr(scene.view_settings, 'use_white_balance'):
        scene.view_settings.use_white_balance = False
    world = stage.own(bpy.data.worlds, bpy.data.worlds.new("__Review_World__"))
    scene.world = world
    world.use_nodes = True
    nodes = world.node_tree.nodes
    nodes.clear()
    output = nodes.new('ShaderNodeOutputWorld')
    background = nodes.new('ShaderNodeBackground')
    background.inputs['Color'].default_value = (0.18, 0.18, 0.18, 1.0)
    background.inputs['Strength'].default_value = 1.0
    dark = nodes.new('ShaderNodeBackground')
    dark.inputs['Strength'].default_value = 0.0
    ray = nodes.new('ShaderNodeLightPath')
    mix = nodes.new('ShaderNodeMixShader')
    links = world.node_tree.links
    links.new(ray.outputs['Is Camera Ray'], mix.inputs[0])
    links.new(dark.outputs[0], mix.inputs[1])
    links.new(background.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], output.inputs['Surface'])


def _camera_rig(stage, radius):
    data = stage.own(bpy.data.cameras, bpy.data.cameras.new("__Review_Camera__"))
    camera = stage.object("__Review_Camera__", data)
    data.type = 'PERSP'
    data.lens = 55.0
    data.sensor_width = 36.0
    data.sensor_fit = 'HORIZONTAL'
    data.dof.use_dof = False
    data.shift_x = data.shift_y = 0.0
    distance = radius / math.sin(math.atan(18.0 / 55.0)) * 1.15
    data.clip_start = max(1.0e-6, radius * 0.001)
    data.clip_end = max(10.0, distance + radius * 20.0)
    stage.scene.camera = camera
    lights = []
    # Fixed camera-relative positions, sizes and energy ratios. Power scales
    # with size squared, keeping illumination independent of asset size.
    for name, location, power, size in (
        ("Key", (-3.0, 4.0, 4.0), 1300.0, 3.0),
        ("Fill", (3.0, 1.0, 2.0), 450.0, 3.5),
        ("Rim", (1.5, 3.0, -3.0), 1100.0, 2.0),
    ):
        light_data = stage.own(bpy.data.lights, bpy.data.lights.new("__Review_" + name, 'AREA'))
        if hasattr(light_data, 'normalize'):
            light_data.normalize = True
        if hasattr(light_data, 'exposure'):
            light_data.exposure = 0.0
        light_data.energy = power * REVIEW_LIGHT_POWER_SCALE * radius * radius
        light_data.color = (1.0, 1.0, 1.0)
        light_data.shape = 'DISK'
        light_data.size = max(1.0e-6, size * radius)
        light = stage.object("__Review_" + name, light_data)
        lights.append((light, Vector(location) * radius))
    return camera, lights, distance


def _pose_camera(camera, lights, distance, direction):
    direction = Vector(direction).normalized()
    camera.location = direction * distance
    # Straight-down top view: image up is world +Y, with no tracking singularity.
    if abs(direction.z - 1.0) < 1.0e-8:
        camera.rotation_euler = (0.0, 0.0, 0.0)
    else:
        camera.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
    rotation = camera.rotation_euler.to_matrix()
    for light, offset in lights:
        light.location = rotation @ offset
        light.rotation_euler = (-light.location).to_track_quat('-Z', 'Y').to_euler()


def _write_mask_png(path, width, height, pixels):
    """Write literal 0/255 grayscale PNG; Blender pixel rows start at bottom."""
    rows = bytearray()
    for y in range(height - 1, -1, -1):
        rows.append(0)  # PNG scanline filter: none.
        for x in range(width):
            rows.append(0 if pixels[(y * width + x) * 4 + 3] >= 0.5 else 255)
    def chunk(kind, data):
        crc = zlib.crc32(kind + data) & 0xffffffff
        return struct.pack('!I', len(data)) + kind + data + struct.pack('!I', crc)
    contents = b'\x89PNG\r\n\x1a\n'
    contents += chunk(b'IHDR', struct.pack('!IIBBBBB', width, height, 8, 0, 0, 0, 0))
    contents += chunk(b'IDAT', zlib.compress(bytes(rows), 6))
    contents += chunk(b'IEND', b'')
    Path(path).write_bytes(contents)


def _read_saved_png(path):
    """Read the actual saved 8-bit PNG, without another colour transform."""
    image = bpy.data.images.load(str(path), check_existing=False)
    try:
        # AgX is already baked into the PNG. Non-Color exposes those encoded
        # values directly, so a check for 255 does not inspect scene-linear HDR.
        image.colorspace_settings.name = 'Non-Color'
        width, height = image.size
        if width < 1 or height < 1 or len(image.pixels) != width * height * 4:
            raise RuntimeError("Cannot read the saved review PNG: " + str(path))
        pixels = array('f', [0.0]) * (width * height * 4)
        image.pixels.foreach_get(pixels)
        return width, height, pixels
    finally:
        bpy.data.images.remove(image, do_unlink=True)


def _make_silhouette(stage, path, mask_source):
    """Render an opaque geometry mask, optionally save the binary silhouette.

    Return (width, height, coverage bytes) for clipping checks. Restore all
    temporary changes even if the render is cancelled or reading/writing fails.
    """
    scene = stage.scene
    old_override = stage.layer.material_override
    old_transparent = scene.render.film_transparent
    old_color_mode = scene.render.image_settings.color_mode
    old_samples = scene.cycles.samples
    old_denoising = scene.cycles.use_denoising
    old_filepath = scene.render.filepath
    try:
        stage.layer.material_override = _black_material(stage)
        scene.render.film_transparent = True
        scene.render.image_settings.color_mode = 'RGBA'
        scene.cycles.samples = 16
        scene.cycles.use_denoising = False
        scene.render.filepath = str(mask_source)
        stage.layer.update()
        result = bpy.ops.render.render(write_still=True, scene=scene.name)
        if 'FINISHED' not in result:
            raise RuntimeError("Silhouette/mask render was cancelled.")
        width, height, pixels = _read_saved_png(mask_source)
        if path is not None:
            _write_mask_png(path, width, height, pixels)
        # Same >= 50% coverage rule as the binary silhouette. Both image
        # buffers use Blender's bottom-to-top row order; no row flip here.
        coverage = bytearray(pixels[i] >= 0.5 for i in range(3, len(pixels), 4))
        return width, height, coverage
    finally:
        stage.layer.material_override = old_override
        scene.render.film_transparent = old_transparent
        scene.render.image_settings.color_mode = old_color_mode
        scene.cycles.samples = old_samples
        scene.cycles.use_denoising = old_denoising
        scene.render.filepath = old_filepath
        stage.layer.update()


def _white_clipping_stats(filename, pixels, coverage):
    """Count literal RGB 255/255/255 inside the object's geometry mask."""
    if len(pixels) != len(coverage) * 4:
        raise RuntimeError("Clipping check: image and object-mask sizes differ.")
    object_pixels = 0
    white_pixels = 0
    # PNG is 8 bit. The midpoint between 254 and 255 safely identifies only
    # encoded value 255, even with floating-point image-buffer roundoff.
    pure_white = 254.5 / 255.0
    for i, covered in enumerate(coverage):
        if not covered:
            continue
        object_pixels += 1
        offset = i * 4
        if (pixels[offset] >= pure_white and
                pixels[offset + 1] >= pure_white and
                pixels[offset + 2] >= pure_white):
            white_pixels += 1
    percentage = 100.0 * white_pixels / object_pixels if object_pixels else None
    return {
        'filename': filename,
        'object_pixels': object_pixels,
        'white_pixels': white_pixels,
        'percent': percentage,
        # Zero visible geometry is not a successful exposure check.
        'passed': bool(object_pixels and
                       white_pixels * 100.0 <= WHITE_CLIP_LIMIT_PERCENT * object_pixels),
    }


def _check_saved_clipping(path, mask):
    width, height, pixels = _read_saved_png(path)
    mask_width, mask_height, coverage = mask
    if (width, height) != (mask_width, mask_height):
        raise RuntimeError("Clipping check: image and object-mask dimensions differ.")
    result = _white_clipping_stats(Path(path).name, pixels, coverage)
    print('[Prop Review]', _clipping_line(result))
    return result


def _clipping_line(result):
    if result['percent'] is None:
        return result['filename'] + ': NOT MEASURABLE (no object pixels).'
    status = 'PASS' if result['passed'] else 'WARNING'
    return (f"{result['filename']}: {status} | {result['percent']:.6f}% pure white "
            f"({result['white_pixels']:,} / {result['object_pixels']:,} object pixels)")


def _clipping_summary(results):
    measured = [r['percent'] for r in results if r['percent'] is not None]
    if not measured:
        return 'White clipping: WARNING (no measurable object pixels).'
    status = 'PASS' if all(r['passed'] for r in results) else 'WARNING'
    missing = ' Some views have no object pixels.' if len(measured) != len(results) else ''
    return (f"White clipping: {status} (worst {max(measured):.6f}%; "
            f"limit {WHITE_CLIP_LIMIT_PERCENT:g}%)." + missing)


def _review_asset_info(model, minimum, maximum, scene):
    """Measure the evaluated asset BEFORE neutral/clay/black substitutions."""
    cm_per_unit = _meters_per_unit(scene) * 100.0
    dimensions = tuple((maximum[i] - minimum[i]) * cm_per_unit for i in range(3))
    model.data.calc_loop_triangles()
    materials = {slot.material.as_pointer() for slot in model.material_slots
                 if slot.material is not None}
    return {
        'dimensions_cm': dimensions,
        'triangles': len(model.data.loop_triangles),
        'materials': len(materials),
        'material_slots': len(model.material_slots),
    }


def _format_review_info(object_name, asset_info, clipping):
    width, depth, height = asset_info['dimensions_cm']
    lines = [
        'PROP REVIEW',
        'Object: ' + object_name,
        f'Dimensions (cm, width x depth x height): {width:.6f} x {depth:.6f} x {height:.6f}',
        f"Triangle count: {asset_info['triangles']:,}",
        f"Material count: {asset_info['materials']:,}",
        f"Material slots (including empty slots): {asset_info['material_slots']:,}",
        '',
        'Dimensions: world-axis bounding box, X width / Y depth / Z height.',
        'Dimensions and triangles include current viewport-evaluated modifiers.',
        'Materials: unique assigned, non-empty materials before review overrides.',
        'Scene units are respected; Unit System NONE means 1 Blender unit = 1 metre.',
        '',
        'EXPOSURE / PURE-WHITE CHECK',
        'View transform: AgX | Look: None | Exposure: 0 EV | Gamma: 1',
        f'Light power: {REVIEW_LIGHT_POWER_SCALE * 100:g}% of the original rig (fixed for all assets).',
        f'Target: at most {WHITE_CLIP_LIMIT_PERCENT:g}% pure-white object pixels in EACH shaded view.',
        'Measured from the saved 8-bit PNG after AgX; pure white = RGB (255, 255, 255).',
        'Object mask: opaque geometry with >= 50% pixel coverage; background excluded.',
        'The geometry mask ignores shader transparency/displacement, as does the silhouette.',
        '05_silhouette.png is intentionally binary and is not an exposure test.',
        '',
    ]
    lines.extend(_clipping_line(result) for result in clipping)
    lines.extend(['', _clipping_summary(clipping)])
    if not all(result['passed'] for result in clipping):
        lines.append('WARNING: the target was not met in every view. See the measurements above.')
        lines.append('Exposure remains fixed; very bright/emissive materials are not silently darkened.')
    lines.extend([
        '',
        'CLAY',
        '06_clay_three_quarter.png uses the same camera and lights as 03_three_quarter.png.',
        'Matte clay: scene-linear base colour (0.5, 0.5, 0.5), roughness 1, metallic 0, specular 0.',
        'Only a temporary view-layer override is used; original material assignments are unchanged.',
    ])
    return '\n'.join(lines) + '\n'


def _make_clay(stage, path):
    """Use the CURRENT camera/lights; never touch the original material slots."""
    old_override = stage.layer.material_override
    old_filepath = stage.scene.render.filepath
    try:
        stage.layer.material_override = _clay_material(stage)
        stage.scene.render.filepath = str(path)
        stage.layer.update()
        result = bpy.ops.render.render(write_still=True, scene=stage.scene.name)
        if 'FINISHED' not in result:
            raise RuntimeError("Clay render was cancelled.")
    finally:
        stage.layer.material_override = old_override
        stage.scene.render.filepath = old_filepath
        stage.layer.update()


def _review_renders(context, src):
    folder = _folder('review', src)
    wm = context.window_manager
    wm.progress_begin(0, 6)
    clipping = []
    try:
        with _object_mode(context), _temporary_stage(context) as stage:
            model, matrix = _snapshot(context, src, stage)
            points = [matrix @ v.co for v in model.data.vertices]
            minimum = Vector(tuple(min(p[i] for p in points) for i in range(3)))
            maximum = Vector(tuple(max(p[i] for p in points) for i in range(3)))
            center = (minimum + maximum) * 0.5
            radius = max((p - center).length for p in points)
            if not math.isfinite(radius) or radius < 1.0e-8:
                raise RuntimeError("The object has no usable size. Check its scale/geometry.")
            asset_info = _review_asset_info(model, minimum, maximum, stage.original_scene)
            matrix.translation -= center
            model.matrix_world = matrix
            neutral = _neutral_material(stage)
            if not model.material_slots:
                model.data.materials.append(neutral)
            for slot in model.material_slots:
                if slot.material is None:
                    slot.link = 'OBJECT'
                    slot.material = neutral
            _setup_render_scene(stage)
            camera, lights, distance = _camera_rig(stage, radius)
            stage.activate()
            # Stage files together: cancellation does not overwrite older renders.
            with tempfile.TemporaryDirectory(prefix='.review_', dir=str(folder)) as work:
                work = Path(work)
                three_quarter_mask = None
                for index, (filename, direction) in enumerate(VIEW_DIRECTIONS):
                    _pose_camera(camera, lights, distance, direction)
                    stage.layer.update()
                    stage.scene.render.filepath = str(work / filename)
                    result = bpy.ops.render.render(write_still=True, scene=stage.scene.name)
                    if 'FINISHED' not in result:
                        raise RuntimeError("Render cancelled; previous review images were kept.")
                    # Dedicated opaque masks avoid counting the grey backdrop as
                    # object pixels. The 3/4 mask also supplies the existing PNG.
                    silhouette_path = work / '05_silhouette.png' if index == 2 else None
                    mask = _make_silhouette(stage, silhouette_path, work / f'_alpha_{index}.png')
                    clipping.append(_check_saved_clipping(work / filename, mask))
                    if index == 2:
                        three_quarter_mask = mask
                    wm.progress_update(index + 1)
                wm.progress_update(5)  # The silhouette was made with the 3/4 mask.
                _pose_camera(camera, lights, distance, VIEW_DIRECTIONS[2][1])
                stage.layer.update()
                clay_path = work / '06_clay_three_quarter.png'
                _make_clay(stage, clay_path)
                clipping.append(_check_saved_clipping(clay_path, three_quarter_mask))
                (work / 'info.txt').write_text(
                    _format_review_info(src.name, asset_info, clipping), encoding='utf-8')
                filenames = [v[0] for v in VIEW_DIRECTIONS] + [
                    '05_silhouette.png', '06_clay_three_quarter.png', 'info.txt']
                for filename in filenames:
                    os.replace(work / filename, folder / filename)
                wm.progress_update(6)
    finally:
        wm.progress_end()
    return folder, clipping


# ------------------------- UV geometry, pure Python -------------------------

def _cross2(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _triangle_area(points):
    return abs(_cross2(*points)) * 0.5


def _intersection_area(a, b):
    """Sutherland-Hodgman clipping: containment counts; boundary contact does not."""
    polygon = list(a)
    if _cross2(*b) < 0:
        b = (b[0], b[2], b[1])
    for i in range(3):
        if not polygon:
            return 0.0
        start, end = b[i], b[(i + 1) % 3]
        output = []
        previous = polygon[-1]
        previous_d = _cross2(start, end, previous)
        for current in polygon:
            current_d = _cross2(start, end, current)
            if (current_d >= 0.0) != (previous_d >= 0.0):
                t = previous_d / (previous_d - current_d)
                output.append((previous[0] + t * (current[0] - previous[0]),
                               previous[1] + t * (current[1] - previous[1])))
            if current_d >= 0.0:
                output.append(current)
            previous, previous_d = current, current_d
        polygon = output
    if len(polygon) < 3:
        return 0.0
    # Translate to a polygon vertex to avoid cancellation far from UV origin.
    return abs(sum(_cross2(polygon[0], polygon[i], polygon[i + 1])
                   for i in range(1, len(polygon) - 1))) * 0.5


def _bounds(points):
    return (min(p[0] for p in points), min(p[1] for p in points),
            max(p[0] for p in points), max(p[1] for p in points))


def _boxes_overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


class _UVTree:
    """2D bounding-volume tree: broad phase only; triangles are tested exactly."""
    def __init__(self, items, indices=None):
        if indices is None:
            indices = list(range(len(items)))
        self.indices = None
        self.left = self.right = None
        boxes = [items[i]['box'] for i in indices]
        self.box = (min(b[0] for b in boxes), min(b[1] for b in boxes),
                    max(b[2] for b in boxes), max(b[3] for b in boxes))
        if len(indices) <= 8:
            self.indices = indices
        else:
            axis = 0 if self.box[2] - self.box[0] >= self.box[3] - self.box[1] else 1
            indices.sort(key=lambda i: items[i]['box'][axis] + items[i]['box'][axis + 2])
            half = len(indices) // 2
            self.left = _UVTree(items, indices[:half])
            self.right = _UVTree(items, indices[half:])

    def query(self, box):
        stack = [self]
        while stack:
            node = stack.pop()
            if not _boxes_overlap(box, node.box):
                continue
            if node.indices is not None:
                yield from node.indices
            else:
                stack.extend((node.left, node.right))


def _overlapping_faces(triangles, progress=None):
    if not triangles:
        return set()
    tree = _UVTree(triangles)
    bad = set()
    for i, first in enumerate(triangles):
        if progress and i % 250 == 0:
            progress(i / len(triangles))
        # Query ALL triangles, including earlier/flagged faces. Once a face is
        # flagged it needs no more source queries, but remains a valid target.
        # This also avoids quadratic work on heavily stacked UVs.
        if first['face'] in bad:
            continue
        for j in tree.query(first['box']):
            if i == j:
                continue
            second = triangles[j]
            if not _boxes_overlap(first['box'], second['box']):
                continue
            threshold = max(UV_AREA_EPS, min(first['area'], second['area']) * OVERLAP_REL_EPS)
            if _intersection_area(first['uv'], second['uv']) > threshold:
                bad.update((first['face'], second['face']))
                break
    return bad


def _uv_islands(face_edges, face_count):
    """Join across mesh edges only when BOTH UV endpoints match."""
    parents = list(range(face_count))
    def root(i):
        while parents[i] != i:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i
    edges = defaultdict(list)
    def close(a, b):
        return abs(a[0] - b[0]) <= UV_EPS and abs(a[1] - b[1]) <= UV_EPS
    for face, edge, uv_start, uv_end in face_edges:
        for other, other_start, other_end in edges[edge]:
            if close(uv_start, other_start) and close(uv_end, other_end):
                parents[root(face)] = root(other)
        edges[edge].append((face, uv_start, uv_end))
    groups = defaultdict(set)
    for face in range(face_count):
        groups[root(face)].add(face)
    return sorted(groups.values(), key=min)


def _density_stats(samples, texture_size, tolerance):
    """samples = (face, UV area, world area in square meters)."""
    if not samples:
        return None, set()
    values = [(texture_size * math.sqrt(uv_area / area), area, face)
              for face, uv_area, area in samples]
    values.sort(key=lambda item: item[0])
    total_area = sum(v[1] for v in values)
    half = total_area * 0.5
    cumulative = 0.0
    median = values[-1][0]
    for density, area, _face in values:
        cumulative += area
        if cumulative >= half:
            median = density
            break
    mean = sum(d * a for d, a, _ in values) / total_area
    variance = sum(a * (d - mean) ** 2 for d, a, _ in values) / total_area
    lower, upper = median * (1 - tolerance / 100), median * (1 + tolerance / 100)
    bad = {face for d, _a, face in values if d < lower or d > upper}
    stats = dict(minimum=values[0][0], maximum=values[-1][0], median=median,
                 mean=mean, cv=math.sqrt(variance) / mean * 100,
                 ratio=values[-1][0] / values[0][0], triangles=len(values),
                 lower=lower, upper=upper)
    return stats, bad


# ------------------------------ UV audit ------------------------------

def _read_uv0(mesh):
    if not mesh.uv_layers:
        return None
    layer = mesh.uv_layers[0]
    # Modern attribute API; do not rely on the deprecated MeshUVLoop.data API.
    if hasattr(layer, 'uv'):
        return [tuple(item.vector) for item in layer.uv]
    return [tuple(item.uv) for item in layer.data]


def _audit_uv(src, scene, texture_size, tolerance, progress=None):
    mesh = src.data
    if not mesh.polygons:
        raise RuntimeError('The selected mesh has no faces to check.')
    mesh.calc_loop_triangles()
    count = len(mesh.polygons)
    uv = _read_uv0(mesh)
    mpu = _meters_per_unit(scene)
    basis = src.matrix_world.to_3x3()
    positions = [mpu * (basis @ v.co) for v in mesh.vertices]
    finite_points = [p for p in positions if all(math.isfinite(x) for x in p)]
    if finite_points:
        diagonal_sq = sum((max(p[i] for p in finite_points) - min(p[i] for p in finite_points)) ** 2
                          for i in range(3))
    else:
        diagonal_sq = 0.0
    world_area_eps = max(1.0e-24, diagonal_sq * 1.0e-14)
    invalid_uv, invalid_geometry = set(), set()
    outside_direct, zero_uv, zero_geometry = set(), set(), set()
    triangles, samples, face_edges = [], [], []
    triangle_counts = [0] * count
    for poly in mesh.polygons:
        face = poly.index
        if any(not all(math.isfinite(x) for x in positions[v]) for v in poly.vertices):
            invalid_geometry.add(face)
        if uv is None:
            continue
        indices = list(poly.loop_indices)
        if any(not all(math.isfinite(x) for x in uv[i]) for i in indices):
            invalid_uv.add(face)
        for i, li in enumerate(indices):
            p = uv[li]
            if all(math.isfinite(x) for x in p):
                if p[0] < -UV_EPS or p[0] > 1 + UV_EPS or p[1] < -UV_EPS or p[1] > 1 + UV_EPS:
                    outside_direct.add(face)
            lj = indices[(i + 1) % len(indices)]
            a, b = uv[li], uv[lj]
            if not all(math.isfinite(x) for x in a + b):
                continue
            if mesh.loops[li].vertex_index > mesh.loops[lj].vertex_index:
                a, b = b, a
            face_edges.append((face, mesh.loops[li].edge_index, a, b))
    for tri in mesh.loop_triangles:
        face = tri.polygon_index
        triangle_counts[face] += 1
        world_area = None
        if face not in invalid_geometry:
            a, b, c = (positions[i] for i in tri.vertices)
            world_area = (b - a).cross(c - a).length * 0.5
            if world_area <= world_area_eps:
                zero_geometry.add(face)
        if uv is None or face in invalid_uv:
            continue
        coords = tuple(uv[i] for i in tri.loops)
        uv_area = _triangle_area(coords)
        if uv_area <= UV_AREA_EPS:
            zero_uv.add(face)
        else:
            triangles.append(dict(face=face, uv=coords, area=uv_area, box=_bounds(coords)))
            if world_area is not None and world_area > world_area_eps:
                samples.append((face, uv_area, world_area))
    for face, num in enumerate(triangle_counts):
        if num == 0:
            zero_geometry.add(face)
            if uv is not None:
                zero_uv.add(face)
    islands = _uv_islands(face_edges, count) if uv is not None else []
    outside_islands = [island for island in islands if island & outside_direct]
    outside = set().union(*outside_islands) if outside_islands else set()
    overlap = _overlapping_faces(triangles, progress) if uv is not None else set()
    density, density_bad = _density_stats(samples, texture_size, tolerance)
    categories = {
        'Missing UV0': set(range(count)) if uv is None else set(),
        'Invalid UV coordinates': invalid_uv,
        'Overlapping UV faces': overlap,
        'Faces in islands outside 0-1': outside,
        'Collapsed UV faces / triangles': zero_uv,
        'Degenerate geometry faces / triangles': zero_geometry,
        'Invalid geometry coordinates': invalid_geometry,
        'Texel density outlier faces': density_bad,
    }
    bad = set().union(*categories.values())
    return dict(categories=categories, selected=bad, density=density,
                islands=islands, outside_islands=outside_islands,
                missing=uv is None, uv_name=mesh.uv_layers[0].name if uv is not None else '(missing)',
                face_count=count, world_area_eps=world_area_eps, meters_per_unit=mpu)


def _select_problem_faces(context, src, faces):
    if context.object and context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    for obj in list(context.selected_objects):
        obj.select_set(False)
    src.select_set(True)
    context.view_layer.objects.active = src
    if src.data.uv_layers:
        src.data.uv_layers.active_index = 0
    context.scene.tool_settings.mesh_select_mode = (False, False, True)
    context.scene.tool_settings.use_uv_select_sync = True
    bpy.ops.object.mode_set(mode='EDIT')
    bm = bmesh.from_edit_mesh(src.data)
    bm.faces.ensure_lookup_table()
    bm.faces.index_update()
    bm.select_mode = {'FACE'}
    # Reveal hidden problem faces too. Ctrl+Z restores selection/visibility.
    for sequence in (bm.faces, bm.edges, bm.verts):
        for element in sequence:
            element.hide_set(False)
            element.select_set(False)
    for face in bm.faces:
        if face.index in faces:
            face.select_set(True)
    bm.select_flush_mode()
    bmesh.update_edit_mesh(src.data, loop_triangles=False, destructive=False)


def _format_uv_report(src, result, size, tolerance):
    cats = result['categories']
    stats = result['density']
    missing = result['missing']
    summary = [f"Object: {src.name}",
               f"UV0: {'MISSING' if missing else result['uv_name']}",
               f"Overlapping faces: {'N/A' if missing else len(cats['Overlapping UV faces'])}",
               f"Outside 0-1 islands: {'N/A' if missing else len(result['outside_islands'])}",
               f"Collapsed UV faces: {'N/A' if missing else len(cats['Collapsed UV faces / triangles'])}",
               f"Degenerate 3D faces: {len(cats['Degenerate geometry faces / triangles'])}",
               f"Invalid UV/3D: {len(cats['Invalid UV coordinates'])}/{len(cats['Invalid geometry coordinates'])}"]
    if stats:
        summary += [f"Density min/median/max (px/m):",
                    f"{stats['minimum']:.1f} / {stats['median']:.1f} / {stats['maximum']:.1f}",
                    f"Spread: {stats['ratio']:.2f}x; outlier faces: {len(cats['Texel density outlier faces'])}"]
    else:
        summary.append("Texel density: N/A (no valid triangles)")
    summary.append(f"Selected faces: {len(result['selected'])} / {result['face_count']}")
    lines = ["PROP REVIEW -- UV CHANNEL 0", '=' * 60, *summary, '',
             f"Blender version: {bpy.app.version_string}",
             f"Texture assumption: {size} x {size} pixels, direct UV0 mapping.",
             f"Density tolerance: +/-{tolerance:g}% of surface-area-weighted median.",
             f"Meters per Blender unit: {result['meters_per_unit']:g}",
             f"UV islands: {len(result['islands']) if not missing else 'N/A'}", '',
             "FACE INDICES BELOW ARE ZERO-BASED BLENDER POLYGON INDICES."]
    for label, ids in cats.items():
        lines += [f"\n{label}: {len(ids)}", ', '.join(map(str, sorted(ids))) or '(none)']
    if stats:
        lines += ['', f"Surface-area-weighted mean: {stats['mean']:.3f} px/m",
                  f"Weighted coefficient of variation: {stats['cv']:.3f}%",
                  f"Accepted interval: {stats['lower']:.3f} to {stats['upper']:.3f} px/m",
                  f"Valid density samples (triangles): {stats['triangles']}"]
    lines += ['', 'INTERPRETATION',
              '- Checks original editable geometry, not modifier-generated faces.',
              '- Both faces of a UV overlap are selected, including intentional stacks.',
              '- Touching edges/vertices are not overlaps; overlap uses triangle clipping.',
              '- An outside island is selected in full, not only its outside faces.',
              '- Collapsed/degenerate includes a face containing ANY near-zero-area triangle.',
              '- Density outliers are diagnostic, not automatically artistic mistakes.',
              '- Density spread does not measure directional distortion or island padding.',
              '- Tile/UDIM/material mapping changes and texture size differences are not inferred.',
              '- Missing UV0 cannot be distinguished into per-face missing assignments:',
              '  a UV layer contains values for every corner; uninitialized UVs collapse.',
              '- Source modifiers can create extra UV issues: check an applied COPY if needed.',
              f'- UV weld/bounds tolerance: {UV_EPS:g}; UV area epsilon: {UV_AREA_EPS:g}.',
              f'- 3D area epsilon for this object: {result["world_area_eps"]:g} square meters.']
    return summary, '\n'.join(lines) + '\n'


# ------------------------- Non-destructive FBX export -------------------------

def _transform_mesh(mesh, matrix):
    """Bake the transform and preserve custom corner normals, including mirrors."""
    if abs(matrix.to_3x3().determinant()) < 1.0e-20:
        raise RuntimeError("The object has a zero/near-zero scale. Fix its scale before export.")
    custom = bool(mesh.has_custom_normals)
    saved = None
    if custom:
        normals = [n.vector.copy() for n in mesh.corner_normals]
        saved = [{mesh.loops[i].vertex_index: normals[i] for i in p.loop_indices}
                 for p in mesh.polygons]
    mesh.transform(matrix)
    if matrix.to_3x3().determinant() < 0.0:
        mesh.flip_normals()
    mesh.update()
    if saved is not None:
        normal_matrix = matrix.to_3x3().inverted().transposed()
        values = [(0.0, 0.0, 0.0)] * len(mesh.loops)
        for poly in mesh.polygons:
            for i in poly.loop_indices:
                old = saved[poly.index][mesh.loops[i].vertex_index]
                values[i] = tuple((normal_matrix @ old).normalized())
        mesh.normals_split_custom_set(values)
        mesh.update()


def _fbx_operator():
    try:
        bpy.ops.export_scene.fbx.get_rna_type()
    except Exception:
        # This is Blender's bundled FBX module, not a network install.
        try:
            import addon_utils
            addon_utils.enable('io_scene_fbx', default_set=False, persistent=False)
            bpy.ops.export_scene.fbx.get_rna_type()
        except Exception as exc:
            raise RuntimeError("Enable Blender's bundled FBX (Legacy) / FBX exporter in Preferences > Add-ons.") from exc
    return bpy.ops.export_scene.fbx


def _export_unreal(context, src):
    folder = _folder('export', src)
    output = folder / (_safe_name(src.name) + '.fbx')
    unit_scale = _meters_per_unit(context.scene)
    operator = _fbx_operator()
    with _object_mode(context), _temporary_stage(context) as stage:
        obj, world_matrix = _snapshot(context, src, stage)
        # Origin becomes (0,0,0), without translating the shape relative to its pivot.
        world_matrix.translation = Vector((0.0, 0.0, 0.0))
        _transform_mesh(obj.data, Matrix.Scale(unit_scale, 4) @ world_matrix)
        obj.matrix_world = Matrix.Identity(4)
        obj.name = _safe_name(src.name) + '_Export'
        stage.scene.unit_settings.system = 'METRIC'
        stage.scene.unit_settings.scale_length = 1.0
        # Preserve object material slot overrides in the temporary FBX object.
        stage.activate()
        stage.layer.objects.active = obj
        obj.select_set(True, view_layer=stage.layer)
        stage.layer.update()
        with tempfile.TemporaryDirectory(prefix='.fbx_', dir=str(folder)) as work:
            staged = Path(work) / output.name
            args = dict(filepath=str(staged), check_existing=False,
                        use_selection=True, object_types={'MESH'},
                        global_scale=1.0, apply_unit_scale=True,
                        apply_scale_options='FBX_SCALE_UNITS',
                        axis_forward='-Y', axis_up='Z',
                        use_space_transform=True, bake_space_transform=True,
                        use_mesh_modifiers=False, mesh_smooth_type='FACE',
                        use_triangles=True, use_tspace=False,
                        bake_anim=False, add_leaf_bones=False,
                        path_mode='STRIP', embed_textures=False,
                        use_custom_props=False)
            required = set(args)
            available = set(operator.get_rna_type().properties.keys())
            missing = required - available
            if missing:
                raise RuntimeError("This FBX exporter lacks required settings: " + ', '.join(sorted(missing)))
            with context.temp_override(scene=stage.scene, view_layer=stage.layer,
                                       active_object=obj, object=obj,
                                       selected_objects=[obj], selected_editable_objects=[obj]):
                result = operator(**args)
            if 'FINISHED' not in result or not staged.is_file() or staged.stat().st_size == 0:
                raise RuntimeError("FBX export did not finish. No existing FBX was replaced.")
            os.replace(staged, output)
    return output


# ---------------------------- Buttons and panel ----------------------------

class _MeshButton:
    @classmethod
    def poll(cls, context):
        obj = context.active_object
        return bool(obj and obj.type == 'MESH' and context.mode in {'OBJECT', 'EDIT_MESH'})


class PROP_REVIEW_OT_render(_MeshButton, bpy.types.Operator):
    bl_idname = 'prop_review.render'
    bl_label = 'Review Renders'
    bl_description = 'Render four views, silhouette and matte clay; save info.txt with asset stats and clipping checks'

    def execute(self, context):
        try:
            src = _active_mesh(context)
            original_scene = context.scene
            folder, clipping = _review_renders(context, src)
            summary = _clipping_summary(clipping)
            passed = all(result['passed'] for result in clipping)
            original_scene.prop_review_last_action = (
                'Saved 6 PNGs + info.txt in //review/' + _safe_name(src.name) + '. ' + summary)
            self.report({'INFO'} if passed else {'WARNING'}, summary + ' Saved: ' + str(folder))
            _message(context, 'Review renders saved',
                     ['6 PNGs, 1024 x 1024 + info.txt', summary] +
                     [_clipping_line(result) for result in clipping] + [str(folder)],
                     'INFO' if passed else 'ERROR')
            return {'FINISHED'}
        except Exception as exc:
            traceback.print_exc()
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


class PROP_REVIEW_OT_uv_check(_MeshButton, bpy.types.Operator):
    bl_idname = 'prop_review.uv_check'
    bl_label = 'UV Check'
    bl_description = 'Audit original mesh UV0, report issues and select their faces (Ctrl+Z to undo selection)'
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        wm = context.window_manager
        started = False
        try:
            src = _active_mesh(context)
            if src.library or src.data.library:
                raise RuntimeError('Make the linked mesh local before selecting its UV problem faces.')
            if context.object.mode == 'EDIT':
                bpy.ops.object.mode_set(mode='OBJECT')
            scene = context.scene
            size = scene.prop_review_texture_px
            tolerance = scene.prop_review_density_tolerance
            wm.progress_begin(0, 100)
            started = True
            result = _audit_uv(src, scene, size, tolerance,
                               progress=lambda fraction: wm.progress_update(fraction * 100))
            summary, report = _format_uv_report(src, result, size, tolerance)
            name = 'UV Review - ' + src.name
            text = bpy.data.texts.get(name) or bpy.data.texts.new(name)
            text.clear()
            text.write(report)
            scene.prop_review_last_uv = '\n'.join(summary[1:])
            scene.prop_review_last_uv_object = src.name
            path_line = 'Full report: Text Editor > ' + text.name
            try:
                folder = _folder('review', src, require_saved=False)
                if folder:
                    (folder / 'uv_report.txt').write_text(report, encoding='utf-8')
                    path_line = 'Full report: //review/' + _safe_name(src.name) + '/uv_report.txt'
            except OSError as exc:
                path_line = 'Disk write failed; full report is in Blender Text Editor.'
                self.report({'WARNING'}, str(exc))
            _select_problem_faces(context, src, result['selected'])
            scene.prop_review_last_action = path_line
            self.report({'INFO'}, f"UV Check: {len(result['selected'])} faces selected. " + path_line)
            _message(context, 'UV Check', summary + [path_line],
                     'ERROR' if result['selected'] else 'INFO')
            return {'FINISHED'}
        except Exception as exc:
            traceback.print_exc()
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        finally:
            if started:
                wm.progress_end()


class PROP_REVIEW_OT_export(_MeshButton, bpy.types.Operator):
    bl_idname = 'prop_review.export'
    bl_label = 'Export to Unreal'
    bl_description = 'Export active mesh as static FBX, preserving original mesh, modifiers and pivot'

    def execute(self, context):
        try:
            src = _active_mesh(context)
            original_scene = context.scene
            output = _export_unreal(context, src)
            original_scene.prop_review_last_action = 'Saved //export/' + output.name
            self.report({'INFO'}, 'FBX saved: ' + str(output))
            _message(context, 'FBX exported', [str(output),
                     'UE: Scale 1; Convert Scene and Scene Unit ON.',
                     'Force Front XAxis OFF; Import Normals.',
                     'Static mesh only. Original object unchanged.'])
            return {'FINISHED'}
        except Exception as exc:
            traceback.print_exc()
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


class PROP_REVIEW_PT_panel(bpy.types.Panel):
    bl_label = 'Review'
    bl_idname = 'PROP_REVIEW_PT_panel'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Review'

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        obj = context.active_object
        layout.label(text='Active: ' + (obj.name if obj and obj.type == 'MESH' else '(select a mesh)'))
        if not bpy.data.filepath:
            layout.label(text='Save .blend for renders/export.', icon='ERROR')
        layout.label(text='Front: -Y     Up: +Z')
        column = layout.column(align=True)
        column.scale_y = 1.4
        column.operator('prop_review.render', icon='RENDER_STILL')
        column.operator('prop_review.uv_check', icon='UV')
        column.operator('prop_review.export', icon='EXPORT')
        box = layout.box()
        box.label(text='UV density assumptions')
        box.prop(scene, 'prop_review_texture_px', text='Texture (px)')
        box.prop(scene, 'prop_review_density_tolerance', text='Tolerance (%)')
        if scene.prop_review_last_uv:
            box = layout.box()
            box.label(text='Last UV check: ' + scene.prop_review_last_uv_object)
            for line in scene.prop_review_last_uv.splitlines():
                box.label(text=line)
            box.label(text='Recheck after editing.', icon='INFO')
        if scene.prop_review_last_action:
            box = layout.box()
            # Wrap status to fit typical sidebar widths, without extra buttons.
            import textwrap
            width = max(20, int(context.region.width / 7))
            for line in textwrap.wrap(scene.prop_review_last_action, width=width):
                box.label(text=line)


_CLASSES = (PROP_REVIEW_OT_render, PROP_REVIEW_OT_uv_check,
            PROP_REVIEW_OT_export, PROP_REVIEW_PT_panel)
_PROPS = ('prop_review_texture_px', 'prop_review_density_tolerance',
          'prop_review_last_uv', 'prop_review_last_uv_object', 'prop_review_last_action')


def unregister():
    for cls in reversed(_CLASSES):
        old = getattr(bpy.types, cls.__name__, None)
        if old is not None:
            bpy.utils.unregister_class(old)
    for name in _PROPS:
        if hasattr(bpy.types.Scene, name):
            delattr(bpy.types.Scene, name)


def register():
    if bpy.app.version < (4, 2, 0):
        raise RuntimeError('Prop Review needs Blender 4.2 or newer.')
    unregister()  # Safe to press Run Script again: no duplicate panel/classes.
    bpy.types.Scene.prop_review_texture_px = IntProperty(
        name='Texture (px)', default=2048, min=16, max=32768,
        description='Assumed square UV0 texture size; changes px/m, not density ratios')
    bpy.types.Scene.prop_review_density_tolerance = FloatProperty(
        name='Tolerance (%)', default=25.0, min=0.1, max=99.0, precision=1,
        description='Flag triangle density outside this percentage of the area-weighted median')
    bpy.types.Scene.prop_review_last_uv = StringProperty(default='')
    bpy.types.Scene.prop_review_last_uv_object = StringProperty(default='')
    bpy.types.Scene.prop_review_last_action = StringProperty(default='')
    for cls in _CLASSES:
        bpy.utils.register_class(cls)
    print('[Prop Review] Ready: 3D Viewport > N > Review')


if __name__ == '__main__':
    register()
