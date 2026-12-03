#!/usr/bin/env python3
"""Record the PySCF analytic density-fitted water Hessian and wavenumbers."""

from datetime import date
import json
from pathlib import Path

import numpy as np
import pyscf
from pyscf import gto, lib, scf
from pyscf.data import nist
from pyscf.hessian import thermo


GEOMETRY = "O 0 0 0.1173; H 0 0.7572 -0.4692; H 0 -0.7572 -0.4692"
MASSES = np.array([15.9994, 1.00784, 1.00784])
BASIS = "cc-pvdz"
AUXILIARY_BASIS = "def2-universal-jkfit"
ROOT = Path(__file__).resolve().parents[2]


def main():
    lib.num_threads(1)
    molecule = gto.M(atom=GEOMETRY, unit="angstrom", basis=BASIS, verbose=0)
    rhf = scf.RHF(molecule).density_fit(auxbasis=AUXILIARY_BASIS)
    rhf.conv_tol = 1e-13
    rhf.conv_tol_grad = 1e-9
    rhf.kernel()
    if not rhf.converged:
        raise RuntimeError("Water RHF did not converge.")
    derivatives = rhf.Hessian()
    derivatives.auxbasis_response = 2
    blocks = derivatives.kernel()
    frequencies = thermo.harmonic_analysis(
        molecule, blocks, mass=MASSES, imaginary_freq=False
    )["freq_wavenumber"]
    # Match pyscf.hessian.thermo's conversion, including its constants and operation order.
    frequency_factor = (nist.HARTREE2J / (nist.ATOMIC_MASS * nist.BOHR_SI**2))**0.5
    frequency_factor = frequency_factor / (2 * np.pi) / nist.LIGHT_SPEED_SI * 1e-2
    hessian = blocks.transpose(0, 2, 1, 3).reshape(9, 9)
    reference = {
        "provenance": {
            "program": "PySCF", "programVersion": pyscf.__version__,
            "script": str(Path(__file__).resolve().relative_to(ROOT)),
            "created": date.today().isoformat(), "method": "RHF analytic density-fitted Hessian",
            "basis": BASIS, "auxiliaryBasis": AUXILIARY_BASIS, "auxiliaryBasisResponse": 2,
            "frequencyConversionConstants": f"PySCF {pyscf.__version__} pyscf.data.nist: CODATA 2010/2014 values",
        },
        "coordinatesBohr": molecule.atom_coords().tolist(),
        "massesAmu": MASSES.tolist(),
        "energyHartree": rhf.e_tot,
        "frequencyConversionFactorCm1": frequency_factor,
        "frequenciesCm1": frequencies.tolist(),
        "hessianEhPerBohr2": hessian.tolist(),
    }
    path = ROOT / "tests/fixtures/results/water_pyscf_hessian_reference.json"
    path.write_text(json.dumps(reference, indent=2, allow_nan=False) + "\n")
    print(json.dumps({key: reference[key] for key in ("provenance", "energyHartree", "frequenciesCm1")}, indent=2))


if __name__ == "__main__":
    main()
