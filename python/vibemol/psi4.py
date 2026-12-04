"""Export computed Psi4 SCF wavefunctions as VibeMol results documents."""

from __future__ import annotations

from datetime import datetime, timezone
from math import pi, prod, sqrt
import re

import numpy as np

from .results import _CONVENTIONS, _UNITS, save as save, validate


def _pure_to_cca(l: int) -> tuple[int, ...]:
    """Psi4 source indices in CCA order, from magnetic quantum number −l to +l."""
    return tuple(0 if m == 0 else 2 * m - 1 if m > 0 else -2 * m for m in range(-l, l + 1))


def _odd_double_factorial(power: int) -> int:
    return prod(range(2 * power - 1, 0, -2))


def _normalized_coefficient(l: int, exponent: float, coefficient: float) -> float:
    """Remove the axial primitive normalization already included by Psi4."""
    normalization = (2 * exponent / pi) ** 0.75 * (4 * exponent) ** (l / 2)
    return coefficient * sqrt(_odd_double_factorial(l)) / normalization


def _cartesian_scales(l: int) -> tuple[float, ...]:
    """MO factors for replacing Psi4's common radial factor with unit-norm components."""
    axial = _odd_double_factorial(l)
    return tuple(
        sqrt(_odd_double_factorial(x) * _odd_double_factorial(y) * _odd_double_factorial(l - x - y) / axial)
        for x in range(l, -1, -1)
        for y in range(l - x, -1, -1)
    )


def _require_psi4():
    try:
        import psi4
    except ModuleNotFoundError as error:
        if error.name != "psi4":
            raise
        raise ImportError("vibemol.psi4 needs Psi4: conda install -c conda-forge psi4") from error
    return psi4


def _reference_type(psi4, wfn):
    # Psi4 implements RKS and UKS through the same RHF and UHF classes.
    for reference in ("ROHF", "UHF", "RHF", "ROKS", "UKS", "RKS"):
        cls = getattr(psi4.core, reference, None)
        if cls is not None and isinstance(wfn, cls):
            return reference
    raise TypeError("Pass a Psi4 RHF, UHF or ROHF reference SCF wavefunction, including its DFT variants.")


def _structure(molecule):
    numbers = [int(molecule.Z(i)) for i in range(molecule.natom())]
    if 0 in numbers:
        raise ValueError("VibeMol results v1 does not support ghost atoms.")
    return {
        "atomicNumbers": numbers,
        "coordinates": np.asarray(molecule.geometry()).tolist(),
        "charge": int(molecule.molecular_charge()),
        "multiplicity": int(molecule.multiplicity()),
    }


def _basis(basis):
    shells, order, scales = [], [], []
    for index in range(basis.nshell()):
        shell = basis.shell(index)
        l, pure = shell.am, shell.is_pure()
        if l > 4:
            raise ValueError("VibeMol results v1 supports basis shells through g (l = 4).")
        shell_order = _pure_to_cca(l) if pure else range(shell.nfunction)
        order.extend(shell.function_index + i for i in shell_order)
        scales.extend([1.0] * shell.nfunction if pure else _cartesian_scales(l))
        exponents = [shell.exp(i) for i in range(shell.nprimitive)]
        shells.append({
            "atom": basis.shell_to_center(index), "l": l, "pure": pure, "exponents": exponents,
            "coefficients": [_normalized_coefficient(l, exponent, shell.coef(i))
                             for i, exponent in enumerate(exponents)],
        })
    if sorted(order) != list(range(basis.nbf())):
        raise ValueError("Psi4 shells did not supply one index for every basis function.")
    return {"conventions": dict(_CONVENTIONS), "shells": shells}, order, np.asarray(scales)


