# PropForge 1.0.1

PropForge 1.0.1 fixes a Blender crash that could occur when exporting a static mesh to Godot with other objects in the scene. If you use GLB export, update before your next export.

## What changed

- The Godot exporter now reads only the temporary export scene. The selected mesh keeps its own pivot.
- Added regression tests for multi-object GLB export and mirrored UV triangles that share an edge. Thanks to AyushPaul26 for [#4](https://github.com/ckc8208/PropForge/pull/4).
- The Unreal and Unity FBX presets are unchanged.

## Install or update

Save your work. Download **propforge-1.0.1.zip** from the [release assets](https://github.com/ckc8208/PropForge/releases/tag/v1.0.1) and leave it zipped. In Blender 5.3 or newer, open **Edit → Preferences → Get Extensions**. Use the top-right menu to choose **Install from Disk…**, select the ZIP and enable PropForge.

## Verification

All 249 tests passed on Windows with Blender 5.3.1, with zero skips. Fresh installation, upgrades from v1.0.0 and v0.2.0, OptiX rendering and the field radio import in Godot 4.8 headless passed. Native Unity and Unreal imports remain unverified.

SHA-256 for `propforge-1.0.1.zip` is `97e86cc72a3078825b6e9a4424c98a978376ceb93e5c167c52300edc5fdda03b`.

[Try the field radio](https://github.com/ckc8208/PropForge/tree/v1.0.1/examples/field-radio) · [Report an issue](https://github.com/ckc8208/PropForge/issues/new/choose)
