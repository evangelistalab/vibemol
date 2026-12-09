"""Results v2 conformance on the published Forte2 package."""

from math import exp, fsum, pi, prod
import json
from pathlib import Path

import pytest

from vibemol import __version__
from vibemol.forte2 import _basis_shells, results

pytestmark = [pytest.mark.forte2, pytest.mark.usefixtures("forte2_package")]


def test_v2_basis_refuses_cartesian_shells(forte2_package, tmp_path):
    system = forte2_package.System(
        xyz="O 0 0 0.1173\nH 0 0.7572 -0.4692\nH 0 -0.7572 -0.4692",
        basis_set="6-31G**",
        auxiliary_basis_set="def2-universal-jkfit",
    )
    filename = tmp_path / "water"
    system.save(str(filename))
    path = filename.with_suffix(".json")
    payload = json.loads(path.read_text(encoding="utf-8"))
    d_shell, = [shell for shell in payload["basis_data"]["shells"] if shell["l"] == 2]
    d_shell["is_pure"] = False
    path.write_text(json.dumps(payload), encoding="utf-8")
    cartesian = forte2_package.System.load(str(filename))

    assert (system.nbf, cartesian.nbf) == (24, 25)
    assert all(shell["pure"] for shell in _basis_shells(system, require_pure=True))
    assert any(not shell["pure"] for shell in _basis_shells(cartesian))
    reason = (
        r"Forte2 2026\.12\.3 cannot use Cartesian shells in an SCF or evaluate them at points, "
        r"so the results v2 document could not be certified\."
    )
    with pytest.raises(NotImplementedError, match=reason):
        _basis_shells(cartesian, require_pure=True)
    method = forte2_package.RHF(charge=0)(cartesian)
    with pytest.raises(NotImplementedError, match=reason):
        results(method, version=2, probes=False)


def test_default_results_has_a_conformant_v2_certificate(small_forte2_scf):
    from vibemol.results import check

    method = small_forte2_scf("RHF")
    document = results(method, gradients=False, dipoles=False)
    assert document["version"] == 2
    assert document["source"]["producer"] == f"vibemol-widget {__version__}"
    report = check(document)
    assert report["conforms"] and not report["diagnostics"], report
    checks = {item["check"]: item["status"] for item in report["checks"]}
    assert {name: checks.get(name) for name in ("ao-overlap", "orthonormality", "probes")} == {
        "ao-overlap": "verified", "orthonormality": "verified", "probes": "verified",
    }, report


def _v2(method, **options):
    from vibemol.results import check

    document = results(method, version=2, **options)
    report = check(document)
    assert report["conforms"] and not report["diagnostics"], report
    assert not report["rejected"] and not report["skipped"], report
    return document


def _point_key(points):
    return tuple(map(tuple, points))


@pytest.fixture
def certificate_arrays(record_forte2_array):
    from importlib import import_module
    from forte2.lib import ints

    integrals = import_module("forte2.integrals")
    overlaps = record_forte2_array(integrals, "overlap")
    basis_values = record_forte2_array(ints, "basis_at_points", key=lambda _basis, points: _point_key(points))
    return overlaps, basis_values


def _record_displaced_scf(monkeypatch):
    from forte2.base_classes import rebuild

    original = rebuild.rebuild_method_chain
    evaluations = []

    def capture(method, system):
        rebuilt = original(method, system)
        run = rebuilt.run

        def run_and_record():
            result = run()
            evaluations.append((system.atomic_positions.copy(), result.E))
            return result

        monkeypatch.setattr(rebuilt, "run", run_and_record)
        return rebuilt

    monkeypatch.setattr(rebuild, "rebuild_method_chain", capture)
    return evaluations


