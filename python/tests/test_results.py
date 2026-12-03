"""Conformance of the Python validator to the shared results fixtures."""

import json
from pathlib import Path

import pytest

from vibemol.results import ResultsError, validate


_FIXTURES = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "results"
_UNKNOWN_WARNINGS = [
    {"code": "unknown-key", "path": "$.futureSection"},
    {"code": "unknown-key", "path": "$.source.reference"},
    {"code": "unknown-key", "path": "$.structure.atomLabels"},
]


@pytest.mark.parametrize("path", sorted((_FIXTURES / "valid").glob("*.json")), ids=lambda p: p.name)
def test_valid_results(path):
    doc = json.loads(path.read_text())
    before = json.dumps(doc)
    assert validate(doc) == {"warnings": _UNKNOWN_WARNINGS if path.name == "unknown-keys.json" else []}
    assert json.dumps(doc) == before


@pytest.mark.parametrize("path", sorted((_FIXTURES / "invalid").glob("*.json")), ids=lambda p: p.name)
def test_invalid_results(path):
    case = json.loads(path.read_text())
    with pytest.raises(ResultsError) as error:
        validate(case["document"])
    assert {"code": error.value.code, "path": error.value.path} == case["expected"]
