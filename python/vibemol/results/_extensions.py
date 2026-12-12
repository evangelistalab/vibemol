"""Required features and revisioned analysis blocks (specification §2.2)."""

from math import isfinite

BLOCKS = {
    "orbitals.embeddings": (("orbitals", "embeddings"),),
    "orbitals.spectra": (("orbitals", "spectra"),),
    "properties.entries": (("properties", "entries"), ("properties", "definitions")),
    "states.configurations": (("states", int, "configurations"),),
}
KIT_CAPABILITIES = [
    "ao-evaluation:12",
    "ao-overlap",
    "two-component-evaluation",
    "feature:ghost-centers",
    *(f"block:{name}@1" for name in BLOCKS),
]
BROWSER_CORE_CAPABILITIES = ["ao-evaluation:4"]
BROWSER_CAPABILITIES = [
    *BROWSER_CORE_CAPABILITIES, "block:orbitals.spectra@1", "block:states.configurations@1",
    "block:properties.entries@1",
]


def _expand(document, pattern, path=()):
    if not pattern:
        yield path
    elif pattern[0] is int and isinstance(document, list):
        for index, value in enumerate(document):
            yield from _expand(value, pattern[1:], path + (index,))
    elif isinstance(document, dict) and pattern[0] in document:
        name = pattern[0]
        yield from _expand(document[name], pattern[1:], path + (name,))


def _features(document, report):
    required = document.get("requires")
    declared = set()
    if isinstance(required, list):
        for index, name in enumerate(required):
            if isinstance(name, str):
                declared.add(name)
                if name != "ghost-centers" or f"feature:{name}" not in report.capabilities:
                    report.emit("unsupported-feature", ("requires", index), f"Required feature {name!r} is unavailable.")
                    report.fatal = True

    structure = document.get("structure")
    ghosts = structure.get("ghost") if isinstance(structure, dict) else None
    if isinstance(ghosts, list) and any(ghost is True for ghost in ghosts):
        path = ("structure", "ghost")
        if "ghost-centers" not in declared:
            report.emit("missing-required-feature", path, "Ghost centers require a ghost-centers declaration.")
        if "feature:ghost-centers" not in report.capabilities and "ghost-centers" not in declared:
            report.emit("unsupported-feature", path, "Required feature 'ghost-centers' is unavailable.")
            report.fatal = True


def _valid_revision(value):
    return type(value) is int and value > 0 or (
        type(value) is float and isfinite(value) and value.is_integer() and value > 0
    )


def apply_extensions(document, report):
    _features(document, report)
    revisions = document.get("blockRevisions")
    if not isinstance(revisions, dict):
        revisions = {}
    for name, patterns in BLOCKS.items():
        paths = [path for pattern in patterns for path in _expand(document, pattern)]
        if not paths:
            continue
        revision = revisions.get(name)
        if name not in revisions:
            code, severity = "undeclared-block", "error"
            message = f"Declare a revision for {name!r}."
        elif _valid_revision(revision) and f"block:{name}@{int(revision)}" in report.capabilities:
            continue
        else:
            code, severity = "unsupported-block", "warning"
            message = f"Revision {revision!r} of {name!r} is unavailable."
        for path in paths:
            report.emit(code, path, message, severity=severity)
            report.skipped[path] = code
