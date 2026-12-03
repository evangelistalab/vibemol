"""Direct results exports and finite differences on the published Forte2 API."""

import json
from pathlib import Path

import numpy as np
import pytest

from vibemol import forte2 as vmf
from vibemol.results import validate


pytestmark = [pytest.mark.forte2, pytest.mark.usefixtures("forte2_package")]
_FIXTURES = Path(__file__).resolve().parents[2] / "tests/fixtures/results"


def test_cyclopropene_document(cyclopropene, mc_gradient, mc_transition_properties, reference):
    mc, _ = cyclopropene
    doc = vmf.results(mc, title="Cyclopropene")
    assert validate(doc) == {"warnings": []}
    assert doc["structure"]["atomicNumbers"] == reference["atomicNumbers"]
    np.testing.assert_array_equal(doc["structure"]["coordinates"], mc.system.atomic_positions)
    orbitals, = doc["orbitals"]["sets"]
    assert orbitals["spin"] == "restricted"
    np.testing.assert_array_equal(orbitals["coefficients"], mc.mos.C[0].T)
    assert orbitals["symmetries"] == mc.mos.irrep_labels[0]
    for i, state in enumerate(doc["states"]):
        assert state["index"] == i
        assert state["energy"] == mc.E_ci[i]
        np.testing.assert_allclose(state["gradient"], reference["gradientEhPerBohr"][f"S{i}"], rtol=0, atol=1e-6)
        np.testing.assert_allclose(state["dipole"], reference["dipoleAu"][f"S{i}"], rtol=0, atol=1e-5)
    assert len(doc["transitions"]) == len(mc.ci_solver.transition_dipoles)
    for transition in doc["transitions"]:
        pair = (transition["from"], transition["to"])
        assert transition["oscillatorStrength"] == mc.ci_solver.oscillator_strengths[pair]
        np.testing.assert_array_equal(transition["dipole"], mc.ci_solver.transition_dipoles[pair])
    active = mc.mo_space.active_indices
    np.testing.assert_array_equal(np.asarray(orbitals["spaces"])[active], ["active"] * len(active))
    np.testing.assert_array_equal(np.asarray(orbitals["occupations"])[active], np.clip(np.diag(mc.make_average_rdm(1)), 0, 2))


def test_results_selects_absolute_roots(cyclopropene, mc_transition_properties):
    mc, _ = cyclopropene
    doc = vmf.results(mc, roots=[1], gradients=False)
    assert [state["index"] for state in doc["states"]] == [1]
    assert "gradient" not in doc["states"][0]
    assert [(record["from"], record["to"]) for record in doc["transitions"]] == [(1, 1)]
    with pytest.raises(ValueError, match="distinct roots"):
        vmf.results(mc, roots=[0, 0], gradients=False, dipoles=False)


def test_results_requires_transition_properties(cyclopropene_rhf):
    rhf = cyclopropene_rhf.run()
    with pytest.raises(ValueError, match="do_transition_dipole=True"):
        vmf.results(rhf, gradients=False)
    result = vmf.results(rhf, gradients=False, dipoles=False)
    assert "dipole" not in result["states"][0]
    assert "transitions" not in result
    assert result["orbitals"]["sets"][0]["energies"] == rhf.eps[0].tolist()


def test_results_refuses_charged_state_dipoles(light_ci):
    driver = light_ci(charge=1, do_transition_dipole=True)
    with pytest.raises(ValueError, match="charged system depends on the origin"):
        vmf.results(driver, gradients=False)


def test_water_hessian_reproduces_analytic_reference(forte2_package):
    reference = json.loads((_FIXTURES / "water_pyscf_hessian_reference.json").read_text())
    system = forte2_package.System(
        xyz="O 0 0 0.1173\nH 0 0.7572 -0.4692\nH 0 -0.7572 -0.4692",
        basis_set="cc-pvdz", auxiliary_basis_set="def2-universal-jkfit",
    )
    calls = 0

    def build(displaced):
        nonlocal calls
        calls += 1
        return forte2_package.RHF(charge=0, e_tol=1e-12, d_tol=1e-10)(displaced).run()

    matrix, asymmetry = vmf.hessian(build, system)
    assert calls == 6 * len(system.atoms)
    np.testing.assert_array_equal(system.atomic_masses, reference["massesAmu"])
    np.testing.assert_array_equal(matrix, matrix.T)
    assert asymmetry > 0
    section = vmf.vibrations(system, matrix, state=0)
    actual = np.asarray(section["frequencies"])
    expected = np.asarray(reference["frequenciesCm1"])
    max_error = np.max(np.abs(matrix - reference["hessianEhPerBohr2"]))
    print({
        "Forte2": forte2_package.__version__, "frequenciesCm1": actual.tolist(),
        "PySCF": expected.tolist(), "maximumHessianError": float(max_error), "asymmetry": asymmetry,
    })
    np.testing.assert_allclose(matrix, reference["hessianEhPerBohr2"], rtol=0, atol=5e-5)
    np.testing.assert_allclose(actual, expected, rtol=0, atol=0.2)


def test_hessian_refuses_symmetry(forte2_package):
    system = forte2_package.System(xyz="H 0 0 0\nH 0 0 0.74", basis_set="sto-3g", symmetry=True)

    def build(_):
        pytest.fail("The builder should run only for valid displaced systems.")

    with pytest.raises(NotImplementedError, match="with_geometry requires symmetry=False"):
        vmf.hessian(build, system)
