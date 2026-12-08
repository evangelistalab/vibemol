"""Build diagnostics, invariant receipts and containment readbacks."""

from dataclasses import dataclass

from ._order import DocumentOrder, path_string, text_key

CHECK_IDS = (
    "nuclear-repulsion", "electron-count-sum", "electron-count-total", "probes", "ao-overlap",
    "gradient-probe", "display-energy", "energy-components", "oscillator-strength", "mode-norm",
    "mode-orthogonality", "ghost-modes", "mode-rigid-motion", "gradient-invariance", "orthonormality",
    "sector-bookkeeping", "sector-limits", "space-type", "sector-spin", "state-spin",
    "ensemble-weights", "spectrum", "configurations", "quadrupole", "correlation-pair",
    "correlation-bound", "charge-sum", "role-occupations", "embedding-coverage",
)


def unverified_reason(*, applies=True, has_input=True, capable=True):
    """Resolve unavailable checks in the document-first order of §14.2."""
    if not applies:
        return "precondition"
    if not has_input:
        return "missing-input"
    return None if capable else "capability"


@dataclass(frozen=True)
class Diagnostic:
    severity: str
    code: str
    path: tuple
    message: str
    check: str | None

    def as_dict(self):
        return dict(severity=self.severity, code=self.code, path=path_string(self.path), message=self.message)


class Report:
    def __init__(self, document, mode, capabilities):
        self.mode = mode
        self.capabilities = list(capabilities)
        self.order = DocumentOrder(document)
        self.diagnostics = []
        self.checks = []
        self.rejected = {}
        self.skipped = {}
        self.dropped = set()
        self.fatal = False

    def diagnostic_key(self, item):
        identifier = -1 if item.check is None else CHECK_IDS.index(item.check)
        return self.order.position(item.path), item.check is not None, identifier, text_key(path_string(item.path))

    def emit(self, code, path, message, *, severity="error", check=None):
        item = Diagnostic(severity, code, path, message, check)
        self.diagnostics.append(item)
        return item

    def reject(self, path, cause):
        first = self.rejected.get(path)
        if first is None or self.diagnostic_key(cause) < self.diagnostic_key(first):
            self.rejected[path] = cause
            return True
        return False

    def invariant(self, check, path, status, *, reason=None, code=None):
        entry = dict(check=check, path=path_string(path), status=status)
        if reason is not None:
            entry["reason"] = reason
        if code is not None:
            entry["code"] = code
        self.checks.append((path, entry))

    def usable(self, path):
        return not any(path[:len(base)] == base for base in (*self.rejected, *self.dropped, *self.skipped))

    def result(self):
        diagnostics = [item.as_dict() for item in sorted(self.diagnostics, key=self.diagnostic_key)]
        checks = [entry for _, entry in sorted(self.checks, key=lambda row: (*self.order.key(row[0]), row[1]["check"]))]
        rejected = [
            dict(path=path_string(path), code=self.rejected[path].code)
            for path in sorted(self.rejected, key=self.order.key)
        ]
        skipped = [dict(path=path_string(path), code=self.skipped[path]) for path in sorted(self.skipped, key=self.order.key)]
        return dict(
            conforms=not any(item["severity"] == "error" for item in diagnostics),
            mode=self.mode, capabilities=self.capabilities, diagnostics=diagnostics,
            checks=checks, rejected=rejected, skipped=skipped,
        )
