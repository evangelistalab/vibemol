"""Compare results exports with real Psi4 calculations."""

import json
from math import pi, sqrt
from pathlib import Path

import numpy as np
import pytest

from vibemol import psi4 as adapter, vibrations

psi4 = pytest.importorskip("psi4")
pytestmark = pytest.mark.psi4

WATER = """
0 1
O 0 0 0
H 0 0.755 0.587
H 0 -0.755 0.587
no_com
no_reorient
"""


@pytest.fixture(scope="module", autouse=True)
def psi4_scratch(tmp_path_factory):
    with pytest.MonkeyPatch.context() as patch:
        patch.chdir(tmp_path_factory.mktemp("psi4-results"))
        psi4.core.set_output_file("psi4.log", False)
        psi4.set_num_threads(1)
        yield
        psi4.core.clean()


def scf_options(reference="rhf"):
    psi4.set_options({
        "basis": "cc-pvdz", "reference": reference, "scf_type": "pk",
        "puream": True, "e_convergence": 1e-12, "d_convergence": 1e-12,
    })


@pytest.fixture(scope="module")
def water_pair():
    scf_options()
    return [
        psi4.energy("hf", molecule=psi4.geometry(WATER + f"symmetry {group}"), return_wfn=True)[1]
        for group in ("c2v", "c1")
    ]


def test_symmetry_assembly(water_pair):
    symmetric, c1 = water_pair
    sets = [adapter.results(wfn)["orbitals"]["sets"][0] for wfn in water_pair]
    a, b = sets
    labels = symmetric.molecule().irrep_labels()
    energies = sorted((float(e), h, i) for h, block in enumerate(symmetric.epsilon_a().nph)
                      for i, e in enumerate(block))
    assert a["symmetries"] == [labels[h] for _, h, _ in energies]
    assert b["symmetries"] == ["A"] * len(energies)
    np.testing.assert_allclose(a["energies"], b["energies"], atol=1e-9, rtol=0)
    assert a["occupations"] == b["occupations"]
    left, right = (np.asarray(s["coefficients"]) for s in sets)
    signs = np.where(np.sum(left * right, axis=1) < 0, -1, 1)
    difference = np.abs(left * signs[:, None] - right)
    print("C2v vs C1 maximum absolute AO coefficient difference", difference.max())
    np.testing.assert_allclose(left * signs[:, None], right, atol=1e-8, rtol=0)
    assert c1.molecule().irrep_labels() == ["A"]


@pytest.mark.parametrize("reference", ["uhf", "rohf"])
def test_open_shell_occupations(reference):
    scf_options(reference)
    molecule = psi4.geometry("0 2\nO 0 0 0\nH 0 0 0.97\nsymmetry c1\n")
    _, wfn = psi4.energy("hf", molecule=molecule, return_wfn=True)
    doc = adapter.results(wfn)
    sets = doc["orbitals"]["sets"]
    assert doc["states"][0]["label"] == "D0"
    assert doc["states"][0]["multiplicity"] == 2
    alpha, beta = (np.asarray(occupations) for occupations in [wfn.occupation_a(), wfn.occupation_b()])
    order_a, order_b = (np.argsort(np.asarray(energies), kind="stable")
                        for energies in (wfn.epsilon_a(), wfn.epsilon_b()))
    if reference == "uhf":
        assert [s["spin"] for s in sets] == ["alpha", "beta"]
        assert sets[0]["occupations"] == alpha[order_a].tolist()
        assert sets[1]["occupations"] == beta[order_b].tolist()
    else:
        assert [s["spin"] for s in sets] == ["restricted"]
        assert sets[0]["occupations"] == (alpha + beta)[order_a].tolist()
        assert set(sets[0]["occupations"]) == {0, 1, 2}


def test_gradient_and_dipole():
    scf_options()
    gradient, wfn = psi4.gradient("hf", molecule=psi4.geometry(WATER), return_wfn=True)
    state = adapter.results(wfn)["states"][0]
    assert state["energy"] == wfn.energy()
    np.testing.assert_array_equal(state["gradient"], np.asarray(gradient))
    np.testing.assert_array_equal(state["dipole"], wfn.variable("SCF DIPOLE"))
    for override in (gradient, np.asarray(gradient)):
        assert adapter.results(wfn, gradient=override)["states"][0] == state