def _assert_producer_certificate(document, system, certificate_arrays):
    import numpy as np

    source, structure = document["source"], document["structure"]
    assert source["pointGroup"] == system.point_group
    assert structure["atomicNumbers"] == [atom[0] for atom in system.atoms]
    np.testing.assert_array_equal(structure["coordinates"], system.atomic_positions)
    np.testing.assert_array_equal(structure["masses"], system.atomic_masses)
    for name, basis in (("orbital", system.basis), ("auxiliary", system.auxiliary_basis), ("minimal", system.minao_basis)):
        if basis is not None:
            assert {"role": name, "name": basis.name} in source["basisSets"]
    shells = document["basis"]["shells"]
    serialized = system.basis.serialize()["shells"]
    assert [(row["pure"], row["l"], row["exponents"]) for row in shells] == [
        (row["is_pure"], row["l"], row["exponents"]) for row in serialized
    ]
    for source_shell, row in zip(serialized, shells, strict=True):
        exponents = np.asarray(row["exponents"])
        l = row["l"]
        norm = (2 * exponents / pi)**0.75 * np.sqrt((4 * exponents)**l / prod(range(2*l - 1, 0, -2)))
        np.testing.assert_allclose(np.asarray(row["coefficients"]) * norm, source_shell["coefficients"],
                                   rtol=1e-14, atol=0)
    checks = document["checks"]
    assert checks["nuclearRepulsion"] == system.nuclear_repulsion
    entries = {item["id"]: item for item in document["orbitals"]["sets"]}
    for name, orbital in entries.items():
        assert checks["electronCounts"][name] == fsum(orbital["occupations"])
    overlaps, basis_values = certificate_arrays
    metric = overlaps[None]
    np.testing.assert_array_equal(checks["aoOverlap"]["lower"], metric[np.tril_indices(len(metric))])
    probes = checks["probes"]
    values = basis_values[_point_key(probes["points"])]
    for row, reference in zip(probes["orbitals"], probes["values"], strict=True):
        coefficient = np.asarray(entries[row["set"]]["coefficients"][row["index"]])
        np.testing.assert_allclose(reference, values @ coefficient, rtol=1e-13, atol=1e-14)


@pytest.mark.parametrize("name", ("RHF", "ROHF", "UHF"))
def test_v2_scf_sources_and_partnered_occupations(
    name, small_forte2_scf, monkeypatch, record_forte2_array, certificate_arrays,
):
    import numpy as np

    method = small_forte2_scf(name)
    system = method.system
    gradients = record_forte2_array(method, "gradient") if name != "ROHF" else {}
    displaced_scf = _record_displaced_scf(monkeypatch) if name == "RHF" else []
    document = _v2(method, dipoles=False, gradients=name != "ROHF", gradient_probe=name == "RHF")
    stage, = document["stages"]
    assert stage == {"id": name.lower(), "method": name, "converged": method.converged}
    assert document["source"]["method"] == name
    assert document["source"]["integrals"] == {"approximation": "density-fitting"}
    state, = document["states"]
    assert state["energies"][0]["value"] == method.E
    assert state["spinSquared"] == method.S2
    assert state["twiceMs"] == method.na - method.nb

    sets = document["orbitals"]["sets"]
    for orbital, coefficients, energies in zip(sets, method.mos.C, method.eps, strict=True):
        np.testing.assert_array_equal(orbital["coefficients"], coefficients.T)
        np.testing.assert_array_equal(orbital["energies"], energies)
        assert orbital["reference"] == name and orbital["stage"] == stage["id"]
        assert orbital["energyDefinition"] == "fock-eigenvalue"
        assert orbital["occupationDefinition"] == "determinant"
    if name == "UHF":
        alpha, beta = sets
        assert (alpha["id"], alpha["partner"], beta["id"], beta["partner"]) == ("alpha", "beta", "beta", "alpha")
        assert sum(alpha["occupations"]) == method.aocc
        assert sum(beta["occupations"]) == method.bocc
    elif name == "ROHF":
        assert sets[0]["occupations"].count(1) == method.nsocc
        assert "effective Fock" in sets[0]["label"]
    else:
        assert sets[0]["occupations"].count(2) == method.ndocc
        probe = document["checks"]["gradientProbe"]
        assert probe["state"] == 0 and probe["step"] == 1e-3
        direction = np.asarray(probe["direction"]).reshape(-1, 3)
        np.testing.assert_array_equal(direction, gradients[None] / np.linalg.norm(gradients[None]))
        for sign, energy, (positions, evaluated_energy) in zip((1, -1), probe["energies"], displaced_scf, strict=True):
            np.testing.assert_array_equal(positions, system.atomic_positions + sign * probe["step"] * direction)
            assert energy == evaluated_energy
    if name != "ROHF":
        assert state["gradientOf"] == "scf" and state["gradientMethod"] == {"kind": "analytic"}
        np.testing.assert_array_equal(state["gradient"], gradients[None])
    _assert_producer_certificate(document, system, certificate_arrays)


