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

from vibemol.results import BROWSER_CORE_CAPABILITIES, KIT_CAPABILITIES, ResultsError, check, validate
from vibemol.results._containment import INVARIANTS, _ANNOTATIONS, _STRUCTURAL, _UNITS

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "tests" / "fixtures" / "results" / "v2"
SPEC = ROOT / "docs" / "formats" / "vibemol-results-v2.md"
CASES = sorted((CORPUS / "cases").glob("*.json"))
PROFILES = json.loads((CORPUS / "profiles.json").read_text(encoding="utf-8"))
AO_CODES = {"certificate-mismatch", "overlap-mismatch", "orbitals-not-orthonormal", "probe-coverage"}
DIAGNOSTIC_KEYS = ("severity", "code", "path")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _index(token, size, *, append=False):
    if token == "-" and append:
        return size
    if not re.fullmatch(r"0|[1-9][0-9]*", token):
        raise ValueError(f"Invalid array index {token!r}")
    index = int(token)
    if index > size or (index == size and not append):
        raise IndexError(index)
    return index


def _patch(document, operations):
    for operation in operations:
        name, path = operation["op"], operation["path"]
        if name not in {"add", "remove", "replace"}:
            raise ValueError(f"Unsupported corpus patch operation {name!r}")
        if path == "" and name in {"add", "replace"}:
            document = operation["value"]
            continue
        if not path.startswith("/"):
            raise ValueError(f"Invalid JSON Pointer {path!r}")
        tokens = [token.replace("~1", "/").replace("~0", "~") for token in path[1:].split("/")]
        parent = document
        for token in tokens[:-1]:
            parent = parent[_index(token, len(parent)) if isinstance(parent, list) else token]
        last = tokens[-1]
        if isinstance(parent, list):
            index = _index(last, len(parent), append=name == "add")
            if name == "add":
                parent.insert(index, operation["value"])
            elif name == "remove":
                del parent[index]
            else:
                parent[index] = operation["value"]
        elif name == "remove":
            del parent[last]
        elif name == "replace" and last not in parent:
            raise KeyError(path)
        else:
            parent[last] = operation["value"]
    return document


def _document(case):
    assert ("document" in case) != ("base" in case)
    base = case["document"] if "document" in case else read_json(CORPUS / case["base"])
    return _patch(base, case["patch"])


def _expected(case, profile):
    expected = case["expected"][profile]
    return case["expected"]["kit"] if expected == {"sameAs": "kit"} else expected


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
    assert interactive == {**actual, "mode": "interactive"}, (interactive, actual)
    assert actual["conforms"] == expected["conforms"]
    assert diagnostics == expected["diagnostics"]
    for field in ("rejected", "skipped"):
        assert _pairs(actual[field]) == _pairs(expected[field])
    for wanted in expected["checks"]:
        actual_entries = [{key: item[key] for key in ("check", "path", "status", "reason") if key in item}
                          for item in actual["checks"]]
        assert wanted in actual_entries, (wanted, actual_entries)


def test_profiles_and_spec_coverage():
    expected_profiles = {"kit": KIT_CAPABILITIES, "browser-core": BROWSER_CORE_CAPABILITIES}
    assert PROFILES == expected_profiles, (PROFILES, expected_profiles)
    spec = SPEC.read_text(encoding="utf-8")
    invariants = spec.split("**Check identifiers.**", 1)[1].split("For v1 documents", 1)[0]
    required_checks = set(re.findall(r"^\d+\. `([a-z-]+)`", invariants, re.MULTILINE))
    vocabulary = spec.split("### 14.5 Codes", 1)[1].split("The codes shared with v1", 1)[0]
    required_codes = set(re.findall(r"`([a-z][a-z-]+)`", vocabulary)) - AO_CODES - {"invalid-json"}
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
