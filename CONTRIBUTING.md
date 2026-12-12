# Contributing to PropForge

Bug reports, documentation improvements, testing feedback and focused code changes are welcome. PropForge is a free, offline Blender extension for static game props, licensed under GPL-3.0-or-later.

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
