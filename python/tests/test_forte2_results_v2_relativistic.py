"""Spinor export checks against the published Forte2 API."""

from copy import deepcopy
from importlib import import_module
from math import erf, sqrt

import pytest

from vibemol.forte2 import results
from vibemol.results import check


pytestmark = [pytest.mark.forte2, pytest.mark.usefixtures("forte2_package")]
_SPIN_QUANTITIES = {"multiplicity", "twiceMs", "spinSquared"}


@pytest.fixture(scope="session")
def spinor_hf(forte2_package):
    from tools.fixtures.make_results_v2_forte2 import hydrogen_fluoride_ci, hydrogen_fluoride_reference

    reference = hydrogen_fluoride_reference()
    return reference, hydrogen_fluoride_ci(reference)


@pytest.fixture(scope="session")
def spinor_hf_gaussian(forte2_package):
    from tools.fixtures.make_results_v2_forte2 import hydrogen_fluoride_ci, hydrogen_fluoride_reference

    return hydrogen_fluoride_ci(hydrogen_fluoride_reference(gaussian=True))


@pytest.fixture(scope="session")
def spinor_hf_explicit_states(forte2_package):
    from tools.fixtures.make_results_v2_forte2 import hydrogen_fluoride_reference

    reference = hydrogen_fluoride_reference(skip_picture_change=True, snso_type="boettger")
    states = [
        forte2_package.RelState(nel=10, multiplicity=3, ms=0, symmetry_label="a", gas_min=[8], gas_max=[8]),
        forte2_package.RelState(nel=10, symmetry_label="a", gas_min=[7], gas_max=[8]),
    ]
    solver = forte2_package.RelCISolver(states=states, nroots=[2, 1], core_orbitals=2, active_orbitals=12)
    return forte2_package.CI(solver, do_transition_dipole=True)(reference).run()


@pytest.fixture(scope="session")
def spinor_hf_selected(forte2_package, spinor_hf):
    from forte2.base_classes import SelectedCIParams

    reference, _ = spinor_hf
    solver = forte2_package.RelSelectedCISolver(
        nel=10, nroots=3, core_orbitals=2, active_orbitals=12,
        sci_params=SelectedCIParams(selection_algorithm="hbci", var_threshold=1e-12, pt2_threshold=0),
    )
    return forte2_package.CI(solver, do_transition_dipole=True)(reference).run()


def _export(method, *, gradients=False, **options):
    document = results(method, version=2, gradients=gradients, **options)
    report = check(document)
    assert report["conforms"] and not report["diagnostics"], report
    assert not report["rejected"] and not report["skipped"], report
    return document


def _assert_sectors(document, solver):
    info = solver.sa_info
    for row, source in zip(document["sectors"], info.states, strict=True):
        assert not _SPIN_QUANTITIES.intersection(row)
        assert row["electrons"] == source.nel
        assert row.get("symmetry") == source.symmetry_label
        for index, limit in enumerate(row.get("limits", ())):
            assert limit["minElectrons"] == source.gas_min[index]
            assert limit["maxElectrons"] == source.gas_max[index]
    for state in document["states"]:
        assert not _SPIN_QUANTITIES.intersection(state)
        sector, root = info.absolute_root_map[state["index"]]
        assert state["sector"] == document["sectors"][sector]["id"]
        assert state["root"] == root
        assert state["label"] == f"Root {state['index']}"


def _assert_transitions(document, method):
    import numpy as np

    solver = method.ci_solver
    assert [(row["from"], row["to"]) for row in document["transitions"]] == [
        pair for pair in sorted(solver.transition_dipoles) if pair[0] != pair[1]
    ]
    applied = not method.system.x2c.skip_picture_change
    for state in document["states"]:
        root = state["index"]
        np.testing.assert_array_equal(state["dipole"], solver.transition_dipoles[root, root].real)
        assert state["dipolePictureChange"] == applied
        assert state["dipoleStage"] == "ci"
    for row in document["transitions"]:
        pair = row["from"], row["to"]
        np.testing.assert_array_equal(row["dipole"], solver.transition_dipoles[pair].real)
        np.testing.assert_array_equal(row["dipoleImag"], solver.transition_dipoles[pair].imag)
        assert row["oscillatorStrength"] == solver.oscillator_strengths[pair].real
        assert row["pictureChange"] == applied and row["stage"] == "ci"
        energies = [
            next(record["value"] for record in document["states"][root]["energies"] if record["id"] == row["gap"][side])
            for root, side in zip(pair, ("from", "to"), strict=True)
        ]
        assert energies[1] - energies[0] == solver.vertical_transition_energies[pair].real


