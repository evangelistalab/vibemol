"""Evaluate normalized contracted basis functions in canonical AO order."""

from dataclasses import dataclass
from math import fsum, pi, sqrt

from ._conventions import cartesian_labels, pure_labels
from ._harmonics import angular_matrix, cartesian_denominators, cartesian_powers


def normalized_contraction(l, exponents, coefficients):
    # Scale before the sum so small or large input contractions can still
    # be normalized. Retain the original floats within the format's window.
    scale = max(map(abs, coefficients))
    if scale == 0:
        raise ValueError("A contracted shell must have nonzero norm.")
    scaled = [value / scale for value in coefficients]
    terms = []
    for i, alpha in enumerate(exponents):
        terms.append(scaled[i] ** 2)
        for j, beta in enumerate(exponents[:i]):
            fraction = min(alpha, beta) / max(alpha, beta)
            decay = (2 * sqrt(fraction) / (1 + fraction)) ** (l + 1.5)
            terms.append(2 * scaled[i] * scaled[j] * decay)
    norm_squared = fsum(terms)
    if norm_squared <= 0:
        raise ValueError("A contracted shell must have nonzero norm.")
    norm = sqrt(norm_squared)
    if abs(scale * norm - 1) <= 1e-10:
        return tuple(coefficients)
    return tuple(value / norm for value in scaled)


@dataclass(frozen=True)
class Shell:
    center: tuple
    l: int
    pure: bool
    exponents: tuple
    radial_weights: tuple

    @classmethod
    def from_record(cls, record, positions):
        l = int(record["l"])
        exponents = tuple(record["exponents"])
        contraction = normalized_contraction(l, exponents, record["coefficients"])
        radial_weights = tuple(
            coeff * (2 * alpha / pi) ** 0.75 * (4 * alpha) ** (l / 2)
            for alpha, coeff in zip(exponents, contraction)
        )
        return cls(tuple(positions[int(record["atom"])]), l, record["pure"], exponents, radial_weights)


def _evaluate_shell(shell, points):
    import numpy as np

    displacement = points - shell.center
    # An overflowing squared radius gives a zero Gaussian. At those points
    # the polynomial is unnecessary and could otherwise produce inf * 0.
    with np.errstate(over="ignore"):
        squared_radius = np.sum(displacement**2, axis=1)
    radial = np.exp(-np.outer(squared_radius, shell.exponents)) @ shell.radial_weights
    angular = angular_matrix(shell.l, shell.pure)
    values = np.zeros((len(points), angular.shape[1]))
    nonzero = radial != 0
    if nonzero.any():
        powers = np.asarray(cartesian_powers(shell.l))
        cartesian = (displacement[nonzero, None, :] ** powers).prod(axis=2)
        values[nonzero] = (cartesian @ angular) * radial[nonzero, None]
    return values


def evaluate_basis(shells, points):
    import numpy as np

    points = np.asarray(points, dtype=float).reshape(-1, 3)
    if not shells:
        return np.empty((len(points), 0))
    return np.concatenate([_evaluate_shell(shell, points) for shell in shells], axis=1)


@dataclass(frozen=True)
class AOConvention:
    """Document index → canonical index, with document AOs as scaled canonical AOs."""

    indices: tuple
    factors: tuple

    @classmethod
    def from_records(cls, shells, conventions):
        indices, factors = [], []
        for shell in shells:
            l, pure = int(shell["l"]), shell["pure"]
            labels = pure_labels(l) if pure else cartesian_labels(l)
            order_key = "pureOrder" if pure else "cartesianOrder"
            order = conventions.get(order_key, {}).get(str(l), labels)
            canonical = {label: i for i, label in enumerate(labels)}
            scales = [1.0] * len(order)
            if not pure and conventions.get("cartesianNormalization") == "axial":
                denominators = cartesian_denominators(l)
                scales = [sqrt(d / denominators[0]) for d in denominators]
            offset = len(indices)
            for label in order:
                index = canonical[label.removeprefix("-")]
                indices.append(offset + index)
                factors.append(-scales[index] if label.startswith("-") else scales[index])
        return cls(tuple(indices), tuple(factors))

    def coefficients(self, coefficients):
        """Apply the same conversion independently to each spin block."""
        import numpy as np

        coefficients = np.asarray(coefficients)
        if not self.indices:
            return coefficients.copy()
        blocks = coefficients.reshape(*coefficients.shape[:-1], -1, len(self.indices))
        canonical = np.empty_like(blocks, dtype=np.result_type(coefficients.dtype, float))
        canonical[..., list(self.indices)] = blocks * self.factors
        return canonical.reshape(coefficients.shape)

    def overlap(self, lower):
        import numpy as np

        size = len(self.indices)
        triangle = np.tril_indices(size)
        declared = np.empty((size, size))
        declared[triangle] = lower
        declared[(triangle[1], triangle[0])] = lower
        canonical = np.empty_like(declared)
        canonical[np.ix_(self.indices, self.indices)] = declared / np.outer(self.factors, self.factors)
        return canonical
