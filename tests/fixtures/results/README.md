# Results fixtures

The `valid/` and `invalid/` documents exercise the JavaScript and Python
validators. An invalid fixture wraps a document and its expected error code
and path.

`water_pyscf_hessian_reference.json` contains the analytic density-fitted
RHF Hessian and raw wavenumbers from PySCF 2.15.1. The generator is
[make_water_hessian_reference.py](../../../tools/fixtures/make_water_hessian_reference.py).
It records PySCF's frequency conversion factor and the provenance of its
constants alongside the untouched Hessian and frequencies.

VibeMol uses CODATA 2018 constants. At the same masses and Hessian, the
older PySCF constants give a relative frequency difference of about 1.0e-9,
or about 4e-6 cm⁻¹ at 4000 cm⁻¹. The harmonic analysis comparison expresses
both values using PySCF's recorded factor. The separate Forte2
finite-difference comparison allows 0.2 cm⁻¹.

The direct Forte2 fixtures were generated on 2026-12-03 from release 2026.12.3
at `69ed51cef0ec4a3c4dac3bc70500d681bb25beb3`.

| Fixture | Calculation | Generator |
| --- | --- | --- |
| `cyclopropene_sa2cas43.vibemol.json` | Equal-weight SA2-CASSCF(4,3)/cc-pVDZ with the AVAS C(2p) plane | [make_cyclopropene_sa2cas43.py](../../../tools/fixtures/make_cyclopropene_sa2cas43.py) |
| `ne_sph_qz_forte2.vibemol.json` | Ne RHF/cc-pVQZ with spherical functions | [make_neon_spherical_results.py](../../../tools/fixtures/make_neon_spherical_results.py) |
| `water_rhf_ccpvdz.vibemol.json` | Water RHF/cc-pVDZ with a 0.005 bohr central-difference Hessian | [make_water_results.py](../../../tools/fixtures/make_water_results.py) |
| `ne_cart_qz.vibemol.json` | Conversion of the existing Cartesian Ne Molden fixture with PySCF 2.15.1 | [convert_neon_cartesian_results.py](../../../tools/fixtures/convert_neon_cartesian_results.py) |

Ne g virtuals are degenerate; separate runs may return different bases within the block. Orbital references must come from the same coefficients as the file under test.

`ne_sph_qz_forte2.amplitudes.json` records every orbital at the 64
Molden-reference sample points. The Forte2 evaluator uses the same RHF
coefficient matrix as the results writer. The file records the SHA-256 of
that results document.