def test_v2_cholesky_and_symmetry_sources(forte2_package, certificate_arrays):
    system = forte2_package.System(
        xyz="H 0 0 0\nH 0 0 0.78", basis_set="sto-3g", symmetry=True,
        cholesky_tei=True, cholesky_tol=1e-8,
    )
    method = forte2_package.RHF(charge=0)(system).run()
    document = _v2(method, gradients=False, dipoles=False)
    assert system.point_group != "C1"
    assert document["source"]["integrals"] == {"approximation": "cholesky", "threshold": system.cholesky_tol}
    assert document["orbitals"]["sets"][0]["symmetries"] == method.mos.irrep_labels[0]
    _assert_producer_certificate(document, system, certificate_arrays)


def test_v2_fd_gradient_provenance(small_forte2_scf, record_forte2_array):
    import numpy as np
    from forte2.gradients import FDGradient

    method = small_forte2_scf("RHF")
    finite_difference = FDGradient(step=1e-3, npoints=2)(method).run()
    gradients = record_forte2_array(finite_difference, "gradient")
    document = _v2(finite_difference, dipoles=False)
    state, = document["states"]
    assert [(stage["method"], stage.get("parent")) for stage in document["stages"]] == [
        ("RHF", None), ("FDGradient", "rhf"),
    ]
    assert state["gradientMethod"] == {
        "kind": "finite-difference", "step": finite_difference.step, "stencilPoints": finite_difference.npoints,
    }
    assert state["gradientOf"] == "scf"
    np.testing.assert_array_equal(state["gradient"], gradients[None])


