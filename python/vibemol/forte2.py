"""Prepare Forte2 calculation results for the VibeMol notebook viewer.

ported from evangelistalab/forte2#322 at 4f1670d7
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from math import isfinite, pi, prod
from operator import index
from typing import TYPE_CHECKING

from .results import save as save

if TYPE_CHECKING:
    import numpy as np


def _require_forte2():
    try:
        import forte2
    except ModuleNotFoundError as error:
        if error.name != "forte2":
            raise
        raise ImportError(
            "vibemol.forte2 needs Forte2: conda install -c conda-forge forte2"
        ) from error


def orbitals_molden(method, *, title=None) -> tuple[str, str]:
    """Export geometry and molecular orbitals as a named Molden document.

    Parameters
    ----------
    method : Method
        Executed method supported by the Forte2 Molden writer.
    title : str, optional
        Molden title and filename stem. The default filename stem is the
        lowercase method class name.

    Returns
    -------
    tuple[str, str]
        Filename ending in ``.molden`` and the Molden text.
    """
    _require_forte2()
    from forte2 import orbitals

    if not hasattr(orbitals, "molden_string"):
        raise ImportError("This Forte2 lacks the Molden writer (evangelistalab/forte2#227).")
    name = title or type(method).__name__.lower()
    return f"{name}.molden", orbitals.molden_string(method, title=title)


def atomic_numbers(method) -> list[int]:
    """Return the atomic numbers in the calculation's atom order."""
    if isinstance(method, dict):
        return list(method["structure"]["atomicNumbers"])
    _require_forte2()
    return [int(number) for number, _ in method.system.atoms]


def _document_state(document, root, field):
    states = document.get("states", [])
    if root is None:
        if len(states) != 1:
            raise ValueError("An absolute root must be specified for a document with multiple states.")
        root = states[0]["index"]
    for state in states:
        if state["index"] == root and field in state:
            return state[field]
    available = sorted(state["index"] for state in states if field in state)
    raise ValueError(f"No state {field} for root {root}. Available roots: {available}.")


def forces(method, root=None) -> np.ndarray:
    """Return the negative analytic nuclear gradient in System atom order.

    Parameters
    ----------
    method : MCOptimizer, RHF, UHF, GHF or dict
        Method or results document supplying the analytic nuclear gradient.
    root : int, optional
        Zero-based absolute root index. Required for a multiroot MCOptimizer.
        Use None for SCF.

    Returns
    -------
    numpy.ndarray
        Cartesian forces with shape ``(natoms, 3)`` in Hartree per bohr.

    Raises
    ------
    TypeError
        If the method does not support this adapter.
    ValueError
        If the root is invalid for the method or the gradient is not finite,
        real, and shaped like the System coordinates.
    """
    if isinstance(method, dict):
        return -_gradient_array(_document_state(method, root, "gradient"), len(atomic_numbers(method)))

    _require_forte2()
    from forte2.mcopt import MCOptimizer
    from forte2.scf import GHF, RHF, UHF

    if isinstance(method, MCOptimizer):
        gradient = method.gradient(root=root)
    elif isinstance(method, (RHF, UHF, GHF)):
        if root is not None:
            raise ValueError("root must be None for SCF forces.")
        gradient = method.gradient()
    else:
        raise TypeError("Forces require MCOptimizer, RHF, UHF, or GHF.")

    return -_gradient_array(gradient, len(method.system.atoms))


def _gradient_array(gradient, atom_count):
    import numpy as np

    gradient = np.asarray(gradient)
    if np.iscomplexobj(gradient) or not np.all(np.isfinite(gradient)):
        raise ValueError("The gradient must be real and finite.")
    shape = (atom_count, 3)
    if gradient.shape != shape:
        raise ValueError(
            f"Expected a gradient with shape {shape}, got {gradient.shape}."
        )
    return gradient


def _transition_solver(method):
    _require_forte2()
    solver = getattr(method, "ci_solver", None)
    if (
        not getattr(method, "executed", False)
        or not getattr(method, "do_transition_dipole", False)
        or getattr(solver, "transition_dipoles", None) is None
    ):
        raise ValueError("Run the active-space driver with do_transition_dipole=True.")
    return solver


