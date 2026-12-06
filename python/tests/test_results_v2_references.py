"""Reference identity survives containment of the target."""

import json
from math import exp, pi, sqrt
from pathlib import Path
from time import perf_counter

import pytest

from vibemol.results import KIT_CAPABILITIES, check
from vibemol.results._containment import (
    INVARIANTS, _ANNOTATIONS, _INTERNAL, _STRUCTURAL, contain_references, contain_structure, invariant_failure,
)
from vibemol.results._extensions import apply_extensions
from vibemol.results._relations import Reference, validate_relations
from vibemol.results._report import Report
from vibemol.results._shape import validate_shape

ROOT = Path(__file__).resolve().parents[2]
SET = ("orbitals", "sets", 0)
PARTNER = ("orbitals", "sets", 1)
SPACE = ("orbitals", "spaces", 0)
SUBSPACE = SPACE + ("subspaces", 0)
SECTOR = ("sectors", 0)
STATE = ("states", 0)
SPECTRUM = ("orbitals", "spectra", 0)
EMBEDDING = ("orbitals", "embeddings", 0)
PROPERTY = ("properties", "entries")
ENERGY = STATE + ("energies", 1)

# Reference field, its owner, and its target. The table uses real paths
# produced by the relationship pass rather than constructing edges in tests.
REFERENCES = {
    "space-set": (SPACE + ("set",), SPACE, SET),
    "sector-space": (SECTOR + ("space",), SECTOR, SPACE),
    "limit-subspace": (SECTOR + ("limits", 0, "subspace"), SECTOR + ("limits", 0), SUBSPACE),
    "spectrum-space": (SPECTRUM + ("space",), SPECTRUM, SPACE),
    "spectrum-density": (SPECTRUM + ("density", "state"), SPECTRUM, STATE),
    "embedding-set": (EMBEDDING + ("set",), EMBEDDING, SET),
    "property-set": (PROPERTY + (0, "set"), PROPERTY + (0,), SET),
    "property-space": (PROPERTY + (0, "space"), PROPERTY + (0,), SPACE),
    "property-owned-state": (PROPERTY + (1, "state"), PROPERTY + (1,), STATE),
    "configurations-set": (STATE + ("configurations", "set"), STATE + ("configurations",), SET),
    "transition-state": (("transitions", 0, "from"), ("transitions", 0), STATE),
    "vibrations-state": (("vibrations", "state"), ("vibrations",), STATE),
    "probe-set": (("checks", "probes", "orbitals", 0, "set"), ("checks", "probes", "orbitals", 0), SET),
    "set-density": (SET + ("density", "state"), SET, STATE),
    "partner": (SET + ("partner",), SET, PARTNER),
    "stage": (ENERGY + ("stage",), ENERGY, ("stages", 0)),
    "state-sector": (STATE + ("sector",), STATE, SECTOR),
    "ensemble-member": (("stateAveraging", 0, "members", 0, "state"), ("stateAveraging", 0), STATE),
    "property-annotation": (PROPERTY + (2, "state"), PROPERTY + (2,), STATE),
    "energy": (STATE + ("displayEnergy",), STATE, ENERGY),
    "component": (ENERGY + ("components", 0), ENERGY, STATE + ("energies", 0)),
    "gradient-probe-state": (("checks", "gradientProbe", "state"), ("checks", "gradientProbe"), STATE),
}


@pytest.fixture(scope="module", autouse=True)
def timing(request):
    started = perf_counter()
    yield
    reporter = request.config.pluginmanager.get_plugin("terminalreporter")
    if reporter:
        reporter.write_line(f"Results v2 reference tests timing: {perf_counter() - started:.6f}s")