def test_v2_casscf_spectroscopy_and_partial_rows(
    cyclopropene, mc_gradient, mc_transition_properties, record_forte2_array, certificate_arrays,
):
    import numpy as np
    from vibemol.results import check

    method, _ = cyclopropene
    gradients = record_forte2_array(method, "gradient", key=lambda root=None: root)
    densities = record_forte2_array(method, "make_average_rdm", key=int)
    full = _v2(method)
    assert [stage["method"] for stage in full["stages"]] == ["RHF", "AVAS", "MCOptimizer"]
    assert [stage.get("parent") for stage in full["stages"]] == [None, "rhf", "avas"]
    solver = method.ci_solver
    sector, = full["sectors"]
    assert sector["electrons"] == solver.sa_info.states[0].nel == 22
    assert sector["multiplicity"] == solver.sa_info.states[0].multiplicity
    assert sector["twiceMs"] == solver.sa_info.states[0].twice_ms
    assert sector["stage"] == "mcoptimizer"
    ensemble, = full["stateAveraging"]
    assert ensemble["stage"] == "mcoptimizer"
    assert ensemble["energies"][0]["value"] == method.E_avg
    assert [m["weight"] for m in ensemble["members"]] == solver.sa_info.weights_flat.tolist()
    for index, state in enumerate(full["states"]):
        assert state["root"] == solver.sa_info.absolute_root_map[index][1]
        assert state["energy"] == method.E_ci[index]
        assert state["gradientOf"] == "reference" and state["dipoleStage"] == "mcoptimizer"
        np.testing.assert_array_equal(state["gradient"], gradients[state["index"]])
        np.testing.assert_array_equal(state["dipole"], solver.transition_dipoles[index, index])
    pair, = full["transitions"]
    assert (pair["from"], pair["to"]) == (0, 1)
    assert pair["stage"] == "mcoptimizer" and pair["gap"] == {"from": "reference", "to": "reference"}
    assert pair["oscillatorStrength"] == solver.oscillator_strengths[0, 1]
    np.testing.assert_array_equal(pair["dipole"], solver.transition_dipoles[0, 1])
    final, = full["orbitals"]["sets"]
    assert method.final_orbitals == "original"
    assert final["kind"] == "other" and final["occupationDefinition"] == "density-diagonal"
    assert final["energyDefinition"] == "generalized-fock-diagonal"
    assert final["density"] == {"ensemble": "state-average"}
    indices = method.mo_space.active_indices
    np.testing.assert_array_equal(np.asarray(final["occupations"])[indices], np.diag(densities[1]))
    _assert_producer_certificate(full, method.system, certificate_arrays)

    gradients.clear()
    densities.clear()
    partial = _v2(method, orbital_rows="active")
    active, = partial["orbitals"]["sets"]
    assert active["coefficients"] == [final["coefficients"][i] for i in indices]
    np.testing.assert_array_equal(active["occupations"], np.diag(densities[1]))
    for state in partial["states"]:
        np.testing.assert_array_equal(state["gradient"], gradients[state["index"]])
    space, = partial["orbitals"]["spaces"]
    assert space["omitted"] == {"core": len(method.mo_space.core_indices), "virtual": len(method.mo_space.virtual_indices)}
    assert partial["checks"]["electronCounts"]["active-space"] == pytest.approx(4)
    assert {"check": "electron-count-total", "path": "$.orbitals.sets[0].occupations", "status": "verified"} in check(partial)["checks"]

    subset = _v2(method, orbital_rows="active", roots=[1], gradients=False)
    assert subset["states"][0]["root"] == 1
    assert subset["stateAveraging"][0]["members"] == [{"state": 1, "weight": 0.5}]
    assert subset["stateAveraging"][0]["complete"] is False


def test_v2_gas_limits_frozen_rows_and_ground_sector(methane_core_hole):
    from vibemol._forte2_results_v2 import _partition

    method = methane_core_hole
    document = _v2(method, gradients=False, dipoles=False)
    space, = document["orbitals"]["spaces"]
    assert space["type"] == "GAS"
    assert [(p["id"], p["orbitals"]) for p in space["subspaces"] if p["role"] == "active"] == [
        ("gas1", method.mo_space.active_orbitals[0]), ("gas2", method.mo_space.active_orbitals[1]),
    ]
    assert method.freeze_inter_gas_rots
    assert space["optimization"] == {"frozenRows": method.active_frozen_orbitals, "interActiveRotations": False}
    assert space["optimization"]["frozenRows"] == [0]
    assert len(document["sectors"]) == 2
    for sector, state in zip(document["sectors"], method.ci_solver.sa_info.states, strict=True):
        assert sector["space"] == space["id"]
        assert sector["limits"] == [{"subspace": "gas1", "minElectrons": state.gas_min[0],
                                     "maxElectrons": state.gas_max[0]}]
    assert document["orbitals"]["sets"][0]["kind"] == method.final_orbitals == "semicanonical"
    # Permuting the exported rows must move the GAS1 and fixed-core-hole row together.
    rows = list(range(1, method.mo_space.nmo)) + [0]
    permuted = _partition(method.mo_space, rows, limits=True, optimizer=method)
    assert permuted["optimization"]["frozenRows"] == [len(rows) - 1]
    assert next(part["orbitals"] for part in permuted["subspaces"] if part["id"] == "gas1") == [len(rows) - 1]


