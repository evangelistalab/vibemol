from dataclasses import FrozenInstanceError

import numpy as np
import pytest

from vibemol.forte2 import (
    Shown,
    atomic_numbers,
    show_dipole,
    show_forces,
    show_orbitals,
    show_transition_dipole,
    state_dipole,
    transition_dipole,
)


pytestmark = [pytest.mark.forte2, pytest.mark.usefixtures("forte2_package")]


@pytest.mark.parametrize("indices", [None, [11]])
def test_orbital_commands(cyclopropene, recording_viewer, indices):
    mc, _ = cyclopropene
    viewer = recording_viewer
    shown = show_orbitals(viewer, mc, indices=indices, title="Cyclopropene")
    assert isinstance(shown, Shown)
    document, = viewer.calls[0][1]
    assert document["schema"] == "vibemol.results"
    assert document["title"] == "Cyclopropene"
    assert document["structure"]["atomicNumbers"] == atomic_numbers(mc)
    assert document["orbitals"]["sets"][0]["spaces"].count("active") == 3
    assert "gradient" not in document["states"][0]
    expected = [("load_results", (document,), {"clear_first": True})]
    if indices is not None:
        expected.append(("show_orbitals", (indices,), {}))
    assert viewer.calls == expected
    assert shown.future is viewer.futures[-1]
    assert shown.scale is None
    with pytest.raises(FrozenInstanceError):
        shown.scale = 2


def test_force_commands_share_explicit_scale(cyclopropene, mc_gradient, recording_viewer, reference):
    mc, _ = cyclopropene
    viewer = recording_viewer
    s1 = show_forces(viewer, mc, root=1)
    s0 = show_forces(viewer, mc, root=0, scale=s1.scale)
    gradients = reference["gradientEhPerBohr"]
    expected_scale = 1.0 / np.linalg.norm(gradients["S1"], axis=1).max()
    np.testing.assert_allclose(s1.scale, expected_scale, atol=1e-6, rtol=0)
    assert s0.scale == s1.scale
    assert [s1.future, s0.future] == viewer.futures
    for (method, args, kwargs), state in zip(viewer.calls, ("S1", "S0"), strict=True):
        assert method == "set_atom_vectors"
        name, values, color = args
        assert (name, color) == ("forces", "#B22D73")
        np.testing.assert_allclose(
            values, -np.array(gradients[state]), atol=1e-6, rtol=0
        )
        assert kwargs == {
            "scale": s1.scale,
            "atomic_numbers": reference["atomicNumbers"],
        }


def test_rhf_force_command(cyclopropene_rhf, rhf_gradient, recording_viewer):
    rhf = cyclopropene_rhf
    viewer = recording_viewer
    shown = show_forces(viewer, rhf)
    ((method, args, kwargs),) = viewer.calls
    assert method == "set_atom_vectors"
    name, values, color = args
    assert (name, color) == ("forces", "#B22D73")
    np.testing.assert_allclose(values, -rhf.gradient(), atol=1e-6, rtol=0)
    np.testing.assert_allclose(np.linalg.norm(values, axis=1).max() * shown.scale, 1.0)
    assert kwargs == {"scale": shown.scale, "atomic_numbers": atomic_numbers(rhf)}
    assert shown.future is viewer.futures[0]


def test_dipole_commands(cyclopropene, mc_transition_properties, recording_viewer):
    mc, _ = cyclopropene
    viewer = recording_viewer
    s0_vector, s1_vector = (state_dipole(mc, root) for root in (0, 1))
    transition, _ = transition_dipole(mc, 0, 1)
    s1 = show_dipole(viewer, mc, root=1)
    s0 = show_dipole(viewer, mc, root=0, scale=s1.scale)
    tdm = show_transition_dipole(viewer, mc, 1, 0)
    assert s1.scale == 1.5 / np.linalg.norm(s1_vector)
    assert s0.scale == s1.scale
    assert tdm.scale is None
    assert [s1.future, s0.future, tdm.future] == viewer.futures
    assert viewer.calls == [
        ("set_arrow", ("dipole", s1_vector.tolist(), "#2365C6"), {"scale": s1.scale}),
        ("set_arrow", ("dipole", s0_vector.tolist(), "#2365C6"), {"scale": s1.scale}),
        (
            "set_arrow",
            ("transition dipole", transition.tolist(), "#208375"),
            {"length": 2.4, "heads": "both"},
        ),
    ]


def test_invalid_force_roots_send_no_commands(cyclopropene, mc_gradient, recording_viewer):
    mc, rhf = cyclopropene
    viewer = recording_viewer
    with pytest.raises(ValueError, match="absolute root must be specified"):
        show_forces(viewer, mc)
    with pytest.raises(ValueError, match="root must be None for SCF"):
        show_forces(viewer, rhf, root=0)
    assert viewer.calls == []


def test_missing_transition_properties_send_no_commands(light_ci, recording_viewer):
    viewer = recording_viewer
    driver = light_ci(charge=0, do_transition_dipole=False)
    with pytest.raises(ValueError, match="do_transition_dipole=True"):
        show_dipole(viewer, driver, 0)
    with pytest.raises(ValueError, match="do_transition_dipole=True"):
        show_transition_dipole(viewer, driver, 0, 1)
    assert viewer.calls == []


def test_charged_state_dipole_sends_no_commands(light_ci, recording_viewer):
    viewer = recording_viewer
    driver = light_ci(charge=1, do_transition_dipole=True)
    with pytest.raises(ValueError, match="charged system depends on the origin"):
        show_dipole(viewer, driver, 0)
    assert viewer.calls == []


def test_missing_transition_pair_sends_no_commands(cyclopropene, mc_transition_properties, recording_viewer):
    mc, _ = cyclopropene
    viewer = recording_viewer
    with pytest.raises(
        ValueError, match=r"Available pairs: \[\(0, 0\), \(0, 1\), \(1, 1\)\]"
    ):
        show_transition_dipole(viewer, mc, 0, 2)
    assert viewer.calls == []


def test_zero_dipole_needs_explicit_scale(cyclopropene, mc_transition_properties, recording_viewer, monkeypatch):
    mc, _ = cyclopropene
    viewer = recording_viewer
    monkeypatch.setitem(mc.ci_solver.transition_dipoles, (0, 0), np.zeros(3))
    with pytest.raises(ValueError, match="Cannot scale zero dipole"):
        show_dipole(viewer, mc, 0)
    assert viewer.calls == []
    assert show_dipole(viewer, mc, 0, scale=2).scale == 2
    assert viewer.calls == [
        ("set_arrow", ("dipole", [0.0] * 3, "#2365C6"), {"scale": 2})
    ]
