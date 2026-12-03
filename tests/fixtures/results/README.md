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
