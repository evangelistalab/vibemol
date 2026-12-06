# VibeMol results format v1

A results document is UTF-8 JSON with `"schema": "vibemol.results"` and
`"version": 1`. Readers identify it by the schema field. The suggested file
suffix is `.vibemol.json`. Keep files below 25 MB for interactive use. The
Python writer warns above that size.

The required keys are `schema`, `version`, `title`, `source`, `units` and
`structure`. Optional sections are `basis`, `orbitals`, `states`, `transitions`
and `vibrations`. See the [JSON Schema](vibemol-results-v1.schema.json) and the
[complete example](../../tests/fixtures/results/valid/complete.json).

See the [version 2 draft](vibemol-results-v2.md) for the next format revision.

## Metadata and units

`title` is a non-blank string. The `source` object records `program`,
`programVersion`, `method`, `producer` and `created` as strings. A producer
should set `created` to an ISO 8601 timestamp. The source fields are
informational.

The `units` object has these values.

| Field | Value | Quantity |
| --- | --- | --- |
| `length` | `bohr` | Structure coordinates, basis centers and vibration displacements |
| `energy` | `hartree` | Electronic and orbital energies |
| `gradient` | `hartree/bohr` | Cartesian energy derivatives |
| `dipole` | `e*bohr` | Electric dipoles |
| `frequency` | `cm^-1` | Harmonic wavenumbers |
| `mass` | `amu` | Reduced masses |

## Structure, basis and orbitals

- `structure.atomicNumbers` contains atomic numbers from 1 to 100, the
  app's supported element range. `coordinates` contains one `[x, y, z]` row
  per atom in that order. `charge` and positive `multiplicity` are optional
  integers.
- `basis.conventions` uses `{"sphericalOrder":"cca","cartesianOrder":"cca","primitives":"normalized"}`.
  Each shell has a zero-based `atom`, angular momentum `l` from 0 through 4,
  a boolean `pure`, and equally sized `exponents` and `coefficients`.
  Exponents are positive. The atom supplies the shell center.
- In a pure shell, real spherical functions follow CCA order
  $m=-l,\ldots,+l$. In a Cartesian shell, the powers of $x$ decrease
  first, then the powers of $y$ decrease for each fixed power of $x$.
  A Cartesian d shell is `xx, xy, xz, yy, yz, zz`.
- A Cartesian primitive $x^a y^b z^c e^{-\alpha r^2}$ is normalized
  individually so its squared integral is 1. For $l=a+b+c$, its
  normalization is $(2\alpha/\pi)^{3/4}(4\alpha)^{l/2}$ divided by the
  square root of $(2a-1)!!(2b-1)!!(2c-1)!!$, with $(-1)!!=1$.
  A contraction uses the same shell coefficients for its normalized
  components. This is the convention of the app's Cartesian Molden d, f
  and g evaluator.
- The results and Molden readers normalize each contracted function by
  dividing its primitive coefficients by the contraction norm $N$, where
  $N^2=\sum_{ij} c_i c_j (2\sqrt{\alpha_i\alpha_j}/(\alpha_i+\alpha_j))^{l+3/2}$.
  The Molden reader treats the s and p parts of an sp shell separately.
  Readers leave coefficients unchanged when $|N-1|\le 10^{-10}$.
- `orbitals.sets` contains a restricted set or spin-separated `alpha` and
  `beta` sets. Each spin label occurs at most once. Each set has one
  coefficient row per molecular orbital, with one entry per basis function.
  Traverse shells in file order and each shell in its declared CCA order.
  The `energies` and `occupations` arrays align with the rows. Optional
  `symmetries` and `spaces` arrays have the same length. Space labels are
  `frozen_core`, `core`, `active`, `virtual` and `frozen_virtual`.
  Orbitals require a basis.

## States, transitions and vibrations

- Each state has a unique non-negative integer `index`, a `label`, an
  `energy`, and optional `multiplicity`, `gradient` and `dipole`.
  The gradient contains one Cartesian energy derivative per atom. The
  dipole has three components and includes both nuclei and electrons.
- A transition has `from` and `to` state indices, a three-component
  `dipole`, and a dimensionless `oscillatorStrength`. Its ordered pair of
  indices is unique and contains two different states. Older widget exports
  can contain diagonal entries copied from the state dipoles. The app warns
  with `ignored-self-transition` and skips those entries. State dipoles
  remain available on their states.
- Vibrations have a `method` and one row in `modes` per value in
  `frequencies`. Each row contains a Cartesian displacement for every atom
  in structure order. Flattened displacements have unit Euclidean norm.
  Readers allow 1e-9 numerical error in that norm. Negative frequencies
  denote imaginary modes. An optional `state` identifies the electronic
  state. Optional `reducedMasses` and `irIntensities` each have one entry
  per mode. IR intensities are in km/mol.

## Validation and compatibility

Scientific numeric fields contain finite numbers. Validation checks both
the shape of each section and relationships such as atom counts, orbital
dimensions and state indices. Readers reject other major versions and
report ignored keys as `{code: "unknown-key", path}` warnings. Paths use
`$` for the document and zero-based bracketed indices for arrays.

The JavaScript and Python validators return `{warnings}` on success and
raise a `ResultsError` with a `code`, `path` and message on invalid input.
The [shared fixtures](../../tests/fixtures/results/) exercise both
implementations.

VibeMol uses CODATA 2018 constants to convert harmonic frequencies to
cm⁻¹. PySCF 2.15.1 uses older CODATA constants, so its wavenumbers for the
same Hessian and masses differ by about 1.0e-9 relative, or 4e-6 cm⁻¹ near
4000 cm⁻¹. The water conformance test uses PySCF's factor when comparing
against its raw wavenumbers.
