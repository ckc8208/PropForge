"""Entry point executed INSIDE Blender:

    blender --background --factory-startup --python tests/blender_baseline/run_baseline.py -- [options]

Options after "--":
    --pattern GLOB   test file glob (default: test_*.py)
    --fast           skip the slow render/export integration tests
    -v               verbose unittest output

Exit code is 0 only if every executed test passed (and at least one ran).
"""
import argparse
import os
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--pattern", default="test_*.py")
    parser.add_argument("--fast", action="store_true")
    parser.add_argument("-v", action="store_true")
    args = parser.parse_args(argv)

    if args.fast:
        os.environ["PROPFORGE_SKIP_RENDER"] = "1"
        args.pattern = "test_0[1-4]_*.py"

    import bpy
    print(f"[PropForge tests] Blender {bpy.app.version_string}  pattern={args.pattern}")
    suite = unittest.defaultTestLoader.discover(str(HERE), pattern=args.pattern,
                                                top_level_dir=str(HERE))
    result = unittest.TextTestRunner(verbosity=2 if args.v else 1).run(suite)
    ok = result.wasSuccessful() and result.testsRun > 0
    print(f"[PropForge tests] ran={result.testsRun} failures={len(result.failures)} "
          f"errors={len(result.errors)} skipped={len(result.skipped)} -> {'OK' if ok else 'FAILED'}")
    sys.stdout.flush()
    sys.exit(0 if ok else 1)


main()