def test_tda_explicit_and_stored_variables():
    from psi4.driver.procrouting.response.scf_response import tdscf_excitations

    scf_options()
    psi4.set_options({"save_jk": True})
    _, wfn = psi4.energy("hf", molecule=psi4.geometry(WATER), return_wfn=True)
    roots = tdscf_excitations(wfn, states=3, tda=True)
    explicit = adapter.results(wfn, excitations=roots)
    derived = adapter.results(wfn)
    assert explicit["source"].pop("created")
    assert derived["source"].pop("created")
    assert explicit == derived
    for index, (root, state, transition) in enumerate(
            zip(roots, explicit["states"][1:], explicit["transitions"], strict=True), 1):
        assert state == {
            "index": index, "label": f"S{index} ({root['SYMMETRY']})", "multiplicity": 1,
            "energy": wfn.energy() + root["EXCITATION ENERGY"],
        }
        assert transition == {
            "from": 0, "to": index,
            "dipole": root["ELECTRIC DIPOLE TRANSITION MOMENT (LEN)"].tolist(),
            "oscillatorStrength": root["OSCILLATOR STRENGTH (LEN)"],
        }


def test_frequency_analysis_and_conversion():
    from psi4.driver.qcdb.vib import constants

    scf_options()
    _, wfn = psi4.frequency("hf", molecule=psi4.geometry(WATER), return_wfn=True, project_rot=True)
    ground = adapter.results(wfn)
    analysis = wfn.frequency_analysis
    section = ground["vibrations"]
    assert section == adapter.results(wfn, frequencies=analysis)["vibrations"]
    assert section == adapter.results(wfn, frequencies=wfn)["vibrations"]
    selected = np.asarray(analysis["TRV"].data) == "V"
    omega = analysis["omega"].data[selected]
    assert len(omega) == 3
    np.testing.assert_array_equal(section["frequencies"], np.where(omega.imag != 0, -np.abs(omega), omega.real))
    np.testing.assert_array_equal(section["modes"], analysis["x"].data[:, selected].T.reshape(-1, 3, 3))
    np.testing.assert_array_equal(section["reducedMasses"], np.asarray(analysis["mu"].data)[selected])
    np.testing.assert_array_equal(section["irIntensities"], np.asarray(analysis["IR_intensity"].data)[selected])
    np.testing.assert_allclose(np.linalg.norm(section["modes"], axis=(1, 2)), 1, atol=1e-12, rtol=0)
    molecule = wfn.molecule()
    frequencies, _ = vibrations.harmonic_analysis(
        np.asarray(molecule.geometry()), [molecule.mass(i) for i in range(molecule.natom())],
        np.asarray(wfn.hessian()),
    )
    # Psi4's libmints/QCDB harmonic analysis uses qcelemental's constants.
    factor = sqrt(constants.na * constants.hartree2J * 1e19) / (2 * pi * constants.c * constants.bohr2angstroms)
    fixture = Path(__file__).resolve().parents[2] / "tests/fixtures/results/psi4-wavenumber-factor.json"
    recorded = json.loads(fixture.read_text())
    assert factor == pytest.approx(recorded["factor"], rel=1e-12)
    residuals = frequencies * factor / vibrations.WAVENUMBER_FACTOR - np.sort(section["frequencies"])
    print("Psi4 and VibeMol cm^-1 factors", factor, vibrations.WAVENUMBER_FACTOR, "residuals", residuals)
    np.testing.assert_allclose(residuals, 0, atol=1e-9, rtol=0)


def test_refuses_unsupported_wavefunctions_and_geometry(water_pair):
    _, wfn = water_pair
    other = psi4.core.Wavefunction.build(wfn.molecule(), "cc-pvdz")
    with pytest.raises(TypeError, match="reference SCF wavefunction"):
        adapter.results(other)
    moved = psi4.core.Wavefunction.build(
        psi4.geometry(WATER.replace("0.755 0.587", "0.755 0.600")), "cc-pvdz",
    )
    with pytest.raises(ValueError, match="same atoms and geometry"):
        adapter.results(wfn, frequencies=moved)
    scf_options()
    _, ghost = psi4.energy("hf", molecule=psi4.geometry(
        "0 1\nHe 0 0 0\n@He 0 0 2\nsymmetry c1\n"
    ), return_wfn=True)
    with pytest.raises(ValueError, match="ghost atoms"):
        adapter.results(ghost)


def test_load_returns_viewer_future(water_pair):
    class Viewer:
        def load_results(self, document):
            self.document = document
            return future

    future = object()
    viewer = Viewer()
    _, wfn = water_pair
    assert adapter.load(viewer, wfn, title="Test export") is future
    assert viewer.document["title"] == "Test export"