def test_v2_selected_ci_energy_components_and_variational_transition(selected_ci_h4):
    method = selected_ci_h4
    solver = method.ci_solver
    document = _v2(method, gradients=False)
    assert solver.E_pt2[0] != solver.E_pt2[1]
    assert document["stages"][-1]["solver"] == type(solver).__name__
    spin_squared = [value for worker in solver.sub_solvers for value in worker.spin2_var]
    for index, state in enumerate(document["states"]):
        variational, correction_var, correction_pt, total = state["energies"]
        assert (variational["value"], correction_var["value"], correction_pt["value"], total["value"]) == (
            solver.evar_flat[index], solver.ept2_var_flat[index], solver.ept2_pt_flat[index], solver.etot_flat[index],
        )
        assert state["spinSquared"] == spin_squared[index]
        assert total["components"] == ["variational", "pt2-variational", "pt2-perturbative"]
        assert state["displayEnergy"] == "corrected" and state["energy"] == solver.etot_flat[index]
    transition, = document["transitions"]
    pair = (transition["from"], transition["to"])
    assert transition["gap"] == {"from": "variational", "to": "variational"}
    assert transition["oscillatorStrength"] == solver.oscillator_strengths[pair]


@pytest.mark.parametrize("mode,setting,count", [(False, "none", 0), ("once", "once", 1), ("twice", "twice", 2)])
def test_v2_dsrg_ensemble_and_final_energies(mode, setting, count, water_dsrg_calculation):
    method = water_dsrg_calculation(mode)
    document = _v2(method, gradients=False)
    stage = document["stages"][-1]
    assert stage["method"] == type(method).__name__
    assert stage["settings"] == {"flowParameter": method.flow_param, "referenceRelaxation": setting,
                                 "relaxationIterations": count}
    assert len(method.relax_eigvals_history) == count
    ensemble, = document["stateAveraging"]
    records = {item["label"]: item["value"] for item in ensemble["energies"]}
    expected = {"averaged reference": method.parent_method.E_avg, "fixed reference": method.relax_energies[0, 0]}
    if count:
        expected["relaxed"] = method.E_relaxed_ref.real
    if count > 1:
        expected["fixed reference, final cycle"] = method.E_dsrg.real
        assert expected["fixed reference"] != expected["fixed reference, final cycle"]
    assert records == expected
    for index, state in enumerate(document["states"]):
        assert state["energies"][0]["value"] == method.parent_method.E_ci[index]
        if count:
            assert state["energy"] == method.relax_eigvals[index]
        else:
            assert state["energy"] == method.parent_method.E_ci[index]
    transition, = document["transitions"]
    assert transition["stage"] == "mcoptimizer"
    assert transition["gap"] == {"from": "reference", "to": "reference"}


def test_cyclopropene_notebook_combines_casscf_results_with_rhf_vibrations(cyclopropene):
    import numpy as np
    from vibemol.forte2 import vibrations
    from vibemol.results import check

    method, rhf = cyclopropene
    document = _v2(method, gradients=False, dipoles=False)
    # Use a small synthetic Hessian to exercise the notebook's document assembly
    # without repeating every displaced RHF calculation in the compatibility job.
    modes = vibrations(rhf.system, np.eye(rhf.system.atomic_positions.size))
    notebook = Path(__file__).resolve().parents[1] / "examples/forte2_cyclopropene.ipynb"
    cell, = [cell for cell in json.loads(notebook.read_text())["cells"] if cell["id"] == "vibrations-snapshot"]
    _, start, assembly = "".join(cell["source"]).partition("scf_energy = ")
    assembly, finish, _ = assembly.partition("\n_ = viewer.load_results(complete_results)")
    assert start and finish
    namespace = {"results": document, "rhf": rhf, "modes": modes}
    exec(compile(start + assembly, str(notebook), "exec"), namespace)
    combined = namespace["complete_results"]

    report = check(combined)
    assert report["conforms"] and not report["diagnostics"], report
    state = combined["states"][0]
    assert state["energies"][-1] == {"id": "scf", "stage": "rhf", "kind": "total", "value": rhf.E}
    assert state["displayEnergy"] == document["states"][0]["displayEnergy"]
    assert state["energy"] == document["states"][0]["energy"]
    assert combined["vibrations"] == {**modes, "state": 0, "energy": "scf"}


