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

The amplitude files preserve the results document SHA-256 and give both the
native evaluator's amplitude and the sum of absolute AO contributions for
each sampled point and orbital. The results-reader tests allow float32
coefficient storage error of `2**-23 * sum(abs(C * AO)) + 1e-12`. Forte2's
neon and cyclopropene references can be regenerated from the committed
coefficients with [write_forte2_orbital_references.py](../../../tools/fixtures/write_forte2_orbital_references.py).

[make_psi4_results.py](../../../tools/fixtures/make_psi4_results.py) records
pure and Cartesian neon at the 64 Molden-reference points, and water at 200
fixed points. It evaluates every orbital using Psi4's `BasisSet.compute_phi`
and the same wavefunction's coefficients. Both of the water files use that
wavefunction. `psi4-wavenumber-factor.json` records the factor from the
QCDB harmonic analysis for comparisons with VibeMol's CODATA 2018 factor.

## Unrestricted H₂ Molden fixture

`h2_uhf_ccpvdz_pyscf.molden` records a broken-symmetry UHF solution for
H₂ in PySCF 2.13.0. The H atoms are at (0, 0, −1.5) and (0, 0, +1.5) Å
with a spherical cc-pVDZ basis and `spin=0`. A localized density places
one α electron on the first atom and one β electron on the second.
Each channel has ten orbitals and one occupied orbital. The converged
energy is −0.998721125461 Eh and the occupied α and β orbitals have
absolute overlap 0.071558588642.

```python
import numpy as np
from pyscf import gto, scf
from pyscf.tools import molden

mol = gto.M(atom="H 0 0 -1.5; H 0 0 1.5", basis="cc-pvdz", unit="Angstrom", spin=0)
guess = np.zeros((2, mol.nao, mol.nao))
for spin, (first, _) in enumerate(mol.aoslice_by_atom()[:, 2:]):
    guess[spin, first, first] = 1
uhf = scf.UHF(mol)
uhf.conv_tol = 1e-12
uhf.kernel(dm0=guess)
assert uhf.converged
molden.from_scf(uhf, "h2_uhf_ccpvdz_pyscf.molden", ignore_h=False)
```

## Unrestricted lithium doublet Molden fixture

`li_uhf_ccpvdz_pyscf.molden` records a Li UHF/cc-pVDZ doublet from
PySCF 2.13.0. Each spin channel has 14 orbitals. Alpha occupies two and beta
occupies one. The converged energy is −7.432420527596 Eh and ⟨S²⟩ is 0.75000054.

```python
from pyscf import gto, scf
from pyscf.tools import molden

mol = gto.M(atom="Li 0 0 0", basis="cc-pvdz", spin=1)
uhf = scf.UHF(mol)
uhf.conv_tol = 1e-12
uhf.kernel()
assert uhf.converged
assert tuple(int(occupations.sum()) for occupations in uhf.mo_occ) == (2, 1)
molden.from_scf(uhf, "li_uhf_ccpvdz_pyscf.molden", ignore_h=False)
```

### Synthetic water lattice for orbital grid tests

[make_water_lattice.py](make_water_lattice.py) generates
`water_lattice_5x4x3.molden` from the Psi4 water fixture
`water_rhf_ccpvdz_psi4.molden`. Run it with Python 3.10 or later. It translates
60 copies of water by multiples of 3.1 Å on a 5 × 4 × 3 lattice and retains
their cc-pVDZ shells (180 atoms, 1,440 basis functions). The four rows use
water MOs 2, 3, (4 + 5)/√2 and (4 − 5)/√2, scaled by 1/√60 per site.
Both mixtures use the mean of the two source energies. The first row has constant sign and
the next three alternate sign along x, y and z. These four synthetic rows
exercise rendering and cache behavior. They do not describe a calculated
electronic state of a water cluster.
