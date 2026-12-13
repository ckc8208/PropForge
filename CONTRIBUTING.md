# Contributing to PropForge

Bug reports, documentation improvements, testing feedback and focused code changes are welcome. PropForge is a free, offline Blender extension for static game props, licensed under GPL-3.0-or-later.

## Try one check and share the result

You can help without writing code or sharing an asset. [Install PropForge](README.md#install), save your work, and open a writable copy of the [field radio](examples/field-radio/). Use **v1.0.1 or newer** for GLB export. Pick one row and follow the issue link to see what others have already tried.

| If you have | Try this with FieldRadio selected | Where to share |
| --- | --- | --- |
| Linux or macOS | Set **Triangle budget** to **10000**, run **Topology Check**, then repeat at **0**. The count should stay at 21,280 and the warning should clear. | [Platform checks #2](https://github.com/ckc8208/PropForge/issues/2) |
| Godot | Export with **Godot** and import `export/Godot/FieldRadio.glb` with defaults. Compare the display and handle with the [reference views](examples/field-radio/). | [Godot #1](https://github.com/ckc8208/PropForge/issues/1) |
| Unity | Export with **Unity** and import `export/Unity/FieldRadio.fbx`. Record the scale factor, unit conversion and axis settings. | [Unity #8](https://github.com/ckc8208/PropForge/issues/8) |
| Unreal Engine | Export with **Unreal Engine** and import `export/FieldRadio.fbx` as a static mesh. Record the importer, scale, units and front axis. | [Unreal #9](https://github.com/ckc8208/PropForge/issues/9) |

For engine checks, measure before changing settings. The radio is **36.25 cm wide, 29.915 cm tall and 16.145 cm deep**, with a base pivot and nine materials. The orange grip is on top. Record the direction the dial faces in your engine. The [Godot measurements](examples/field-radio/GODOT.md) apply to this sample.

Copy the lines you need into a public issue comment. A single unexpected result with steps to reproduce it helps. Remove private paths, account names and client assets.

```text
OS and CPU architecture:
Blender build and PropForge version (ZIP or source):
Check, steps and settings:
Expected and observed result:
Engine version, importer and units, if used:
Size, pivot, facing and materials before edits:
Any adjustments and their effect:
What I could not check:
```

If you use PropForge on your own project, [describe the workflow](https://github.com/ckc8208/PropForge/issues/new?template=workflow.md). What did you check or export, how often, and which step saved time or needed a workaround? A link to a public example is optional.

## Other ways to help

- **Artists** can run the [field radio walkthrough](examples/field-radio/) and describe any step that was unclear. A screenshot or a small documentation fix helps.
- **Game developers** can import an export into a native engine. Check the dimensions, facing direction, pivot and materials. Include the importer settings and version. A successful Blender re-import alone cannot verify these.
- **Python contributors** can start with a small regression in `tests/extension/`. Include a failing example when reporting a bug and check the fix on the same input.

Browse [help wanted](https://github.com/ckc8208/PropForge/labels/help%20wanted) or [good first issues](https://github.com/ckc8208/PropForge/labels/good%20first%20issue). If a task is already open, add your findings there. Use the [issue templates](https://github.com/ckc8208/PropForge/issues/new/choose) for new reports. Issues and pull requests are public.

## Report a problem

Open a [GitHub issue](https://github.com/ckc8208/PropForge/issues) and include your operating system, Blender and PropForge versions, what you expected, what happened, and steps to reproduce it. Include the relevant error text and, if possible, a minimal example file that you are allowed to share. Remove private or proprietary content first. For export problems, include the chosen preset and whether the result was checked in Blender or in a game engine.

Feature requests are welcome too: describe the workflow, the difficulty you encounter, and a concrete example. Please check existing issues before opening a new one.

## Make a change

1. For larger changes, open an issue to discuss the approach before investing substantial time.
2. Fork the repository and create a branch for your change. Keep changes focused and explain the problem and solution in your pull request.
3. Review [the README](README.md), [project roadmap](ROADMAP.md), and [engineering instructions](AGENTS.md). Do not modify the preserved prototype `blender_prop_review_updated.py` or its baseline hash.
4. Add or update regression coverage when behavior changes. State exactly which tests you ran, including any skips, and identify platforms or workflows you could not verify. Documentation, reproducible reports and testing feedback are valuable contributions too.

The extension lives in `propforge/`; Blender-facing behavior must protect source objects and restore user state. Keep the extension offline and dependency-free, and preserve the existing operator identifiers and legacy Unreal export behavior. Do not include proprietary assets, credentials or generated test output in a pull request.

## Run tests

On a Windows workstation with Blender 5.3 installed, run the baseline and extension suites from PowerShell:

```powershell
.\tests\run_tests.ps1 -Blender 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -Suite all -VerboseTests
```

Replace the executable path with your Blender installation. The runner uses background, factory-startup and offline modes. The full suite includes render and export tests and can take time. The repository's complete release gate and installed-package checks are described in [AUTOMATION.md](AUTOMATION.md). Testing on other systems or Blender versions is useful, but report the exact version and any unsupported or skipped checks; no one needs to claim checks they did not run.
