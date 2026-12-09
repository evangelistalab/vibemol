import subprocess
import sys
import textwrap

import numpy as np
import pytest

from vibemol import forte2


def test_import_without_forte2_or_numpy():
    script = textwrap.dedent("""\
        import importlib.abc
        import sys

        attempted = []

        class BlockOptionalPackages(importlib.abc.MetaPathFinder):
            def find_spec(self, fullname, path=None, target=None):
                if fullname.split('.')[0] in {'forte2', 'numpy'}:
                    attempted.append(fullname)
                    raise ModuleNotFoundError(fullname, name=fullname)

        sys.meta_path.insert(0, BlockOptionalPackages())
        import vibemol
        assert 'vibemol.forte2' not in sys.modules
        from vibemol import forte2
        assert attempted == []
        try:
            forte2.orbitals_molden(object())
        except ImportError as error:
            assert str(error) == (
                'vibemol.forte2 needs Forte2: conda install -c conda-forge forte2'
            )
        else:
            raise AssertionError('Molden export must report the missing package')
        assert attempted == ['forte2']
    """)
    result = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr


def test_missing_molden_writer_is_reported_at_call(monkeypatch):
    from types import ModuleType

    package = ModuleType("forte2")
    package.orbitals = ModuleType("forte2.orbitals")
    monkeypatch.setitem(sys.modules, "forte2", package)
    with pytest.raises(ImportError, match=r"lacks the Molden writer .*forte2#227"):
        forte2.orbitals_molden(object())


@pytest.mark.parametrize("indices", [None, [11]])
def test_orbitals_command_stream(monkeypatch, recording_viewer, indices):
    method = object()
    document = {"schema": "vibemol.results", "title": "Cyclopropene"}

    def results(actual, *, version, gradients, dipoles, title):
        assert actual is method
        assert version == 1
        assert gradients is dipoles is False
        assert title == "Cyclopropene"
        return document

    monkeypatch.setattr(forte2, "results", results)
    shown = forte2.show_orbitals(recording_viewer, method, title="Cyclopropene", indices=indices)
    calls = [("load_results", (document,), {"clear_first": True})]
    if indices is not None:
        calls.append(("show_orbitals", (indices,), {}))
    assert recording_viewer.calls == calls
    assert shown == forte2.Shown(recording_viewer.futures[-1])


def test_force_command_stream(monkeypatch, recording_viewer, reference):
    method = object()
    gradients = reference["gradientEhPerBohr"]
    numbers = reference["atomicNumbers"]
    s1_values = -np.array(gradients["S1"])
    s0_values = -np.array(gradients["S0"])

    def forces(actual, *, root):
        assert actual is method
        return {0: s0_values, 1: s1_values}[root]

    monkeypatch.setattr(forte2, "forces", forces)
    monkeypatch.setattr(forte2, "atomic_numbers", lambda actual: numbers)
    s1 = forte2.show_forces(recording_viewer, method, root=1)
    s0 = forte2.show_forces(recording_viewer, method, root=0, scale=s1.scale)
    scale = 1.0 / float(np.linalg.norm(s1_values, axis=1).max())
    kwargs = {"scale": scale, "atomic_numbers": numbers}
    assert recording_viewer.calls == [
        ("set_atom_vectors", ("forces", s1_values.tolist(), "#B22D73"), kwargs),
        ("set_atom_vectors", ("forces", s0_values.tolist(), "#B22D73"), kwargs),
    ]
    assert (s1, s0) == tuple(forte2.Shown(future, scale) for future in recording_viewer.futures)


def test_dipole_command_stream(monkeypatch, recording_viewer, reference):
    method = object()
    s0_values, s1_values = (np.array(reference["dipoleAu"][key]) for key in ("S0", "S1"))
    transition_values = np.array(reference["transitionDipoleAu"]["S0-S1"])

    def state_dipole(actual, root):
        assert actual is method
        return {0: s0_values, 1: s1_values}[root]

    def transition_dipole(actual, i, j):
        assert actual is method
        assert (i, j) == (1, 0)
        return transition_values, reference["oscillatorStrength"]["S0-S1"]

    monkeypatch.setattr(forte2, "state_dipole", state_dipole)
    monkeypatch.setattr(forte2, "transition_dipole", transition_dipole)
    s1 = forte2.show_dipole(recording_viewer, method, root=1)
    s0 = forte2.show_dipole(recording_viewer, method, root=0, scale=s1.scale)
    transition = forte2.show_transition_dipole(recording_viewer, method, 1, 0)
    scale = 1.5 / float(np.linalg.norm(s1_values))
    assert recording_viewer.calls == [
        ("set_arrow", ("dipole", s1_values.tolist(), "#2365C6"), {"scale": scale}),
        ("set_arrow", ("dipole", s0_values.tolist(), "#2365C6"), {"scale": scale}),
        ("set_arrow", ("transition dipole", transition_values.tolist(), "#208375"),
         {"length": 2.4, "heads": "both"}),
    ]
    first, second, third = recording_viewer.futures
    assert (s1, s0, transition) == (forte2.Shown(first, scale), forte2.Shown(second, scale), forte2.Shown(third))


def test_presentation_reuses_a_document_without_requiring_forte2(recording_viewer, reference, monkeypatch):
    def require_forte2():
        pytest.fail("A results document should supply all presentation data.")

    monkeypatch.setattr(forte2, "_require_forte2", require_forte2)
    gradient = reference["gradientEhPerBohr"]["S1"]
    dipole = reference["dipoleAu"]["S1"]
    transition = reference["transitionDipoleAu"]["S0-S1"]
    document = {
        "title": "Cyclopropene",
        "structure": {"atomicNumbers": reference["atomicNumbers"], "charge": 0},
        "states": [{"index": 1, "gradient": gradient, "dipole": dipole}],
        "transitions": [{"from": 0, "to": 1, "dipole": transition,
                         "oscillatorStrength": reference["oscillatorStrength"]["S0-S1"]}],
    }
    viewer = recording_viewer
    forte2.show_orbitals(viewer, document, indices=[11])
    forte2.show_forces(viewer, document, root=1, scale=1)
    forte2.show_dipole(viewer, document, root=1, scale=2)
    forte2.show_transition_dipole(viewer, document, 1, 0)
    shown = forte2.show_vibration(viewer, mode=np.int64(2), arrows=False, amplitude=0)
    assert viewer.calls == [
        ("load_results", (document,), {"clear_first": True}),
        ("show_orbitals", ([11],), {}),
        ("set_atom_vectors", ("forces", (-np.asarray(gradient)).tolist(), "#B22D73"),
         {"scale": 1, "atomic_numbers": reference["atomicNumbers"]}),
        ("set_arrow", ("dipole", dipole, "#2365C6"), {"scale": 2}),
        ("set_arrow", ("transition dipole", transition, "#208375"), {"length": 2.4, "heads": "both"}),
        ("set_vibration", (), {"mode": 2, "arrows": False, "amplitude": 0}),
    ]
    assert shown == forte2.Shown(viewer.futures[-1])
