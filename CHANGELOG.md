# Changelog

## 0.2.0
Added
- **Render settings:** device (CPU / GPU), square resolution (64-8192 px) and samples (1-4096). Defaults stay CPU / 1024 / 64. A GPU request uses the best available Cycles back-end (OptiX, CUDA, HIP, Metal, oneAPI), falls back to CPU with a note when none is found, and restores the user's compute-device preferences afterwards. The settings used are appended to `info.txt`.
- **Topology check** (`propforge.topology_check`): non-manifold edges, degenerate faces, repeated-vertex faces, inconsistent winding, zero-length edges (errors); loose vertices/edges, duplicate vertices, open boundaries and n-gons (warnings; the last two are optional). Report in `//review/<object>/topology_report.txt`.
- **Export presets** (`propforge.export_preset`): Unreal Engine (identical to 0.1.0), Unity (FBX, -Z forward / Y up, `FBX_SCALE_ALL`, `//export/Unity/`) and Godot (GLB, `//export/Godot/`).
- **Batch processing** (`propforge.batch`): runs the ticked steps on every selected mesh; a failing object or step is recorded and does not stop the rest. Summary in `//review/batch_summary.txt`.
- **Sidebar:** header panel with collapsible sections (Review Render, Topology, UV Check, Export, Batch).
- `tools/build_extension.ps1` builds the installable ZIP into `dist/`.

Unchanged: `propforge.render`, `propforge.uv_check`, `propforge.export` (ids, labels and behaviour), the original prototype, and the 0.1.0 output layout.

## 0.1.0
Initial public release: review renders, UV0 audit, Unreal FBX export.
