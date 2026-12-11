# Results v2 conformance corpus

The Python and browser validators use the same cases and
[format specification](../../../../docs/formats/vibemol-results-v2.md).
The base documents in `documents/` include hand-written structural examples
and six numerical examples. The adjacent format example is copied byte for
byte as `water-scf-example`.

Each file in `cases/` contains a description, either a `base` path relative to
this directory or an inline `document`, and a `patch` array. Patches use
[RFC 6902](https://www.rfc-editor.org/rfc/rfc6902) `add`, `remove`, and `replace`.
Every case supplies an expectation for every profile in `profiles.json`.
`{"sameAs": "kit"}` or `{"sameAs": "browser-core"}` shares an expectation
with the named profile.

The runner compares `conforms` and the ordered diagnostics by severity, code,
and path. It compares the rejected and skipped path/code pairs as sets. Each
listed check must appear with the stated status and, when specified, reason.
An expectation may omit checks unrelated to the behavior under test. Both
validation modes must agree on every field apart from `mode`.

```sh
python -m pytest -q python/tests/test_results_v2_corpus.py
```

## Numerical cases

| Base document | Independent reference |
| --- | --- |
| `water-scf-example` | The published PySCF RHF/STO-3G example, including gradients and normal modes |
| `water-sa3-casscf` | Three equally weighted singlet roots at a fixed, asymmetric water geometry, using PySCF without symmetry, with two orbital sets, three analytic gradients, three transitions and a central energy difference for S1 |
| `spinor-rotated` | PySCF RHF orbitals with a fixed SU(2) rotation and a common complex phase, checked with independent alpha and beta amplitudes |
| `ghost-counterpoise` | RHF water in the basis of a water dimer, including the real-atom harmonic analysis with ghost centers fixed and Mulliken populations on those centers |
| `high-l` | Mixed Cartesian l=5 and pure l=7 PySCF functions with Löwdin-orthonormalized orbitals |
| `water-cartesian-axial` | Cartesian RHF/6-31G** water, converted to axial normalization and declared Molden d order |

The numerical cases pin AO-overlap, probe and orthonormality failures
separately. The three combined-containment cases keep both orbital sets and
all three oscillator strengths verified while varying the S1 gradient or
its energy reference. The legacy case pins an orthonormality warning with
an empty rejected list.

The `kit` profile checks numerical certificates through l=12. Under
`browser-core` and `browser`, the AO evaluator checks real orbitals through l=4.
The `browser` profile also validates revision 1 occupation spectra.
Analytic overlap and two-component evaluation are unavailable in that
profile. Every profile applies the specification's
`precondition`, `missing-input`, `capability` precedence.

## Regenerating references and base documents

Run these offline generators from the repository root with NumPy, SymPy and
PySCF installed. Their outputs record producer versions and the generation
date. The checked-in references were generated with SymPy 1.14.0 and PySCF
2.13.0. The PySCF generators use fixed geometries and the corpus uses probe
seed 84729.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python tools/fixtures/make_solid_harmonics_reference.py \
  --output tests/fixtures/results/v2/references/solid_harmonics.json
python tools/fixtures/make_results_v2_overlap_references.py
python tools/fixtures/make_results_v2_corpus.py
```

The generators use SymPy's exact polynomial evaluation and PySCF/libcint's
AO values and overlap integrals. The kit uses its own evaluator and analytic
integrals. The corpus generator writes base documents. The case patches and
expectations are reviewed against the specification.