def state_dipole(method, root) -> np.ndarray:
    """Return the total electric dipole of a neutral state in atomic units.

    Parameters
    ----------
    method : ActiveSpaceDriver or dict
        Results from a neutral reference, with ``do_transition_dipole=True``.
    root : int
        Zero-based absolute root index.

    Returns
    -------
    numpy.ndarray
        Electronic plus nuclear dipole in units of electron charge times bohr.

    Raises
    ------
    ValueError
        If the dipole is unavailable, the system is charged, or the reference
        charge cannot be determined.
    """
    if isinstance(method, dict):
        import numpy as np

        charge = method["structure"].get("charge")
        if charge is None:
            raise ValueError("Cannot determine the SCF reference charge.")
        if charge != 0:
            raise ValueError("The state dipole of a charged system depends on the origin.")
        return np.asarray(_document_state(method, root, "dipole"), dtype=float)

    solver = _transition_solver(method)
    import numpy as np

    charge = getattr(_scf_parent(method), "charge", None)
    if charge is None:
        raise ValueError("Cannot determine the SCF reference charge.")
    if charge != 0:
        raise ValueError("The state dipole of a charged system depends on the origin.")

    dipoles = solver.transition_dipoles
    key = (root, root)
    if key not in dipoles:
        available = sorted(i for i, j in dipoles if i == j)
        raise ValueError(
            f"No state dipole for root {root}. Available roots: {available}."
        )
    return np.array(dipoles[key])


def transition_dipole(method, i, j) -> tuple[np.ndarray, float]:
    """Return a transition dipole and oscillator strength.

    Parameters
    ----------
    method : ActiveSpaceDriver or dict
        Executed driver with ``do_transition_dipole=True`` or a results document.
    i, j : int
        Zero-based absolute root indices, in either order.

    Returns
    -------
    tuple[numpy.ndarray, float]
        Dipole in atomic units and dimensionless oscillator strength for the
        stored lower- to higher-energy transition.

    Raises
    ------
    ValueError
        If the driver did not compute transition properties or the pair is
        unavailable.
    """
    if isinstance(method, dict):
        import numpy as np

        transitions = {(row["from"], row["to"]): row for row in method.get("transitions", [])}
        for pair in ((i, j), (j, i)):
            if pair in transitions:
                row = transitions[pair]
                return np.asarray(row["dipole"], dtype=float), float(row["oscillatorStrength"])
        raise ValueError(f"No transition for {(i, j)}. Available pairs: {sorted(transitions)}.")

    solver = _transition_solver(method)
    import numpy as np

    dipoles = solver.transition_dipoles
    strengths = solver.oscillator_strengths
    available = dipoles.keys() & strengths.keys()
    for key in ((i, j), (j, i)):
        if key in available:
            return np.array(dipoles[key]), float(strengths[key])
    raise ValueError(
        f"No transition for {(i, j)}. Available pairs: {sorted(available)}."
    )


def _scf_parent(method):
    from forte2.scf.scf_base import SCFBase

    while method is not None and not isinstance(method, SCFBase):
        method = getattr(method, "parent_method", None)
    return method


def _basis_shells(system, *, require_pure=False):
    import numpy as np

    basis = system.basis
    serialized = basis.serialize()
    if serialized.get("schema_version") != 1:
        raise ValueError(f"Unsupported Forte2 basis schema {serialized.get('schema_version')!r}. Expected version 1.")
    raw_shells = serialized["shells"]
    if require_pure and any(not shell["is_pure"] for shell in raw_shells):
        raise NotImplementedError(
            "Forte2 2026.12.3 cannot use Cartesian shells in an SCF or evaluate them at points, "
            "so the results v2 document could not be certified."
        )
    atoms_by_shell = {
        shell: atom
        for atom, (first, last) in enumerate(basis.center_first_and_last_shell)
        for shell in range(first, last)
    }
    if len(raw_shells) != serialized["nshells"] or len(raw_shells) != len(atoms_by_shell):
        raise ValueError("The Forte2 basis shells do not match their atom indices.")

    shells = []
    for index, raw in enumerate(raw_shells):
        atom = atoms_by_shell[index]
        if np.linalg.norm(raw["center"] - system.atomic_positions[atom]) > 1e-6:
            raise ValueError("The results format requires atom-centered basis shells.")
        l = raw["l"]
        exponents = np.asarray(raw["exponents"], dtype=float)
        if len(exponents) != raw["nprim"]:
            raise ValueError("The Forte2 basis shell has an inconsistent primitive count.")
        # Forte2 includes the axial primitive normalization in the shell data.
        double_factorial = prod(range(2 * l - 1, 0, -2))
        normalization = np.sqrt(
            2.0**l * (2 * exponents)**(l + 1.5) / (pi**1.5 * double_factorial)
        )
        shells.append({
            "atom": atom, "l": l, "pure": raw["is_pure"], "exponents": exponents.tolist(),
            "coefficients": (np.asarray(raw["coefficients"]) / normalization).tolist(),
        })
    return shells


