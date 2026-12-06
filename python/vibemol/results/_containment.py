"""Data-driven containment and invariant dispositions from §14.2 and §14.3."""

from dataclasses import dataclass

from ._report import CHECK_IDS

_UNITS = {
    ("orbitals", "sets", int): {"id", "kind", "spin", "coefficients", "coefficientsImag", "energies", "occupations"},
    ("stages", int): {"id", "method"},
    ("orbitals", "spaces", int): {"id", "set", "type", "subspaces"},
    ("sectors", int): {"id", "space", "electrons"},
    ("orbitals", "embeddings", int): {"id", "method", "set", "fragments"},
    ("orbitals", "spectra", int): {"id", "space", "density", "occupations"},
    ("states", int): {"index", "label", "energy", "root"},
    ("stateAveraging", int): {"id", "members"},
    ("transitions", int): {"from", "to", "dipole", "oscillatorStrength"},
    ("properties", "entries", int): {"property", "values", "set", "rows", "space", "measure"},
    ("states", int, "configurations"): {"set", "rows", "basis", "entries", "representedWeight", "truncation"},
    ("vibrations",): {"method", "frequencies", "modes", "state"},
}

_STRUCTURAL = {
    "space-set", "sector-space", "limit-subspace", "spectrum-space", "spectrum-density", "embedding-set",
    "property-set", "property-space", "property-owned-state", "configurations-set", "transition-state",
    "vibrations-state", "probe-set",
}
_ANNOTATIONS = {"set-density", "partner", "stage", "state-sector", "ensemble-member", "property-annotation", "energy"}
# References inside the certificate or an energy record have local effects.
_INTERNAL = {"component", "gradient-probe-state"}

# Paths relative to the owner: malformed references are unavailable annotations.
_ANNOTATION_FIELDS = {
    ("orbitals", "sets", int): {"density", "partner", "stage"},
    ("states", int): {"sector", "displayEnergy", "gradientOf", "dipoleStage"},
    ("stages", int): {"parent"},
    ("sectors", int): {"stage"},
    ("orbitals", "spectra", int): {"stage"},
    ("stateAveraging", int): {"stage", "displayEnergy", "members"},
    ("transitions", int): {"gap", "stage"},
    ("properties", "entries", int): {"stage"},
    ("vibrations",): {"energy"},
}


@dataclass(frozen=True)
class Disposition:
    code: str
    severity: str
    effect: str


INVARIANTS = {
    "nuclear-repulsion": Disposition("nuclear-repulsion-mismatch", "error", "inconsistent"),
    "electron-count-sum": Disposition("electron-count-mismatch", "error", "inconsistent"),
    "electron-count-total": Disposition("electron-count-mismatch", "error", "inconsistent"),
    "probes": Disposition("certificate-mismatch", "error", "coefficients"),
    "ao-overlap": Disposition("overlap-mismatch", "error", "basis"),
    "gradient-probe": Disposition("gradient-probe-mismatch", "error", "field"),
    "display-energy": Disposition("display-energy-mismatch", "error", "inconsistent"),
    "energy-components": Disposition("energy-sum-mismatch", "error", "inconsistent"),
    "oscillator-strength": Disposition("oscillator-strength-mismatch", "error", "inconsistent"),
    "mode-norm": Disposition("non-normalized", "error", "field"),
    "mode-orthogonality": Disposition("mode-not-orthogonal", "error", "field"),
    "ghost-modes": Disposition("invalid-ghost-center", "error", "field"),
    "mode-rigid-motion": Disposition("mode-contaminated", "warning", "retain"),
    "gradient-invariance": Disposition("gradient-not-invariant", "warning", "retain"),
    "orthonormality": Disposition("orbitals-not-orthonormal", "error", "coefficients"),
    "sector-bookkeeping": Disposition("sector-electron-mismatch", "error", "unit"),
    "sector-limits": Disposition("invalid-occupation-limits", "error", "field"),
    "space-type": Disposition("invalid-space-type", "error", "inconsistent"),
    "sector-spin": Disposition("invalid-spin-sector", "error", "paired-sector"),
    "state-spin": Disposition("invalid-spin-sector", "error", "inconsistent"),
    "ensemble-weights": Disposition("invalid-state-averaging", "error", "inconsistent"),
    "spectrum": Disposition("invalid-spectrum", "error", "unit"),
    "configurations": Disposition("invalid-configurations", "error", "unit"),
    "quadrupole": Disposition("invalid-property", "error", "unit"),
    "correlation-pair": Disposition("invalid-property", "error", "unit"),
    "correlation-bound": Disposition("invalid-property", "error", "inconsistent"),
    "charge-sum": Disposition("charge-sum-mismatch", "warning", "retain"),
    "role-occupations": Disposition("unexpected-occupation", "warning", "retain"),
    "embedding-coverage": Disposition("embedding-incomplete", "warning", "retain"),
}
assert tuple(INVARIANTS) == CHECK_IDS

