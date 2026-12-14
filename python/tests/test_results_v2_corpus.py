"""Run the portable Results v2 cases and pin the specification coverage."""

from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys
from textwrap import dedent
from time import perf_counter

import pytest

from vibemol.results import BROWSER_CAPABILITIES, BROWSER_CORE_CAPABILITIES, KIT_CAPABILITIES, ResultsError, check, validate
from vibemol.results._containment import INVARIANTS, _ANNOTATIONS, _STRUCTURAL, _UNITS
from tools.fixtures import make_results_v2_mutations as mutation_fixtures
from tools.fixtures.make_results_v2_browser_reports import OUTPUTS, browser_reports, case_document, read_json

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "tests" / "fixtures" / "results" / "v2"
SPEC = ROOT / "docs" / "formats" / "vibemol-results-v2.md"
CASES = sorted((CORPUS / "cases").glob("*.json"))
PROFILES = json.loads((CORPUS / "profiles.json").read_text(encoding="utf-8"))
DIAGNOSTIC_KEYS = ("severity", "code", "path")


def _document(case):
    return case_document(case, CORPUS)


@pytest.mark.parametrize("profile", OUTPUTS)
def test_browser_differential_fixture(profile):
    expected = read_json(OUTPUTS[profile])
    actual = browser_reports(profile, CORPUS)
    assert set(actual) == set(expected)
    for name, report in actual.items():
        assert report == expected[name], (name, report, expected[name])


def _expected(case, profile):
    seen = set()
    while profile not in seen:
        seen.add(profile)
        expected = case["expected"][profile]
        if set(expected) != {"sameAs"}:
            return expected
        profile = expected["sameAs"]
    raise ValueError(f"Cyclic profile expectation: {profile!r}")


def _pairs(items):
    pairs = Counter((item["path"], item["code"]) for item in items)
    assert all(count == 1 for count in pairs.values()), pairs
    return set(pairs)


@pytest.fixture(scope="module", autouse=True)
def timings(request):
    started = perf_counter()
    elapsed = {}
    yield elapsed
    reporter = request.config.pluginmanager.get_plugin("terminalreporter")
    if reporter and elapsed:
        slowest, maximum = max(elapsed.items(), key=lambda sample: sample[1])
        reporter.write_line(
            f"Results v2 timing: {len(elapsed)} case/profile tests, slowest {slowest} "
            f"{maximum:.6f}s, new test file {perf_counter() - started:.6f}s"
        )


@pytest.mark.parametrize("path", CASES, ids=lambda path: path.stem)
@pytest.mark.parametrize("profile", PROFILES)
def test_corpus_case(path, profile, timings):
    started = perf_counter()
    case = read_json(path)
    assert set(case["expected"]) == set(PROFILES), case["expected"]
    document = _document(case)
    expected = _expected(case, profile)
    actual = check(document, capabilities=PROFILES[profile])
    interactive = check(document, mode="interactive", capabilities=PROFILES[profile])
    elapsed = perf_counter() - started
    timings[f"{profile}/{path.stem}"] = elapsed
    diagnostics = [{key: entry[key] for key in DIAGNOSTIC_KEYS} for entry in actual["diagnostics"]]
    print(json.dumps({"case": path.stem, "profile": profile, "seconds": elapsed, "actual": actual,
                      "expected": expected}, allow_nan=False))
    assert elapsed < 5, (path.stem, profile, elapsed, 5)
    assert json.dumps(interactive) == json.dumps({**actual, "mode": "interactive"}), (interactive, actual)
    assert actual["conforms"] == expected["conforms"]
    assert diagnostics == expected["diagnostics"]
    for field in ("rejected", "skipped"):
        assert _pairs(actual[field]) == _pairs(expected[field])
    for wanted in expected["checks"]:
        actual_entries = [{key: item[key] for key in ("check", "path", "status", "reason") if key in item}
                          for item in actual["checks"]]
        assert wanted in actual_entries, (wanted, actual_entries)


