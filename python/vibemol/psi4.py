"""Export computed Psi4 SCF wavefunctions as VibeMol results documents."""

from __future__ import annotations

from math import pi, prod, sqrt


def _pure_to_cca(l: int) -> tuple[int, ...]:
    """Psi4 source indices in CCA order, from magnetic quantum number −l to +l."""
    return tuple(0 if m == 0 else 2 * m - 1 if m > 0 else -2 * m for m in range(-l, l + 1))


def _odd_double_factorial(power: int) -> int:
    return prod(range(2 * power - 1, 0, -2))


def _normalized_coefficient(l: int, exponent: float, coefficient: float) -> float:
    """Remove the axial primitive normalization already included by Psi4."""
    normalization = (2 * exponent / pi) ** 0.75 * (4 * exponent) ** (l / 2)
    return coefficient * sqrt(_odd_double_factorial(l)) / normalization


def _cartesian_scales(l: int) -> tuple[float, ...]:
    """MO factors for replacing Psi4's common radial factor with unit-norm components."""
    axial = _odd_double_factorial(l)
    return tuple(
        sqrt(_odd_double_factorial(x) * _odd_double_factorial(y) * _odd_double_factorial(l - x - y) / axial)
        for x in range(l, -1, -1)
        for y in range(l - x, -1, -1)
    )
