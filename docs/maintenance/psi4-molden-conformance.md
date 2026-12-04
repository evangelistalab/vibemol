# Psi4 Molden contraction normalization

## Before the fix

The pre-fix JavaScript readers were byte-identical to main at
`07193350575727e33b79c42456e472f56aa5def1`. The probes used conda-forge Psi4
1.11 (runtime `1.11a1.dev31`), with one thread. Water RHF/cc-pVDZ Molden and
results files came from the same wavefunction. At 200 fixed points per MO,
Psi4's float64 `compute_phi` times the original AO coefficients supplied the
reference. Both JavaScript readers retained their normal float32 MO storage.
The probe accumulated each shell sample in float64 to isolate coefficient
storage from rendering-grid rounding.

| Reader | Samples | Largest absolute error | Worst error divided by the pointwise bound |
| --- | ---: | ---: | ---: |
| Water results | 4,800 | 3.18425e-8 | 0.3769381 |
| Water Molden | 4,800 | 0.354780059 | 2,648,270.28 |

The old Molden reader failed on 22 of 24 orbitals. At zero-based MO 15 and
point `[0.7545203696936369, -0.09309191629290581, 0.06657633371651173]` bohr,
Psi4 evaluated 0.0512610916558. The results reader evaluated 0.0512610598133
and the Molden reader evaluated −0.3035189670342.

The following values are contraction norm squares in the Psi4 Molden file,
in file order.

| Atom | Shells in order, with norm² |
| --- | --- |
| O | s 1.000998080253, s 0.258913661184, s 1, p 0.471035900071, p 1, d 1 |
| H (first) | s 0.345314048326, s 1, p 1 |
| H (second) | s 0.345314048326, s 1, p 1 |

For Cartesian neon, the float32 rounding was applied in the results reader's
normalized coefficient basis before mapping back to Psi4's AO basis for the
float64 reference. Across 70 orbitals × 64 points the worst error between
the rounded reference and the results reader was 1.205e-14. At the two
original failure points, both at
`[0.203161653412, 0.238215937417, 0.921195599682]` bohr, the independent
native evaluator gave the following sums and residuals.

| Zero-based MO | Σ abs(Cₖ φₖ) | Error against the rounded reference |
| ---: | ---: | ---: |
| 60 | 26.635927157503 | 2.22e-16 |
| 68 | 12.209043609940 | 9.68e-16 |

## Molden fixture inventory

| File | Contractions | Largest abs(N − 1) |
| --- | ---: | ---: |
| `python/tests/data/cyclopropene_cas43.molden` | 13 | 7.922e-12 |
| `python/tests/data/cyclopropene_sa2cas43.molden` | 30 | 1.047e-11 |
| `tests/fixtures/molden-g/ne_cart_qz.molden` | 15 | 8.438e-15 |
| `tests/fixtures/molden-g/ne_sph_qz_forte2.molden` | 15 | 6.604e-12 |
| `tests/fixtures/results/water_rhf_ccpvdz_psi4.molden` | 12 | 0.491164407 |

The inline Molden fixtures in Smoke, Premerge, Scientific buffers, Atomic
identity (browser and Node) and the parser unit tests use single primitives
with contraction coefficients of 1, giving zero deviation. Characterization
loads sample, methane and two-component grids, a recorded PubChem SDF, a Look,
an XYZ trajectory, an XYZ with vibration data, and a two-scene session with
a cube and an XYZ. None of its captures has a Molden basis. The expected
release-baseline change is limited to the two version fields per capture.

## After the fix

Water Molden versus Psi4's native evaluator passed all 4,800 samples.
The worst absolute error is 3.185e-8 and the worst ratio to the pointwise
bound is 0.376988. The largest difference from the results reader was 2.133e-11.
The 1e-10 near-unit guard preserves the coefficients of the four existing
file fixtures exactly.

The first full unit run exposed a missing script dependency in the
file-loader test setup. Its harness now loads `parsers.js` before
`results-format.js`, in the same order as the app. The assertions are unchanged.
