"""Analytic Obara–Saika overlap integrals of contracted Gaussian shells."""

from math import exp, isfinite, pi, sqrt

from ._harmonics import angular_matrix, cartesian_powers


def _axis_overlap(la, lb, alpha, beta, a, b):
    import numpy as np

    total = alpha + beta
    displacement = b - a
    result = np.zeros((la + 1, lb + 1))
    if abs(displacement) > 2**500:
        # Weight the displacement before squaring it. Subtract the scaled
        # centers when the difference between the finite centers overflows.
        small, large = sorted((alpha, beta))
        scale = sqrt(small) / sqrt(1 + small / large)
        scaled = scale * displacement if isfinite(displacement) else scale * b - scale * a
        decay = exp(-scaled * scaled)
        if decay == 0:
            return result
    else:
        decay = exp(-alpha * (beta / total) * displacement**2)
    pa = beta / total * displacement
    pb = -alpha / total * displacement
    inverse = 0.5 / total
    result[0, 0] = sqrt(pi / total) * decay
    for j in range(lb):
        result[0, j + 1] = pb * result[0, j] + j * inverse * result[0, j - 1]
    for i in range(la):
        for j in range(lb + 1):
            result[i + 1, j] = pa * result[i, j] + inverse * (
                i * result[i - 1, j] + j * result[i, j - 1]
            )
    return result


def shell_overlap(a, b):
    import numpy as np

    powers_a = np.asarray(cartesian_powers(a.l))
    powers_b = np.asarray(cartesian_powers(b.l))
    cartesian = np.zeros((len(powers_a), len(powers_b)))
    for alpha, weight_a in zip(a.exponents, a.radial_weights):
        for beta, weight_b in zip(b.exponents, b.radial_weights):
            primitive = weight_a * weight_b
            for axis, (ca, cb) in enumerate(zip(a.center, b.center)):
                integral = _axis_overlap(a.l, b.l, alpha, beta, ca, cb)
                primitive = primitive * integral[np.ix_(powers_a[:, axis], powers_b[:, axis])]
            cartesian += primitive
    return angular_matrix(a.l, a.pure).T @ cartesian @ angular_matrix(b.l, b.pure)


def basis_overlap(shells):
    import numpy as np

    sizes = [angular_matrix(shell.l, shell.pure).shape[1] for shell in shells]
    offsets = np.cumsum([0, *sizes])
    overlap = np.empty((offsets[-1], offsets[-1]))
    for i, a in enumerate(shells):
        rows = slice(offsets[i], offsets[i + 1])
        for j, b in enumerate(shells[:i + 1]):
            columns = slice(offsets[j], offsets[j + 1])
            block = shell_overlap(a, b)
            overlap[rows, columns] = block
            if j != i:
                overlap[columns, rows] = block.T
    return overlap
