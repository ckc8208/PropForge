# PropForge 1.0.0 — local candidate

This is a local release draft. It has not been published.

PropForge remains an offline Blender extension for static game props, with review renders, UV auditing, topology diagnostics, batch workflows and Unreal, Unity and Godot export presets. The legacy Unreal export operator and path are retained.

Since v0.2.0, the extension adds evaluated triangle budgets and transform diagnostics; UV tile coverage estimates and clearer reports; render frame metadata and recovery for ordinary publication failures; improved export preflight, batch collision checks and sidebar guidance; and UV performance and failure-recovery improvements.

Coverage is a 256 × 256 estimate for the 0–1 tile, not exact geometry or UDIM coverage. Batch collision checks cannot identify ownership of prior files from another scene or a deleted object. A canceled UV check can still update its text or disk report. Review-output backups may need manual recovery after a process or power failure. See the README for details.

The local GPU release gate passed on Windows with Blender 5.3.1: 32 baseline and 200 extension tests, no failures or skips, plus installed OptiX render and export smoke checks. The installed upgrade from the exact published v0.2.0 ZIP also passed. See DEVELOPMENT_REPORT.md for commands and evidence. Native engine imports and other platforms remain unverified.