def test_profiles_and_spec_coverage():
    expected_profiles = {"kit": KIT_CAPABILITIES, "browser-core": BROWSER_CORE_CAPABILITIES,
                         "browser": BROWSER_CAPABILITIES}
    assert PROFILES == expected_profiles, (PROFILES, expected_profiles)
    spec = SPEC.read_text(encoding="utf-8")
    invariants = spec.split("**Check identifiers.**", 1)[1].split("For v1 documents", 1)[0]
    required_checks = set(re.findall(r"^\d+\. `([a-z-]+)`", invariants, re.MULTILINE))
    vocabulary = spec.split("### 14.5 Codes", 1)[1].split("The codes shared with v1", 1)[0]
    required_codes = set(re.findall(r"`([a-z][a-z-]+)`", vocabulary)) - {"invalid-json"}
    covered_codes, covered_checks = set(), set()
    for path in CASES:
        case = read_json(path)
        for profile in PROFILES:
            expected = _expected(case, profile)
            covered_codes.update(item["code"] for item in expected["diagnostics"])
            covered_checks.update(item["check"] for item in expected["checks"])
    print(f"Required codes {len(required_codes)}, covered {len(covered_codes)}. "
          f"Required checks {len(required_checks)}, covered {len(covered_checks)}.")
    assert covered_codes == required_codes, (sorted(required_codes - covered_codes), sorted(covered_codes - required_codes))
    assert covered_checks == required_checks, (sorted(required_checks - covered_checks), sorted(covered_checks - required_checks))


def test_import_and_v1_results_without_widget_or_numpy():
    script = dedent("""\
        import importlib.abc
        import json
        from pathlib import Path
        import runpy
        import sys

        attempted = []

        class BlockOptionalPackages(importlib.abc.MetaPathFinder):
            def find_spec(self, fullname, path=None, target=None):
                if fullname == 'vibemol.widget' or fullname.split('.')[0] in {
                    'anywidget', 'forte2', 'numpy', 'traitlets'
                }:
                    attempted.append(fullname)
                    raise ModuleNotFoundError(fullname, name=fullname)

        sys.meta_path.insert(0, BlockOptionalPackages())
        import vibemol
        from vibemol import results

        fixtures = sorted(Path(sys.argv[1]).glob("*.json"))
        assert fixtures
        for path in fixtures:
            document = json.loads(path.read_text(encoding="utf-8"))
            results.validate(document)
            assert json.loads(results.dumps(document)) == document, path.name
        minimal = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
        assert results.check(minimal)["conforms"]
        sys.argv = ["vibemol.results", "check", str(Path(sys.argv[1]) / "structure.json"), "--json"]
        try:
            runpy.run_module("vibemol.results", run_name="__main__", alter_sys=True)
        except SystemExit as error:
            assert error.code == 0, error.code
        else:
            raise AssertionError("The CLI did not report an exit code.")
        print(f"Checked {len(fixtures)} v1 fixtures, the v1 CLI and a structural v2 document. "
              f"Import attempts: {attempted!r}")
        assert attempted == [], attempted
    """)
    v1 = CORPUS.parent / "valid"
    minimal = CORPUS / "documents" / "minimal.vibemol.json"
    process = subprocess.run(
        [sys.executable, "-c", script, str(v1), str(minimal)],
        capture_output=True, text=True, check=False, timeout=20,
    )
    print(process.stdout, process.stderr)
    assert process.returncode == 0, (process.returncode, process.stdout, process.stderr)