@pytest.fixture
def document():
    path = ROOT / "tests" / "fixtures" / "results" / "valid" / "structure.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc["version"] = 2
    doc["structure"]["masses"] = [1, 1]
    doc["blockRevisions"] = {
        "orbitals.embeddings": 1, "orbitals.spectra": 1, "properties.entries": 1, "states.configurations": 1,
    }
    doc["basis"] = {"conventions": {"primitives": "normalized"}, "shells": [
        {"atom": 0, "l": 0, "pure": True, "exponents": [1], "coefficients": [1]},
    ]}
    doc["stages"] = [{"id": "scf", "method": "Model"}]
    doc["orbitals"] = {
        "sets": [
            {"id": "a", "kind": "canonical", "spin": "alpha", "partner": "b", "density": {"state": 0},
             "coefficients": [[1]], "energies": [-1], "occupations": [1]},
            {"id": "b", "kind": "canonical", "spin": "beta", "partner": "a",
             "coefficients": [[1]], "energies": [-1], "occupations": [1]},
        ],
        "spaces": [{"id": "space", "set": "a", "type": "GAS",
                    "subspaces": [{"id": "active", "role": "active", "orbitals": [0]}]}],
        "embeddings": [{"id": "e", "method": "Model", "set": "a",
                        "fragments": [{"id": "f", "role": "embedded", "atoms": [0, 1]}]}],
        "spectra": [{"id": "s", "space": "space", "density": {"state": 0}, "occupations": [1]}],
    }
    doc["sectors"] = [{"id": "sector", "space": "space", "electrons": 1,
                       "limits": [{"subspace": "active", "minElectrons": 0, "maxElectrons": 1}]}]
    doc["states"] = [
        {"index": 0, "label": "S0", "energy": -1, "sector": "sector", "root": 0,
         "energies": [
             {"id": "part", "stage": "scf", "kind": "correction", "value": -1},
             {"id": "total", "stage": "scf", "kind": "total", "value": -1, "components": ["part"]},
         ],
         "displayEnergy": "total", "gradient": [[0, 0, 0], [0, 0, 0]], "gradientOf": "total",
         "configurations": {"set": "a", "rows": [0], "basis": "determinant", "entries": [{"occupation": "a", "weight": 1}],
                            "representedWeight": 1, "truncation": "only configuration"}},
        {"index": 1, "label": "S1", "energy": -0.5},
    ]
    doc["stateAveraging"] = [{"id": "sa", "members": [{"state": 0, "weight": 1}]}]
    doc["transitions"] = [{"from": 0, "to": 1, "dipole": [1, 0, 0], "oscillatorStrength": 1 / 3, "gap": {"value": 0.5}}]
    doc["vibrations"] = {"method": "Model", "state": 0, "energy": "total", "frequencies": [100],
                         "modes": [[[0, 0, -sqrt(0.5)], [0, 0, sqrt(0.5)]]]}
    doc["properties"] = {
        "entries": [
            {"property": "selection.score", "set": "a", "space": "space", "rows": [0], "values": [0.5], "measure": "Model"},
            {"property": "quadrupole.traceless", "state": 0, "values": [[0, 0, 0], [0, 0, 0], [0, 0, 0]]},
            {"property": "charges.mulliken", "state": 0, "values": [1, 0]},
        ],
    }
    # The origin lies 0.7 bohr from the center of the normalized s primitive.
    alpha, radius_squared = 1, 0.49
    amplitude = (2 * alpha / pi)**0.75 * exp(-alpha * radius_squared)
    doc["checks"] = {"probes": {"points": [[0, 0, 0]], "orbitals": [{"set": "a", "index": 0}], "values": [[amplitude]]},
                     "gradientProbe": {"state": 0, "direction": [1, 0, 0, 0, 0, 0], "step": 0.001, "energies": [-1, -1]}}
    return doc


def test_reference_cases_cover_the_containment_table():
    expected = _STRUCTURAL | _ANNOTATIONS | _INTERNAL
    assert set(REFERENCES) == expected, (set(REFERENCES), expected)


@pytest.mark.parametrize("kind", sorted(_STRUCTURAL | _ANNOTATIONS | _INTERNAL))
def test_rejected_target_still_resolves(document, kind):
    field, owner, target = REFERENCES[kind]
    report = Report(document, "strict", KIT_CAPABILITIES)
    apply_extensions(document, report)
    shape = validate_shape(document, report)
    cause = report.emit("invalid-value", target, "The target was rejected independently.")
    report.reject(target, cause)
    relations = validate_relations(document, shape)
    contain_references(relations)
    link = Reference(kind, owner, field, target)
    print(f"Expected link {link!r}. Relationships {relations.references!r}. Report {report.result()!r}.")
    assert link in relations.references
    assert report.diagnostics == [cause]
    if kind in _STRUCTURAL:
        assert report.rejected[owner] == cause
    else:
        assert report.usable(owner)
        assert field in report.dropped


def test_genuinely_missing_subspace_is_an_invalid_reference(document):
    document["sectors"][0]["limits"][0]["subspace"] = "absent"
    result = check(document)
    actual = [(item["code"], item["path"]) for item in result["diagnostics"]]
    expected = [("invalid-reference", "$.sectors[0].limits[0].subspace")]
    print(f"Expected {expected!r}. Actual {actual!r}.")
    assert actual == expected


