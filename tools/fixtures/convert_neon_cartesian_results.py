#!/usr/bin/env python3
"""Use PySCF to convert the Cartesian Ne Molden fixture to normalized CCA AOs."""

from datetime import datetime, timezone
import json
from pathlib import Path

import numpy as np
import pyscf
from pyscf.tools import molden


FIXTURES = Path(__file__).resolve().parents[2] / "tests" / "fixtures"


def main():
    molecule, energies, coefficients, occupations, symmetries, _ = molden.load(
        str(FIXTURES / "molden-g/ne_cart_qz.molden")
    )
    if not molecule.cart:
        raise ValueError("Expected the Cartesian Molden fixture.")
    # PySCF reads the coefficient matrix in Cartesian CCA order. Its
    # Cartesian AOs have component-dependent norms, so recover coefficients
    # for individually normalized components using the analytic AO metric.
    norm = np.sqrt(molecule.intor("int1e_ovlp").diagonal())
    mo_coefficients = (coefficients * norm[:, None]).T
    shells = [
        {
            "atom": molecule.bas_atom(shell), "l": molecule.bas_angular(shell), "pure": False,
            "exponents": molecule.bas_exp(shell).tolist(), "coefficients": contraction.tolist(),
        }
        for shell in range(molecule.nbas)
        for contraction in molecule.bas_ctr_coeff(shell).T
    ]
    doc = {
        "schema": "vibemol.results", "version": 1, "title": "Ne RHF/cc-pVQZ (Cartesian)",
        "source": {
            "program": "PySCF", "programVersion": pyscf.__version__, "method": "RHF",
            "producer": Path(__file__).name, "created": datetime.now(timezone.utc).isoformat(),
        },
        "units": {
            "length": "bohr", "energy": "hartree", "gradient": "hartree/bohr",
            "dipole": "e*bohr", "frequency": "cm^-1", "mass": "amu",
        },
        "structure": {
            "atomicNumbers": molecule.atom_charges().tolist(), "coordinates": molecule.atom_coords().tolist(),
        },
        "basis": {
            "conventions": {"sphericalOrder": "cca", "cartesianOrder": "cca", "primitives": "normalized"},
            "shells": shells,
        },
        "orbitals": {"sets": [{
            "spin": "restricted", "coefficients": mo_coefficients.tolist(),
            "energies": energies.tolist(), "occupations": occupations.tolist(),
            "symmetries": symmetries,
        }]},
    }
    path = FIXTURES / "results/ne_cart_qz.vibemol.json"
    path.write_text(json.dumps(doc, separators=(",", ":"), allow_nan=False) + "\n")
    print(path)


if __name__ == "__main__":
    main()
