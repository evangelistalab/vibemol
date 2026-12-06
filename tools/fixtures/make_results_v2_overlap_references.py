"""Generate independent Results v2 overlap references using PySCF/libcint."""

from datetime import date
import json
from pathlib import Path

import numpy as np
import pyscf
from pyscf import gto


REFERENCE = (Path(__file__).resolve().parents[2] /
             "tests/fixtures/results/v2/references/pyscf_overlap.json")
MOLDEN_D_ORDER = ("xx", "yy", "zz", "xy", "xz", "yz")
MOLDEN_D_INDICES = (0, 3, 5, 1, 2, 4)


def shell_records(mol):
    """Split general contractions, keeping PySCF's AO order."""
    for shell in range(mol.nbas):
        for contraction in mol.bas_ctr_coeff(shell).T:
            yield {
                "atom": int(mol.bas_atom(shell)), "l": int(mol.bas_angular(shell)), "pure": not mol.cart,
                "exponents": mol.bas_exp(shell).tolist(), "coefficients": contraction.tolist(),
            }


def lower_triangle(matrix):
    return matrix[np.tril_indices(len(matrix))].tolist()


def axial_transform(shells, native_overlap):
    """Map libcint's Cartesian functions to axial normalization and Molden d order."""
    columns, scales = [], []
    offset = 0
    for shell in shells:
        l = shell["l"]
        size = (l + 1) * (l + 2) // 2
        order = MOLDEN_D_INDICES if l == 2 else range(size)
        columns.extend(offset + index for index in order)
        scales.extend([1 / np.sqrt(native_overlap[offset, offset])] * size)
        offset += size
    return np.eye(offset)[:, columns] * scales


def reference(mol, *, axial=False):
    shells = list(shell_records(mol))
    native_overlap = mol.intor("int1e_ovlp")
    conventions = {"primitives": "normalized"}
    if axial:
        conventions.update(cartesianNormalization="axial", cartesianOrder={"2": list(MOLDEN_D_ORDER)})
        transform = axial_transform(shells, native_overlap)
        overlap = transform.T @ native_overlap @ transform
    else:
        conventions["pureOrder"] = {"1": ["c1", "s1", "c0"]}
        overlap = native_overlap
    return {
        "positions": mol.atom_coords().tolist(),
        "shells": shells, "conventions": conventions, "lower": lower_triangle(overlap),
    }


def main():
    atoms = "He 0.1 -0.3 0.2; He 0.7 0.5 -0.6"
    pure_basis = [
        [l, [1.36, 0.7], [0.42, 0.3]]
        for l in (0, 1, 2, 3, 4, 7)
    ]
    cart_basis = [[l, [1.07, 0.5], [0.31, 0.5]] for l in range(4)]
    pure = gto.M(atom=atoms, basis={"He": pure_basis}, unit="Bohr", verbose=0)
    axial = gto.M(atom=atoms, basis={"He": cart_basis}, unit="Bohr", cart=True, verbose=0)
    document = {
        "provenance": {
            "generator": "tools/fixtures/make_results_v2_overlap_references.py",
            "pyscf": pyscf.__version__,
            "created": date.today().isoformat(),
            "method": "PySCF/libcint int1e_ovlp at fixed geometries",
        },
        "cases": {
            "pure-with-l7": reference(pure),
            "cartesian-axial-molden-d": reference(axial, axial=True),
        },
    }
    REFERENCE.parent.mkdir(parents=True, exist_ok=True)
    REFERENCE.write_text(json.dumps(document, indent=1, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