def test_ghf_spinor_set_and_hamiltonian(spinor_hf, record_forte2_array):
    import numpy as np

    reference, _ = spinor_hf
    gradients = record_forte2_array(reference, "gradient")
    document = _export(reference, dipoles=False, gradients=True)
    orbital, = document["orbitals"]["sets"]
    assert document["stages"][0]["hamiltonian"] == {"relativistic": "X2C", "spin": "spin-orbit", "decoupling": "1e"}
    assert orbital["reference"] == "GHF" and orbital["spin"] == "spinor"
    assert orbital["occupationDefinition"] == "determinant" and orbital["energyDefinition"] == "fock-eigenvalue"
    np.testing.assert_array_equal(orbital["coefficients"], reference.mos.C[0].T.real)
    np.testing.assert_array_equal(orbital["coefficientsImag"], reference.mos.C[0].T.imag)
    np.testing.assert_array_equal(orbital["energies"], reference.eps[0])
    assert orbital["occupations"] == [1] * reference.nocc + [0] * reference.nuocc
    assert document["states"][0]["spinSquared"] == reference.S2
    assert "twiceMs" not in document["states"][0]
    np.testing.assert_array_equal(document["states"][0]["gradient"], gradients[None])


def test_x2c_quadrupole_has_no_picture_change(spinor_hf, record_forte2_array):
    import numpy as np

    reference, _ = spinor_hf
    quadrupoles = record_forte2_array(import_module("forte2.props"), "get_1e_property")
    document = _export(reference, dipoles=False, analysis=("quadrupole",))
    quadrupole, = document["properties"]["entries"]
    assert quadrupole["property"] == "quadrupole.traceless"
    assert quadrupole["pictureChange"] is False
    np.testing.assert_array_equal(quadrupole["values"], quadrupoles[None].real)


def test_spin_free_x2c_hamiltonian(forte2_package):
    system = forte2_package.System(
        xyz="H 0 0 0\nF 0 0 2", basis_set="cc-pvdz", auxiliary_basis_set="cc-pVTZ-JKFIT", unit="bohr",
        x2c=forte2_package.X2CParams(x2c_type="sf"),
    )
    method = forte2_package.RHF(charge=0)(system).run()
    document = _export(method, dipoles=False)
    assert document["stages"][0]["hamiltonian"] == {"relativistic": "X2C", "spin": "spin-free", "decoupling": "1e"}
    assert document["orbitals"]["sets"][0]["spin"] == "restricted"


def test_spinor_ci_sources_and_component_probes(spinor_hf, record_forte2_array):
    import numpy as np
    from forte2.lib import ints
    from forte2.state import State

    _, method = spinor_hf
    densities = record_forte2_array(method, "make_average_rdm", key=int)
    overlaps = record_forte2_array(import_module("forte2.integrals"), "overlap")
    ao_values = record_forte2_array(ints, "basis_at_points")
    fock = record_forte2_array(method.system.fock_builder, "build_generalized_fock")
    document = _export(method)
    assert type(method.ci_solver.sa_info.states[0]) is State
    _assert_sectors(document, method.ci_solver)
    _assert_transitions(document, method)
    assert all(stage["hamiltonian"] == {"relativistic": "X2C", "spin": "spin-orbit", "decoupling": "1e"}
               for stage in document["stages"])
    orbital, = document["orbitals"]["sets"]
    c = method.mos.C[0].T
    nbf = method.system.nbf
    assert c.shape[1] == 2 * nbf
    np.testing.assert_array_equal(orbital["coefficients"], c.real)
    np.testing.assert_array_equal(orbital["coefficientsImag"], c.imag)
    np.testing.assert_array_equal(orbital["energies"], np.einsum("mi,mn,ni->i", c.T.conj(), fock[None], c.T).real)
    np.testing.assert_array_equal(np.asarray(orbital["occupations"])[method.mo_space.active_indices],
                                  np.diag(densities[1]).real)
    ao = ao_values[None]
    probes = document["checks"]["probes"]
    rows = [entry["index"] for entry in probes["orbitals"]]
    alpha_coefficients, beta_coefficients = np.split(c[rows], 2, axis=1)
    alpha, beta = alpha_coefficients @ ao.T, beta_coefficients @ ao.T
    np.testing.assert_array_equal(probes["values"], np.stack((alpha.real, alpha.imag, beta.real, beta.imag), axis=-1))
    metric = overlaps[None]
    np.testing.assert_array_equal(document["checks"]["aoOverlap"]["lower"], metric[np.tril_indices(nbf)])

    row = max(document["transitions"], key=lambda item: np.linalg.norm(item["dipoleImag"]))
    assert np.linalg.norm(row["dipoleImag"]) > 0
    altered = deepcopy(document)
    moment = (np.asarray(row["dipole"]) + 1j * np.asarray(row["dipoleImag"])) * 1j
    reverse = {**row, "from": row["to"], "to": row["from"],
               "dipole": moment.real.tolist(), "dipoleImag": (-moment.imag).tolist()}
    altered["transitions"] = [reverse]
    report = check(altered)
    assert report["conforms"] and not report["diagnostics"], report
    assert {"check": "oscillator-strength", "path": "$.transitions[0].oscillatorStrength",
            "status": "verified"} in report["checks"]


