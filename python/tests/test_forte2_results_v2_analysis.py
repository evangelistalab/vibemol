"""Analysis exports compared with values from the published Forte2 package."""

from functools import cache, partial
from importlib import import_module
import json
from pathlib import Path

import pytest

from vibemol.forte2 import results
from vibemol.results import check


pytestmark = [pytest.mark.forte2, pytest.mark.usefixtures("forte2_package")]


@pytest.fixture(scope="session")
def h2_analysis_reference(forte2_package):
    from tools.fixtures.make_results_v2_forte2 import hydrogen_analysis_reference

    return hydrogen_analysis_reference()


@pytest.fixture(scope="session")
def h2_analysis(h2_analysis_reference):
    from tools.fixtures.make_results_v2_forte2 import hydrogen_analysis

    return cache(partial(hydrogen_analysis, h2_analysis_reference))


@pytest.fixture(scope="session")
def analysis_water(forte2_package):
    from tools.fixtures.make_results_v2_forte2 import water_analysis

    return water_analysis()


def _export(method, **options):
    return results(method, version=2, gradients=False, dipoles=False, **options)


@pytest.mark.parametrize("nroots", [1, 2])
def test_spectra_use_only_the_published_occupations(h2_analysis, nroots):
    import numpy as np

    method = h2_analysis(nroots=nroots)
    solver = method.ci_solver
    plain = _export(method)
    assert "spectra" not in plain["orbitals"] and "blockRevisions" not in plain
    document = _export(method, analysis=("spectra",))
    assert document["blockRevisions"] == {"orbitals.spectra": 1}
    assert document["stateAveraging"] == plain["stateAveraging"]
    spectra = document["orbitals"]["spectra"]
    for index, spectrum in enumerate(spectra[:nroots]):
        assert spectrum["density"] == {"state": index}
        assert spectrum["space"] == document["orbitals"]["spaces"][0]["id"]
        assert spectrum["stage"] == "ci"
        np.testing.assert_array_equal(spectrum["occupations"], solver.nat_occs[:, index])
    if nroots == 1:
        assert solver.nat_occs_avg is None
        assert len(spectra) == 1
        assert document["stateAveraging"][0]["members"] == [{"state": 0, "weight": 1.0}]
    else:
        average, = spectra[nroots:]
        assert average["density"] == {"ensemble": document["stateAveraging"][0]["id"]}
        np.testing.assert_array_equal(average["occupations"], solver.nat_occs_avg)
    report = check(document)
    assert report["conforms"] and not report["diagnostics"], report


def test_configurations_use_the_received_determinants(h2_analysis, monkeypatch):
    method = h2_analysis(nroots=2)
    solver = method.ci_solver
    original = solver.get_top_determinants
    observed = []

    def record(n):
        rows = original(n)
        observed.extend(rows)
        return rows

    monkeypatch.setattr(solver, "get_top_determinants", record)
    document = _export(method, roots=[1], orbital_rows="active", analysis=("configurations",))
    assert document["blockRevisions"] == {"states.configurations": 1}
    state, = document["states"]
    configurations = state["configurations"]
    assert len(observed) == 2 and state["index"] == 1
    assert configurations["rows"] == list(range(10))
    assert configurations["set"] == document["orbitals"]["sets"][0]["id"]
    for entry, (determinant, coefficient) in zip(configurations["entries"], observed[1], strict=True):
        assert entry == {"occupation": determinant.str(10)[1:-1],
                         "weight": abs(coefficient)**2, "coefficient": coefficient}
    assert check(document)["conforms"]


def _record_charges(monkeypatch, module_name, function):
    module = import_module(module_name)
    original = getattr(module, function)
    received = []

    def capture(*args):
        populations, charges = original(*args)
        received.append(charges.copy())
        return populations, charges

    monkeypatch.setattr(module, function, capture)
    return received


def test_water_properties_use_received_charges_and_quadrupole(analysis_water, monkeypatch, record_forte2_array):
    import numpy as np

    mulliken = _record_charges(monkeypatch, "forte2.props", "mulliken_population")
    iao = _record_charges(monkeypatch, "forte2.props.props", "iao_partial_charge")
    quadrupole = record_forte2_array(import_module("forte2.props"), "get_1e_property")
    document = _export(analysis_water, analysis=("charges", "quadrupole"))
    assert document["blockRevisions"] == {"properties.entries": 1}
    entries = document["properties"]["entries"]
    assert [entry["property"] for entry in entries] == ["charges.mulliken", "charges.iao", "quadrupole.traceless"]
    for entry, expected in zip(entries, (*mulliken, *iao, quadrupole[None]), strict=True):
        assert entry["state"] == 0 and entry["stage"] == "rhf"
        np.testing.assert_array_equal(entry["values"], expected)
    assert check(document)["conforms"]

    only_quadrupole = _export(analysis_water, analysis=("quadrupole",))
    assert [item["property"] for item in only_quadrupole["properties"]["entries"]] == ["quadrupole.traceless"]
    only_charges = _export(analysis_water, analysis=("charges",))
    assert [item["property"] for item in only_charges["properties"]["entries"]] == ["charges.mulliken", "charges.iao"]