def test_rejected_space_drops_sector_annotation_without_rejecting_state(document):
    document["orbitals"]["spaces"][0]["subspaces"][0]["orbitals"] = []
    report = Report(document, "strict", KIT_CAPABILITIES)
    apply_extensions(document, report)
    relations = validate_relations(document, validate_shape(document, report))
    contain_structure(relations)
    expected = [("invalid-space-partition", SPACE + ("subspaces",))]
    actual = [(item.code, item.path) for item in report.diagnostics]
    print(f"Expected {expected!r}. Actual {actual!r}. Dropped {report.dropped!r}.")
    assert actual == expected
    assert report.rejected[SECTOR].code == "invalid-space-partition"
    assert report.usable(STATE + ("energy",))
    assert STATE + ("sector",) in report.dropped


def test_rejected_ensemble_retains_set_and_drops_density(document):
    document["orbitals"]["sets"][0]["density"] = {"ensemble": "sa"}
    document["orbitals"]["spectra"][0]["density"] = {"ensemble": "sa"}
    report = Report(document, "strict", KIT_CAPABILITIES)
    apply_extensions(document, report)
    shape = validate_shape(document, report)
    target = ("stateAveraging", 0)
    cause = report.emit("invalid-value", target, "The ensemble was rejected independently.")
    report.reject(target, cause)
    relations = validate_relations(document, shape)
    contain_references(relations)
    set_density = SET + ("density", "ensemble")
    spectrum_density = SPECTRUM + ("density", "ensemble")
    print(f"Expected the ensemble to resolve at {set_density!r} and {spectrum_density!r}. "
          f"Relationships {relations.references!r}. Report {report.result()!r}.")
    assert Reference("set-density", SET, set_density, target) in relations.references
    assert Reference("spectrum-density", SPECTRUM, spectrum_density, target) in relations.references
    assert report.diagnostics == [cause]
    assert report.usable(SET)
    assert set_density in report.dropped
    assert report.rejected[SPECTRUM] == cause


def test_a_rejected_energy_record_is_distinct_from_an_absent_record(document):
    document["states"][0]["energies"][1]["kind"] = "absent-kind"
    result = check(document)
    actual = [(item["code"], item["path"]) for item in result["diagnostics"]]
    expected = [("invalid-energy-record", "$.states[0].energies[1].kind")]
    print(f"Expected {expected!r}. Report {result!r}.")
    assert actual == expected


def test_rejected_v1_state_keeps_its_reference_identity():
    path = ROOT / "tests" / "fixtures" / "results" / "valid" / "complete.json"
    original = json.loads(path.read_text(encoding="utf-8"))
    original["states"][0]["label"] = None
    result = check(original)
    actual = [(item["code"], item["path"]) for item in result["diagnostics"]]
    expected = [
        ("orbitals-not-orthonormal", "$.orbitals.sets[0].coefficients"),
        ("invalid-type", "$.states[0].label"),
    ]
    print(f"Expected {expected!r}. Report {result!r}.")
    assert actual == expected
    assert result["diagnostics"][0]["severity"] == "warning"
    assert "$.orbitals.sets[0].coefficients" not in {item["path"] for item in result["rejected"]}
    assert {"path": "$.states[0]", "code": "invalid-type"} in result["rejected"]
    assert {"path": "$.transitions[0]", "code": "invalid-type"} in result["rejected"]


@pytest.mark.parametrize("identifier", [name for name in INVARIANTS if name != "mode-norm"])
def test_legacy_invariant_dispositions_are_advisory(document, identifier):
    report = Report(document, "strict", KIT_CAPABILITIES)
    relations = validate_relations(document, validate_shape(document, report))
    path = SET + ("coefficients",)
    invariant_failure(relations, identifier, path, "Test advisory only.", owner=SET, version=1)
    contain_references(relations)
    result = report.result()
    assert result["conforms"]
    assert result["diagnostics"] == [{
        "code": INVARIANTS[identifier].code, "severity": "warning",
        "path": "$.orbitals.sets[0].coefficients", "message": "Test advisory only.",
    }]
    assert result["checks"] == [{
        "check": identifier, "path": "$.orbitals.sets[0].coefficients",
        "status": "inconsistent", "code": INVARIANTS[identifier].code,
    }]
    assert result["rejected"] == result["skipped"] == []
    assert not report.dropped
    assert report.usable(path)
