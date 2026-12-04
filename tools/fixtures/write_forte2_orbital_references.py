"""Evaluate the exact coefficients in the two committed Forte2 results fixtures."""

import argparse
from hashlib import sha256
from datetime import datetime, timezone
import json
from pathlib import Path

import numpy as np
from forte2 import System, __version__
from forte2.lib import ints


ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests" / "fixtures"
OUTPUT = FIXTURES / "results"


def _fixed_points():
    seed = 20261203
    points = []
    for _ in range(200):
        point = []
        for _ in range(3):
            seed = (1664525 * seed + 1013904223) % 2**32
            point.append(seed / 2**32 * 8 - 4)
        points.append(point)
    return points


def record(stem, basis_name, points, commit):
    path = OUTPUT / f"{stem}.vibemol.json"
    document = json.loads(path.read_bytes())
    structure = document["structure"]
    symbols = {1: "H", 6: "C", 10: "Ne"}
    xyz = "\n".join(
        f"{symbols[z]} {x:.17g} {y:.17g} {w:.17g}"
        for z, (x, y, w) in zip(structure["atomicNumbers"], structure["coordinates"], strict=True)
    )
    system = System(xyz=xyz, unit="bohr", basis_set=basis_name)
    coefficients = np.asarray(document["orbitals"]["sets"][0]["coefficients"]).T
    identity = np.eye(coefficients.shape[0])
    axes = np.eye(3).tolist()
    # An identity coefficient matrix makes the Forte2 evaluator return AO values.
    aos = np.concatenate([
        ints.orbitals_on_grid(system.basis, identity, point, [1, 1, 1], axes) for point in points
    ])
    reference = {
        "provenance": {
            "program": "Forte2", "programVersion": __version__, "commit": commit,
            "script": str(Path(__file__).resolve().relative_to(ROOT)),
            "created": datetime.now(timezone.utc).date().isoformat(),
        },
        "resultsSha256": sha256(path.read_bytes()).hexdigest(),
        "pointsBohr": points,
        "valuesByOrbital": (aos @ coefficients).T.tolist(),
        "absoluteTermsByOrbital": (np.abs(aos) @ np.abs(coefficients)).T.tolist(),
    }
    output = OUTPUT / f"{stem}.amplitudes.json"
    output.write_text(json.dumps(reference, separators=(",", ":"), allow_nan=False) + "\n")
    print(output, (aos.shape[0], coefficients.shape[1]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--forte2-commit", required=True, help="Commit used to build the installed Forte2 package.")
    args = parser.parse_args()
    points = json.loads((FIXTURES / "molden-g/molden_g_reference.json").read_text())["points_bohr"]
    record("ne_sph_qz_forte2", "cc-pvqz", points, args.forte2_commit)
    record("cyclopropene_sa2cas43", "cc-pvdz", _fixed_points(), args.forte2_commit)


if __name__ == "__main__":
    main()