def test_containment_table_lists_the_spec_units_references_and_dispositions():
    assert set(_UNITS) == {
        ("orbitals", "sets", int), ("stages", int), ("orbitals", "spaces", int), ("sectors", int),
        ("orbitals", "embeddings", int), ("orbitals", "spectra", int), ("states", int),
        ("stateAveraging", int), ("transitions", int), ("properties", "entries", int),
        ("states", int, "configurations"), ("vibrations",),
    }
    assert _STRUCTURAL == {
        "space-set", "sector-space", "limit-subspace", "spectrum-space", "spectrum-density",
        "embedding-set", "property-set", "property-space", "property-owned-state", "configurations-set",
        "transition-state", "vibrations-state", "probe-set",
    }
    assert _ANNOTATIONS == {
        "set-density", "partner", "stage", "state-sector", "ensemble-member", "property-annotation", "energy",
    }
    spec = SPEC.read_text(encoding="utf-8")
    invariant_rows = spec.split("### 14.3 Invariants", 1)[1].split("**How the tolerances are measured.**", 1)[0]
    rows = [line for line in invariant_rows.splitlines() if re.search(r"\| (?:error|warning)(?: \(| \|)", line)]
    expected_effects = (
        "inconsistent", "inconsistent", "inconsistent", "coefficients", "basis", "field", "inconsistent",
        "inconsistent", "inconsistent", "field", "field", "field", "retain", "retain", "coefficients",
        "unit", "field", "inconsistent", "paired-sector", "inconsistent", "inconsistent", "unit", "unit",
        "unit", "unit", "inconsistent", "retain", "retain", "retain",
    )
    expected = []
    for row, effect in zip(rows, expected_effects, strict=True):
        columns = re.split(r"(?<!\\)\|", row)
        severity = columns[3].split()[0]
        code = re.search(r"`([a-z-]+)`", columns[4]).group(1)
        expected.append((code, severity, effect))
    actual = [(entry.code, entry.severity, entry.effect) for entry in INVARIANTS.values()]
    assert actual == expected, (actual, expected)


def test_cli_and_public_wrappers(tmp_path):
    source = CORPUS / "documents" / "core.vibemol.json"
    document = read_json(source)
    original = json.dumps(document)
    first = check(document)
    assert json.dumps(first) == json.dumps(check(document)), first
    assert json.dumps(document) == original
    assert validate(document) == {"warnings": []}

    def cli(path, *args, status):
        command = [sys.executable, "-m", "vibemol.results", "check", str(path), "--json", *args]
        result = subprocess.run(command, capture_output=True, text=True, check=False, timeout=20)
        print(result.stdout, result.stderr)
        assert result.returncode == status, (result.returncode, status, result.stdout, result.stderr)
        return json.loads(result.stdout)

    assert cli(source, status=0) == first
    assert cli(source, "--profile", "browser-core", "--interactive", status=0) == check(
        document, mode="interactive", capabilities=BROWSER_CORE_CAPABILITIES,
    )
    analysis = CORPUS / "documents" / "analysis.vibemol.json"
    assert cli(analysis, "--profile", "browser", status=0) == check(
        read_json(analysis), capabilities=BROWSER_CAPABILITIES,
    )
    warning = tmp_path / "warning.json"
    document["future"] = 0
    warning.write_text(json.dumps(document), encoding="utf-8")
    assert cli(warning, status=0) == cli(warning, "--strict", status=1)
    assert [item["code"] for item in validate(document)["warnings"]] == ["unknown-key"]

    error = tmp_path / "error.json"
    document["version"] = 3
    error.write_text(json.dumps(document), encoding="utf-8")
    assert cli(error, status=1) == check(document)
    with pytest.raises(ResultsError) as raised:
        validate(document)
    assert (raised.value.code, raised.value.path) == ("unsupported-version", "$.version")
    invalid = tmp_path / "invalid.json"
    invalid.write_text("{", encoding="utf-8")
    for path in (invalid, tmp_path / "missing.json"):
        result = cli(path, "--interactive", status=1)
        assert not result["conforms"]
        assert [(item["severity"], item["code"], item["path"]) for item in result["diagnostics"]] == [
            ("error", "invalid-json", "$"),
        ], result


