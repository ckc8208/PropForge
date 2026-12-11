# SPDX-License-Identifier: GPL-3.0-or-later
"""Review renders: four shaded views, binary silhouette, clay, info.txt."""

import math
import os
import shutil
import struct
import tempfile
import zlib
from array import array
from pathlib import Path

import bpy
from mathutils import Vector

from contextlib import contextmanager

from .constants import (LOG_PREFIX, REVIEW_LIGHT_POWER_SCALE,
                        VIEW_DIRECTIONS, WHITE_CLIP_LIMIT_PERCENT)
from .settings import GPU_BACKENDS, RenderSettings, resolve_device
from .stage import _snapshot, _temporary_stage
from .utils import _folder, _meters_per_unit, _object_mode

# ---------------------------- Render device ----------------------------

def _gpu_backends(prefs):
    """{backend: [non-CPU devices]} for back-ends this Blender/hardware offers."""
    found = {}
    for backend in GPU_BACKENDS:
        try:
            prefs.compute_device_type = backend  # TypeError when unsupported here
            devices = [d for d in prefs.get_devices_for_type(backend) if d.type != 'CPU']
        except Exception:
            continue
        if devices:
            found[backend] = devices
    return found


@contextmanager
def _render_device(settings):
    """Yield {'device', 'backend', 'note'}; GPU preferences are restored on exit.

    CPU requests never touch the user's preferences. A GPU request temporarily
    selects the best back-end and enables its devices, then puts every
    preference back exactly as it was (also on errors/cancel).
    """
    info = {'device': 'CPU', 'backend': None, 'note': ''}
    if settings.device != 'GPU':
        yield info
        return
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
    except Exception:
        info['note'] = 'Cycles preferences are unavailable; rendered on CPU instead.'
        yield info
        return
    old_type = prefs.compute_device_type
    old_use = []
    try:
        # Probing populates prefs.devices (lazily filled), so snapshot flags afterwards.
        available = _gpu_backends(prefs)
        old_use = [(device, device.use) for device in prefs.devices]
        device, backend, note = resolve_device('GPU', available, old_type)
        if backend is not None:
            prefs.compute_device_type = backend
            for dev in prefs.get_devices_for_type(backend):
                dev.use = dev.type != 'CPU'
        info.update(device=device, backend=backend, note=note)
        yield info
    finally:
        try:
            prefs.compute_device_type = old_type
            for device, use in old_use:
                device.use = use
        except Exception:
            pass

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


def _setup_render_scene(stage, settings=None, device='CPU'):
    settings = settings or RenderSettings()
    scene = stage.scene
    try:
        scene.render.engine = 'CYCLES'
    except Exception as exc:
        raise RuntimeError("Cycles is unavailable in this Blender build.") from exc
    scene.cycles.device = device  # 'GPU' only after _render_device found one.
    scene.cycles.samples = settings.samples
    scene.cycles.seed = 0
    scene.cycles.use_animated_seed = False
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.max_bounces = 8
    render = scene.render
    render.resolution_x = render.resolution_y = settings.resolution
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
    print(LOG_PREFIX, _clipping_line(result))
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


def _format_render_settings(settings, device_info):
    lines = ['', 'RENDER SETTINGS',
             f'Requested device: {settings.device} | Used: {device_info["device"]}' +
             (f' ({device_info["backend"]})' if device_info.get('backend') else ''),
             f'Resolution: {settings.resolution} x {settings.resolution} px | '
             f'Samples: {settings.samples} (silhouette mask: 16)']
    if device_info.get('note'):
        lines.append('NOTE: ' + device_info['note'])
    return lines


def _format_review_info(object_name, asset_info, clipping, render_info=None, source_frame=None):
    width, depth, height = asset_info['dimensions_cm']
    lines = [
        'PROPFORGE REVIEW',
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
    if render_info is not None:
        lines.extend(_format_render_settings(*render_info))
    if source_frame is not None:
        frame, subframe = source_frame
        lines.extend(['', 'SOURCE SNAPSHOT',
                      f'Source frame: {frame} | Subframe: {float(subframe)!r}'])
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


def _publish_review(work, folder, filenames):
    """Publish a review set, restoring previous files if a replacement fails.

    If restoration itself fails, retain the recovery directory and report its
    path. A process crash or power loss can still interrupt the transaction.
    """
    recovery = Path(tempfile.mkdtemp(prefix='.review-recovery_', dir=str(folder)))
    backed_up = []
    published = []
    try:
        for filename in filenames:
            destination = folder / filename
            if os.path.lexists(destination):
                if destination.is_dir() and not destination.is_symlink():
                    raise IsADirectoryError(str(destination))
                os.replace(destination, recovery / filename)
                backed_up.append(filename)
            os.replace(work / filename, destination)
            published.append(filename)
    except Exception as exc:
        errors = []
        for filename in reversed(published):
            if filename not in backed_up:
                try:
                    (folder / filename).unlink()
                except OSError as restore_error:
                    errors.append(f'{filename}: {restore_error}')
        for filename in reversed(backed_up):
            try:
                os.replace(recovery / filename, folder / filename)
            except OSError as restore_error:
                errors.append(f'{filename}: {restore_error}')
        if errors:
            raise RuntimeError(
                f'Review publication failed ({exc}); restoration was incomplete. '
                f'Previous files are retained where possible in {recovery}. '
                + '; '.join(errors)) from exc
        shutil.rmtree(recovery)
        raise
    shutil.rmtree(recovery)


def _review_renders(context, src, settings=None, device_report=None):
    """Render the review set. `device_report`, if given, receives the device info dict."""
    settings = settings or RenderSettings()
    folder = _folder('review', src)
    wm = context.window_manager
    wm.progress_begin(0, 6)
    clipping = []
    try:
        with _object_mode(context), _temporary_stage(context) as stage, \
                _render_device(settings) as device_info:
            if device_report is not None:
                device_report.update(device_info)
            source_frame = (stage.original_scene.frame_current, stage.original_scene.frame_subframe)
            model, matrix = _snapshot(context, src, stage)
            # Translation is irrelevant to a centered review. Remove it before
            # multiplying float32 coordinates: distant props would otherwise
            # lose their local detail (or appear to have zero size).
            matrix.translation = Vector((0.0, 0.0, 0.0))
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
            _setup_render_scene(stage, settings, device_info['device'])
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
                    _format_review_info(src.name, asset_info, clipping,
                                        (settings, device_info), source_frame), encoding='utf-8')
                filenames = [v[0] for v in VIEW_DIRECTIONS] + [
                    '05_silhouette.png', '06_clay_three_quarter.png', 'info.txt']
                _publish_review(work, folder, filenames)
                wm.progress_update(6)
    finally:
        wm.progress_end()
    return folder, clipping
