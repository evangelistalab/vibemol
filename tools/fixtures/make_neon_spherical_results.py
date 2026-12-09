#!/usr/bin/env python3
"""Record a Ne/cc-pVQZ RHF calculation with pure shells through g."""

import argparse
import json
from pathlib import Path

from forte2 import RHF, System

from vibemol.forte2 import results
from vibemol.results import save
from write_forte2_orbital_references import record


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
    doc = results(rhf, version=1, gradients=False, dipoles=False, title="Ne RHF/cc-pVQZ (spherical)")
    save(doc, OUTPUT / "ne_sph_qz_forte2.vibemol.json")
    points = json.loads((FIXTURES / "molden-g/molden_g_reference.json").read_text())["points_bohr"]
    record("ne_sph_qz_forte2", "cc-pvqz", points, args.forte2_commit)


if __name__ == "__main__":
    main()