def test_general_solid_harmonics_through_l7():
    from math import fsum, prod

    from vibemol.results._conventions import pure_labels
    from vibemol.results._harmonics import solid_polynomials

    reference = read_json(CORPUS / "references" / "solid_harmonics.json")
    point = reference["pointBohr"]
    assert reference["lmax"] == 7
    for l in range(reference["lmax"] + 1):
        errors = {}
        for label, polynomial in zip(pure_labels(l), solid_polynomials(l)):
            value = fsum(coefficient * prod(coord**n for coord, n in zip(point, powers))
                         for powers, coefficient in polynomial)
            errors[label] = abs(value - reference["values"][str(l)][label])
        print(f"Solid harmonics l={l}: {errors}")
        assert max(errors.values()) <= 1e-14, (l, errors)


@pytest.mark.parametrize("l", range(13))
def test_normalized_pure_primitive_overlap(l):
    import numpy as np

    from vibemol.results._evaluate import Shell
    from vibemol.results._overlap import shell_overlap

    record = {"atom": 0, "l": l, "pure": True, "exponents": [0.42], "coefficients": [1.0]}
    shell = Shell.from_record(record, [(0.1, -0.2, 0.3)])
    deviation = np.max(np.abs(shell_overlap(shell, shell) - np.eye(2 * l + 1)))
    print(f"Pure primitive l={l}: max |S-I| = {deviation:.6e}")
    assert deviation <= 1e-12, (l, deviation)


@pytest.mark.parametrize("name", ("pure-with-l7", "cartesian-axial-molden-d"))
def test_pyscf_overlap_reference(name):
    import numpy as np

    from vibemol.results._evaluate import AOConvention, Shell
    from vibemol.results._overlap import basis_overlap

    reference = read_json(CORPUS / "references" / "pyscf_overlap.json")["cases"][name]
    records = reference["shells"]
    shells = [Shell.from_record(shell, reference["positions"]) for shell in records]
    conventions = AOConvention.from_records(records, reference["conventions"])
    expected = conventions.overlap(reference["lower"])
    actual = basis_overlap(shells)
    deviation = np.abs(actual - expected)
    where = np.unravel_index(np.argmax(deviation), deviation.shape)
    print(f"Overlap {name}: max difference = {deviation[where]:.6e} at {where}, "
          f"kit = {actual[where]:.16g}, PySCF = {expected[where]:.16g}")
    assert deviation[where] <= 1e-12, (name, where, actual[where], expected[where])


def test_signed_cartesian_axial_order_in_both_spin_blocks():
    import numpy as np

    from vibemol.results._evaluate import AOConvention

    convention = AOConvention.from_records(
        [{"l": 2, "pure": False}],
        {"cartesianNormalization": "axial", "cartesianOrder": {"2": ["xx", "yy", "zz", "-xy", "xz", "yz"]}},
    )
    declared = [1, 2, 3, 4, 5, 6]
    root_three = np.sqrt(3)
    expected = np.array([1, -4 / root_three, 5 / root_three, 2, 6 / root_three, 3])
    actual = convention.coefficients([declared + [-value for value in declared]])[0]
    print(f"Signed axial coefficient conversion: {actual}, expected {np.r_[expected, -expected]}")
    np.testing.assert_allclose(actual, np.r_[expected, -expected], rtol=0, atol=1e-15)


def test_contraction_renormalization_preserves_near_unit_input():
    from vibemol.results._evaluate import normalized_contraction

    coefficient = 1 + 5e-11
    assert normalized_contraction(7, [0.42], [coefficient]) == (coefficient,)
    assert normalized_contraction(7, [0.42], [-2]) == (-1,)


