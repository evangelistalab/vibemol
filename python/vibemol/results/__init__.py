"""Validate and serialize VibeMol results documents."""

import json
from pathlib import Path
import warnings

from . import _v1
from ._containment import contain_references, contain_structure
from ._extensions import BROWSER_CAPABILITIES, BROWSER_CORE_CAPABILITIES, KIT_CAPABILITIES, apply_extensions
from ._invariants import Invariants
from ._relations import validate_legacy_relations, validate_relations
from ._report import Report
from ._shape import validate_legacy_shape, validate_shape
from ._v1 import _CONVENTIONS as _CONVENTIONS
from ._v1 import _UNITS as _UNITS
from ._v1 import ResultsError

__all__ = ["ResultsError", "validate", "check", "dumps", "save", "KIT_CAPABILITIES",
           "BROWSER_CORE_CAPABILITIES", "BROWSER_CAPABILITIES"]


def _version(doc):
    value = doc.get("version") if isinstance(doc, dict) else None
    return value if type(value) in (int, float) else None


def check(doc, *, mode="strict", capabilities=None):
    """Return the ordered diagnostic report for a results document (§14.2)."""
    if mode not in ("strict", "interactive"):
        raise ValueError("Expected mode 'strict' or 'interactive'.")
    report = Report(doc, mode, KIT_CAPABILITIES if capabilities is None else capabilities)
    version = _version(doc)
    if version == 1:
        shape, model = validate_legacy_shape(doc, report)
        relations = validate_legacy_relations(model, shape)
    else:
        if version == 2:
            apply_extensions(doc, report)
        relations = validate_relations(doc, validate_shape(doc, report))
    if not report.fatal:
        contain_structure(relations)
        Invariants(relations, version).run()
        contain_references(relations)
    return report.result()


def validate(doc):
    """Validate v1 with the shipped validator and v2 with the strict report."""
    if _version(doc) != 2:
        return _v1.validate(doc)
    result = check(doc)
    for item in result["diagnostics"]:
        if item["severity"] == "error":
            raise ResultsError(item["code"], item["path"], item["message"])
    return {"warnings": [{key: item[key] for key in ("code", "path", "message")}
                         for item in result["diagnostics"]]}


def dumps(doc):
    """Validate and serialize a results document with round-trippable floats."""
    if _version(doc) != 2:
        return _v1.dumps(doc)
    validate(doc)
    text = json.dumps(doc, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    if len(text.encode("utf-8")) > 25_000_000:
        warnings.warn("VibeMol results exceed the 25 MB interactive-use guideline.", stacklevel=2)
    return text


def save(doc, path):
    """Write a results document and return the path of the saved file."""
    if _version(doc) != 2:
        return _v1.save(doc, path)
    path = Path(path)
    if not path.name.endswith(".vibemol.json"):
        path = path.with_name(path.name + ".vibemol.json")
    path.write_text(dumps(doc) + "\n", encoding="utf-8")
    return path
