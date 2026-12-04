"""Record Psi4 results and independent amplitude references from the same SCF runs."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from math import pi, sqrt
from pathlib import Path

import numpy as np
import psi4
from psi4.driver.qcdb.vib import constants
import qcelemental

from vibemol import psi4 as adapter


ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests" / "fixtures"
WATER = """0 1
O 0 0 0.1173
H 0 0.7572 -0.4692
H 0 -0.7572 -0.4692
no_com
no_reorient
symmetry c1
"""


def _water_points():
    seed = 20261203
    points = []
    for _ in range(200):
        point = []
        for _ in range(3):
            seed = (1664525 * seed + 1013904223) % 2**32
            point.append(seed / 2**32 * 8 - 4)
        points.append(point)
    return points


def _water(directory):
    psi4.set_options({"basis": "cc-pvdz", "reference": "rhf", "scf_type": "pk", "puream": True})
    _, wavefunction = psi4.energy("hf", molecule=psi4.geometry(WATER), return_wfn=True)
    name = "water_rhf_ccpvdz_psi4"
    doc = adapter.results(wavefunction, title="Water RHF/cc-pVDZ (Psi4)")
    path = adapter.save(doc, directory / f"{name}.vibemol.json")
    molden = directory / f"{name}.molden"
    psi4.molden(wavefunction, str(molden))
    reference = _reference(wavefunction, _water_points(), doc, path, "cc-pVDZ", "pure")
    reference["moldenSha256"] = sha256(molden.read_bytes()).hexdigest()
    _write_reference(directory / f"{name}.amplitudes.json", reference)


def _neon(directory, pure, points):
    label = "sph" if pure else "cart"
    psi4.set_options({"basis": "cc-pvqz", "reference": "rhf", "scf_type": "pk", "puream": pure})
    molecule = psi4.geometry("0 1\nNe 0 0 0\nno_com\nno_reorient\nsymmetry c1\n")
    _, wavefunction = psi4.energy("hf", molecule=molecule, return_wfn=True)
    name = f"ne_{label}_qz_psi4"
    doc = adapter.results(wavefunction, title=f"Ne RHF/cc-pVQZ ({label}, Psi4)")
    path = adapter.save(doc, directory / f"{name}.vibemol.json")
    assert wavefunction.basisset().has_puream() is pure
    representation = "pure" if pure else "Cartesian"
    reference = _reference(wavefunction, points, doc, path, "cc-pVQZ", representation)
    _write_reference(directory / f"{name}.amplitudes.json", reference)


def _reference(wavefunction, points, doc, path, basis_name, representation):
    basis = wavefunction.basisset()
    coefficients = wavefunction.aotoso().nph[0] @ wavefunction.Ca().nph[0]
    indices = np.argsort(wavefunction.epsilon_a().nph[0], kind="stable")
    ao = np.asarray([basis.compute_phi(*point) for point in points])
    assert ao.shape == (len(points), basis.nbf())
    coefficients = coefficients[:, indices]
    return {
        "provenance": {
            "program": "Psi4", "version": psi4.__version__, "created": doc["source"]["created"],
            "script": "tools/fixtures/make_psi4_results.py", "method": f"RHF/{basis_name} (PK)",
            "evaluator": "BasisSet.compute_phi multiplied by this wavefunction's AO coefficients",
            "angularRepresentation": representation,
        },
        "resultsSha256": sha256(path.read_bytes()).hexdigest(),
        "pointsBohr": points,
        "valuesByOrbital": (ao @ coefficients).T.tolist(),
        "absoluteTermsByOrbital": (np.abs(ao) @ np.abs(coefficients)).T.tolist(),
    }


def _write_reference(path, reference):
    path.write_text(json.dumps(reference, separators=(",", ":"), allow_nan=False) + "\n")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=FIXTURES / "results")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    points = json.loads((FIXTURES / "molden-g/molden_g_reference.json").read_text())["points_bohr"]
    psi4.core.be_quiet()
    psi4.set_num_threads(1)
    for pure in (True, False):
        _neon(args.output, pure, points)
    _water(args.output)
    factor = sqrt(constants.na * constants.hartree2J * 1e19) / (2 * pi * constants.c * constants.bohr2angstroms)
    (args.output / "psi4-wavenumber-factor.json").write_text(json.dumps({
        "factor": factor, "units": "cm^-1",
        "provenance": {"program": "Psi4", "version": psi4.__version__,
                       "implementation": "psi4.driver.qcdb.vib.harmonic_analysis",
                       "constants": constants.name, "qcelementalVersion": qcelemental.__version__},
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
