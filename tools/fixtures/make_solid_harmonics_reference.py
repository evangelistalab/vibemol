#!/usr/bin/env python3
"""Record reference values of the canonical real solid harmonics through l = 7.

The values follow Section 6.3 of the results v2 specification:
R_l^m = sqrt(4 pi / (2l + 1)) r^l Y_l^m with the Condon-Shortley phase,
c0 = R_l^0, c_m = sqrt(2) (-1)^m Re R_l^m and s_m = sqrt(2) (-1)^m Im R_l^m.
They are evaluated in exact arithmetic with SymPy at one fixed point.

With --engines, the script also evaluates a single normalized primitive of each l
with PySCF (libcint) and Forte2 (libint), divides by N(alpha, l) exp(-alpha r^2),
and records the largest absolute difference from the exact values. Engines that
are not installed are skipped with a reason.
"""

import argparse
from datetime import date
import json
from math import exp, pi, prod, sqrt
from pathlib import Path

import sympy as sp

POINT = (sp.Rational(3, 10), sp.Rational(-7, 10), sp.Rational(1, 2))
LMAX = 7
ALPHA = 0.8
ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT = ROOT / "tests/fixtures/results/v2/references/solid_harmonics.json"


def labels(l):
    """Canonical pure labels for angular momentum l (Section 6.6)."""
    return [f"s{m}" for m in range(l, 0, -1)] + ["c0"] + [f"c{m}" for m in range(1, l + 1)]


def exact_values(l):
    x, y, z = POINT
    r = sp.sqrt(x**2 + y**2 + z**2)
    theta, phi = sp.acos(z / r), sp.atan2(y, x)
    values = {}
    for m in range(l + 1):
        harmonic = sp.Ynm(l, m, theta, phi).expand(func=True)
        regular = complex(sp.N(sp.sqrt(4 * sp.pi / (2 * l + 1)) * r**l * harmonic, 40))
        if m == 0:
            values["c0"] = regular.real
        else:
            values[f"c{m}"] = sqrt(2) * (-1) ** m * regular.real
            values[f"s{m}"] = sqrt(2) * (-1) ** m * regular.imag
    return [values[label] for label in labels(l)]


def radial_factor(l, point):
    """N(alpha, l) exp(-alpha r^2) for a unit-normalized pure primitive (Section 6.2)."""
    norm = sqrt((2 * ALPHA / pi) ** 1.5 * (4 * ALPHA) ** l / prod(range(2 * l - 1, 0, -2)))
    return norm * exp(-ALPHA * sum(c * c for c in point))


def pyscf_values(l, point):
    import numpy as np
    from pyscf import gto

    molecule = gto.M(atom="He 0 0 0", basis={"He": [[l, [ALPHA, 1.0]]]}, spin=0, unit="bohr", verbose=0)
    values = molecule.eval_gto("GTOval_sph", np.array([point]))[0] / radial_factor(l, point)
    if l == 1:  # PySCF writes p as (x, y, z) = (c1, s1, c0)
        values = [values[1], values[2], values[0]]
    return list(values)


def libint_values(l, point):
    import numpy as np
    from forte2.lib.ints import Basis, Shell, basis_at_points

    basis = Basis()
    basis.add(Shell(l, [ALPHA], [1.0], [0.0, 0.0, 0.0], is_pure=True,
                    embed_normalization_into_coefficients=True))
    return list(np.asarray(basis_at_points(basis, [list(point)]))[0] / radial_factor(l, point))


ENGINES = {"pyscf": pyscf_values, "forte2-libint": libint_values}


def engine_report(table, point):
    """Largest absolute difference between each engine and the exact values, over all functions."""
    report = {}
    for name, evaluate in ENGINES.items():
        try:
            worst = 0.0
            for l in range(LMAX + 1):
                exact = [table[str(l)][label] for label in labels(l)]
                worst = max(worst, max(abs(a - b) for a, b in zip(exact, evaluate(l, point))))
            report[name] = {"maxAbsoluteDifference": worst}
        except ImportError as error:
            report[name] = {"skipped": f"not installed: {error}"}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="where to write the JSON table")
    parser.add_argument("--engines", action="store_true", help="also compare with PySCF and Forte2 when installed")
    args = parser.parse_args()

    table = {str(l): dict(zip(labels(l), exact_values(l))) for l in range(LMAX + 1)}
    point = tuple(float(c) for c in POINT)
    document = {
        "provenance": {
            "generator": "tools/fixtures/make_solid_harmonics_reference.py",
            "sympy": sp.__version__,
            "created": date.today().isoformat(),
            "definition": "results v2 specification, Section 6.3",
        },
        "pointBohr": list(point),
        "lmax": LMAX,
        "values": table,
    }
    if args.engines:
        document["engines"] = engine_report(table, point)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(document, indent=1, allow_nan=False) + "\n")
    print(json.dumps({key: document[key] for key in ("pointBohr", "lmax", "engines") if key in document}, indent=1))


if __name__ == "__main__":
    main()
