"""AO-dependent certificate and orthonormality checks (§13.3, §13.4, §14.3)."""

from collections import defaultdict
from functools import cached_property
from math import dist

from ._containment import reject_basis
from ._evaluate import AOConvention, Shell, evaluate_basis
from ._overlap import basis_overlap

_BASIS = ("basis",)
_SHELLS = (*_BASIS, "shells")
_OVERLAP = ("checks", "aoOverlap")
_PROBES = ("checks", "probes")
_TWO_COMPONENT = ("spinor", "general")


def _unavailable(*, applies=True, has_input=True, capable=True):
    """Resolve simultaneous reasons in the document-first order of §14.2."""
    if not applies:
        return "precondition"
    if not has_input:
        return "missing-input"
    return None if capable else "capability"


def probe_comparison(coefficients, ao, expected):
    """Return per-spin amplitude, float32 storage bound and error ratio."""
    import numpy as np

    amplitude = coefficients @ ao.T
    bound = 2**-23 * (np.abs(coefficients) @ np.abs(ao).T) + 1e-12
    ratio = np.abs(amplitude - expected) / bound
    return amplitude, bound, ratio


def orthonormality_difference(coefficients, overlap):
    import numpy as np

    gram = sum(rows @ overlap @ rows.conj().T for rows in coefficients)
    return np.abs(gram - np.eye(len(gram)))


def _producer_values(values, spin):
    import numpy as np

    values = np.asarray(values, dtype=float)
    if spin == "spinor":
        return (values[:, ::2] + 1j * values[:, 1::2]).T
    if spin == "general":
        return values.T
    return values[None, :]


