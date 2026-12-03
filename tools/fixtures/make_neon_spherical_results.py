#!/usr/bin/env python3
"""Record a Ne/cc-pVQZ RHF calculation with pure shells through g."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from forte2 import RHF, System, __version__
from forte2.lib import ints

from vibemol.forte2 import results
from vibemol.results import save


ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests/fixtures"
OUTPUT = FIXTURES / "results"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--forte2-commit", required=True, help="Commit used to build the installed Forte2 package.")
    args = parser.parse_args()

    system = System(
        xyz="Ne 0 0 0", basis_set="cc-pvqz", auxiliary_basis_set="def2-universal-jkfit",
    )
    rhf = RHF(charge=0, e_tol=1e-10)(system).run()
    if not rhf.converged:
        raise RuntimeError("Neon RHF did not converge.")
    doc = results(rhf, gradients=False, dipoles=False, title="Ne RHF/cc-pVQZ (spherical)")
    path = save(doc, OUTPUT / "ne_sph_qz_forte2.vibemol.json")
    points = json.loads((FIXTURES / "molden-g/molden_g_reference.json").read_text())["points_bohr"]
    coefficients = np.ascontiguousarray(rhf.mos.C[0])
    axes = np.eye(3).tolist()
    # A one-point grid per sample invokes the same Forte2 evaluator as the
    # independent check in make_molden_g_reference.py.
    samples = np.concatenate([
        ints.orbitals_on_grid(system.basis, coefficients, point, [1, 1, 1], axes)
        for point in points
    ])
    assert samples.shape == (64, coefficients.shape[1])
    reference = {
        "provenance": {
            "program": "Forte2", "programVersion": __version__, "commit": args.forte2_commit,
            "script": str(Path(__file__).resolve().relative_to(ROOT)),
            "created": doc["source"]["created"][:10],
        },
        "resultsSha256": sha256(path.read_bytes()).hexdigest(),
        "pointsBohr": points,
        "valuesByOrbital": samples.T.tolist(),
    }
    output = OUTPUT / "ne_sph_qz_forte2.amplitudes.json"
    output.write_text(json.dumps(reference, separators=(",", ":"), allow_nan=False) + "\n")
    print(path, output, samples.shape)


if __name__ == "__main__":
    main()