_FIELD_EXCEPTIONS = {
    (("orbitals", "sets", int, "occupations"), "out-of-range"): ("orbitals", "sets", int, "occupations"),
    (("checks", "gradientProbe", "direction"), "invalid-value"): ("checks", "gradientProbe"),
}


def _prefix(path, pattern):
    return len(path) >= len(pattern) and all(
        isinstance(actual, int) if part is int else actual == part for actual, part in zip(path, pattern)
    )


def _unit(path):
    matches = (pattern for pattern in _UNITS if _prefix(path, pattern))
    return max(matches, key=len, default=())


def reject_basis(rels, cause):
    rels.report.reject(("basis",), cause)
    for item in rels.entries["set"]:
        rels.report.reject(item.field("coefficients"), cause)
        if "coefficientsImag" in item.values:
            rels.report.dropped.add(item.field("coefficientsImag"))


def _rejection_for(report, path):
    causes = (cause for target, cause in report.rejected.items() if path[:len(target)] == target)
    return min(causes, key=report.diagnostic_key, default=None)


def contain_references(rels):
    report = rels.report
    links = rels.references
    cascades = set()
    while True:
        changed = False
        for link in links:
            if link.kind in _STRUCTURAL:
                if link.target is not None:
                    cause = _rejection_for(report, link.target)
                else:
                    cause = next(
                        (diag for diag in sorted(report.diagnostics, key=report.diagnostic_key)
                         if diag.severity == "error" and diag.path[:len(link.field)] == link.field), None,
                    )
                if cause is not None and report.reject(link.source, cause):
                    cascades.add(link.source)
                    changed = True
            elif link.kind in _ANNOTATIONS | _INTERNAL:
                if link.target is None or not report.usable(link.target):
                    report.dropped.add(link.field)
        if not changed:
            break
    # A rejection of the owner already contains every field reached by the
    # same cause. Keep independently rejected children in the report.
    for path in cascades:
        if report.rejected[path] == _rejection_for(report, path[:-1]):
            del report.rejected[path]


def contain_structure(rels):
    report = rels.report
    if report.fatal:
        return
    for cause in sorted(report.diagnostics, key=report.diagnostic_key):
        path = cause.path
        if cause.code == "ignored-self-transition":
            report.reject(path, cause)
        elif cause.severity != "error" or any(_prefix(path, skipped) for skipped in report.skipped):
            continue
        elif _prefix(path, ("basis",)):
            reject_basis(rels, cause)
        elif cause.code in ("undeclared-block", "missing-required-feature"):
            continue
        else:
            pattern = _unit(path)
            unit = path[:len(pattern)]
            field = path[len(pattern):len(pattern) + 1]
            exceptions = (
                target for (source, code), target in _FIELD_EXCEPTIONS.items()
                if cause.code == code and _prefix(path, source)
            )
            target = next(exceptions, None)
            if target is not None:
                report.reject(path[:len(target)], cause)
            elif cause.code in ("missing-stage-reference", "missing-energy-reference") or (
                field and field[0] in _ANNOTATION_FIELDS.get(pattern, ())
            ):
                report.dropped.add(unit + field)
            elif pattern and (not field or field[0] in _UNITS[pattern]):
                report.reject(unit, cause)
            elif pattern and cause.code == "duplicate" and pattern == ("properties", "entries", int):
                report.reject(unit, cause)
            else:
                report.reject(unit + field if pattern else path, cause)
    contain_references(rels)


def invariant_failure(rels, identifier, path, message, *, owner=None, version=2):
    disposition = INVARIANTS[identifier]
    # Legacy invariants report an inconsistency without changing what the reader displays.
    legacy_advisory = version == 1 and identifier != "mode-norm"
    severity = "warning" if legacy_advisory else disposition.severity
    report = rels.report
    cause = report.emit(disposition.code, path, message, severity=severity, check=identifier)
    report.invariant(identifier, path, "inconsistent", code=cause.code)
    if legacy_advisory or disposition.severity == "warning":
        return
    effect = disposition.effect
    if effect == "basis":
        reject_basis(rels, cause)
    elif effect == "coefficients":
        report.reject(owner + ("coefficients",), cause)
    elif effect == "unit":
        report.reject(owner, cause)
    elif effect == "paired-sector" and isinstance(rels.read(owner + ("space",)), dict):
        report.reject(owner, cause)
    elif effect == "field":
        report.reject(path, cause)