class AOCertificate:
    def __init__(self, invariants):
        self.invariants = invariants
        self.rels = invariants.rels
        self.report = invariants.report
        self.ready = invariants.ready
        self.positions = invariants.positions
        self.records = self.rels.at(_SHELLS)
        self.capabilities = self.report.capabilities
        limits = [int(limit) for value in self.capabilities
                  if (limit := value.removeprefix("ao-evaluation:")) != value and limit.isascii() and limit.isdigit()]
        self.limit = max(limits, default=-1)
        self.can_overlap = "ao-overlap" in self.capabilities
        self.can_evaluate = self.limit >= 0
        self.can_spin = "two-component-evaluation" in self.capabilities

    @cached_property
    def shells(self):
        result = []
        for item in self.records:
            try:
                result.append(Shell.from_record(item.values, self.positions))
            except ValueError as error:
                # The basis cannot define normalized functions if the contraction
                # is zero. For legacy documents the invariant is advisory.
                severity = "warning" if self.invariants.version == 1 else "error"
                cause = self.report.emit("invalid-value", item.field("coefficients"), str(error), severity=severity)
                if severity == "error":
                    reject_basis(self.rels, cause)
                return None
        return result

    @cached_property
    def convention(self):
        conventions = self.rels.read((*_BASIS, "conventions"), {}) if self.invariants.version == 2 else {}
        return AOConvention.from_records([item.values for item in self.records], conventions)

    @cached_property
    def overlap(self):
        return basis_overlap(self.shells)

    @cached_property
    def ao_values(self):
        return evaluate_basis(self.shells, self.rels.read((*_PROBES, "points")))

    def warn_unsupported_shells(self):
        if self.limit < 0 or not self.ready(_BASIS):
            return
        for shell in self.records:
            l = shell.values["l"]
            if l > self.limit:
                self.can_evaluate = False
                self.report.emit("unsupported-angular-momentum", shell.field("l"),
                                 f"Angular momentum {l} exceeds the supported limit {self.limit}.",
                                 severity="warning")

    def check_overlap(self):
        name = "ao-overlap"
        reason = _unavailable(has_input=self.ready(_BASIS, _OVERLAP), capable=self.can_overlap)
        if reason is None and self.shells is None:
            reason = "missing-input"
        if reason is not None:
            self.invariants.unverified(name, _OVERLAP, reason)
            return

        import numpy as np

        lower_path = (*_OVERLAP, "lower")
        lower = self.rels.shape.decoded.get(lower_path, self.rels.read(lower_path))
        stored = self.convention.overlap(lower)
        difference = np.abs(stored - self.overlap)
        if not difference.size:
            self.invariants.check(name, _OVERLAP, True)
            return
        row, column = np.unravel_index(np.argmax(difference), difference.shape)
        self.invariants.check(
            name, _OVERLAP, difference[row, column] <= 1e-10,
            f"Canonical AO pair ({row}, {column}): stored {stored[row, column]:.17g}, "
            f"recomputed {self.overlap[row, column]:.17g}, difference {difference[row, column]:.17g}.",
        )

    def probe_rows(self):
        rows = defaultdict(list)
        points_path = (*_PROBES, "points")
        if not self.ready(points_path) or not self.rels.read(points_path):
            return rows
        for entry in self.rels.at((*_PROBES, "orbitals")):
            path = (*_PROBES, "values", entry.path[-1])
            if self.ready(entry.path, path):
                rows[entry.values["set"]].append((int(entry.values["index"]), self.rels.read(path)))
        return rows

    def warn_probe_coverage(self):
        if self.invariants.version != 2 or "ao-overlap" not in self.capabilities or not self.ready(_BASIS, _PROBES):
            return
        points = self.rels.read((*_PROBES, "points"))
        centers = sorted({int(item.values["atom"]) for item in self.records if item.values["l"] >= 1})
        for atom in centers:
            if not any(0.2 <= dist(point, self.positions[atom]) <= 3 for point in points):
                self.report.emit(
                    "probe-coverage", (*_PROBES, "points"),
                    f"Atom {atom} carries a non-s shell and has no probe point between 0.2 and 3 bohr.",
                    severity="warning",
                )

    def coefficients(self, orbital, components):
        import numpy as np

        rows = np.asarray(self.rels.matrix(orbital, "coefficients"))
        if orbital.values["spin"] == "spinor":
            rows = rows + 1j * np.asarray(self.rels.matrix(orbital, "coefficientsImag"))
        canonical = self.convention.coefficients(rows)
        return canonical.reshape(len(rows), components, len(self.convention.indices))

    def check_probes(self, orbital, coefficients, probes):
        import numpy as np

        spin = orbital.values["spin"]
        worst = None
        for row, values in probes:
            expected = _producer_values(values, spin)
            actual, bound, ratio = probe_comparison(coefficients[row], self.ao_values, expected)
            component, point = np.unravel_index(np.argmax(ratio), ratio.shape)
            at = (component, point)
            measure = float(ratio[at])
            if worst is None or measure > worst[0]:
                worst = (measure, row, component, point, expected[at], actual[at], bound[at])
        ratio, row, component, point, expected, actual, bound = worst
        label = ("alpha", "beta")[component] if spin in _TWO_COMPONENT else "scalar"
        self.invariants.check(
            "probes", orbital.field("coefficients"), ratio <= 1,
            f"Set {orbital.values['id']!r}, orbital {row}, point {point}, component {label}: "
            f"producer {expected:.17g}, reader {actual:.17g}, bound {bound:.17g}, ratio {ratio:.17g}.",
            owner=orbital.path,
        )

    def check_orthonormality(self, orbital, coefficients):
        import numpy as np

        difference = orthonormality_difference(coefficients.transpose(1, 0, 2), self.overlap)
        row, column = np.unravel_index(np.argmax(difference), difference.shape)
        self.invariants.check(
            "orthonormality", orbital.field("coefficients"), difference[row, column] <= 1e-8,
            f"Set {orbital.values['id']!r}: max |C·S·C† − I| = {difference[row, column]:.17g} "
            f"at ({row}, {column}).", owner=orbital.path,
        )

    def check_set(self, orbital, probes):
        path = orbital.field("coefficients")
        spin = orbital.values["spin"]
        two_component = spin in _TWO_COMPONENT
        lacks_spin = two_component and not self.can_spin
        if lacks_spin:
            self.report.emit("two-component-not-rendered", orbital.field("spin"),
                             "This reader does not render two-component orbitals.", severity="warning")
        has_input = self.ready(_BASIS, path) and (
            spin != "spinor" or self.ready(orbital.field("coefficientsImag"))
        )
        probe = _unavailable(has_input=has_input and bool(probes), capable=self.can_evaluate and not lacks_spin)
        orthonormality = _unavailable(applies=orbital.values.get("orthonormal", True),
                                      has_input=has_input, capable=self.can_overlap)
        if probe is None or orthonormality is None:
            if self.shells is None:
                probe = probe or "missing-input"
                orthonormality = orthonormality or "missing-input"
            else:
                coefficients = self.coefficients(orbital, 2 if two_component else 1)
        if probe:
            self.invariants.unverified("probes", path, probe)
        else:
            self.check_probes(orbital, coefficients, probes)
        if orthonormality:
            self.invariants.unverified("orthonormality", path, orthonormality)
        else:
            self.check_orthonormality(orbital, coefficients)

    def run(self):
        self.warn_unsupported_shells()
        self.check_overlap()
        self.warn_probe_coverage()
        probes = self.probe_rows()
        for orbital in self.rels.entries["set"]:
            if self.report.usable(orbital.path):
                self.check_set(orbital, probes.get(orbital.values["id"], ()))