def _orbital_set(wfn, labels, order, scales, spin):
    beta = spin == "beta"
    transforms = wfn.aotoso().nph
    coefficients = (wfn.Cb() if beta else wfn.Ca()).nph
    energies = (wfn.epsilon_b() if beta else wfn.epsilon_a()).nph
    occupations = (wfn.occupation_b() if beta else wfn.occupation_a()).nph
    if spin == "restricted":
        occupations = [a + b for a, b in zip(occupations, wfn.occupation_b().nph, strict=True)]
    rows = []
    for h, (transform, block, energy, occupation) in enumerate(zip(
            transforms, coefficients, energies, occupations, strict=True)):
        if len(energy) == 0:
            continue
        ao = (transform @ block)[order, :] * scales[:, np.newaxis]
        rows.extend((float(e), h, i, float(occupation[i]), ao[:, i].tolist())
                    for i, e in enumerate(energy))
    rows.sort(key=lambda row: row[:3])
    return {
        "spin": spin, "energies": [row[0] for row in rows],
        "symmetries": [labels[row[1]] for row in rows],
        "occupations": [row[3] for row in rows], "coefficients": [row[4] for row in rows],
    }


def _prefix(multiplicity):
    return {1: "S", 2: "D", 3: "T", 4: "Q"}.get(multiplicity, f"M{multiplicity}-")


def _array(value, shape, label):
    value = np.asarray(value)
    if value.shape != shape or np.iscomplexobj(value) or not np.all(np.isfinite(value)):
        raise ValueError(f"{label} must be a finite real array with shape {shape}.")
    return value


def _dipole(value):
    value = np.asarray(value)
    if value.shape == (1, 3):
        value = value[0]
    return _array(value, (3,), "Dipole").tolist()


def _ground_state(wfn, structure, gradient):
    multiplicity = structure["multiplicity"]
    state = {"index": 0, "label": f"{_prefix(multiplicity)}0", "energy": float(wfn.energy()),
             "multiplicity": multiplicity}
    if gradient is None:
        gradient = wfn.gradient()
    if gradient is not None:
        state["gradient"] = _array(gradient, (len(structure["atomicNumbers"]), 3), "Gradient").tolist()
    for name in ("SCF DIPOLE", "CURRENT DIPOLE"):
        if wfn.has_variable(name):
            state["dipole"] = _dipole(wfn.variable(name))
            break
    return state


_TD_ENERGY = re.compile(r"(TD-.+ ROOT 0 \((\w+)\) -> ROOT ([1-9][0-9]*) \((\w+)\)) EXCITATION ENERGY")
_EXCITATION_ENERGY = "EXCITATION ENERGY"
_TRANSITION_MOMENT = "ELECTRIC DIPOLE TRANSITION MOMENT (LEN)"
_OSCILLATOR_STRENGTH = "OSCILLATOR STRENGTH (LEN)"


def _stored_excitations(wfn, labels):
    """Read globally numbered Psi4 TD variables with the symmetry-qualified aliases.

    Psi4 1.11 does not persist spin with its TD variables. The fallback is for
    ordinary singlet TDSCF results. Pass the explicit list when computing triplets.
    """
    variables = wfn.variables()
    functional = wfn.functional().name().upper()
    prefixes = (f"TD-{functional} ", "TD-DFT ")
    by_root = {}
    symmetry_indices = {label.upper(): index for index, label in enumerate(labels)}
    for prefix in prefixes:
        for key, energy in variables.items():
            match = _TD_ENERGY.fullmatch(key) if key.startswith(prefix) else None
            if not match:
                continue
            stem, initial, root_index, final = match.groups()
            root = int(root_index)
            if root in by_root:
                continue
            symmetry = labels[symmetry_indices[initial] ^ symmetry_indices[final]]
            by_root[root] = {
                _EXCITATION_ENERGY: energy, "SYMMETRY": symmetry, "SPIN": "singlet",
                _TRANSITION_MOMENT: variables[f"{stem} ELECTRIC TRANSITION DIPOLE MOMENT (LEN)"],
                _OSCILLATOR_STRENGTH: variables[f"{stem} {_OSCILLATOR_STRENGTH}"],
            }
    return [by_root[root] for root in sorted(by_root)]