def test_spinor_beta_failure_does_not_depend_on_alpha_amplitude():
    case = read_json(CORPUS / "cases" / "spinor-beta-certificate-mismatch.json")
    original = read_json(CORPUS / case["base"])
    perturbed = _document(case)
    before = original["orbitals"]["sets"][0]
    after = perturbed["orbitals"]["sets"][0]
    row = int(case["patch"][0]["path"].split("/")[-2])
    nbf = len(before["coefficients"][row]) // 2
    assert before["coefficients"][row][:nbf] == after["coefficients"][row][:nbf]
    assert before["coefficientsImag"] == after["coefficientsImag"]

    probe = original["checks"]["probes"]
    measured = next(values for orbital, values in zip(probe["orbitals"], probe["values"]) if orbital["index"] == row)
    diagnostic = next(item for item in check(perturbed)["diagnostics"] if item["code"] == "certificate-mismatch")
    location = re.search(r"orbital (\d+), point (\d+), component (alpha|beta)", diagnostic["message"])
    assert location is not None, diagnostic
    failed_row, point, component = location.groups()
    alpha = complex(*measured[int(point)][:2])
    beta = complex(*measured[int(point)][2:])
    print(f"Spinor beta perturbation: alpha={alpha}, beta={beta}, diagnostic={diagnostic}")
    assert int(failed_row) == row
    assert component == "beta"
    assert abs(alpha) > abs(beta)


def test_adjacent_example_remains_unchanged_and_verifies_applicable_checks():
    example = SPEC.with_name("vibemol-results-v2-example.vibemol.json")
    fixture = CORPUS / "documents" / "water-scf-example.vibemol.json"
    assert fixture.read_bytes() == example.read_bytes()
    report = check(read_json(fixture))
    assert report["conforms"] and not report["diagnostics"], report
    assert [item for item in report["checks"] if item["status"] != "verified"] == [{
        "check": "ao-overlap", "path": "$.checks.aoOverlap", "status": "unverified", "reason": "missing-input",
    }]

@pytest.fixture(scope="module")
def mutations():
    documents = mutation_fixtures.bases()
    recipes = mutation_fixtures.select_recipes(documents)
    assert mutation_fixtures.RECIPES_PATH.read_text(encoding="utf-8") == mutation_fixtures.serialized(recipes)
    fingerprints = read_json(mutation_fixtures.REPORTS_PATH)
    assert {item["id"] for item in recipes} == set(fingerprints["reports"])
    return documents, recipes, fingerprints


def test_mutated_document_digests(mutations):
    documents, recipes, fingerprints = mutations
    expected = fingerprints["documents"]
    assert len(expected) == 10
    by_id = {recipe["id"]: recipe for recipe in recipes}
    for identity, fingerprint in expected.items():
        recipe = by_id[identity]
        document = mutation_fixtures.apply(documents[recipe["base"]], recipe)
        assert mutation_fixtures.document_digest(document) == fingerprint, identity


def test_mutation_reports(mutations, request):
    documents, recipes, fingerprints = mutations
    report_path = re.compile(r"\$(?:\.[A-Za-z_][\w-]*|\[(?:0|[1-9]\d*)\])*")
    started = perf_counter()
    for recipe in recipes:
        identity = recipe["id"]
        document = mutation_fixtures.apply(documents[recipe["base"]], recipe)
        expected = fingerprints["reports"][identity]
        assert set(expected) == set(OUTPUTS), identity
        for profile, capabilities in PROFILES.items():
            context = (identity, profile)
            try:
                strict = check(document, capabilities=capabilities)
                interactive = check(document, mode="interactive", capabilities=capabilities)
            except Exception as failure:
                raise AssertionError(f"Validation raised for {identity} under {profile}.") from failure
            assert strict["conforms"] == all(item["severity"] != "error" for item in strict["diagnostics"]), context
            assert json.dumps(interactive) == json.dumps({**strict, "mode": "interactive"}), context
            for field in ("rejected", "skipped"):
                paths = [row["path"] for row in strict[field]]
                assert len(set(paths)) == len(paths), (context, field, paths)
                assert all(report_path.fullmatch(path) for path in paths), (context, field, paths)
            if profile in expected:
                assert mutation_fixtures.report_digest(strict) == expected[profile], context
    reporter = request.config.pluginmanager.get_plugin("terminalreporter")
    if reporter:
        reporter.write_line(f"Results v2 mutations: {len(recipes)} recipes, three profiles and both modes, "
                            f"{perf_counter() - started:.3f} s")
