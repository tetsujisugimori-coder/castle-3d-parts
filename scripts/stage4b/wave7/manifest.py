"""Make or verify manifests for Wave 7 only. Never replace committed files."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CAD = ROOT / "cad/stage4b/west-gate-wave7"
SPEC = json.loads((CAD / "spec.json").read_text())
BLENDER = ROOT / "blender/stage4b/wave7"


def desired(ident, spec):
    stem = spec["stem"]
    assets = dict(glb=CAD / f"{stem}.glb", cad=CAD / f"{stem}.FCStd",
                  step=CAD / f"{stem}.step", blender=BLENDER / f"{stem}.blend")
    return {
        "schema_version": 1, "assembly_id": ident, "revision": SPEC["revision"],
        "basis": SPEC["basis"], "cad_eligibility": "reference_only",
        "unit": "m", "frame": SPEC["frame"], "material": spec["material"],
        "ports": spec["ports"],
        "files": {k: {"path": p.name, "repository_path": p.relative_to(ROOT).as_posix(),
                      "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
                  for k, p in assets.items()},
        "parts": [{"glb_node": spec["node"], "bounds_m": [x / 1000 for x in spec["bounds_mm"]]}],
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--generate", action="store_true")
    args = p.parse_args()
    for ident, spec in SPEC["parts"].items():
        path = CAD / (spec["stem"] + ".manifest.json")
        expected = desired(ident, spec)
        if args.generate:
            with path.open("x") as out:
                json.dump(expected, out, ensure_ascii=False, indent=2)
                out.write("\n")
        if json.loads(path.read_text()) != expected:
            raise SystemExit(f"FAIL {ident}: manifest dimensions/ports/hash differ")
        print(f"PASS {ident}: manifest dimensions, ports and four SHA-256 digests")
