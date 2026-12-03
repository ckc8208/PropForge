"""Capture the installed sidebar in a disposable 1280x1000 Blender session.

Pass --output <isolated release verification directory>. The launcher's Blender
profile must point at that directory, as in verify_release.py. Launch with
--window-geometry 50 50 1280 1000 --enable-event-simulate and --offline-mode.
This uses Blender's own testing events inside the disposable process.
"""
import argparse
from pathlib import Path
import sys
import traceback

import bpy

parser = argparse.ArgumentParser()
parser.add_argument('--output', required=True, type=Path)
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
assert 'bl_ext.rc_test.propforge' in bpy.context.preferences.addons
bpy.context.preferences.filepaths.temporary_directory = str(args.output / 'temp')
(args.output / 'temp').mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(args.output / 'release-smoke.blend'))
scene = bpy.context.scene
scene.propforge_render_device = 'GPU'
scene.propforge_resolution = 256
scene.propforge_samples = 16


def prepare():
    try:
        area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
        with bpy.context.temp_override(area=area):
            bpy.ops.screen.screen_full_area(use_hide_panels=False)
        area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
        area.spaces.active.show_region_ui = True
        region = next(r for r in area.regions if r.type == 'WINDOW')
        with bpy.context.temp_override(area=area, region=region):
            bpy.ops.view3d.view_selected(use_all_regions=False)
        area.tag_redraw()
        bpy.app.timers.register(open_sidebar, first_interval=1.0)
    except Exception:
        traceback.print_exc()
        (args.output / 'ui-error.txt').write_text(traceback.format_exc(), encoding='utf-8')
        bpy.ops.wm.quit_blender()
    return None


def open_sidebar():
    # Coordinates in the fixed test window, below Blender's other sidebar tabs.
    # Verify the category on the subsequent draw, before capturing the window.
    click_from_top_right(13, 327)
    bpy.app.timers.register(open_batch, first_interval=1.0)
    return None


def click_from_top_right(right, top):
    window = bpy.context.window
    point = dict(x=window.width - right, y=window.height - top)
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', **point)
    window.event_simulate(type='LEFTMOUSE', value='PRESS', **point)
    window.event_simulate(type='LEFTMOUSE', value='RELEASE', **point)


def open_batch():
    click_from_top_right(245, 674)
    bpy.app.timers.register(capture, first_interval=1.0)
    return None


def capture():
    try:
        area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
        ui = next(r for r in area.regions if r.type == 'UI')
        assert ui.active_panel_category == 'PropForge', f'Active category: {ui.active_panel_category!r}'
        bpy.ops.screen.screenshot(filepath=str(args.output / 'sidebar.png'))
        click_from_top_right(155, 430)
        bpy.app.timers.register(verify_action, first_interval=1.0)
        return None
    except Exception:
        traceback.print_exc()
        (args.output / 'ui-error.txt').write_text(traceback.format_exc(), encoding='utf-8')
    bpy.ops.wm.quit_blender()
    return None


def verify_action():
    try:
        assert 'Topology: PASS' in bpy.context.scene.propforge_last_topology
        bpy.ops.screen.screenshot(filepath=str(args.output / 'sidebar-topology.png'))
        (args.output / 'ui-capture.txt').write_text(
            'Installed PropForge sidebar drawn and Topology Check button passed.\n', encoding='utf-8')
    except Exception:
        traceback.print_exc()
        (args.output / 'ui-error.txt').write_text(traceback.format_exc(), encoding='utf-8')
    bpy.ops.wm.quit_blender()
    return None


bpy.app.timers.register(prepare, first_interval=2.0)
