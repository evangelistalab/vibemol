#!/usr/bin/env python3
"""Record density-fitted RHF water with its finite-difference normal modes."""

import json
from pathlib import Path

from forte2 import RHF, System

from vibemol.forte2 import hessian, results, vibrations
from vibemol.results import save


GEOMETRY = "O 0 0 0.1173\nH 0 0.7572 -0.4692\nH 0 -0.7572 -0.4692"
OUTPUT = Path(__file__).resolve().parents[2] / "tests/fixtures/results"


def build(system):
    return RHF(charge=0, e_tol=1e-12, d_tol=1e-10)(system).run()


def main():
    system = System(xyz=GEOMETRY, basis_set="cc-pvdz", auxiliary_basis_set="def2-universal-jkfit")
    rhf = build(system)
    if not rhf.converged:
        raise RuntimeError("Water RHF did not converge.")
    matrix, asymmetry = hessian(build, system)
    normal_modes = vibrations(system, matrix, state=0)
    doc = results(rhf, version=1, dipoles=False, vibrations=normal_modes, title="Water RHF/cc-pVDZ")
    path = save(doc, OUTPUT / "water_rhf_ccpvdz.vibemol.json")
    print(json.dumps({
        "path": str(path), "energyHartree": float(rhf.E), "frequenciesCm1": normal_modes["frequencies"],
        "rawHessianAsymmetryFrobenius": asymmetry,
    }))


if __name__ == "__main__":
    main()
