"""Harmonic analysis of a Cartesian Hessian with NumPy."""

import math

import numpy as np


# CODATA 2018 SI values of E_h, a_0 and m_u, and the exact SI speed of light.
_HARTREE_J = 4.3597447222071e-18
_BOHR_M = 5.29177210903e-11
_AMU_KG = 1.66053906660e-27
_SPEED_OF_LIGHT_M_S = 299792458
WAVENUMBER_FACTOR = math.sqrt(_HARTREE_J / (_AMU_KG * _BOHR_M**2)) / (
    2 * math.pi * 100 * _SPEED_OF_LIGHT_M_S
)


def _real_array(value, name):
    array = np.asarray(value)
    if np.iscomplexobj(array) or not np.issubdtype(array.dtype, np.number):
        raise ValueError(f"{name} must contain real numbers.")
    array = array.astype(np.float64, copy=False)
    if not np.all(np.isfinite(array)):
        raise ValueError(f"{name} must be finite.")
    return array


def _internal_coordinates(coordinates, masses):
    """Orthonormal mass-weighted basis perpendicular to rigid motions."""
    natoms = len(masses)
    centered = coordinates - np.average(coordinates, weights=masses, axis=0)
    translations = np.broadcast_to(np.eye(3), (natoms, 3, 3))
    rotations = np.cross(np.eye(3)[:, None, :], centered).transpose(1, 2, 0)
    radius = np.linalg.norm(centered)
    if radius:
        # Use the geometry scale so the rank test does not depend on bond length.
        rotations /= radius
    rigid = np.concatenate((translations, rotations), axis=2)
    rigid = (rigid * np.sqrt(masses)[:, None, None]).reshape(3 * natoms, 6)
    basis, values, _ = np.linalg.svd(rigid, full_matrices=True)
    tolerance = max(rigid.shape) * np.finfo(values.dtype).eps * values[0]
    rank = np.count_nonzero(values > tolerance)
    return basis[:, rank:]


def harmonic_analysis(coordinates_bohr, masses_amu, hessian):
    """Return wavenumbers and unit-norm Cartesian modes in structure order.

    The Hessian is a (3N, 3N) Cartesian matrix in hartree/bohr². Frequencies
    are ascending in cm⁻¹, with negative values for imaginary frequencies.
    Mode displacements have shape (nmodes, N, 3).
    """
    coordinates = _real_array(coordinates_bohr, "Coordinates")
    masses = _real_array(masses_amu, "Masses")
    hessian = _real_array(hessian, "Hessian")
    if masses.ndim != 1 or not masses.size or np.any(masses <= 0):
        raise ValueError("Expected a nonempty vector of positive atomic masses.")
    if coordinates.shape != (masses.size, 3):
        raise ValueError("Expected one Cartesian coordinate per atomic mass.")
    if hessian.shape != (3 * masses.size, 3 * masses.size):
        raise ValueError("Expected a Hessian with shape (3N, 3N).")

    internal = _internal_coordinates(coordinates, masses)
    inverse_roots = np.repeat(1 / np.sqrt(masses), 3)
    weighted = ((hessian + hessian.T) * 0.5) * np.outer(inverse_roots, inverse_roots)
    eigenvalues, eigenvectors = np.linalg.eigh(internal.T @ weighted @ internal)
    frequencies = np.sign(eigenvalues) * np.sqrt(np.abs(eigenvalues)) * WAVENUMBER_FACTOR
    modes = (internal @ eigenvectors).T * inverse_roots
    modes /= np.linalg.norm(modes, axis=1, keepdims=True)
    return frequencies, modes.reshape(len(frequencies), masses.size, 3)