def test_v2_water_vibrations_use_forte2_masses(water_hessian_calculation, record_forte2_array):
    import numpy as np
    from vibemol.forte2 import vibrations
    from vibemol.vibrations import harmonic_analysis

    method, input_hessian, _, _ = water_hessian_calculation
    section = vibrations(method.system, input_hessian, state=0)
    section["hessian"] = input_hessian.tolist()
    gradients = record_forte2_array(method, "gradient")
    document = _v2(method, dipoles=False, vibrations=section)
    reference = json.loads((Path(__file__).resolve().parents[2] /
                            "tests/fixtures/results/water_pyscf_hessian_reference.json").read_text())
    vibration = document["vibrations"]
    structure = document["structure"]
    assert vibration["energy"] == document["states"][0]["energies"][0]["id"] == "scf"
    assert vibration["state"] == 0
    assert "energy" not in section
    np.testing.assert_array_equal(structure["masses"], method.system.atomic_masses)
    np.testing.assert_array_equal(document["states"][0]["gradient"], gradients[None])
    matrix = np.asarray(vibration["hessian"])
    np.testing.assert_array_equal(matrix, input_hessian)
    finite_difference_error = np.max(np.abs(matrix - reference["hessianEhPerBohr2"]))
    recomputed, _ = harmonic_analysis(structure["coordinates"], structure["masses"], matrix)
    frequency_error = np.max(np.abs(recomputed - reference["frequenciesCm1"]))
    print(f"Water Hessian max error {finite_difference_error:.12g} Eh/bohr²; max frequency error {frequency_error:.12g} cm⁻¹")
    np.testing.assert_array_equal(matrix, matrix.T)
    np.testing.assert_allclose(matrix, reference["hessianEhPerBohr2"], rtol=0, atol=5e-5)
    np.testing.assert_allclose(recomputed, reference["frequenciesCm1"], rtol=0, atol=0.2)


def test_v2_l7_forte2_evaluator_matches_independent_harmonics(hydrogen_high_l, certificate_arrays):
    import numpy as np
    from forte2.lib.ints import basis_at_points
    from vibemol.results._conventions import pure_labels

    method = hydrogen_high_l
    document = _v2(method, gradients=False, dipoles=False)
    reference = json.loads((Path(__file__).resolve().parents[2] /
                            "tests/fixtures/results/v2/references/solid_harmonics.json").read_text())
    point = reference["pointBohr"]
    l7, = [shell for shell in method.system.basis.serialize()["shells"] if shell["l"] == 7]
    assert l7["is_pure"]
    radius_squared = np.dot(point, point)
    radial = sum(c * exp(-a * radius_squared) for c, a in zip(l7["coefficients"], l7["exponents"], strict=True))
    actual = basis_at_points(method.system.basis, [point])[0, -15:] / radial
    expected = [reference["values"]["7"][label] for label in pure_labels(7)]
    error = np.max(np.abs(actual - expected))
    print(f"Forte2 l=7 solid harmonics max error {error:.12g}")
    np.testing.assert_allclose(actual, expected, atol=1e-14, rtol=0)
    _assert_producer_certificate(document, method.system, certificate_arrays)


def test_v2_natural_orbitals_and_certificate_options(forte2_package, small_forte2_scf, record_forte2_array):
    import numpy as np

    reference = small_forte2_scf("RHF")
    solver = forte2_package.CISolver(
        forte2_package.State(nel=2, multiplicity=1, ms=0), active_orbitals=2,
    )
    method = forte2_package.CI(solver, final_orbitals="natural")(reference).run()
    densities = record_forte2_array(method, "make_average_rdm", key=int)
    document = _v2(method, gradients=False, dipoles=False, probes=False, ao_overlap=False)
    orbital, = document["orbitals"]["sets"]
    assert method.final_orbitals == orbital["kind"] == "natural"
    assert orbital["occupationDefinition"] == "block-natural"
    np.testing.assert_array_equal(orbital["occupations"], np.diag(densities[1]))
    assert set(document["checks"]) == {"electronCounts", "nuclearRepulsion"}