def _fock_diagonal(coefficients, fock):
    import numpy as np

    return np.einsum("mi,mn,ni->i", coefficients, fock, coefficients)


def _active_space_orbitals(method, coefficients):
    import numpy as np

    space = method.mo_space
    density = method.make_average_rdm(1)
    if density.shape != (space.nactv, space.nactv):
        raise ValueError("The state-averaged 1-RDM does not match the active orbital space.")
    occupations = np.zeros(coefficients.shape[1])
    occupations[space.docc_indices] = 2
    occupations[space.active_indices] = np.clip(np.diag(density), 0, 2)
    hcore = getattr(method, "Hcore", None)
    if hcore is None:
        solver = getattr(method, "ci_solver", method)
        hcore = getattr(solver, "ao_hcore", None)
    fock = method.system.fock_builder.build_generalized_fock(
        C_core=coefficients[:, space.docc_indices], C_act=coefficients[:, space.active_indices],
        g1=density, hcore=hcore,
    )
    return _fock_diagonal(coefficients, fock), occupations


def _scf_orbitals(reference, blocks):
    import numpy as np
    from forte2.integrals import overlap

    metric = overlap(reference.system)
    energies = [
        eps if np.array_equal(block, original) else _fock_diagonal(block, fock)
        for block, original, eps, fock in zip(blocks, reference.C, reference.eps, reference.F, strict=True)
    ]
    alpha, beta = reference.D if len(reference.D) == 2 else (reference.D[0], reference.D[0])

    def project(coefficients, density):
        weighted = metric @ coefficients
        occupation = _fock_diagonal(weighted, density).real
        occupation[np.abs(occupation) < 1e-10] = 0
        return occupation

    if len(blocks) == 1:
        block, = blocks
        occupations = [np.clip(project(block, alpha) + project(block, beta), 0, 2)]
    else:
        occupations = [project(blocks[0], alpha), project(blocks[1], beta)]
    return energies, occupations


def _orbital_spaces(space, orbital_count):
    labels = ["virtual"] * orbital_count
    for name in ("core", "active", "frozen_core", "frozen_virtual"):
        for orbital in getattr(space, f"{name}_indices"):
            labels[orbital] = name
    return labels


def _results_orbitals(method, reference, correlated):
    import numpy as np

    blocks = tuple(np.asarray(block) for block in method.mos.C)
    if method.two_component or getattr(method.mos, "spinorbital", False) or any(np.iscomplexobj(c) for c in blocks):
        raise NotImplementedError("Two-component or complex orbitals cannot be written in VibeMol results.")
    if len(blocks) not in (1, 2) or any(c.ndim != 2 or c.shape[0] != method.system.nbf for c in blocks):
        raise ValueError("The molecular orbital coefficients do not match the basis.")
    if correlated:
        if len(blocks) != 1:
            raise NotImplementedError("Active-space results require a restricted orbital basis.")
        e, n = _active_space_orbitals(method, blocks[0])
        energies, occupations = [e], [n]
    else:
        energies, occupations = _scf_orbitals(reference, blocks)

    labels = method.mos.irrep_labels
    spins = ("restricted",) if len(blocks) == 1 else ("alpha", "beta")
    space = getattr(method, "mo_space", None)
    sets = []
    for c, e, n, spin, symmetry in zip(blocks, energies, occupations, spins, labels, strict=True):
        entry = {
            "spin": spin, "coefficients": c.T.tolist(), "energies": e.tolist(),
            "occupations": n.tolist(), "symmetries": list(symmetry),
        }
        if space is not None:
            entry["spaces"] = _orbital_spaces(space, c.shape[1])
        sets.append(entry)
    return {"sets": sets}


