# PropForge v0.2.0

Review, validate and export static game props without leaving Blender. This release adds configurable GPU renders, evaluated topology checks, batch processing and presets for Unreal Engine, Unity and Godot.

- **Review renders** support CPU or GPU, resolutions from 64 to 8192 px, and configurable sampling. The render report records the device actually used.
- **Topology Check** finds invalid edges and faces, inconsistent winding, and loose or nearby geometry. It includes modifiers in the check.
- **Batch** runs selected checks, renders and exports across selected meshes, records per-object results and restores your selection and mode.
- **Export presets** support Unreal FBX, Unity FBX and Godot GLB. The existing Unreal export operator and output path still work.
- **Sidebar** groups rendering, topology, UV, exports and batch into collapsible sections.

## Install

Download `propforge-0.2.0.zip`. In Blender 5.3 or later, open **Edit > Preferences > Get Extensions** and choose **Install from Disk…** from the top-right menu. Once enabled, open the **PropForge** tab in the 3D Viewport sidebar with `N`. Everything runs offline.

## Verification

178 product tests and 14 release-automation regressions passed on Windows with Blender 5.3.0 on December 6, 2026, with no skips. The installable ZIP was tested in a fresh offline Blender profile. Review renders ran on an RTX 4080 SUPER using OptiX, and all three export presets were verified through Blender re-imports. Native engine imports, other operating systems and later Blender versions remain unverified.

SHA-256 for `propforge-0.2.0.zip`

```text
a96527c935a74c6aa4a6ad001b10a2c14dab365b14ba358af1bc4437b81e6df3
```

Licensed under GPL-3.0-or-later.
