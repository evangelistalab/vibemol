#!/usr/bin/env python3
"""Record a Ne/cc-pVQZ RHF calculation with pure shells through g."""

from pathlib import Path

from forte2 import RHF, System

from vibemol.forte2 import results
from vibemol.results import save


OUTPUT = Path(__file__).resolve().parents[2] / "tests/fixtures/results"


def main():
    system = System(
        xyz="Ne 0 0 0", basis_set="cc-pvqz", auxiliary_basis_set="def2-universal-jkfit",
    )
    rhf = RHF(charge=0, e_tol=1e-10)(system).run()
    if not rhf.converged:
        raise RuntimeError("Neon RHF did not converge.")
    doc = results(rhf, gradients=False, dipoles=False, title="Ne RHF/cc-pVQZ (spherical)")
    print(save(doc, OUTPUT / "ne_sph_qz_forte2.vibemol.json"))


if __name__ == "__main__":
    main()
