"""Check the convention conversion without importing Psi4."""

from math import pi, sqrt
import subprocess
import sys

import pytest

from vibemol.psi4 import _cartesian_scales, _normalized_coefficient, _pure_to_cca


@pytest.mark.parametrize(("l", "expected"), [
    (0, (0,)),
    (1, (2, 0, 1)),
    (2, (4, 2, 0, 1, 3)),
    (3, (6, 4, 2, 0, 1, 3, 5)),
    (4, (8, 6, 4, 2, 0, 1, 3, 5, 7)),
    (5, (10, 8, 6, 4, 2, 0, 1, 3, 5, 7, 9)),
    (6, (12, 10, 8, 6, 4, 2, 0, 1, 3, 5, 7, 9, 11)),
])
def test_psi4_pure_order_in_cca(l, expected):
    assert _pure_to_cca(l) == expected


@pytest.mark.parametrize(("l", "denominator"), [(0, 1), (1, 1), (2, 3), (3, 15), (4, 105)])
@pytest.mark.parametrize("exponent", [0.3, 2.1])
def test_coefficients_use_normalized_primitives(l, denominator, exponent):
    # Square of the documented axial primitive normalization.
    normalization = sqrt(2**l * (2 * exponent)**(l + 1.5) / (pi**1.5 * denominator))
    assert _normalized_coefficient(l, exponent, -0.73 * normalization) == pytest.approx(-0.73, rel=1e-15)


def test_cartesian_mixed_components_preserve_the_bare_polynomial():
    assert _cartesian_scales(0) == (1,)
    assert _cartesian_scales(1) == (1, 1, 1)
    mixed = 1 / sqrt(3)
    assert _cartesian_scales(2) == pytest.approx((1, mixed, mixed, 1, mixed, 1), rel=1e-15)
    # CCA f component xyz has a unit double-factorial product versus 15 for xxx.
    assert _cartesian_scales(3)[4] == pytest.approx(1 / sqrt(15), rel=1e-15)


def test_import_is_lazy():
    result = subprocess.run(
        [sys.executable, "-c",
         "import sys; import vibemol; import vibemol.psi4; assert 'psi4' not in sys.modules"],
        check=False, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
