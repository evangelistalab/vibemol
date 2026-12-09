"""Record independent references for the browser Results v2 numerical kernels."""

import json
import math
from pathlib import Path
import random

import numpy as np


OUTPUT = Path(__file__).resolve().parents[2] / "tests/fixtures/results/v2/references/numerical_kernels.json"


def reference_motion(positions, masses):
    coordinates = np.asarray(positions, dtype=float)
    weights = np.sqrt(masses)[:, None]
    centered = coordinates - np.average(coordinates, axis=0, weights=masses)
    axes = np.eye(3)
    cols = [(weights * axis).ravel() for axis in axes]
    cols.extend((weights * np.cross(axis, centered)).ravel() for axis in axes)
    directions, singular, _ = np.linalg.svd(np.column_stack(cols), full_matrices=False)
    kept = singular > 1e-8 * singular[0]
    projector = directions[:, kept] @ directions[:, kept].T
    return {
        "positions": positions, "masses": masses, "rank": int(kept.sum()), "projector": projector.tolist(),
    }


def main():
    rng = random.Random(84729)
    boundaries = [2**-1015, 2**-28, 0.84375, 1.25, 1 / 0.35, 6.0]
    positives = [0.0, 5e-324, 1e-300, 1e-70, 1e-6, 0.1, 1.0, 8.0, 1e100]
    positives.extend(x for b in boundaries for x in (math.nextafter(b, 0), b, math.nextafter(b, math.inf)))
    positives.extend(rng.uniform(0, 6) for _ in range(50))
    terms = [
        [], [0.0, -0.0], [1e16, 1.0, -1e16], [1e16, 1.0, 1e-16], [1e16, 1.0, -1e-16],
        [-1e16, -1.0, -1e-16], [1e-300, 1e300, -1e300], [1.0, 2**-53, 2**-54],
        [2**-1022, -2**-1022, 5e-324], [0.1] * 1000, [2**100, 2**50, 1.0, -2**100, -2**50],
    ]
    for _ in range(24):
        values = [math.ldexp(rng.uniform(-1, 1), rng.randrange(-800, 801)) for _ in range(30)]
        terms.append(values)
    references = {
        "erf": [{"input": sign * x, "output": math.erf(sign * x)} for x in sorted(set(positives)) for sign in (1, -1)],
        "fsum": [{"inputs": inputs, "output": math.fsum(inputs)} for inputs in terms],
        "rigidMotion": {
            "singleAtom": reference_motion([[2, 1, -3]], [12]),
            "linear": reference_motion([[1, 2, 3], [0, 0, 0], [-2, -4, -6]], [1, 2, 3]),
            "belowRankCut": reference_motion([[0, 0, 0], [1, 0, 0], [-1, 1e-9, 0]], [2, 2, 2]),
            "aboveRankCut": reference_motion([[0, 0, 0], [1, 0, 0], [-1, 1e-6, 0]], [2, 2, 2]),
            "nonlinear": reference_motion([[1, 0, 0], [0, 1, 0], [0, 0, 0]], [16, 1, 1]),
        },
    }
    OUTPUT.write_text(json.dumps(references, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
