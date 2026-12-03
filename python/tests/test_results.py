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


def test_save_and_dumps_round_trip_exactly(tmp_path):
    from math import nextafter

    from vibemol.results import dumps, save

    doc = json.loads((_FIXTURES / "valid" / "complete.json").read_text())
    doc["states"][0]["energy"] = nextafter(-1.0, 0.0)
    text = dumps(doc)
    assert json.loads(text) == doc
    path = save(doc, tmp_path / "hydrogen")
    assert path == tmp_path / "hydrogen.vibemol.json"
    assert path.read_text() == text + "\n"
    assert json.loads(path.read_text()) == doc


def test_dumps_refuses_non_finite_numbers():
    from vibemol.results import dumps

    doc = json.loads((_FIXTURES / "valid" / "structure.json").read_text())
    doc["structure"]["coordinates"][0][0] = float("nan")
    with pytest.raises(ResultsError) as error:
        dumps(doc)
    assert error.value.code == "non-finite"
    assert error.value.path == "$.structure.coordinates[0][0]"
    doc["structure"]["coordinates"][0][0] = 0
    doc["futureData"] = float("inf")
    with pytest.raises(ValueError, match="Out of range float values"):
        dumps(doc)
