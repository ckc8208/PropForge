# Changelog

## Unreleased

- Add a [Godot sample checker and measurements](examples/field-radio/GODOT.md) from [flaviomartil’s #6](https://github.com/ckc8208/PropForge/pull/6) with regression checks for missing meshes, changed materials, triangle counts and transforms.
- Link platform and engine checks to the relevant issues with a [short report template](CONTRIBUTING.md#try-one-check-and-share-the-result).

## 1.0.1 — 2026-12-13

- Limit Godot GLB exports to the temporary scene to prevent a Blender crash when the source scene contains other objects.
- Test mirrored UV winding with a shared diagonal on complete and clipped tiles ([#4](https://github.com/ckc8208/PropForge/pull/4)).
- Verify upgrade from v1.0.0 and v0.2.0 with saved settings, legacy FBX export and Godot GLB export.
- Add an original field radio sample, six reference renders, reports and a walkthrough for topology, UV checks and GLB export.
- Add issue and pull request templates for reproducible feedback.
- Add reporting, contribution and test guidance, and link it from the README.
- Record the observed public v1.0.0 release in project status and roadmap.

## 1.0.0 — 2026-12-11

- Extend saved-batch collision preflight to meshes elsewhere in the current scene.
- Add regressions for shared-mesh edit recovery and invalid UVs alongside valid geometry.
- Include the accumulated local development changes described below. The local GPU release gate and installed upgrade check passed. See the [public release](https://github.com/ckc8208/PropForge/releases/tag/v1.0.0).

## 0.7.0 — local development

- Explain unsupported Batch modes before processing.
- Restore UV-selection state if a UV check fails after changing selection.

## 0.6.0 — local development

- Record the source scene frame and subframe in review render metadata.
- Explain that Batch treats UV advisories as findings requiring review, preserving its existing strict result policy.

## 0.5.0 — local development

- Preflight exporter settings and evaluated transforms before creating output directories.
- Explain unavailable single-object actions and identify cached results for a different active object.
- Skip repeated and out-of-tile triangles in the UV coverage estimator.

## 0.4.0 — local development

- Estimate 0–1 UV tile coverage using center samples, counting overlap once and explaining sampling limits.
- Explain missing Batch prerequisites in the sidebar, and restore a temporarily enabled exporter after export.

## 0.3.0 — local development

- Report evaluated triangle counts, an optional triangle budget, bounds and transform advisories.
- Explain UV findings and report summed UV triangle area and valid density sample areas; summed area is not unique coverage.
- Restore previous review outputs after a publication error when possible, retaining backups if restoration fails.
- Reject batches whose review output would collide with the batch summary, and avoid quadratic work on identical UV edge stacks.

## 0.2.0

### Added

- Choose CPU or GPU, resolution (64–8192 px) and samples (1–4096) for review renders. Defaults are CPU, 1024 px and 64 samples. `info.txt` records the requested and actual device, including CPU fallback when Blender finds no usable GPU.
- Check evaluated topology for non-manifold edges, degenerate and duplicate faces, winding, zero-length edges, loose geometry and nearby vertices. Open boundaries and n-gons can be reported as warnings.
- Export static meshes using Unreal FBX, Unity FBX or Godot GLB presets. The legacy `propforge.export` operator still uses Unreal FBX and its established output path.
- Run selected checks, renders and exports for multiple objects. The batch summary records failures and the operator restores selection and mode when it finishes.
- Find all tools in collapsible sections of the PropForge sidebar. The release build script validates the installable ZIP and writes a SHA-256 checksum.
- Run the entire local release gate with one launcher, with isolated profiles, no skipped tests, fresh per-run evidence, source-change detection and preservation of prior release artifacts.

### Fixed during release verification

- Preserve geometry detail in review renders and topology checks for objects far from the world origin.
- Reject invalid or overflowing export transforms and handle more Windows reserved names. Stop saved batches with colliding output names before writing files.
- Flag zero-length loose edges without counting their endpoints as isolated vertices. Speed up duplicate detection for stacked vertices while retaining distance checks between distinct points.
- Restore Edit Mode after a failed UV audit and safely handle operator polls outside view-layer contexts.

## 0.1.0

Initial public release with review renders, UV0 audit and Unreal FBX export.