def _excited_states(ground, excitations):
    states, transitions = [], []
    counters = {"singlet": 0, "triplet": 0}
    for index, row in enumerate(excitations, 1):
        spin = row["SPIN"].casefold()
        if spin not in counters:
            raise ValueError(f"Unsupported Psi4 excitation spin {spin!r}. Supply singlet or triplet roots.")
        counters[spin] += 1
        multiplicity = 1 if spin == "singlet" else 3
        states.append({
            "index": index, "label": f"{_prefix(multiplicity)}{counters[spin]} ({row['SYMMETRY']})",
            "multiplicity": multiplicity, "energy": ground["energy"] + float(row[_EXCITATION_ENERGY]),
        })
        transitions.append({
            "from": 0, "to": index, "dipole": _dipole(row[_TRANSITION_MOMENT]),
            "oscillatorStrength": float(row[_OSCILLATOR_STRENGTH]),
        })
    return states, transitions


def _vibration_analysis(wfn, frequencies, structure):
    if frequencies is None:
        return getattr(wfn, "frequency_analysis", None)
    if isinstance(frequencies, dict):
        return frequencies
    reference = _structure(frequencies.molecule())
    if (reference["atomicNumbers"] != structure["atomicNumbers"] or not np.allclose(
            reference["coordinates"], structure["coordinates"], rtol=0, atol=1e-8)):
        raise ValueError("The frequency wavefunction must use the same atoms and geometry within 1e-8 bohr.")
    analysis = getattr(frequencies, "frequency_analysis", None)
    if analysis is None:
        raise ValueError("The supplied Psi4 wavefunction has no harmonic frequency analysis.")
    return analysis


def _datum_array(value):
    return np.asarray(value if isinstance(value, (list, tuple, np.ndarray)) else value.data)


def _vibrations(analysis, atom_count):
    selected = _datum_array(analysis["TRV"]) == "V"
    if not selected.any():
        return None
    omega = _datum_array(analysis["omega"])[selected]
    modes = _datum_array(analysis["x"])[:, selected].T.reshape(-1, atom_count, 3)
    section = {
        "state": 0, "method": "Psi4 harmonic analysis",
        "frequencies": np.where(omega.imag != 0, -np.abs(omega), omega.real).tolist(),
        "modes": _array(modes, modes.shape, "Vibrational modes").tolist(),
        "reducedMasses": _datum_array(analysis["mu"])[selected].tolist(),
    }
    if "IR_intensity" in analysis:
        section["irIntensities"] = _datum_array(analysis["IR_intensity"])[selected].tolist()
    return section


def results(wfn, *, gradient=None, excitations=None, frequencies=None, title=None) -> dict:
    """Export a Psi4 SCF reference with optional computed gradient, TDSCF, and modes.

    TDSCF exports use length-gauge transition properties. Pass the list from
    `tdscf_excitations` for explicit spin labels. A separate frequency wavefunction
    must have the same geometry and atom order.
    """
    psi4 = _require_psi4()
    from . import __version__

    reference = _reference_type(psi4, wfn)
    molecule = wfn.molecule()
    structure = _structure(molecule)
    basis, order, scales = _basis(wfn.basisset())
    labels = molecule.irrep_labels()
    spins = ("restricted",) if wfn.same_a_b_orbs() else ("alpha", "beta")
    ground = _ground_state(wfn, structure, gradient)
    if excitations is None:
        excitations = _stored_excitations(wfn, labels)
    excited, transitions = _excited_states(ground, excitations)
    functional = wfn.functional().name()
    method = reference if functional.upper() == "HF" else f"{functional} ({reference})"
    doc = {
        "schema": "vibemol.results", "version": 1, "title": title or f"Psi4 {method}",
        "source": {"program": "Psi4", "programVersion": psi4.__version__, "method": method,
                   "producer": f"vibemol-widget {__version__}", "created": datetime.now(timezone.utc).isoformat()},
        "units": dict(_UNITS), "structure": structure, "basis": basis,
        "orbitals": {"sets": [_orbital_set(wfn, labels, order, scales, spin) for spin in spins]},
        "states": [ground, *excited],
    }
    if transitions:
        doc["transitions"] = transitions
    analysis = _vibration_analysis(wfn, frequencies, structure)
    if analysis is not None:
        section = _vibrations(analysis, len(structure["atomicNumbers"]))
        if section is not None:
            doc["vibrations"] = section
    validate(doc)
    return doc


def load(viewer, wfn, **kwargs):
    """Send a Psi4 results document through the viewer's command queue."""
    return viewer.load_results(results(wfn, **kwargs))