def _result_state_labels(multiplicities):
    counters = {}
    prefixes = {1: "S", 2: "D", 3: "T", 4: "Q"}
    labels = []
    for multiplicity in multiplicities:
        ordinal = counters.get(multiplicity, 0)
        counters[multiplicity] = ordinal + 1
        labels.append(f"{prefixes.get(multiplicity, f'M{multiplicity}-')}{ordinal}")
    return labels


def _results_states(method, reference, correlated, roots, gradients, dipoles):
    import numpy as np

    if correlated:
        energies = np.atleast_1d(method.E_ci if hasattr(method, "E_ci") else method.E)
        info = getattr(method, "ci_solver", method).sa_info
        multiplicities = [int(info.states[state_index].multiplicity) for state_index, _ in info.absolute_root_map]
    else:
        energies = [reference.E]
        # The collinear SCF reference specifies its spin through alpha and beta occupations.
        multiplicities = [abs(int(reference.na) - int(reference.nb)) + 1]
    labels = _result_state_labels(multiplicities)
    selections = list(range(len(energies))) if roots is None else [index(root) for root in roots]
    if len(set(selections)) != len(selections) or any(not 0 <= root < len(energies) for root in selections):
        raise ValueError(f"Expected distinct roots in the range 0–{len(energies) - 1}.")
    states = []
    for root in selections:
        state = {"index": root, "label": labels[root], "energy": float(energies[root]),
                 "multiplicity": multiplicities[root]}
        if gradients:
            state["gradient"] = (-forces(method, root=root) if correlated else -forces(reference)).tolist()
        if dipoles:
            state["dipole"] = state_dipole(method, root).tolist()
        states.append(state)
    return states


def _results_transitions(method, states):
    solver = _transition_solver(method)
    indices = {state["index"] for state in states}
    return [
        {"from": i, "to": j, "dipole": vector.tolist(), "oscillatorStrength": float(solver.oscillator_strengths[i, j])}
        for (i, j), vector in sorted(solver.transition_dipoles.items())
        if i != j and i in indices and j in indices
    ]


