"""Exercise the sample checker with a real FieldRadio export and altered copies."""

import argparse
import json
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
CHECKER = HERE.parent / "examples" / "field-radio" / "check_field_radio.gd"


def variants(doc):
    """Yield one change at a time, with the check that must catch it."""
    nodes = doc["nodes"]
    root = doc["scenes"][doc.get("scene", 0)]
    if len(nodes) != 1 or root["nodes"] != [0] or nodes[0].get("mesh") != 0:
        raise ValueError("Expected the original single-node FieldRadio export")
    node = nodes[0]
    yield "NoMesh", "exactly_one_mesh", dict(doc, nodes=[{"name": "Empty"}])
    renamed = [
        dict(m, name="Other" + m["name"]) if m["name"] in ("Display", "Tangerine") else m
        for m in doc["materials"]
    ]
    yield "Renamed", "material_Display_present", dict(doc, materials=renamed)
    yield "Translated", "mesh_position_at_origin", dict(
        doc, nodes=[dict(node, translation=[0.1, 0, 0])]
    )
    yield "Turned", "display_on_front_positive_z", dict(
        doc, nodes=[dict(node, rotation=[0, 1, 0, 0])]
    )
    yield "Duplicate", "exactly_one_mesh", dict(
        doc, nodes=[node, dict(node, name="Duplicate")],
        scenes=[dict(root, nodes=[0, 1])], scene=0,
    )
    indices = doc["meshes"][0]["primitives"][0]["indices"]
    accessors = list(doc["accessors"])
    accessors[indices] = dict(accessors[indices], count=accessors[indices]["count"] - 3)
    yield "Short", "total_triangles", dict(doc, accessors=accessors)
    parent = dict(name="Carrier", children=[0], translation=[0.1, 0, 0])
    yield "Intermediate", "global_min_matches_reference", dict(
        doc, nodes=[node, parent], scenes=[dict(root, nodes=[1])], scene=0,
    )


def prepare(project, data):
    magic, version, size, length, chunk = struct.unpack_from("<4sIII4s", data)
    if (magic, version, size, chunk) != (b"glTF", 2, len(data), b"JSON"):
        raise ValueError("Expected a binary glTF 2.0 export")
    doc = json.loads(data[20:20 + length])
    tail = data[20 + length:]
    (project / "project.godot").write_text(
        'config_version=5\n[application]\nconfig/name="RadioCheck"\n', encoding="utf-8"
    )
    shutil.copyfile(CHECKER, project / CHECKER.name)
    (project / "FieldRadio.glb").write_bytes(data)
    cases = {"FieldRadio": None}
    for name, label, changed in variants(doc):
        raw = json.dumps(changed, separators=(",", ":")).encode()
        raw += b" " * (-len(raw) % 4)
        header = struct.pack("<4sIII4s", magic, version, 20 + len(raw) + len(tail), len(raw), chunk)
        (project / f"{name}.glb").write_bytes(header + raw + tail)
        cases[name] = label
    return cases


def run(godot, project, *args):
    result = subprocess.run(
        [godot, "--headless", "--path", str(project), *args],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        encoding="utf-8", errors="replace", timeout=120,
    )
    if "ERROR:" in result.stdout:
        raise RuntimeError(result.stdout)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("glb", type=Path)
    parser.add_argument("--godot", default="godot", help="Godot executable (console build on Windows)")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="radio-") as folder:
        project = Path(folder)
        cases = prepare(project, args.glb.read_bytes())
        imported = run(args.godot, project, "--import")
        if imported.returncode:
            raise RuntimeError(imported.stdout)
        for name, label in cases.items():
            extra = ["--", f"res://{name}.glb"] if label else []
            result = run(args.godot, project, "--script", "res://" + CHECKER.name, *extra)
            code, marker = (2, "RESULT:FAIL") if label else (0, "RESULT:PASS")
            if (result.returncode != code or marker not in result.stdout
                    or (label and f"CHECK {label}: FAIL" not in result.stdout)):
                raise RuntimeError(f"{name} returned {result.returncode}\n{result.stdout}")
            print(f"PASS {name} (exit {code}, {label or 'reference'})")


if __name__ == "__main__":
    main()