def test_spinor_ci_explicit_relstate_keeps_limits_and_omits_cross_state_pairs(spinor_hf_explicit_states, forte2_package):
    method = spinor_hf_explicit_states
    solver = method.ci_solver
    assert all(isinstance(state, forte2_package.RelState) for state in solver.sa_info.states)
    document = _export(method)
    _assert_sectors(document, solver)
    assert [row["limits"] for row in document["sectors"]] == [
        [{"subspace": "gas1", "minElectrons": 8, "maxElectrons": 8}],
        [{"subspace": "gas1", "minElectrons": 7, "maxElectrons": 8}],
    ]
    _assert_transitions(document, method)
    assert [(row["from"], row["to"]) for row in document["transitions"]] == [(0, 1)]
    assert all(stage["hamiltonian"]["twoElectronSpinOrbit"] == method.system.x2c.snso_type == "boettger"
               for stage in document["stages"])


def test_spinor_selected_ci_keeps_energies_and_omits_spin_quantities(spinor_hf_selected):
    method = spinor_hf_selected
    solver = method.ci_solver
    document = _export(method)
    _assert_sectors(document, solver)
    _assert_transitions(document, method)
    for index, state in enumerate(document["states"]):
        variational, first_correction, second_correction, total = state["energies"]
        assert [row["value"] for row in state["energies"]] == [
            getattr(solver, name)[index].real
            for name in ("evar_flat", "ept2_var_flat", "ept2_pt_flat", "etot_flat")
        ]
        assert total["components"] == [record["id"] for record in (variational, first_correction, second_correction)]
        assert state["displayEnergy"] == total["id"]
    assert all(row["gap"] == {"from": "variational", "to": "variational"} for row in document["transitions"])


def test_spinor_ci_gaussian_nuclei_and_repulsion(spinor_hf_gaussian):
    import numpy as np

    method = spinor_hf_gaussian
    document = _export(method)
    record = document["structure"]
    exponents = [shell["exponents"][0] for shell in method.system.gaussian_charge_basis.serialize()["shells"]]
    assert record["nuclearExponents"] == exponents
    assert record["nuclearModel"] == document["checks"]["nuclearRepulsionInteraction"] == "gaussian"
    assert document["checks"]["nuclearRepulsion"] == method.system.nuclear_repulsion
    distance = np.linalg.norm(method.system.atomic_positions[0] - method.system.atomic_positions[1])
    expected = np.prod(method.system.atomic_charges) * erf(sqrt(exponents[0] * exponents[1] / sum(exponents)) * distance) / distance
    observed = document["checks"]["nuclearRepulsion"]
    print(f"Gaussian nuclear repulsion: Forte2 {observed:.15g} Eh, recomputed {expected:.15g} Eh")
    assert abs(observed - expected) <= 1e-8 * max(1, abs(observed))
    del record["nuclearExponents"]
    report = check(document)
    assert report["conforms"]
    assert {"check": "nuclear-repulsion", "path": "$.checks.nuclearRepulsion", "status": "unverified",
            "reason": "precondition"} in report["checks"]