def results(
    method, *, version=2, roots=None, gradients=True, dipoles=True, vibrations=None, title=None,
    orbital_rows="all", probes=True, ao_overlap=True, gradient_probe=False, analysis=(),
) -> dict:
    """Export an executed Forte2 calculation as VibeMol results.

    Version 2 is the default. It includes calculation stages and a numerical
    certificate and opens in VibeMol 0.10.25 or later. Pass version=1 to
    export the earlier format.

    The v2 certificate can omit probes or analytic overlap on request.
    Use orbital_rows="active" to export only the active rows of a partition,
    or gradient_probe=True for an independent finite difference at one root.
    For v2, analysis can name any of "spectra", "configurations", "charges",
    "quadrupole" and "correlation". These blocks are opt-in.

    Roots are absolute zero-based indices. By default all states and stored
    transitions between those states are included. Set `dipoles=False` when
    the method did not compute transition dipoles, such as an SCF reference.
    """
    if type(version) is not int or version not in (1, 2):
        raise ValueError("Expected results version 1 or 2.")
    if version == 1 and analysis:
        raise ValueError("Analysis blocks require results version 2.")
    _require_forte2()
    if version == 2:
        from ._forte2_results_v2 import export_results

        return export_results(
            method, roots=roots, gradients=gradients, dipoles=dipoles, vibrations=vibrations,
            title=title, orbital_rows=orbital_rows, probes=probes, ao_overlap=ao_overlap,
            gradient_probe=gradient_probe, analysis=analysis,
        )
    from forte2 import __version__ as forte_version
    from forte2.base_classes import ActiveSpaceDriver, ActiveSpaceSolver
    from forte2.orbitals import AVAS
    from forte2.scf.scf_base import SCFBase

    from . import __version__
    from .results import _CONVENTIONS, _UNITS, validate

    name = type(method).__name__
    correlated = isinstance(method, (ActiveSpaceDriver, ActiveSpaceSolver))
    if not correlated and not isinstance(method, (SCFBase, AVAS)):
        raise TypeError("Results require a Forte2 SCF, AVAS, or active-space method.")
    if not method.executed:
        raise ValueError(f"{name} has not run.")
    reference = _scf_parent(method)
    if not correlated and reference is None:
        raise ValueError("The calculation does not have an SCF reference.")

    system = method.system
    orbitals = _results_orbitals(method, reference, correlated)
    structure = {"atomicNumbers": atomic_numbers(method), "coordinates": system.atomic_positions.tolist()}
    if reference is not None:
        structure["charge"] = int(reference.charge)
    doc = {
        "schema": "vibemol.results", "version": 1, "title": title or name,
        "source": {
            "program": "Forte2", "programVersion": forte_version, "method": name,
            "producer": f"vibemol-widget {__version__}", "created": datetime.now(timezone.utc).isoformat(),
        },
        "units": dict(_UNITS), "structure": structure,
        "basis": {"conventions": dict(_CONVENTIONS), "shells": _basis_shells(system)},
        "orbitals": orbitals,
    }
    doc["states"] = _results_states(method, reference, correlated, roots, gradients, dipoles)
    if dipoles:
        doc["transitions"] = _results_transitions(method, doc["states"])
    if vibrations is not None:
        doc["vibrations"] = vibrations
    validate(doc)
    return doc


def hessian(build, system, *, root=None, step=0.005):
    """Central-difference analytic gradients in hartree/bohr².

    The builder runs and returns a converged calculation at each displaced
    system. The second return value is the Frobenius norm of the difference
    between the raw Hessian and its transpose, before symmetrization.
    """
    import numpy as np

    if not isfinite(step) or step <= 0:
        raise ValueError("Hessian step must be positive and finite.")
    coordinates = np.asarray(system.atomic_positions, dtype=float)
    atom_count = len(coordinates)
    raw = np.empty((coordinates.size, coordinates.size))

    def gradient(displaced):
        method = build(system.with_geometry(displaced, unit="bohr"))
        if not method.converged:
            raise ValueError("The Hessian builder returned an unconverged calculation.")
        values = method.gradient() if root is None else method.gradient(root=root)
        return _gradient_array(values, atom_count).ravel()

    for column in range(coordinates.size):
        offset = np.zeros_like(coordinates)
        offset.flat[column] = step
        raw[:, column] = (gradient(coordinates + offset) - gradient(coordinates - offset)) / (2 * step)
    return (raw + raw.T) * 0.5, float(np.linalg.norm(raw - raw.T))


def vibrations(system, hessian, *, state=None, method="finite-difference Hessian of analytic gradients"):
    """Build a results vibrations section with the masses on the Forte2 System."""
    from .vibrations import harmonic_analysis

    frequencies, modes = harmonic_analysis(system.atomic_positions, system.atomic_masses, hessian)
    section = {"method": method, "frequencies": frequencies.tolist(), "modes": modes.tolist()}
    if state is not None:
        section["state"] = index(state)
    return section


@dataclass(frozen=True)
class Shown:
    """Handle to the last queued command and its applied vector scale.

    Attributes
    ----------
    future : object
        Future returned by the viewer's last command.
    scale : float or None
        Applied scale in angstrom per atomic unit of the quantity shown.
        None when the command did not specify a scale.
    """

    future: object
    scale: float | None = None


def _scale_for_length(magnitude, length, quantity):
    if magnitude == 0:
        raise ValueError(f"Cannot scale zero {quantity}. Supply an explicit scale.")
    return length / float(magnitude)


