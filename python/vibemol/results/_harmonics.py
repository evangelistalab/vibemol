"""General Cartesian and Racah-normalized real solid harmonic polynomials."""

from collections import defaultdict
from functools import cache
from math import comb, factorial, prod, sqrt


@cache
def cartesian_powers(l):
    return tuple(
        (a, b, l - a - b)
        for a in range(l, -1, -1)
        for b in range(l - a, -1, -1)
    )


def _solid_polynomial(l, m, sine):
    # Differentiate P_l m times, then homogenize each term by (r²)^j.
    # The signs in §6.3 cancel the Condon–Shortley phase, leaving the
    # real or imaginary part of (x + iy)^m.
    terms = defaultdict(int)
    for j in range((l - m) // 2 + 1):
        n = l - 2 * j
        legendre = (-1) ** j * comb(l, j) * comb(2 * l - 2 * j, l)
        derivative = legendre * (factorial(n) // factorial(n - m))
        for a, b, c in cartesian_powers(j):
            radial = comb(j, a) * comb(j - a, b)
            for k in range(int(sine), m + 1, 2):
                phase = (-1) ** (k // 2)
                powers = (2 * a + m - k, 2 * b + k, 2 * c + n - m)
                terms[powers] += derivative * radial * comb(m, k) * phase
    scale = sqrt((1 if m == 0 else 2) * factorial(l - m) / factorial(l + m)) / 2**l
    return tuple((powers, coeff * scale) for powers, coeff in terms.items() if coeff)


@cache
def solid_polynomials(l):
    return (
        tuple(_solid_polynomial(l, m, True) for m in range(l, 0, -1))
        + tuple(_solid_polynomial(l, m, False) for m in range(l + 1))
    )


def _odd_factorial(n):
    return prod(range(1, 2 * n, 2))


@cache
def cartesian_denominators(l):
    return tuple(prod(_odd_factorial(n) for n in powers) for powers in cartesian_powers(l))


@cache
def angular_matrix(l, pure):
    """Map raw Cartesian monomials to angular parts of normalized AOs."""
    import numpy as np

    if pure:
        index = {powers: i for i, powers in enumerate(cartesian_powers(l))}
        matrix = np.zeros((len(index), 2 * l + 1))
        denom = sqrt(_odd_factorial(l))
        for j, polynomial in enumerate(solid_polynomials(l)):
            for powers, coeff in polynomial:
                matrix[index[powers], j] = coeff / denom
    else:
        matrix = np.diag([1 / sqrt(d) for d in cartesian_denominators(l)])
    matrix.flags.writeable = False
    return matrix
