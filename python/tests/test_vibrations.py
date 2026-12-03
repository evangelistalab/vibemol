"""Scientific checks for harmonic analysis without a Forte2 dependency."""

import json
import math
from pathlib import Path

import numpy as np
import pytest

from vibemol.vibrations import WAVENUMBER_FACTOR, harmonic_analysis


_REFERENCE = Path(__file__).resolve().parents[2] / "tests/fixtures/results/water_pyscf_hessian_reference.json"


@pytest.mark.parametrize("spring", [0.38, -0.38])
def test_diatomic_frequency(spring):
    coords = [[0, 0, -0.5], [0, 0, 0.5]]
    masses = [1.00784, 15.9994]
    stretch = np.array([0, 0, -1, 0, 0, 1])
    frequencies, modes = harmonic_analysis(coords, masses, spring * np.outer(stretch, stretch))
    spring_si = abs(spring) * 4.3597447222071e-18 / (5.29177210903e-11)**2
    reduced_mass = 1.66053906660e-27 / sum(1 / value for value in masses)
    expected = math.copysign(math.sqrt(spring_si / reduced_mass) / (2 * math.pi * 29979245800), spring)
    assert frequencies.shape == (1,)
    np.testing.assert_allclose(frequencies, [expected], rtol=1e-10, atol=0)
    assert modes.shape == (1, 2, 3)
    np.testing.assert_allclose(np.linalg.norm(modes[0]), 1.0, rtol=1e-10, atol=0)
    np.testing.assert_allclose(np.asarray(masses) @ modes[0], [0, 0, 0], rtol=0, atol=1e-12)


@pytest.fixture(scope="module")
def water_reference():
    return json.loads(_REFERENCE.read_text())


@pytest.fixture(scope="module")
def water(water_reference):
    doc = water_reference
    return tuple(np.asarray(doc[key]) for key in (
        "coordinatesBohr", "massesAmu", "hessianEhPerBohr2", "frequenciesCm1",
    ))


def test_wavenumber_conversion_uses_codata_2018():
    assert math.isclose(WAVENUMBER_FACTOR, 5140.487143715828, rel_tol=1e-12)


def test_matches_pyscf_reference(water, water_reference):
    coords, masses, hessian, expected = water
    frequencies, modes = harmonic_analysis(coords, masses, hessian)
    pyscf_factor = water_reference["frequencyConversionFactorCm1"]
    in_pyscf_units = frequencies * pyscf_factor / WAVENUMBER_FACTOR
    residuals = in_pyscf_units - expected
    np.testing.assert_allclose(
        in_pyscf_units, expected, rtol=0, atol=1e-9,
        err_msg=f"VibeMol factor {WAVENUMBER_FACTOR!r}, PySCF factor {pyscf_factor!r}, "
                f"per-mode residuals (cm^-1) {residuals.tolist()}",
    )
    np.testing.assert_allclose(np.linalg.norm(modes.reshape(3, -1), axis=1), [1, 1, 1])


def test_rotation_and_translation_invariance(water):
    coords, masses, hessian, _ = water
    original, _ = harmonic_analysis(coords, masses, hessian)
    rng = np.random.default_rng(20261203)
    for _ in range(5):
        rotation, _ = np.linalg.qr(rng.standard_normal((3, 3)))
        rotation[-1] *= np.linalg.det(rotation)
        transform = np.kron(np.eye(len(masses)), rotation)
        frequencies, _ = harmonic_analysis(
            coords @ rotation.T + rng.normal(size=3), masses, transform @ hessian @ transform.T
        )
        np.testing.assert_allclose(frequencies, original, rtol=1e-8, atol=0)


def test_rigid_body_contamination_is_projected_out(water):
    coords, masses, hessian, _ = water
    original, _ = harmonic_analysis(coords, masses, hessian)
    origin = np.average(coords, weights=masses, axis=0)
    translation = np.broadcast_to([0.3, -0.7, 0.2], coords.shape)
    rotation = np.cross([0.8, 0.3, -0.2], coords - origin)
    rigid = (masses[:, None] * (translation + rotation)).ravel()
    other = np.linspace(-0.7, 0.3, coords.size)
    contamination = 2 * np.outer(rigid, rigid) + np.outer(rigid, other) + np.outer(other, rigid)
    frequencies, _ = harmonic_analysis(coords, masses, hessian + contamination)
    np.testing.assert_allclose(frequencies, original, rtol=1e-8, atol=0)


def test_finite_difference_hessian_for_a_pair_potential():
    from vibemol.forte2 import hessian

    class Pair:
        def __init__(self, positions):
            self.atomic_positions = np.asarray(positions)

        def with_geometry(self, coordinates, *, unit):
            assert unit == "bohr"
            return Pair(coordinates)

    class Calculation:
        converged = True

        def __init__(self, pair):
            self.pair = pair

        def gradient(self, *, root):
            assert root == 1
            vector = np.diff(self.pair.atomic_positions, axis=0)[0]
            radius = np.linalg.norm(vector)
            displacement = radius - 1.3
            force = (0.5 * displacement + 0.8 * displacement**3) * vector / radius
            return np.stack((-force, force))

    pair = Pair([[0, 0, 0], [0, 0, 1.8]])
    radial_derivative = 0.5 * (1.8 - 1.3) + 0.8 * (1.8 - 1.3)**3
    radial_curvature = 0.5 + 2.4 * (1.8 - 1.3)**2
    block = np.diag([radial_derivative / 1.8, radial_derivative / 1.8, radial_curvature])
    expected = np.block([[block, -block], [-block, block]])
    errors = []
    for step in (0.02, 0.01, 0.005):
        actual, asymmetry = hessian(Calculation, pair, root=1, step=step)
        assert asymmetry >= 0
        np.testing.assert_array_equal(actual, actual.T)
        errors.append(np.linalg.norm(actual - expected))
    ratios = np.asarray(errors[:-1]) / errors[1:]
    np.testing.assert_allclose(ratios, [4, 4], rtol=0.02, atol=0)