def test_water_quadrupole_rotates_with_the_geometry(analysis_water):
    import numpy as np
    from forte2.base_classes.rebuild import rebuild_method_chain

    rotation = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1]])
    reference = _export(analysis_water, analysis=("quadrupole",))
    system = analysis_water.system
    rotated = system.with_geometry(system.atomic_positions @ rotation.T, unit="bohr")
    method = rebuild_method_chain(analysis_water, rotated).run()
    document = _export(method, analysis=("quadrupole",))
    expected = rotation @ np.asarray(reference["properties"]["entries"][0]["values"]) @ rotation.T
    np.testing.assert_allclose(document["properties"]["entries"][0]["values"], expected, atol=1e-8, rtol=0)


def test_correlation_writes_two_certified_sets_and_matches_forte2(h2_analysis, monkeypatch):
    import numpy as np

    module = import_module("forte2.props.mutual_correlation")
    original = module.MutualCorrelationAnalysis
    received = []

    def capture(*args, **kwargs):
        analysis = original(*args, **kwargs)
        received.append((analysis.total_correlation, analysis.M1.copy(), analysis.M2.copy()))
        optimize = analysis.optimize_orbitals

        def capture_optimization(*args, **kwargs):
            rotation = optimize(*args, **kwargs)
            received.append((analysis.total_correlation, analysis.M1.copy(), analysis.M2.copy()))
            return rotation

        analysis.optimize_orbitals = capture_optimization
        return analysis

    monkeypatch.setattr(module, "MutualCorrelationAnalysis", capture)
    method = h2_analysis(nroots=1)
    document = _export(method, analysis=("correlation",))
    assert document["blockRevisions"] == {"properties.entries": 1}
    first, second = document["orbitals"]["sets"]
    entries = document["properties"]["entries"]
    for orbital, trio, values, pair_01 in zip(
        (first, second), (entries[:3], entries[3:]), received, (0.416025017, 0.511668631), strict=True,
    ):
        assert [entry["property"] for entry in trio] == ["correlation.total", "correlation.orbital", "correlation.pair"]
        for entry, value in zip(trio, values, strict=True):
            assert entry["set"] == orbital["id"] and entry["rows"] == list(range(10))
            assert entry["measure"] == "cumulant-norm-v1"
            np.testing.assert_array_equal(entry["values"], value)
        assert trio[0]["values"] == pytest.approx(0.512615148, abs=1e-8, rel=0)
        assert trio[2]["values"][0][1] == pytest.approx(pair_01, abs=1e-8, rel=0)
    report = check(document)
    assert report["conforms"] and not report["diagnostics"], report


def test_export_rejects_transposed_correlation_rotation(h2_analysis, monkeypatch):
    from forte2.props.mutual_correlation import MutualCorrelationAnalysis

    original = MutualCorrelationAnalysis.optimize_orbitals

    def transpose(self, **options):
        return original(self, **options).T

    monkeypatch.setattr(MutualCorrelationAnalysis, "optimize_orbitals", transpose)
    with pytest.raises(ValueError, match=r"Correlation orientation for max-correlated-0: M2"):
        _export(h2_analysis(nroots=1), analysis=("correlation",))


def test_cyclopropene_notebook_compares_the_states(cyclopropene, capsys):
    import numpy as np
    from vibemol import forte2 as vmf

    method, _ = cyclopropene
    notebook = Path(__file__).resolve().parents[1] / "examples/forte2_cyclopropene.ipynb"
    cell, = [cell for cell in json.loads(notebook.read_text())["cells"] if cell["id"] == "analysis"]
    namespace = {"mc": method, "np": np, "vmf": vmf}
    exec(compile("".join(cell["source"]), str(notebook), "exec"), namespace)
    document = namespace["results"]
    read = namespace["state_property"]
    report = check(document)
    assert report["conforms"], report
    assert {item["code"] for item in report["diagnostics"]} == {"charge-sum-mismatch"}, report
    leading, other = document["states"][1]["configurations"]["entries"][:2]
    assert {leading["occupation"], other["occupation"]} == {"2ab", "2ba"}
    assert leading["weight"] == pytest.approx(other["weight"], abs=1e-10)
    np.testing.assert_allclose(document["orbitals"]["spectra"][1]["occupations"], [2, 1, 1], atol=1e-6)
    # Exact for two electrons in an open-shell singlet.
    assert float(read("correlation.total", 1)) == pytest.approx(7 / 8, abs=1e-6)
    shift = read("charges.mulliken", 1) - read("charges.mulliken", 0)
    assert shift[namespace["methylene"]].sum() == pytest.approx(0.307, abs=2e-3)
    assert shift[namespace["alkene"]].sum() == pytest.approx(-0.307, abs=2e-3)
    assert "MO 11 and MO 12: 0.729" in capsys.readouterr().out