def show_orbitals(viewer, method, *, indices=None, title=None) -> Shown:
    """Load a results document and optionally show selected orbitals.

    Parameters
    ----------
    viewer : object
        Notebook viewer supporting sequential commands.
    method : Method or dict
        Executed Forte2 method (loaded as v1) or a v1 or v2 results document.
    indices : iterable of int, optional
        One-based orbital indices to show in the current viewer mode.
    title : str, optional
        Results title and filename stem.

    Returns
    -------
    Shown
        Future for loading, or for showing the selected orbitals if given.
    """
    if isinstance(method, dict):
        document = {**method, "title": title} if title else method
    else:
        document = results(method, version=1, gradients=False, dipoles=False, title=title)
    future = viewer.load_results(document, clear_first=True)
    if indices is not None:
        future = viewer.show_orbitals(indices)
    return Shown(future)


def show_forces(
    viewer,
    method,
    root=None,
    *,
    scale=None,
    max_length=1.0,
    name="forces",
    color="#B22D73",
) -> Shown:
    """Draw one force arrow per atom on the viewer's active structure.

    Parameters
    ----------
    viewer : object
        Notebook viewer supporting sequential commands.
    method : MCOptimizer, RHF, UHF, GHF or dict
        Method or results document with forces in the active structure's atom order.
    root : int, optional
        Zero-based root for MCOptimizer. Use None for SCF.
    scale : float, optional
        Angstrom per Hartree/bohr. If omitted, scale the largest force to
        ``max_length``.
    max_length : float, optional
        Length in angstrom of the largest force arrow for automatic scaling.
    name, color : str, optional
        Vector set name and color.

    Returns
    -------
    Shown
        Future and applied scale, which can be reused for another state.
    """
    values = forces(method, root=root)
    if scale is None:
        import numpy as np

        scale = _scale_for_length(
            np.linalg.norm(values, axis=1).max(), max_length, "forces"
        )
    future = viewer.set_atom_vectors(
        name, values.tolist(), color, scale=scale, atomic_numbers=atomic_numbers(method)
    )
    return Shown(future, scale)


def show_dipole(
    viewer, method, root, *, scale=None, length=1.5, name="dipole", color="#2365C6"
) -> Shown:
    """Draw a neutral state's total dipole at the center of mass.

    Parameters
    ----------
    viewer : object
        Notebook viewer supporting sequential commands.
    method : ActiveSpaceDriver or dict
        Executed driver with ``do_transition_dipole=True`` or a results document.
    root : int
        Zero-based absolute root index.
    scale : float, optional
        Angstrom per atomic unit of dipole. If omitted, use ``length``
        to scale the dipole.
    length : float, optional
        Arrow length in angstrom for automatic scaling.
    name, color : str, optional
        Arrow name and color.

    Returns
    -------
    Shown
        Future and applied scale.

    Raises
    ------
    ValueError
        If the dipole is unavailable or zero without an explicit scale.
    """
    vector = state_dipole(method, root)
    if scale is None:
        import numpy as np

        scale = _scale_for_length(np.linalg.norm(vector), length, "dipole")
    future = viewer.set_arrow(name, vector.tolist(), color, scale=scale)
    return Shown(future, scale)


def show_transition_dipole(
    viewer, method, i, j, *, length=2.4, name="transition dipole", color="#208375"
) -> Shown:
    """Draw a two-headed transition dipole whose overall sign is arbitrary.

    Parameters
    ----------
    viewer : object
        Notebook viewer supporting sequential commands.
    method : ActiveSpaceDriver or dict
        Executed driver with ``do_transition_dipole=True`` or a results document.
    i, j : int
        Zero-based absolute root indices, in either order.
    length : float, optional
        Arrow length in angstrom.
    name, color : str, optional
        Arrow name and color.

    Returns
    -------
    Shown
        Future for creating the arrow.
    """
    vector, _ = transition_dipole(method, i, j)
    future = viewer.set_arrow(name, vector.tolist(), color, length=length, heads="both")
    return Shown(future)


def show_vibration(viewer, mode, *, arrows=True, amplitude=None) -> Shown:
    """Select a zero-based normal mode on a viewer with a loaded vibration file."""
    settings = {"mode": index(mode), "arrows": arrows}
    if amplitude is not None:
        settings["amplitude"] = amplitude
    return Shown(viewer.set_vibration(**settings))
