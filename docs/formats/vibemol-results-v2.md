# VibeMol results format, version 2

Status: the core blocks are stable from VibeMol 0.10.25, `orbitals.spectra` revision 1 from VibeMol 0.10.26, and `states.configurations` revision 1 from VibeMol 0.10.27 (Section 18.2); the other analysis block revisions remain provisional (Section 2.2). The Python conformance kit implements every check, and VibeMol reads the core blocks, and the analysis blocks it displays, with its browser profile; a reader without analysis displays uses the browser-core profile. Version 1 remains supported.

This document is self-contained. It specifies every field of a v2 document, not only the changes from v1. It also explains the design choices that a reviewer is most likely to question. A complete example document generated from a real calculation sits next to this file: `vibemol-results-v2-example.vibemol.json`.

Revision 3, as amended on approval, is the basis of this implementation. Appendix C lists the changes between revisions.

## 0. Notes for the reader

Revision 3 is the basis for implementation. Its main changes from revision 2:

1. **Diagnostics and containment** (Section 14). A failed check rejects or flags the narrowest field it tested, never the objects that merely mention that field. Every reader returns one diagnostic report, which separates values that were verified, values that could not be verified, values flagged as inconsistent and values that were rejected.
2. **Explicit stages** (Section 4.2). A document with several stages names the stage of every value. Nothing is inferred.
3. **Delivery in two tiers** (Sections 2.2 and 18). Core blocks are stable from the first release. Analysis blocks carry a declared revision, start provisional, and may be skipped by readers that do not display them.
4. **Must-understand features** (Section 2.2). Ghost centers are specified. External point charges are reserved: a document that uses them is rejected until a later revision defines them.
5. **Corrections** to root numbering, property identity, energy records, partial electron counts, two-component probes, picture-change rules and the acceptance fixtures.

Section 19 lists what remains open. Background that motivates the design is summarized in Appendix B.

**The required-field rule.** A field is required only if omitting it can change the scientific interpretation of another value in the document, or can make a valid result fail validation. Everything else is optional or lives in a free-form `parameters` or `settings` object. The energy gap used for an oscillator strength meets the rule. The plane normal of an AVAS π subspace does not.

## 1. Purpose and scope

A results document carries what a molecular viewer and an analysis agent need from one quantum chemistry calculation at one geometry:

- the molecular structure, including ghost centers that carry basis functions but no nucleus;
- the atomic-orbital (AO) basis;
- the calculation stages (for example SCF, then CASSCF, then DSRG-MRPT2) with their settings and convergence;
- molecular orbitals, including two-component spinors, with the reference and relativistic treatment that produced them;
- the partition of those orbitals into frozen-core, core, active and virtual subspaces, how the active orbitals were selected, and which orbital rotations were constrained;
- embedding fragments and the assignment of orbitals to them;
- state sectors: the electron number, spin, symmetry and occupation limits that define a group of states on a partition;
- electronic states with one or more energies each, gradients, dipoles, spin expectation values and leading configurations;
- ensembles of states with their weights and ensemble energies;
- transitions between states, with real or complex transition dipoles;
- named properties owned by atoms, orbitals, orbital pairs or states, such as atomic charges, quadrupoles and orbital correlation measures;
- one harmonic vibrational analysis;
- a certificate that lets any reader verify that it interprets the basis and orbitals as the producer meant them.

The format is code-neutral. Any program can write it, and readers do not need to know which program wrote it.

Out of scope for v2:

- CI vectors and wavefunction amplitudes beyond a bounded list of leading configurations (Section 9.5);
- density matrices, transition density matrices and gridded densities (Appendix D);
- natural transition orbitals (Appendix D);
- nonadiabatic couplings and other phase-sensitive state-pair vectors (Appendix D);
- quantities that connect different electron numbers, such as Dyson orbitals (Appendix D);
- trajectories, optimization paths and root tracking across geometries, which need a companion multi-document format (Appendix D);
- more than one harmonic analysis per document;
- model Hamiltonians without nuclei and Gaussian shells, such as Hubbard models, which need a distinct site-based profile;
- periodic systems;
- ECP parameters (only the number of core electrons per atom is recorded);
- Slater-type orbitals and numerical AOs;
- bond functions and other basis centers away from atoms;
- external point charges, which are reserved as a must-understand feature (Section 2.2) until a later revision defines them.

## 2. Document, encoding and extension model

### 2.1 Encoding

- A document is a UTF-8 JSON object. The suggested file suffix is `.vibemol.json`.
- Every scientific number must be finite. NaN and infinity are not valid JSON and are rejected.
- Integers are JSON numbers with no fractional part.
- Keep documents below 25 MB for interactive use; writers should warn above that. Typed buffers (Section 12) roughly halve the size of large matrices.
- Paths in messages use `$` for the document root and zero-based bracketed indices for arrays, for example `$.orbitals.sets[0].coefficients[4]`.
- Readers and validators describe every problem in one diagnostic report (Section 14.2). Section 14.5 lists the codes.
- Readers report keys they do not recognize as `unknown-key` warnings and otherwise ignore them.
- Readers reject documents whose `version` they do not support.

### 2.2 Required features and analysis blocks

Two mechanisms let the format grow without changing the meaning of existing files.

**Required features.** `requires` is an optional top-level array of feature identifiers. A required feature is one that a reader cannot ignore without misreading fields it does interpret. A reader that does not implement every listed feature rejects the whole document with `unsupported-feature`, naming the feature. Identifiers that a reader does not recognize are unsupported features, which is how a later revision can add one safely.

| Feature | Meaning | Status in revision 3 |
| --- | --- | --- |
| `ghost-centers` | Some centers are ghost centers: they carry basis functions but no nuclear charge, electrons or mass (Section 5) | Defined |
| `external-charges` | External point charges that interact with the electrons and nuclei | Reserved. No v2 reader implements it, so a document that lists it is rejected. Producers must not write external charges until a later revision defines their payload and their energy and property conventions |

A document in which any `structure.ghost` entry is `true` must list `ghost-centers`; otherwise the error is `missing-required-feature`. A reader that does not implement ghost centers rejects any document with a `true` ghost entry, whether or not the document lists the feature.

**Analysis blocks.** Core blocks carry no revision: this specification fixes their meaning, and they are stable from the first release that implements them. Once a producer writes a stable field, its scientific meaning stays fixed for every existing file. Analysis blocks carry a revision. `blockRevisions` is an optional top-level object that maps each analysis block a document uses to the revision of that block it follows, for example `"blockRevisions": {"properties.entries": 1}`. The declaration stays in the file for as long as the block is written, whether its revision is provisional or stable.

| Block | Sections | Revision 1 |
| --- | --- | --- |
| `orbitals.embeddings` | 7.3 | provisional |
| `orbitals.spectra` | 7.4 | stable from VibeMol 0.10.26 |
| `properties.entries`, with `properties.definitions` | 8.2 and 8.3 | provisional |
| `states.configurations` | 9.5 | stable from VibeMol 0.10.27 |

Rules:

- A document that contains an analysis block declares it with its revision. An undeclared analysis block is the error `undeclared-block`, and the block is skipped.
- A reader that implements the declared revision validates and displays the block. A reader that does not, because it lacks support or knows another revision, skips the block with an `unsupported-block` warning. Annotations that point into a skipped block become unavailable (Section 14.2). The reader still validates everything it uses.
- The meaning of a block revision never changes. A change of meaning takes a new revision number, so every file keeps the meaning of the revision it declares.
- Each revision is either provisional or stable:
  - A provisional revision may be withdrawn. Producers write it only behind an option, and a later reader may stop implementing it.
  - A stable revision stays. Producers may write it by default, and readers that display the block keep implementing it.
- Promotion (Section 18.2) marks a revision stable. It changes that guarantee and nothing in the file, so a reader written before the promotion reads the promoted block exactly as before.

## 3. Top-level object

| Key | Type | Required | Meaning |
| --- | --- | --- | --- |
| `schema` | string | yes | Exactly `"vibemol.results"` |
| `version` | integer | yes | Exactly `2` |
| `title` | string | yes | A human-readable title containing at least one non-space character |
| `source` | object | yes | Provenance (Section 4.1) |
| `units` | object | yes | Unit declarations (Section 4.3) |
| `structure` | object | yes | Atoms and frame (Section 5) |
| `requires` | string[] | when the document uses a required feature | Required features (Section 2.2) |
| `blockRevisions` | object | when the document contains an analysis block | The revision of each analysis block (Section 2.2) |
| `basis` | object | when orbitals are present | AO basis (Section 6) |
| `stages` | array | when any value names a stage, which includes every energy record | Calculation stages (Section 4.2) |
| `orbitals` | object | no | Orbital sets, partitions, embeddings and occupation spectra (Section 7) |
| `properties` | object | no | Property conventions and named property entries (Section 8) |
| `sectors` | array | no | State sectors (Section 9.1) |
| `states` | array | no | Electronic states (Section 9.2) |
| `stateAveraging` | array | no | State-averaging ensembles (Section 9.4) |
| `transitions` | array | no | Transitions between states (Section 10) |
| `vibrations` | object | no | Harmonic analysis (Section 11) |
| `checks` | object | no in the schema; required of conforming producers (Section 13) | Certificate |

Cross-section requirements:

- `orbitals` requires `basis`.
- `orbitals.spaces`, `orbitals.embeddings` and `orbitals.spectra` reference orbital sets, states or ensembles by id.
- `sectors[].space` references `orbitals.spaces` by id.
- `states[].sector` references `sectors` by id.
- `stateAveraging[].members[].state` references `states` by index.
- Every `stage` value references `stages` by id.
- `vibrations` requires `structure.masses`.
- `checks.probes` requires `orbitals`.
- `checks.aoOverlap` requires `basis`.

**The ownership rule.** Every displayed number has an owner that a reader can name without knowing the producing program: an atom, an orbital row of a named set, a pair of rows, a state, an ordered pair of states, or an ensemble. Where a number depends on a choice among several energies of its owner, the document names the energy used (Sections 9.3, 10 and 11).

## 4. Provenance, stages and units

### 4.1 `source`

`source` is required. The first five keys are required strings and are informational only.

| Key | Type | Required | Meaning |
| --- | --- | --- | --- |
| `program` | string | yes | Program that ran the calculation, for example `"Forte2"` |
| `programVersion` | string | yes | Its version string |
| `method` | string | yes | Method name as the program reports it, for example `"RHF"` or `"SA-CASSCF"`. With several stages, the name of the final one |
| `producer` | string | yes | The software that wrote the document, for example `"forte2 write_results 2027.1"` |
| `created` | string | yes | An ISO 8601 timestamp |
| `basisSets` | array | no | Named basis sets by role: each entry is `{role, name, atoms?}`. `role` is `orbital`, `auxiliary`, `minimal` or `other`. `atoms` lists zero-based atom indices when the name applies to some atoms only. The explicit shells of Section 6 remain the authority for the orbital basis |
| `integrals` | object | no | `{approximation, threshold?}`. `approximation` is `exact`, `density-fitting`, `cholesky` or `other`. `threshold` is the Cholesky tolerance in hartree where one applies |
| `pointGroup` | string | no | The point group the solver actually used to label and block orbitals and states, for example `"C2v"`. `"C1"` when the calculation ran without symmetry, whatever the molecular point group is |

### 4.2 `stages`

A stage is one step of the calculation that produces energies, orbitals or properties, for example an SCF, an orbital selection such as AVAS, an MCSCF built on it, and a perturbative correction built on that. `stages` is an array:

| Key | Type | Required | Meaning |
| --- | --- | --- | --- |
| `id` | string | yes | Unique among stages |
| `method` | string | yes | Method name as the program reports it, for example `"RHF"`, `"CASSCF"`, `"DSRG-MRPT2"` |
| `parent` | string | no | The id of the stage whose orbitals or wavefunction this stage starts from. Parent references must not form a cycle |
| `solver` | string | no | The many-electron solver, for example `"CI"`, `"selected CI"` or `"DMRG"`. The solver is a property of the stage, not of the orbital partition (Section 7.2) |
| `converged` | boolean | no | Whether the stage met its own convergence criteria |
| `iterations` | integer ≥ 0 | no | Iterations taken |
| `hamiltonian` | object | no | The electronic Hamiltonian of the stage, defined below. Omitted means nonrelativistic |
| `settings` | object | no | Free-form and informational, as the program reports them, except for the registered keys below |
| `label` | string | no | Free text |

`hamiltonian`:

| Key | Type | Required | Meaning |
| --- | --- | --- | --- |
| `relativistic` | string | yes | `"none"` or the Hamiltonian family, for example `"X2C"` or `"DKH2"` |
| `spin` | `"spin-free"` or `"spin-orbit"` | when `relativistic` is not `"none"` | Whether spin–orbit coupling is included |
| `decoupling` | string | no | The decoupling model as the program names it, for example `"1e"` or `"SAP"` |
| `twoElectronSpinOrbit` | string | no | The approximation to two-electron spin–orbit terms, for example an SNSO variant such as `"boettger"` or `"row-dependent"` |

**Stage references.** In a document with more than one stage, every value names the stage that produced it, and readers never infer a stage. The references are:

| Object | Reference | Names |
| --- | --- | --- |
| Orbital set | `stage` | The stage that produced the orbitals and their energy and occupation columns |
| Sector | `stage` | The stage whose solver computed the states of the sector |
| State | `energies`, with `displayEnergy` | Each energy record names its stage (Section 9.3) |
| State dipole | `dipoleStage` | The stage whose wavefunction or density produced the dipole |
| Ensemble | `stage` | The stage that used the ensemble |
| Transition | `stage` | The stage whose wavefunctions produced the transition dipole |
| Transition gap given as a value | `gap.stage` | The stage whose energies gave the gap. It may differ from the stage of the transition dipole |
| Property entry (analysis block) | `stage` | The stage that produced the analyzed density or wavefunction |
| Occupation spectrum (analysis block) | `stage` | The stage that produced the density |

Gradients, Hessians and oscillator strengths name the energy records they used (`gradientOf`, `vibrations.energy`, `gap`), and those records name their stages. A missing reference in a multistage document is the error `missing-stage-reference`. The reader still shows the value, with its stage marked unavailable (Section 14.2).

In a document with one stage, or without `stages`, stage references may be omitted, and every value belongs to that stage. A document without `stages` describes a single-stage calculation named by `source.method`.

The references keep apart values that a reader could otherwise pair wrongly. For example, a document may display relaxed DSRG energies while its transition dipoles were computed with the CASSCF wavefunctions. Its transitions then name the CASSCF stage in `stage`, and their `gap` names the energy records the oscillator strength was computed with, whichever stage those belong to.

**Relativistic context.** A value is in a relativistic context when the stage it names, or the only stage of the document, has a `hamiltonian` whose `relativistic` is not `"none"`. In a document without stages, a value is in a relativistic context when any orbital set has a `relativistic` label other than `"none"`. A relativistic stage elsewhere in the document has no effect. Sections 8.2, 9.2 and 10 use this to decide when a picture-change flag is required.

Registered `settings` keys. A producer that writes one of these keys uses the stated type and unit. All other keys are uninterpreted.

| Key | Type | Meaning |
| --- | --- | --- |
| `flowParameter` | number > 0 | DSRG flow parameter s, in hartree⁻² |
| `referenceRelaxation` | `"none"`, `"once"`, `"twice"` or `"iterate"` | DSRG reference relaxation mode |
| `relaxationIterations` | integer ≥ 0 | Reference relaxation steps performed |
| `variationalThreshold` | number > 0 | Selected-CI variational selection threshold, in hartree |
| `perturbativeThreshold` | number > 0 | Selected-CI perturbative threshold, in hartree |

Example, for SA-CASSCF followed by relaxed DSRG-MRPT2:

```json
"stages": [
  {"id": "scf",   "method": "RHF", "converged": true},
  {"id": "mc",    "method": "SA-CASSCF", "parent": "scf", "solver": "CI", "converged": true},
  {"id": "mrpt2", "method": "DSRG-MRPT2", "parent": "mc", "converged": true,
   "settings": {"flowParameter": 0.5, "referenceRelaxation": "once", "relaxationIterations": 1}}
]
```

### 4.3 `units`

`units` is required, and every value is fixed. A document cannot choose other units; the object exists so a reader never has to guess.

| Key | Required value | Applies to |
| --- | --- | --- |
| `length` | `"bohr"` | coordinates, basis centers, displacements, property origins, probe points, gradient-probe step |
| `energy` | `"hartree"` | state, ensemble and orbital energies, energy records, transition gaps, nuclear repulsion |
| `gradient` | `"hartree/bohr"` | Cartesian gradients |
| `dipole` | `"e*bohr"` | state and transition dipoles |
| `frequency` | `"cm^-1"` | harmonic wavenumbers |
| `mass` | `"amu"` | atomic masses and reduced masses |

Units fixed by the spec without a key: the Hessian is in hartree/bohr², IR intensities are in km/mol, and each registered property carries the unit stated in its definition (Section 8.2).

## 5. Structure

| Key | Type | Required | Meaning |
| --- | --- | --- | --- |
| `atomicNumbers` | integer[N] | yes | Each from 1 to 118. A reader may reject elements it cannot display, naming them. For a ghost center, the element whose basis functions it carries |
| `coordinates` | number[N][3] | yes | Cartesian positions in bohr |
| `ghost` | boolean[N] | no (default all `false`) | `true` marks a ghost center. Requires the feature `ghost-centers` (Section 2.2) |
| `charge` | integer | no | Total molecular charge: Σ_A Z'_A minus the number of electrons |
| `multiplicity` | integer ≥ 1 | no | Spin multiplicity of the reference |
| `masses` | number[N] ≥ 0 | when `vibrations` is present | Atomic masses in amu, exactly those used in the harmonic analysis. Positive for real atoms, 0 for ghost centers |
| `ecpElectrons` | integer[N] ≥ 0 | no (default all 0) | Core electrons replaced by an ECP on each atom; 0 for ghost centers |
| `nuclearModel` | `"point"` or `"gaussian"` | no (default `"point"`) | Nuclear charge distribution used in the calculation |
| `nuclearExponents` | number[N] > 0 | no; only with `nuclearModel: "gaussian"` | Exponents ζ_A in bohr⁻² of the Gaussian nuclear charge distributions ρ_A(r) = Z'_A·(ζ_A/π)^{3/2}·exp(−ζ_A·\|r − R_A\|²). Values on ghost centers are ignored. They let a reader verify the nuclear repulsion (Section 13.1) |

**Effective nuclear charge.** Z'_A = Z_A − n_A^ECP for a real atom, with n_A^ECP its `ecpElectrons`, and Z'_A = 0 for a ghost center. Every formula in this specification that involves a nuclear charge uses Z'.

**Ghost centers.** A ghost center carries the basis functions of its element and nothing else: no nuclear charge, no electrons and no mass. It exists so that a calculation can use the basis of atoms that are absent, as in a counterpoise correction.

- **No nuclear terms.** Z'_A = 0 removes a ghost center's nuclear contribution to the nuclear repulsion, the dipole and the quadrupole, and its electrons from the expected electron count N_exp.
- **Electron density still counts.** The basis functions of a ghost center can carry electron density. The electronic parts of dipoles and quadrupoles include that density, and a ghost center can have a nonzero population: its Mulliken charge is −n_A, where n_A is the population of its functions.
- **Gradients.** A gradient row for a ghost center holds the derivative of the energy with respect to that center's position, which moves only its basis functions.
  - Translation and rotation invariance (Section 14.3) apply to a joint motion of all centers, ghost centers included.
  - Moving the real atoms relative to fixed ghost functions can change the energy.
- **Harmonic analysis.** It covers real atoms only, with ghost centers held fixed.
  - Modes are zero on ghost centers.
  - Mass weighting and the center of mass use real atoms only.
  - A `hessian`, when given, covers all 3N coordinates as computed, and the frequencies derive from its block over real atoms.
  - Because the ghost functions stay fixed, translating or rotating the real atoms is not a zero mode. The free-molecule contamination check of Section 14.3 therefore applies only when the producer declares, through `vibrations.rigidMotionsProjected`, that it projected those motions out.
- Readers draw ghost centers distinctly from atoms and never bond them.

**The single-frame rule.** All geometric quantities in the document refer to one Cartesian frame: coordinates, basis centers, gradients, dipoles, dipole origin, normal modes, probe points and the gradient-probe direction. If the program reoriented or recentered the molecule (Psi4 does by default), the producer writes everything in the frame in which the orbitals were computed. It never mixes the input frame with the program's standard frame.

## 6. Basis

```
basis: {
  conventions: { primitives, cartesianNormalization?, pureOrder?, cartesianOrder? },
  shells: [ { atom, l, pure, exponents, coefficients }, ... ]
}
```

### 6.1 Shells

| Key | Type | Meaning |
| --- | --- | --- |
| `atom` | integer | Zero-based atom index. The shell is centered on that atom's coordinates |
| `l` | integer ≥ 0 | Angular momentum. The schema sets no upper limit |
| `pure` | boolean | `true` for real solid-harmonic (spherical) functions, `false` for Cartesian functions. Each shell sets this independently, so pure and Cartesian shells may be mixed |
| `exponents` | number[K] > 0 | Primitive exponents α_k in bohr⁻² |
| `coefficients` | number[K] | Contraction coefficients d_k, multiplying normalized primitives (Section 6.2) |

Constraints:

- **Segmented shells only.** An sp (L) shell is written as one s shell and one p shell with the same exponents. A general contraction is written as one shell per contracted function. The producer reorders the coefficient columns to match.
- **Center-based.** Every shell sits on an entry of `structure`: a real atom or a ghost center (Section 5). Other centers, such as bond functions, are not representable in v2.
- **Evaluator limits.** Any l parses. A reader without an evaluator for some l reports `unsupported-angular-momentum`, naming the shell and its own limit, and disables orbital surfaces and probe verification only; everything else in the document still loads (Section 14.2). The browser app currently evaluates l ≤ 4.

### 6.2 Primitives and contractions

`conventions.primitives` must be `"normalized"`. The coefficients d_k multiply L²-normalized primitives:

- A pure primitive of angular momentum l is N(α, l)·S(r − A)·exp(−α|r − A|²), with N(α, l) = sqrt( (2α/π)^{3/2} · (4α)^l / (2l−1)!! ) and S one of the real solid harmonics of Section 6.3. Here (−1)!! = 1.
- A Cartesian primitive x^a·y^b·z^c (with l = a+b+c) has the unit normalization N(α, a, b, c) = sqrt( (2α/π)^{3/2} · (4α)^l / ((2a−1)!!·(2b−1)!!·(2c−1)!!) ).

**Contraction renormalization.** Readers normalize each contracted function. They divide every coefficient of a shell by N_c, where:

N_c² = Σ_{i,j} d_i·d_j·( 2·sqrt(α_i·α_j) / (α_i + α_j) )^{l + 3/2}

Readers leave the coefficients unchanged when |N_c − 1| ≤ 1e-10. The same N_c applies to every component of a shell, pure or Cartesian, because the overlap of two unit-normalized primitives with equal (a, b, c) does not depend on (a, b, c).

Producers may therefore write contraction coefficients either normalized or not. They must not include the primitive normalization N in d_k: dividing it out is the producer's job. A producer whose MO coefficients refer to deliberately unnormalized contracted functions must rescale those coefficients; otherwise its probes fail (Section 13.3) instead of the document loading silently with wrong orbitals. Coefficients as stored internally do include it in some programs. Forte2's `basis.serialize()` includes it, and so do the coefficients PySCF passes to libcint, whereas PySCF's user-level basis data (`mol._basis`) does not.

### 6.3 Pure (real solid harmonic) functions

The angular parts are IOData's real regular solid harmonics: Racah-normalized, with no Condon–Shortley phase.

- R_l^m = sqrt(4π/(2l+1)) · r^l · Y_l^m(θ, φ), where Y_l^m are the complex spherical harmonics with the Condon–Shortley phase.
- c0 = R_l^0.
- c_m = √2 · (−1)^m · Re R_l^m, for m = 1 … l.
- s_m = √2 · (−1)^m · Im R_l^m, for m = 1 … l.

Explicit forms for l ≤ 3, with x, y, z relative to the shell center and r² = x² + y² + z². These were checked to 1e-16 against PySCF/libcint and agree with libint (Forte2) and NVIDIA cuEST:

| l | Label | Function |
| --- | --- | --- |
| 1 | s1 | y |
| 1 | c0 | z |
| 1 | c1 | x |
| 2 | s2 | √3·xy |
| 2 | s1 | √3·yz |
| 2 | c0 | (3z² − r²)/2 |
| 2 | c1 | √3·xz |
| 2 | c2 | (√3/2)·(x² − y²) |
| 3 | s3 | √(5/8)·y·(3x² − y²) |
| 3 | s2 | √15·xyz |
| 3 | s1 | √(3/8)·y·(5z² − r²) |
| 3 | c0 | z·(5z² − 3r²)/2 |
| 3 | c1 | √(3/8)·x·(5z² − r²) |
| 3 | c2 | (√15/2)·z·(x² − y²) |
| 3 | c3 | √(5/8)·x·(x² − 3y²) |

With N(α, l) from Section 6.2, every pure primitive is unit-normalized.

The definition above holds for every l. Appendix A lists the canonical labels through l = 7 and the value of every canonical function at one reference point, so that an implementation of any l can be checked against numbers rather than against prose.

### 6.4 Cartesian functions

A Cartesian shell of angular momentum l contains (l+1)(l+2)/2 monomials x^a·y^b·z^c with a + b + c = l. Labels spell the monomial, for example `xx`, `xy`, `xxyz`; an s function is labeled `1`.

### 6.5 Cartesian normalization

`conventions.cartesianNormalization` is `"unit"` (the default) or `"axial"`.

- `"unit"`: each Cartesian component is unit-normalized, using N(α, a, b, c) of Section 6.2. This is Gaussian's fchk convention and GAMESS's, and the convention TREXIO's per-AO factors restore.
- `"axial"`: every component of a shell shares the normalization of x^l, which is N(α, l, 0, 0). Component (a, b, c) then has squared norm (2a−1)!!·(2b−1)!!·(2c−1)!! / (2l−1)!!, so d-xy has squared norm 1/3 and f-xyz has 1/15. This is the libint, Psi4 and NVIDIA cuEST convention.

Write d_abc = sqrt( (2a−1)!!·(2b−1)!!·(2c−1)!! / (2l−1)!! ), so that the axial function is d_abc times the unit-normalized one. A reader converts axial to unit by multiplying the MO coefficient of component (a, b, c) by d_abc. For d-xy this divides the coefficient by √3. AO-basis matrices convert with the inverse factor on each index: an overlap element becomes S_ij / (d_i·d_j), so the d-xy self-overlap goes from 1/3 to 1 (Section 13.4).

No other normalization is allowed. In particular, PySCF/libcint Cartesian functions for l ≥ 2 are not normalized at all: ⟨xx|xx⟩ = 4π/5 and ⟨xy|xy⟩ = 4π/15 for d. A PySCF producer converts these to unit.

Pure functions are always unit-normalized; the key does not apply to them.

### 6.6 Order and signs of functions within a shell

**Canonical order:**

- Pure shells: `s_l, s_{l−1}, …, s_1, c0, c1, …, c_l`. That is m = −l … +l, read with s_|m| for negative m. For p this gives (y, z, x).
- Cartesian shells: lexicographic, with the power of x decreasing first and then the power of y. For d this is `xx, xy, xz, yy, yz, zz`; for f it is `xxx, xxy, xxz, xyy, xyz, xzz, yyy, yyz, yzz, zzz`.

**Declared order.** A document may declare a different order, with sign flips, for any l:

- `conventions.pureOrder` maps a string key `"l"` to a list of 2l+1 labels.
- `conventions.cartesianOrder` maps `"l"` to a list of (l+1)(l+2)/2 monomial labels.
- A label may carry a leading `-`, meaning the document's function is the negative of the canonical function with that label.
- Each list must be a signed permutation of the canonical labels for that l; otherwise the error is `invalid-conventions`.
- An l without a list uses the canonical order.

Examples:

- ORCA pure f: `["c0", "c1", "s1", "c2", "s2", "-c3", "-s3"]`.
- Psi4, Gaussian and Molden pure d: `["c0", "c1", "s1", "c2", "s2"]`.
- PySCF pure p: `["c1", "s1", "c0"]`.
- Molden and Gaussian Cartesian d: `["xx", "yy", "zz", "xy", "xz", "yz"]`.

**Reader conversion.** For each shell, the reader builds the map from declared position j (label L_j with sign σ_j) to canonical position k(L_j). It then sets C_canonical[k(L_j)] = σ_j · C_declared[j] for every orbital row. Axial-to-unit scaling (Section 6.5) is applied after the permutation. Downstream code then sees only canonical, unit-normalized data.

**Rule for producers:** either declare the native order or convert to canonical, never both.

**The p trap.** A pure p shell and a Cartesian p shell contain the same three functions. In canonical order they are (y, z, x) and (x, y, z) respectively. The `pure` flag of an l = 1 shell therefore changes the column order.

### 6.7 AO index

The AO index runs over shells in file order, and within each shell over its functions in the document's (declared or canonical) order. The total is nbf.

## 7. Orbitals

```
orbitals: { sets: [ set, ... ], spaces?: [ space, ... ], embeddings?: [ embedding, ... ], spectra?: [ spectrum, ... ] }
```

Section 7.1 defines the orbital sets. Section 7.2 describes how a set's rows are partitioned into core, active and virtual subspaces. Section 7.3 describes embedding fragments and Section 7.4 occupation spectra, which carry occupation numbers without coefficients; both are analysis blocks (Section 2.2).

The electrons, spin and occupation limits of the states built on a partition are not part of the partition. They belong to state sectors (Section 9.1), because one partition can serve several sectors.

### 7.1 Orbital sets

`sets` is a non-empty array. Each set:

| Key | Type | Required | Meaning |
| --- | --- | --- | --- |
| `id` | string | yes | Unique within the document; used by spaces, embeddings, property entries, configurations, checks and tools |
| `kind` | enum | yes | How the orbitals were constructed: `canonical`, `natural`, `semicanonical`, `localized` or `other` |
| `spin` | enum | yes | `restricted`, `alpha`, `beta`, `spinor` or `general` |
| `reference` | enum | no | The mean-field method that produced the set, or, for a correlated method, the mean-field reference of the calculation: `RHF`, `ROHF`, `UHF`, `GHF`, `RKS`, `ROKS`, `UKS`, `GKS` or `other` |
| `relativistic` | string | no | A display label for the relativistic Hamiltonian, for example `"sf-X2C-1e"` or `"X2C-1e"`. It has no default. For scientific interpretation the `hamiltonian` of the set's stage (Section 4.2) takes precedence, and a set that omits the label inherits that description. A document without stages may use the label alone; there, an omitted label means nonrelativistic. Spin-free treatments give `restricted`, `alpha` or `beta` sets; treatments with spin–orbit coupling give `spinor` sets |
| `stage` | string | in a document with several stages | The stage that produced the set (Section 4.2) |
| `group` | string | no (default: the set's `id`) | Sets sharing a group describe one wavefunction. Informational |
| `partner` | string | no | For an `alpha` set, the id of the `beta` set that is its complementary spin channel in the same representation, and the reverse. The two sets name each other |
| `density` | object | when `kind` is `natural`, or `occupationDefinition` is `density-diagonal`, `natural` or `block-natural` | The density that defines the occupations: `{"state": index}` or `{"ensemble": id}` |
| `label` | string | no | Free text, for example `"SA-CASSCF natural orbitals"` |
| `coefficients` | matrix | yes | MO-major: one row per orbital. Row length is nbf, or 2·nbf for `spinor` and `general` sets |
| `coefficientsImag` | matrix | `spinor` sets only | Imaginary parts, the same shape as `coefficients` |
| `energies` | number[M] | yes, unless `energyDefinition` is `unavailable` | Orbital energies in hartree |
| `energyDefinition` | enum | no | What `energies` holds: `fock-eigenvalue`, `generalized-fock-diagonal` or `unavailable` (see below) |
| `occupations` | number[M] | yes, unless `occupationDefinition` is `unavailable` | Electron populations: 0–2 for `restricted` sets; 0–1 for `alpha`, `beta`, `spinor` and `general` sets |
| `occupationDefinition` | enum | no | What `occupations` holds: `determinant`, `density-diagonal`, `natural`, `block-natural` or `unavailable` (see below) |
| `symmetries` | string[M] | no | Irreducible-representation labels in `source.pointGroup`, as the producer assigns them in the document frame (Section 9.1) |
| `partial` | boolean | no (default `false`) | `true` when the set omits some orbitals, for example active orbitals only |
| `orthonormal` | boolean | no (default `true`) | `false` for non-orthogonal orbitals. Readers then skip the orthonormality check |

A matrix is a nested JSON array or a typed buffer (Section 12).

**Construction and column meanings are separate.** `kind` says how the orbitals were built. `energyDefinition` and `occupationDefinition` say what the two numeric columns mean. Both definitions are optional. When one is absent, a reader labels the column generically ("orbital energy", "occupation") and does not call it a Fock eigenvalue or a natural occupation.

`energyDefinition`:

| Value | Meaning |
| --- | --- |
| `fock-eigenvalue` | Eigenvalues of the Fock or Kohn–Sham operator that the orbitals diagonalize |
| `generalized-fock-diagonal` | Diagonal expectation values of a generalized Fock operator in orbitals that do not, or only blockwise, diagonalize it. The producer names the operator in `label` |
| `unavailable` | No meaningful orbital energy exists. `energies` is omitted |

`occupationDefinition`:

| Value | Meaning |
| --- | --- |
| `determinant` | Occupations of a single determinant or ROHF configuration: 0, 1 or 2 for restricted sets, 0 or 1 otherwise |
| `density-diagonal` | Diagonal of the one-particle density matrix of `density` in this orbital basis. These are orbital populations. They are not eigenvalues unless the orbitals happen to be natural |
| `natural` | Eigenvalues of the full one-particle density matrix of `density`, of which the rows are eigenvectors |
| `block-natural` | Eigenvalues of the one-particle density matrix of `density` diagonalized separately within blocks, for example within each active subspace and irrep. Density elements between blocks may be nonzero |
| `unavailable` | The set has no electron populations. `occupations` is omitted, and electron-count checks do not apply |

Spin semantics:

- `restricted`: spatial orbitals, each holding up to two electrons. ROHF orbitals are restricted sets with occupations 0, 1 or 2. ROHF orbital energies are not unique, so the producer states its choice in `label`.
- `alpha` and `beta`: spatial orbitals for each spin, normally a pair naming each other as `partner`.
- `spinor`: complex two-component orbitals ψ_i = Σ_μ (c^α_{μi}·χ_μ ⊗ α + c^β_{μi}·χ_μ ⊗ β). Each row holds the nbf alpha coefficients followed by the nbf beta coefficients, with real and imaginary parts in two matrices.
- `general`: real two-component spin-orbitals, as from a real GHF. The layout is the same as `spinor` with no `coefficientsImag`.

"Two-component sets" below means `spinor` and `general` sets. Their AO basis is the scalar basis in `basis`. A producer that works in a j-adapted spinor basis transforms back to it first.

**Alternative representations.** A document may hold several complete sets for the same electrons, for example canonical SCF orbitals and CASSCF natural orbitals. Each is a full description by itself. Their electron counts are never added together. Only an `alpha` set and its `partner` `beta` set are added, because they are the two channels of one representation.

Relationships:

- Every row length must match nbf, or 2·nbf for two-component sets.
- `energies`, `occupations` and `symmetries` must have one entry per row.
- A `density` must name an existing state or ensemble.
- `partner` must name an existing set of the opposite spin with the same number of rows, which names this set back.

**Role labels are not written in v2.** v1 sets carried per-orbital role labels in `spaces`. In v2 the roles live only in space objects (Section 7.2). A v2 set that still carries `spaces` draws a `deprecated-key` warning, and readers ignore the labels. Readers use them only to build a display partition for v1 documents (Section 15).

### 7.2 Orbital spaces (partitions)

`orbitals.spaces` is an optional array. Each space partitions the rows of one orbital set into ordered, named subspaces with roles. It also records how the active orbitals were selected and which orbital rotations the optimization constrained.

| Key | Type | Required | Meaning |
| --- | --- | --- | --- |
| `id` | string | yes | Unique among spaces; referenced by sectors, spectra and property entries |
| `set` | string | yes | The id of the orbital set whose rows the subspaces index |
| `type` | enum | yes | `CAS`, `RAS`, `GAS` or `other`. This describes the partition. The solver that works in it (CI, selected CI, DMRG) is `stages[].solver` |
| `subspaces` | array | yes | Ordered subspaces, defined below |
| `omitted` | object | `partial` sets only | Counts of orbitals of each role that the partial set leaves out, for example `{"frozen_core": 1, "core": 8, "virtual": 50}`. The electron bookkeeping uses them. Active orbitals may not be omitted when a sector or an electron count is to be checked |
| `optimization` | object | no | Orbital-rotation constraints, defined below |
| `selection` | object | no | Provenance of the orbital choice, defined below |
| `label` | string | no | Free text |

Each subspace:

| Key | Type | Required | Meaning |
| --- | --- | --- | --- |
| `id` | string | yes | Unique within the space, for example `"core"`, `"gas1"` or `"ras2"` |
| `role` | enum | yes | `frozen_core`, `core`, `active`, `virtual` or `frozen_virtual` |
| `orbitals` | integer[] | yes | Row indices into the set, ascending. They need not be contiguous |

**Roles.** Every determinant of the correlated wavefunction treats the roles as follows:

| Role | Occupation in every determinant | Treatment |
| --- | --- | --- |
| `frozen_core` | fully occupied | excluded from the correlation treatment and, where the method optimizes orbitals, from that optimization |
| `core` | fully occupied | for CASSCF these are the inactive orbitals; for methods correlating beyond the reference, a correlated core |
| `active` | varies | occupation set by the wavefunction, within the limits of the sector (Section 9.1) |
| `virtual` | empty | empty in the reference space |
| `frozen_virtual` | empty | excluded from the correlation treatment |

A role is about occupation. An orbital that is singly occupied in every determinant, such as a core hole pinned to one electron, is `active` with sector limits of one electron. It is never `frozen_core`, which would assign it two electrons.

**Capacity.** An orbital holds 2 electrons in a `restricted` set and 1 in `alpha`, `beta`, `spinor` and `general` sets.

**Space types:**

- `CAS`: exactly one active subspace. Sectors on a CAS space carry no occupation limits.
- `RAS`: exactly three active subspaces, in the order RAS1, RAS2, RAS3. Sectors express RAS1 holes as its `minElectrons` (capacity minus the maximum number of holes) and RAS3 particles as its `maxElectrons`.
- `GAS`: any number of active subspaces, with limits on the sectors.
- `other`: any partition that fits none of these.

**Optimization constraints.** `optimization` records constraints on orbital rotations that are independent of roles:

| Key | Type | Required | Meaning |
| --- | --- | --- | --- |
| `frozenRows` | integer[] | no | Rows of the set, ascending, that were excluded from every orbital rotation although their role is not `frozen_core` or `frozen_virtual`. A core-hole orbital held fixed is the typical case |
| `interActiveRotations` | boolean | no (default `true`) | `false` when rotations between different active subspaces were suppressed |

**Selection.** `selection` is `{method, parameters?}`:

| Key | Type | Required | Meaning |
| --- | --- | --- | --- |
| `method` | string | yes | How the active orbitals were chosen. Suggested values: `"AVAS"`, `"ASET"`, `"natural-occupation"`, `"manual"`. Other strings are allowed |
| `parameters` | object | no | Free-form and informational: target atomic orbitals, plane normals, cutoffs |

Per-orbital selection scores, such as AVAS projector values, are property entries named `selection.score` (Section 8.2). Each such entry names this space, so two selections that score the same orbitals against different targets stay distinct.

#### Example: SA2-CASSCF(4,3) on cyclopropene

Cyclopropene (C₃H₄) in cc-pVDZ has 22 electrons and 62 orbitals. The 9 core orbitals hold 18 electrons, and the active space holds 4 electrons in 3 orbitals.

```json
"spaces": [{
  "id": "cas", "set": "sa-casscf", "type": "CAS",
  "subspaces": [
    {"id": "core",    "role": "core",    "orbitals": [0, 1, 2, 3, 4, 5, 6, 7, 8]},
    {"id": "active",  "role": "active",  "orbitals": [9, 10, 11]},
    {"id": "virtual", "role": "virtual", "orbitals": [12, 13, "… through", 61]}
  ],
  "selection": {"method": "AVAS", "parameters": {"subspace": "C(2p) pi plane"}}
}]
```

The electrons of this calculation are stated by its sector (Section 9.1): `{"id": "singlet", "space": "cas", "electrons": 22, "multiplicity": 1, "twiceMs": 0, "stage": "mc"}`. The bookkeeping holds: 22 − 2·9 = 4 active electrons in 3 orbitals.

#### Example: a carbon 1s core hole in methane

This follows Forte2's GASSCF regression test for methane in cc-pVDZ (34 orbitals, 10 electrons, no core subspace). The carbon 1s orbital is in its own active subspace, pinned to one electron, and held fixed during the orbital optimization. The other nine electrons occupy the eight orbitals of the second subspace:

```json
"spaces": [{
  "id": "gas", "set": "gasscf", "type": "GAS",
  "subspaces": [
    {"id": "gas1",    "role": "active",  "orbitals": [0]},
    {"id": "gas2",    "role": "active",  "orbitals": [1, 2, 3, 4, 5, 6, 7, 8]},
    {"id": "virtual", "role": "virtual", "orbitals": [9, 10, "… through", 33]}
  ],
  "optimization": {"frozenRows": [0]}
}],
"sectors": [{
  "id": "core-hole", "space": "gas", "electrons": 10, "multiplicity": 1, "twiceMs": 0, "stage": "mc",
  "limits": [{"subspace": "gas1", "minElectrons": 1, "maxElectrons": 1}]
}]
```

The limits are consistent: 1 + 0 ≤ 10 ≤ 1 + 16. A reader shows row 0 as active, restricted to one electron, and frozen against rotation. A ground-state sector with two electrons in `gas1` can share the same space.

### 7.3 Embedding

*Analysis block; revision 1, provisional (Section 2.2).*

`orbitals.embeddings` is an optional array. Each entry describes a partition of the molecule into fragments and assigns orbitals of one set to them, as in ASET, projection-based embedding or DMET.

| Key | Type | Required | Meaning |
| --- | --- | --- | --- |
| `id` | string | yes | Unique among embeddings |
| `method` | string | yes | For example `"ASET"`, `"projection"` or `"DMET"` |
| `set` | string | yes | The orbital set whose rows are assigned |
| `fragments` | array | yes | Each fragment is `{id, atoms, role, label?}`, with `atoms` zero-based and `role` one of `embedded`, `environment` or `other` |
| `orbitalFragments` | (string or null)[M] | no | The fragment id of each row of the set, or null for an orbital assigned to no fragment |
| `fragmentPopulations` | number[M][F] | no | Per-orbital weights on each fragment, in fragment order, for the rows of `set` as exported. Values computed for the orbitals of an earlier step, before a later rotation such as semicanonicalization, must not be attached to the rotated rows; export the earlier set and name it in `set` |
| `populationKind` | string | when `fragmentPopulations` is given | What the weights are, for example `"projector-expectation"` (⟨φ\|P\|φ⟩ of each exported orbital) or `"projector-eigenvalue"` (eigenvalues of the fragment projector within a block, of which the rows are the eigenvectors) |
| `parameters` | object | no | Free-form and informational, as the program reports them |

Fragments must not share atoms. An atom in no fragment draws a warning.

Example, with ASET on cyclopropene and the carbon ring embedded:

```json
"embeddings": [{
  "id": "aset", "method": "ASET", "set": "sa-casscf",
  "fragments": [{"id": "A", "atoms": [4, 5, 6], "role": "embedded"},
                {"id": "B", "atoms": [0, 1, 2, 3], "role": "environment"}],
  "orbitalFragments": ["A", "A", "B", "…one entry per orbital"]
}]
```

### 7.4 Occupation spectra

*Analysis block; revision 1, stable from VibeMol 0.10.26 (Section 2.2).*

`orbitals.spectra` is an optional array. A spectrum carries the natural occupation numbers of one density within the active orbitals of a space, without the corresponding orbital coefficients. It lets a document report per-root natural occupations for many roots without storing a coefficient matrix for each.

| Key | Type | Required | Meaning |
| --- | --- | --- | --- |
| `id` | string | yes | Unique among spectra |
| `density` | object | yes | `{"state": index}` or `{"ensemble": id}` |
| `space` | string | yes | The space whose active orbitals span the density block that was diagonalized |
| `stage` | string | in a document with several stages | The stage that produced the density (Section 4.2) |
| `occupations` | number[K] | yes | Eigenvalues of the active block of the one-particle density matrix, in descending order. K is the number of active orbitals of the space. Each lies between 0 and the capacity of the space's set |
| `label` | string | no | Free text |

The values are eigenvalues. They are not attached to rows of any exported set, and a reader must not pair them with rows by position.

## 8. Properties

```
properties: { dipoleOrigin?: [x, y, z], definitions?: { name: definition, ... }, entries?: [ entry, ... ] }
```

### 8.1 Dipole origin

`dipoleOrigin` is in bohr and defaults to [0, 0, 0] in the document frame. Every state dipole is the total dipole, nuclear plus electronic, about this origin:

μ = Σ_A Z'_A·(R_A − O) − ∫ ρ(r)·(r − O) dr, with Z' the effective nuclear charge of Section 5.

For a system with total charge q, moving the origin by d changes μ by −q·d. Charged systems are valid; the origin makes their dipole well defined.

### 8.2 Named property entries

*Analysis block; revision 1, provisional (Section 2.2). `properties.dipoleOrigin` is a core field.*

`entries` holds values that belong to atoms, orbitals, orbital pairs or states and that have no dedicated field elsewhere. All entries share one set of indexing and storage rules. A short registry fixes the owner, shape, unit and scientific convention of each named property, so an entry carries only its values and the identifiers that locate them.

Each entry:

| Key | Type | Required | Meaning |
| --- | --- | --- | --- |
| `property` | string | yes | A registered name (below), or a name beginning with `x-` that is defined in `properties.definitions` |
| `values` | number, or numeric array of the registered shape | yes | The values. Arrays may be typed buffers (Section 12) |
| `state` | integer | one of `state` or `ensemble`, when the property derives from a density or wavefunction | The state whose density or wavefunction was analyzed |
| `ensemble` | string | see `state` | The ensemble whose averaged density was analyzed |
| `stage` | string | in a document with several stages | The stage that produced the analyzed density or wavefunction, or the scores (Section 4.2) |
| `set` | string | for `orbital` and `orbital-pair` owners, and where the registry requires it | The orbital set the values refer to. It must be the set actually used in the analysis. If the analysis rotated the orbitals, the producer exports the rotated set, names it here and checks its orientation (Section 8.3) |
| `rows` | integer[K] | with `set` | The rows of `set`, distinct, in the order of the values |
| `space` | string | where the registry requires it | The space whose `selection` produced the values |
| `origin` | number[3] | no; only for origin-dependent properties | Origin in bohr. Defaults to `properties.dipoleOrigin`, which itself defaults to [0, 0, 0]. On a property that is not origin-dependent, the key draws an `ignored-key` warning |
| `pictureChange` | boolean | where the registry says picture change applies, in a relativistic context (Section 4.2) | Whether picture change was actually applied to this property's operator. A program may transform some operators and not others, so the flag is per entry |
| `measure` | string | where the registry requires it | The identifier of the definition used: a correlation measure (Section 8.3), or what a selection score measures |
| `label` | string | no | Free text |

Owners and shapes:

| Owner | Shape of `values` | Indexing |
| --- | --- | --- |
| `atom` | [N] | structure order, ghost centers included |
| `orbital` | [K] | `rows` of `set` |
| `orbital-pair` | [K][K], symmetric | `rows` of `set` on both axes |
| `state` | scalar, [3] or [3][3], as registered | none |

**Identity.** Several entries with the same `property` may coexist, for example charges for two states or under two stages. Two entries must not agree in every identifying key: `property`, `state`, `ensemble`, `stage`, `set`, `rows` compared as a set of row indices, `space`, `measure`, and, for origin-dependent properties, the resolved origin compared numerically. Otherwise the error is `duplicate`.

**Registry, revision 1.**

| Name | Owner | Shape | Unit | Picture change | Convention |
| --- | --- | --- | --- | --- | --- |
| `charges.mulliken` | atom | [N] | e | not applicable | q_A = Z'_A − Σ_{μ on A} (D·S)_μμ, with D the spin-summed AO density matrix and S the AO overlap |
| `charges.iao` | atom | [N] | e | not applicable | q_A = Z'_A − Σ_{ρ on A} D^IAO_ρρ, with D^IAO the spin-summed density in orthonormal intrinsic atomic orbitals |
| `quadrupole.traceless` | state | [3][3], symmetric, trace 0 | e·bohr² | applies | Origin-dependent. Total (nuclear plus electronic) Q_ij = ½·(3·M_ij − δ_ij·tr M), with M_ij = Σ_A Z'_A·(R_A − O)_i·(R_A − O)_j − ∫ ρ(r)·(r − O)_i·(r − O)_j dr |
| `correlation.total` | state | scalar | dimensionless | not applicable | Total correlation over the analyzed rows; requires `set`, `rows` and `measure` (Section 8.3) |
| `correlation.orbital` | orbital | [K] | dimensionless | not applicable | Single-orbital correlation M1 of each row; requires `measure` (Section 8.3) |
| `correlation.pair` | orbital-pair | [K][K], zero diagonal | dimensionless | not applicable | Mutual correlation M2 of each pair of rows; requires `measure` (Section 8.3) |
| `selection.score` | orbital | [K] | dimensionless | not applicable | The score of each row in the selection of the space named by `space`; requires `space` and `measure`. Suggested measures: `"projector-expectation"` (⟨φ\|P\|φ⟩ of each orbital) and `"projector-eigenvalue"` (eigenvalues of the target projector within a block, of which the rows are the eigenvectors). Scores belong to the orbitals they were computed for: when a later step, such as semicanonicalization, rotates the orbitals, the producer exports the selection-step set and names it in `set` |

Charges are populations, not expectation values of a transformed operator, and correlation measures and selection scores are not expectation values at all, so picture change does not apply to them.

**Custom definitions.** `properties.definitions` maps an `x-` name to `{owner, shape, unit, convention, originDependent?, pictureChange?}`. `owner` comes from the table above. `shape` is a list of dimensions using the symbols `"N"`, `"K"` or integers. `unit` and `convention` are free strings. `originDependent` (default `false`) and `pictureChange` (`"applies"` or `"not applicable"`, default `"not applicable"`) play the roles of the registry columns. Readers display custom properties generically.

Readers report an entry whose `property` is neither registered nor defined as an `unknown-property` warning and ignore it: the entry takes part in no check, identity comparison or display.

Example of a selection score, for the AVAS selection of the cyclopropene space of Section 7.2, computed before semicanonicalization. The AVAS step is a stage of its own, `avas`, which produced the set `avas`:

```json
{"property": "selection.score", "stage": "avas", "space": "cas", "set": "avas",
 "rows": [8, 9, 10, 11, 12], "measure": "projector-expectation",
 "values": [0.012, 0.981, 0.974, 0.966, 0.031]}
```

The numbers are illustrative.

Example, following Forte2's H₂ regression test (full CI in ten active orbitals, cc-pVDZ, 2.0 Å). The document has an SCF stage `scf` and a CI stage `ci`. The total belongs to all ten rows and is the same before and after the orbital rotation. The pair matrices are 10 × 10; only the element for rows 0 and 1 is quoted:

```json
"entries": [
  {"property": "correlation.total", "state": 0, "stage": "ci", "set": "rhf",
   "rows": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9], "measure": "cumulant-norm-v1", "values": 0.512615148},
  {"property": "correlation.pair", "state": 0, "stage": "ci", "set": "rhf",
   "rows": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9], "measure": "cumulant-norm-v1",
   "values": "… 10 × 10, with values[0][1] = 0.416025017"},
  {"property": "correlation.total", "state": 0, "stage": "ci", "set": "max-correlated",
   "rows": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9], "measure": "cumulant-norm-v1", "values": 0.512615148},
  {"property": "correlation.pair", "state": 0, "stage": "ci", "set": "max-correlated",
   "rows": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9], "measure": "cumulant-norm-v1",
   "values": "… 10 × 10, with values[0][1] = 0.511668631"}
]
```

Selecting a pair in a reader opens the two orbitals of the set that the entry names.

### 8.3 Correlation measures

`measure` identifies the definition behind a `correlation.*` entry, because several inequivalent measures are in use. v2 defines one measure normatively. Other identifiers are allowed and are displayed with their name; readers do not compare values across measures.

**`cumulant-norm-v1`.** Let p, q, r, s label the K analyzed spatial orbitals (the entry's `rows`) and σ, τ, σ', τ' spin. With the one- and two-particle density matrices of the state, γ^{pσ}_{rσ'} = ⟨a†_{pσ} a_{rσ'}⟩ and γ^{pσ,qτ}_{rσ',sτ'} = ⟨a†_{pσ} a†_{qτ} a_{sτ'} a_{rσ'}⟩, the two-body cumulant is

λ^{pσ,qτ}_{rσ',sτ'} = γ^{pσ,qτ}_{rσ',sτ'} − γ^{pσ}_{rσ'}·γ^{qτ}_{sτ'} + γ^{pσ}_{sτ'}·γ^{qτ}_{rσ'}

Summing its squared modulus over spin, with a prefactor of ¼, gives a tensor over spatial labels:

c(p, q, r, s) = ¼ · Σ_{σ,τ,σ',τ'} |λ^{pσ,qτ}_{rσ',sτ'}|²

Then:

- `correlation.total` = Σ_{p,q,r,s} c(p, q, r, s);
- `correlation.orbital`: M1(p) = c(p, p, p, p);
- `correlation.pair`: for p ≠ q, M2(p, q) is the sum of c over all index tuples whose set of distinct labels is exactly {p, q}, and M2(p, p) = 0. By the permutational symmetry of c, M2(p, q) = 4·c(p,p,p,q) + 2·c(p,p,q,q) + 4·c(p,q,p,q) + 4·c(p,q,q,q).

When M_S is conserved, the spin sum reduces to the αα, αβ and ββ cumulant blocks, and the total equals ¼·(‖λ^αα‖² + 4·‖λ^αβ‖² + ‖λ^ββ‖²), with ‖·‖ the Frobenius norm.

The total also contains terms with three and four distinct labels (Appendix D), so Σ_p M1(p) + Σ_{p<q} M2(p, q) ≤ total, with each pair counted once and equality only when those terms vanish. Readers apply this bound only among entries that agree in state, stage, orbital set, analyzed rows and measure. Each entry is valid alone: a `correlation.pair` matrix may be published without the total or the single-orbital values. The total is invariant under orthogonal rotations among the analyzed orbitals; M1 and M2 are not.

The measure assumes a common orthonormal spatial-orbital basis for both spins, so the entry's `set` is a `restricted` set with `orthonormal` true.

The measure is defined for a single state. An entry with this measure names a `state`, never an `ensemble`. Averaging the correlation values of the member states and computing the correlation from averaged density matrices give different quantities, and v2 defines neither.

This is the definition implemented by Forte2 2026.12.3 (`MutualCorrelationAnalysis`), which targets the nonrelativistic case. Forte2 verifies at construction that the total equals ΣM1 + ΣM2/2 + ΣM3/6 + ΣM4/24, where M3 and M4 are the three- and four-orbital terms; since they are non-negative, the bound above holds.

**Rotated orbitals.** M1 and M2 change when the analyzed orbitals rotate, so an entry computed in rotated orbitals names the rotated set, exported as it was used. For a real orthogonal rotation Q among the analyzed orbitals, as in Forte2's correlation-maximizing optimization, the cumulant transforms as λ'_ijkl = Σ_pqrs λ_pqrs·Q_pi·Q_qj·Q_rk·Q_sl. Rotated orbital i is therefore Σ_p φ_p·Q_pi:

- in an AO-major coefficient array (one column per orbital, as Forte2 stores them), C_exp = C_orig·Q over the analyzed columns;
- in the document's MO-major rows, the rotated rows are Qᵀ times the original rows.

A set built with Qᵀ in place of Q is just as orthonormal and passes every certificate check, while M2 then belongs to different orbitals. Readers cannot detect this, so the producer checks the orientation before writing:

1. Read back the analyzed rows as serialized, original and exported, and form U = C_origᵀ·S·C_exp in AO-major layout, with S the AO overlap in the same convention as those coefficients, which is the matrix written to `checks.aoOverlap`.
2. Require ‖Uᵀ·U − 1‖_max ≤ 1e-10, which confirms that the exported rows span the analyzed orbitals.
3. Transform the original, unrotated cumulant with U, recompute M2 from it, and compare every element with the exported matrix: |ΔM2| ≤ 1e-8.

A producer whose check fails does not write the entry. Comparing the full matrix catches a wrong assignment of orbitals that orthonormality and the rotation-invariant total both miss.

## 9. Sectors, states and state averaging

A **sector** defines a group of states on a partition by electron number, spin, symmetry and occupation limits. A **state** is one root of a sector, or a standalone state such as an SCF solution. An **ensemble** is a weighted set of states whose averaged energy or density was optimized or analyzed.

### 9.1 Sectors

`sectors` is an optional top-level array:

| Key | Type | Required | Meaning |
| --- | --- | --- | --- |
| `id` | string | yes | Unique among sectors |
| `space` | string, or `{alpha, beta}` | yes | The partition the sector is built on. For a wavefunction built on an unrestricted pair of sets, an object naming the space over the `alpha` set and the space over its `partner` `beta` set |
| `electrons` | integer ≥ 0 | yes | The total number of electrons of every state in the sector, including frozen-core and core electrons. It may differ from the structure's electron count, for example for ionized states |
| `multiplicity` | integer ≥ 1 | no | Spin multiplicity 2S+1, given only when the states are spin eigenfunctions to the solver's accuracy |
| `twiceMs` | integer | no | 2·M_S, given only when M_S is conserved. Required when `space` is an `{alpha, beta}` pair |
| `symmetry` | string | no | Irreducible-representation label of the states, as the producer assigns it in the document frame. Labels such as B1 and B2 in C2v depend on the producer's axis convention, so readers display them verbatim and never derive them from the geometry |
| `pointGroup` | string | no (default `source.pointGroup`) | The point group in which `symmetry` is expressed |
| `limits` | array | no | Occupation limits on active subspaces, defined below |
| `stage` | string | in a document with several stages | The stage whose solver computed the states of the sector (Section 4.2) |
| `label` | string | no | Free text. A nominal spin label used only to initialize a solver for a spin-mixed Hamiltonian goes here, not in `multiplicity` |

Each `limits` entry:

| Key | Type | Required | Meaning |
| --- | --- | --- | --- |
| `subspace` | string | yes | The id of an active subspace of the sector's space |
| `minElectrons` | integer | no | Minimum number of electrons in this subspace |
| `maxElectrons` | integer | no | Maximum number of electrons in this subspace |
| `cumulativeMinElectrons` | integer | no | Minimum number of electrons in this subspace together with all preceding active subspaces |
| `cumulativeMaxElectrons` | integer | no | Maximum number of electrons in this subspace together with all preceding active subspaces |

Some programs (Forte2) bound each subspace's electrons separately and use `minElectrons` and `maxElectrons`. Others bound cumulative counts over the first k subspaces and use the cumulative fields. Both may appear together. For an `{alpha, beta}` pair, the two spaces list their active subspaces with the same ids in the same order. A limit names one of these matched subspaces and counts electrons of both spins in it. The capacity of a matched subspace is n_α + n_β: its number of orbitals in the alpha space plus its number in the beta space. The two channels may have different numbers of orbitals in a matched subspace. Cumulative limits follow the common order.

**Electron bookkeeping.** Let cap be the capacity of the space's set, and n_fc and n_c the numbers of frozen-core and core orbitals of the space, including `omitted` counts.

- For a single space, the active electrons are N_act = `electrons` − cap·(n_fc + n_c).
- For an `{alpha, beta}` pair, N_α = (`electrons` + `twiceMs`)/2 and N_β = (`electrons` − `twiceMs`)/2. The active electrons of each channel are N_σ minus that channel's frozen-core and core orbital count.

Validation requires 0 ≤ N_act ≤ cap·(number of active orbitals), per channel for a pair, and consistency with the limits (Section 14.3). Spin parity is checked on the whole sector, `twiceMs` ≡ `electrons` (mod 2), never on one channel. A doublet with N_α = 2 and N_β = 1 active electrons is valid.

Several sectors may share one space. They may differ in electrons, spin, symmetry and limits.

### 9.2 States

`states` is an array of objects:

| Key | Type | Required | Meaning |
| --- | --- | --- | --- |
| `index` | integer ≥ 0 | yes | Document-wide state index, unique, referenced by transitions, vibrations, densities, ensembles, properties and checks |
| `label` | string | yes | For example `"S0"` or `"T1"` |
| `energy` | number | yes | The display energy: a total energy in hartree |
| `energies` | array | in a document with several stages, and whenever the state has more than one energy | Energy records (Section 9.3) |
| `displayEnergy` | string | when `energies` is present | The id of the energy record whose value the producer copied into `energy` |
| `sector` | string | no | The sector the state belongs to |
| `root` | integer ≥ 0 | when `sector` is present | The zero-based ordinal of the state among the roots of its sector, in the producer's ordering of that sector: the first root is 0. Exporters for programs that number roots from 1 subtract 1. The ordinal is preserved when only some roots are exported, so the exported values need not be contiguous. The pair (`sector`, `root`) is unique |
| `multiplicity` | integer ≥ 1 | no | Spin multiplicity, for a state without a sector. With a sector, it is inherited and, if repeated, must agree |
| `twiceMs` | integer | no | 2·M_S of the state, with the same rule |
| `symmetry` | string | no | Irreducible-representation label, with the same rule |
| `spinSquared` | number ≥ 0 | no | The computed expectation value ⟨S²⟩. It is independent of `multiplicity`, which is a target or an exact label |
| `gradient` | number[N][3] | no | dE/dR_A in hartree/bohr, one row per center in structure order, ghost centers included (Section 5). This is the gradient, never the force |
| `gradientOf` | string | when `gradient` and `energies` are both present | The id of the energy record that was differentiated. Without `energies`, the gradient differentiates `energy` |
| `gradientMethod` | object | no | `{kind, step?, stencilPoints?}`. `kind` is `analytic` or `finite-difference`; `step` is in bohr |
| `dipole` | number[3] | no | Total dipole about `properties.dipoleOrigin`, in e·bohr |
| `dipoleStage` | string | when `dipole` is present in a document with several stages | The stage whose wavefunction or density produced the dipole (Section 4.2). A dipole computed on a reference wavefunction names the reference stage even when the display energy comes from a later stage |
| `dipolePictureChange` | boolean | when `dipole` is present in a relativistic context (Section 4.2) | Whether picture change was actually applied to the dipole operator |
| `configurations` | object | no | Leading configurations (Section 9.5; analysis block) |

A two-component state under a spin–orbit Hamiltonian normally has no `multiplicity` and no `twiceMs`. It may carry `spinSquared` when computed.

### 9.3 Energy records

A state or an ensemble may have several energies: a variational energy and a perturbatively corrected one, or a reference energy and a correlated one. An energy record is:

| Key | Type | Required | Meaning |
| --- | --- | --- | --- |
| `id` | string | yes | Unique within the owning state or ensemble |
| `stage` | string | yes | The stage that produced the value |
| `kind` | `"total"` or `"correction"` | yes | A total energy, or a contribution that is added to a total |
| `value` | number | yes | In hartree |
| `components` | string[] | no, `total` records only | Ids of records of the same owner whose values sum to this one. Readers verify the sum |
| `label` | string | no | For example `"variational"`, `"PT2 (variational space)"`, `"relaxed"` |

Rules:

- The record named by a `displayEnergy` has `kind` `"total"`. For a state, the producer copies that record's value into `energy`, so the two are the same number and readers compare them exactly. An ensemble has no scalar `energy`; its `displayEnergy` only selects one of its total records.
- `components` lists distinct ids of other records of the same owner. A record never lists itself, no id appears twice in one list, and the component lists of an owner form no cycle. Readers verify each sum with the tolerance of Section 14.3.
- A gradient, a Hessian and a transition each name the energy record they used whenever the owning state has `energies` (Sections 9.2, 10 and 11). This prevents a reader from pairing an observable with an energy it was not computed from.
- An energy that describes only an average over states belongs to an ensemble (Section 9.4), not to any state.

Example, for one root of a selected-CI calculation with a perturbative correction:

```json
{"index": 1, "label": "S1", "sector": "singlet", "root": 1,
 "energy": -76.241803, "displayEnergy": "total",
 "energies": [
   {"id": "var",     "stage": "sci", "kind": "total",      "value": -76.238914, "label": "variational"},
   {"id": "pt2-var", "stage": "sci", "kind": "correction", "value": -0.001102},
   {"id": "pt2",     "stage": "sci", "kind": "correction", "value": -0.001787},
   {"id": "total",   "stage": "sci", "kind": "total",      "value": -76.241803,
    "components": ["var", "pt2-var", "pt2"]}
 ]}
```

The numbers are illustrative.

### 9.4 State averaging

`stateAveraging` is an optional top-level array. Each entry is one ensemble: a weighted set of states, for example the states averaged in SA-CASSCF:

| Key | Type | Required | Meaning |
| --- | --- | --- | --- |
| `id` | string | yes | Unique among ensembles; referenced by densities and property entries |
| `members` | array | yes | Each member is `{state, weight}`: a state index and its non-negative weight as used in the calculation |
| `complete` | boolean | no (default `true`) | `false` when the document exports only some members. Weights then keep their original values and sum to at most 1 (to exactly 1 only when every omitted member had zero weight) |
| `stage` | string | in a document with several stages | The stage that used the ensemble (Section 4.2) |
| `energies` | array | no | Energy records (Section 9.3) owned by the ensemble, for example the averaged energy or a state-averaged correlated energy with no per-state resolution |
| `displayEnergy` | string | no | The id of the ensemble's `total` energy record that a reader shows by default |
| `label` | string | no | Free text |

Members may belong to different sectors. Two ensembles may contain the same states with different weights; that is why densities name an ensemble by id and not by its list of states.

Example, for SA-CASSCF over one singlet and one triplet root followed by DSRG-MRPT2 with reference relaxation. The fixed-reference and relaxed correlated energies describe the average, and the eigenvalues of the relaxed effective Hamiltonian describe the individual roots:

```json
"stateAveraging": [{
  "id": "sa2", "stage": "mc",
  "members": [{"state": 0, "weight": 0.5}, {"state": 1, "weight": 0.5}],
  "energies": [
    {"id": "casscf",  "stage": "mc",    "kind": "total", "value": -109.031742, "label": "averaged reference"},
    {"id": "fixed",   "stage": "mrpt2", "kind": "total", "value": -109.249518, "label": "fixed reference"},
    {"id": "relaxed", "stage": "mrpt2", "kind": "total", "value": -109.250107, "label": "relaxed"}
  ],
  "displayEnergy": "relaxed"
}]
```

Each state then carries a `mc` record for its CASSCF root energy and, when relaxation was performed, a `mrpt2` record for its relaxed eigenvalue. The numbers are illustrative.

### 9.5 Leading configurations

*Analysis block; revision 1, stable from VibeMol 0.10.27 (Section 2.2).*

`states[].configurations` is a bounded summary of the wavefunction. It is not a CI vector.

| Key | Type | Required | Meaning |
| --- | --- | --- | --- |
| `set` | string | yes | The orbital set the occupation strings refer to: a `restricted` set, an `alpha` set that has a `partner`, a `spinor` set or a `general` set. For an unrestricted pair the configurations name the alpha set. A `beta` set, or an `alpha` set without a partner, is invalid, because its strings could not describe both spin channels of a determinant |
| `rows` | integer[K] | yes | The rows of `set`, distinct, in the order of the characters of each string; normally the active rows |
| `basis` | string | yes | Exactly `"determinant"` in v2 |
| `entries` | array | yes | Each entry is `{occupation, weight, coefficient?, coefficientImag?}`, in order of descending weight |
| `representedWeight` | number | yes | The sum of the listed weights; at most 1 |
| `truncation` | string | yes | The rule that selected the entries, for example `"top 5 by weight"` |
| `totalCount` | integer | no | The number of determinants in the full expansion |

- `occupation` is a string of K characters. For `restricted` sets the characters are `2`, `a`, `b` and `0`: doubly occupied, alpha only, beta only, empty. For `alpha` sets with a `partner`, the same four characters describe row i of the alpha set and row i of its partner. For `spinor` and `general` sets the characters are `1` and `0`.
- `weight` is the squared modulus of the determinant's coefficient in the normalized wavefunction. It does not depend on phase or operator-ordering conventions.
- `coefficient` and `coefficientImag` are informational. Their signs depend on the producer's ordering of creation operators.

## 10. Transitions

`transitions` is an array of objects:

| Key | Type | Required | Meaning |
| --- | --- | --- | --- |
| `from` | integer | yes | A state index: the bra |
| `to` | integer | yes | A state index different from `from`: the ket |
| `dipole` | number[3] | yes | Real part of the transition dipole ⟨from\|μ̂\|to⟩ in the length gauge, in e·bohr |
| `dipoleImag` | number[3] | no (default [0, 0, 0]) | Imaginary part of the same vector. Transitions between two-component states are complex in general |
| `oscillatorStrength` | number ≥ 0 | yes | Dimensionless |
| `gap` | object | when either state has `energies` | The excitation energy used for `oscillatorStrength`: either `{"from": id, "to": id}` naming one `total` energy record of each state, or `{"value": number, "stage": id, "label"?: string}` giving the non-negative gap in hartree directly. `gap.stage` names the stage whose energies gave the value; it is required in a document with several stages. The record form already identifies its stages through the records |
| `gauge` | `"length"`, `"velocity"` or `"mixed"` | no (default `"length"`) | The gauge in which `oscillatorStrength` was computed |
| `stage` | string | in a document with several stages | The stage whose wavefunctions produced the transition dipole (Section 4.2). It may differ from the stage of the gap: a reference-level moment can be combined with a correlated gap, so `gap` identifies only one of the two inputs to the strength |
| `pictureChange` | boolean | in a relativistic context (Section 4.2) | Whether picture change was actually applied to the dipole operator |

Rules:

- **Order and reversal.** The vector is ⟨from|μ̂|to⟩. The moment of the reverse order is its complex conjugate. Each unordered pair of states appears at most once; a reader that needs the reverse order conjugates.
- **Phase.** The overall phase of the vector is arbitrary, because it depends on the phases of the two states. A real transition dipole has an arbitrary sign. Readers must not discard `dipoleImag`: the real part alone can lose intensity.
- **Strength.** For the length gauge, f = (2/3)·ΔE·(|Re μ|² + |Im μ|²), with ΔE the non-negative gap. Without `gap`, ΔE = |E_to − E_from| from the two states' `energy` values. With `gap`, ΔE is the absolute difference of the two named records or the given value. This keeps a valid strength valid when a document displays corrected energies but the program computed the strength with variational ones.
- **Verification status of the strength** (Section 14.3):
  - *verified* when the length-gauge relation holds;
  - *inconsistent* when a supplied gap and dipole contradict the reported strength. The reader shows the strength flagged and leaves it out of derived displays such as simulated spectra;
  - *unverified* when the relation cannot be evaluated: the gauge is `velocity` or `mixed`, for which no matching moment is stored, or a required `gap` is missing or names records that do not exist. The reader shows the strength marked unverified.
- **One result per pair.** A program may be able to produce several results for the same pair, for example at two stages. A v2 document holds one. The exporter chooses which result to publish and identifies it through `stage` and `gap`.
- **Absent is not zero.** A pair with no entry was not computed. Producers do not write zero vectors for pairs they could not compute, and readers do not show an absent pair as a dark transition.
- A transition from a state to itself is an error in v2 (`self-transition`). A program that stores state dipoles as diagonal transition moments writes them to `states[].dipole`.
- **Self-transitions in v1 documents.** These follow the shipped browser reader:
  - the reader first validates the transition's keys and its `from` and `to` references;
  - a self-transition then draws the warning `ignored-self-transition` and is listed in `rejected` with that code;
  - none of its other fields are examined, so a malformed dipole on a self-transition produces no further diagnostic.

  The Python `validate` function keeps its v1 behavior unchanged, which checks that dipole (Section 15).

## 11. Vibrations

```
vibrations: { method, frequencies, modes, state?, energy?, reducedMasses?, irIntensities?, rigidMotionsProjected?, constants?, hessian? }
```

A document holds one harmonic analysis.

| Key | Type | Required | Meaning |
| --- | --- | --- | --- |
| `method` | string | yes | For example `"analytic RHF Hessian"` or `"finite differences of analytic gradients"` |
| `frequencies` | number[F] | yes | Harmonic wavenumbers in cm⁻¹. A negative value denotes an imaginary frequency |
| `modes` | number[F][N][3] or a typed buffer of shape [F, 3N] | yes | Cartesian displacements, not mass-weighted, in structure order. Each mode flattened to 3N numbers has unit Euclidean norm. Displacements of ghost centers are zero (Section 5) |
| `state` | integer | when the document has more than one state | The electronic state, by index |
| `energy` | string | when the state has `energies` | The id of the state's energy record whose second derivatives were taken |
| `reducedMasses` | number[F] | no | In amu |
| `irIntensities` | number[F] | no | In km/mol |
| `rigidMotionsProjected` | boolean | no | `true` when the producer projected translations and rotations of the real atoms out of the Hessian before the analysis. It matters only for documents with ghost centers (Section 5) |
| `constants` | string | no | The physical constants used to convert to wavenumbers, for example `"CODATA2018"` |
| `hessian` | number[3N][3N] or a typed buffer | no | The Cartesian Hessian, not mass-weighted, in hartree/bohr², over all centers. It is symmetric: a producer whose Hessian is not symmetric by construction, such as one from finite differences or from loosely converged response equations, writes (H + Hᵀ)/2. The tolerance is in Section 14.1. With ghost centers, the frequencies derive from its block over real atoms |

The masses used are `structure.masses`, which is required whenever vibrations are present. Masses are part of the result: Psi4 uses isotopic masses and Forte2 standard atomic weights, and the frequencies differ accordingly. A comparison of two harmonic analyses compares Hessians, or frequencies recomputed with the same masses.

## 12. Typed buffers

Any matrix or vector field listed below may be given as a typed buffer instead of nested arrays:

```
{ "type": "Float64Array", "shape": [rows, cols], "data": "<base64>", "checksum": "<8 hex digits>" }
```

- `type` must be `"Float64Array"`.
- `shape` has one or two positive integers; the product equals the number of elements.
- `data` is standard base64 (RFC 4648, with padding) of the raw little-endian IEEE 754 doubles, in row-major order.
- `checksum` is the 32-bit FNV-1a hash of those raw bytes, as 8 lowercase hexadecimal digits. The offset basis is 2166136261 and the prime 16777619. This is the record shape and checksum the VibeMol session format already uses; it guards transport integrity, not authenticity.
- Every decoded value must be finite.

Fields that may be typed buffers:

| Field | Shape |
| --- | --- |
| `orbitals.sets[].coefficients` | [M, nbf] or [M, 2·nbf] |
| `orbitals.sets[].coefficientsImag` | the same as `coefficients` |
| `vibrations.modes` | [F, 3N] |
| `vibrations.hessian` | [3N, 3N] |
| `properties.entries[].values` | the registered shape, when it is an array |
| `checks.aoOverlap.lower` | [nbf·(nbf+1)/2] |

## 13. The certificate (`checks`)

The certificate lets any reader verify, without trusting the producer's conventions, that it evaluates the same orbitals the producer computed. Every value must be computed by the producer, never typed in.

```
checks: { nuclearRepulsion?, nuclearRepulsionInteraction?, electronCounts?, probes?, aoOverlap?, gradientProbe? }
```

**A conforming producer always writes `nuclearRepulsion`, `electronCounts` and `probes`** whenever the corresponding data exists. `aoOverlap` and `gradientProbe` are optional; conformance tests will always include them.

### 13.1 `nuclearRepulsion`

A number in hartree: the repulsion between the nuclei of the calculation, with the effective charges Z' of Section 5. Ghost centers contribute nothing, and external charges are not part of it.

`nuclearRepulsionInteraction` is `"point"` or `"gaussian"`, the interaction the producer used for this number. It defaults to `structure.nuclearModel`. A program that uses Gaussian nuclei for the electron–nucleus attraction but point charges for the repulsion between nuclei writes `"point"`.

- **Point interaction:** E = Σ_{A<B} Z'_A·Z'_B / R_AB, with R_AB = |R_A − R_B|.
- **Gaussian interaction,** between the charge distributions of Section 5: E = Σ_{A<B} Z'_A·Z'_B·erf(√(ζ_A·ζ_B/(ζ_A + ζ_B))·R_AB) / R_AB. This is Forte2's convention when `use_gaussian_charges` is set.

Readers recompute the point interaction always, and the Gaussian interaction when `structure.nuclearExponents` is present. A Gaussian interaction without exponents is reported as unverified. The check catches length-unit errors, swapped atoms, missing ECP counts and ghost centers counted as atoms.

### 13.2 `electronCounts`

A map from set id to the sum of the occupations of the rows the document exports for that set. Only sets that carry `occupations` have an entry. For a `partial` set this is the count of the visible rows, not the electron number of the molecule. The full electron number of a correlated wavefunction is `sectors[].electrons` (Section 9.1).

Readers check two things:

1. **Sum.** The sum of the exported occupations equals the stated count.
2. **Expected total.** Let N_exp be the electron number the set should describe:
   - if the set's `density` names a state with a sector, that sector's `electrons`;
   - if it names a complete ensemble whose members all have sectors, the weighted average Σ_i w_i·N_i of their `electrons`;
   - if it names an incomplete ensemble, or an ensemble in which only some members have sectors, N_exp is undefined. The molecular charge is not used as a fallback here, because it can reject a valid density;
   - otherwise (no density, a state without a sector, or a complete ensemble of states without sectors) Σ_A Z'_A − `charge`, when `structure.charge` is present.

   When N_exp is defined:
   - a complete `restricted`, `spinor` or `general` set must have count = N_exp;
   - a complete `alpha` set and its `partner` must have count_α + count_β = N_exp, and count_α − count_β = `twiceMs` when the state or sector gives one;
   - a `partial` set covered by exactly one space whose `omitted` has no `active` entry is checked through its reconstructed total, count + cap·(omitted frozen_core + omitted core) = N_exp, summed over both channels for a partnered pair. This check applies only when the omitted occupations are exactly known in the named density (below).

**When omitted occupations are known.** The omitted rows of a partial set have exactly known occupations in two cases:

1. the set's `occupationDefinition` is `determinant`; or
2. every state of the set's density belongs to a sector on the covering space whose stage is the set's stage. This means the state itself, or every member of a complete ensemble. In a single-stage document the stages always match. The roles of Section 7.2 then fix the omitted occupations: cap for frozen-core and core rows and 0 for virtual and frozen-virtual rows.

In every other case the reader verifies the visible sum only and reports the full count as unverified (Section 14.2). An example is the natural orbitals of a relaxed DSRG or MRCI density, whose core occupations are fractional. A user can therefore still export three active orbitals of such a density.

Counts of different complete sets are never added: each complete set is an alternative representation of the same electrons (Section 7.1). An `alpha` or `beta` set without a `partner`, and a set with no defined N_exp, get the sum check only.

Example: an active-only export of three cyclopropene SA-CASSCF natural orbitals has `electronCounts` 4 for the visible rows. Its density is the ensemble of the SA-CASSCF stage, whose members belong to a 22-electron sector of that stage on the covering space, and `omitted` is `{"core": 9, "virtual": 50}`. The reader verifies 4 + 2·9 = 22.

### 13.3 `probes`

```
probes: {
  points:   [[x, y, z], ...],              // P points, bohr, document frame
  orbitals: [{set: "<id>", index: i}, ...], // K orbitals; index = row in that set
  values:   [[v_0, ..., v_{P−1}], ...]      // K rows
}
```

`values[k][p]` is orbital k evaluated at point p by the producer's own code, using its own AO evaluator.

- For real sets, each value is a number.
- For `spinor` sets, each value is `[re_α, im_α, re_β, im_β]`.
- For `general` sets, each value is `[v_α, v_β]`.

Probe values are physical function values, independent of every convention, so a reader that misinterprets order, sign, normalization, units or frame gets different numbers.

**Reader test.** The reader evaluates each listed orbital at each point, from the canonical-converted coefficients in double precision. For a real set it requires at every point:

|v_reader − v_producer| ≤ 2⁻²³ · Σ_μ |C_μ·φ_μ(r)| + 1e-12

For a two-component set the test applies to each spin component separately, with that component's coefficients only. For σ = α and σ = β, with v^σ the complex (for `spinor`) or real (for `general`) value of the σ component and c^σ_μ the σ block of the row:

|v^σ_reader − v^σ_producer| ≤ 2⁻²³ · Σ_μ |c^σ_μ|·|φ_μ(r)| + 1e-12

A large alpha amplitude therefore never masks an error in the beta component.

The bound is the float32 storage bound the browser app already uses, so it holds after single-precision storage. On failure the reader reports `certificate-mismatch`, naming the set, orbital, point and ratio, and marks that set's orbital surfaces unavailable (Section 14.2). The set's energies, occupations and spaces, and everything else in the document, still load.

**Recommended choice (not normative):**

- 24 to 32 points at the atom positions plus Gaussian offsets (σ ≈ 0.9 bohr) from a fixed seed.
- Orbitals:
  - up to 8 highest occupied;
  - the 4 lowest virtual;
  - for each l present in the basis, the orbital with the largest Σ|C_μ|² over shells of that l.

The last rule ensures that the ordering of g functions is exercised even when frontier orbitals carry almost no g character. Keep K ≤ 32.

A function with l ≥ 1 vanishes at its own center, so a probe point at a nucleus says nothing about that atom's p, d and higher functions; the off-center offsets matter. The conformance kit warns (`probe-coverage`) when an atom that carries shells with l ≥ 1 has no probe point between 0.2 and 3 bohr from it.

### 13.4 `aoOverlap` (optional)

`{lower: [...]}` is the producer's AO overlap matrix: the row-major lower triangle, including the diagonal, so element (i, j) with i ≥ j sits at i·(i+1)/2 + j. It uses the same AO order, signs and normalization as the document's coefficient columns, so a producer writes its native matrix.

Readers with the `ao-overlap` capability (Section 14.2) convert it to canonical, unit-normalized form and compare elementwise with tolerance 1e-10. The conversion applies the same signed permutation as for the coefficients, to rows and to columns. The axial scaling is the inverse of the coefficient scaling: with d_i the factor of Section 6.5 for AO i (1 for pure functions and for `unit` documents),

S_unit[i][j] = S_document[i][j] / (d_i·d_j)

For example, an axial d-xy function has self-overlap 1/3 in the document and 1 after conversion.

Because the overlap involves the basis but not the orbitals, a mismatch locates the faulty shell; it cannot detect permuted coefficients.

### 13.5 `gradientProbe` (optional)

```
gradientProbe: { state, direction: [3N numbers], step, energies: [E_plus, E_minus] }
```

E_plus and E_minus are the energies of the state, taken as the energy record its `gradientOf` names when the state has energy records, at R + step·d and at R − step·d, where d is `direction` (unit norm, in structure order) and `step` is in bohr. Producers should choose d = g/|g| from the written gradient and step ≈ 1e-3. They omit the probe when |g| < 1e-4.

Readers check |(E_plus − E_minus)/(2·step) − g·d| ≤ 1e-5 + 1e-3·|g·d|. This is the only check that can detect forces written in place of gradients; with d = g/|g| such a document fails by about 2|g|.

## 14. Validation

### 14.1 Shape, type and relationships

Validation covers every key, type, enum and constraint stated in Sections 2–13, and these relationships:

- **Extension model:** `requires` lists only features the reader implements (otherwise `unsupported-feature`); a document with any ghost center lists `ghost-centers`; every analysis block present is declared in `blockRevisions` with a revision.
- **Centers:** center counts agree across `coordinates`, `ghost`, `masses`, `ecpElectrons`, `nuclearExponents`, gradients, modes, atom-owned property values and probe directions; ghost centers have mass 0 and `ecpElectrons` 0, and real atoms have positive masses.
- **Basis and orbital sets:**
  - shell centers are in range;
  - orbital row lengths match nbf, or 2·nbf for two-component sets;
  - `energies` and `occupations` are present unless their definition is `unavailable`, and absent when it is;
  - `partner` sets name each other, have opposite spin and equal row counts;
  - a `density` names an existing state or ensemble, and is present where Section 7.1 requires it;
  - set ids are unique.
- **Spaces:**
  - subspaces index existing rows, in ascending order, and together cover every row of their set exactly once;
  - subspace ids are unique within a space;
  - `omitted` appears only for partial sets;
  - `frozenRows` index existing rows.
- **Embeddings** (analysis block): fragments reference existing centers and share none; `orbitalFragments` and `fragmentPopulations` have one entry per row and name existing fragments; `fragmentPopulations` comes with `populationKind`.
- **Spectra** (analysis block): each names an existing space and density, and has one occupation per active orbital of the space.
- **Sectors and states:**
  - sector limits name active subspaces of the sector's space;
  - an `{alpha, beta}` sector names two spaces over partnered sets, whose active subspaces have the same ids in the same order, and gives `twiceMs`;
  - (`sector`, `root`) pairs are unique;
  - a state's `multiplicity`, `twiceMs` and `symmetry`, where repeated, equal its sector's.
- **Energy records:**
  - record ids are unique within their owner;
  - `displayEnergy`, `gradientOf`, `components`, `gap` and `vibrations.energy` name existing records of the right owner, and are present where Sections 9–11 require them;
  - records named by a `displayEnergy` or a `gap` have kind `total`, and an explicit gap value is non-negative;
  - component lists hold distinct ids, never the record's own id, and form no cycle.
- **Stages:**
  - stage ids are unique;
  - every `stage` and `parent` reference exists, and parent references form no cycle;
  - in a document with several stages, the references of Section 4.2 are present;
  - picture-change flags are present wherever Sections 8.2, 9.2 and 10 require them.
- **Property entries** (analysis block):
  - entries have the registered owner and shape, and carry the keys the registry requires;
  - `rows` are distinct rows of the named set (`invalid-property`, the entry rejected);
  - no two entries share an identity (Section 8.2);
  - `cumulant-norm-v1` entries name a state and a `restricted`, orthonormal set;
  - `selection.score` entries name an existing space.
- **Ensembles:** members name existing states, each at most once.
- **Configurations** (analysis block): `set` names a set of an allowed kind (Section 9.5; otherwise `invalid-configurations` at the `set` path, and the state's configurations are rejected), and `rows` are distinct rows of the set, and each string has one valid character per listed row.
- **Transitions:** `from` and `to` differ, and each unordered pair of states appears in at most one transition.
- **References in general:** every referenced set id and state index exists.
- **Encoding:** order lists are valid signed permutations, and typed buffers have a matching shape and checksum.

**Tolerances of value constraints.** Some constraints of Sections 5–13 apply to floating-point values that a producer computes, so an exact reading would reject valid documents. These are checked with the tolerances below. Each violation rejects only the field named in the last column, even where that field is required, as `occupations` is:

| Constraint | Tolerance | Code | On violation |
| --- | --- | --- | --- |
| `vibrations.hessian` is symmetric | \|H_ij − H_ji\| ≤ 1e-12·max(1, max_kl \|H_kl\|) | `invalid-value` | `vibrations.hessian` rejected; frequencies and modes stay |
| Values of a custom property with owner `orbital-pair` are symmetric. The registered `correlation.pair` is covered by its own check in Section 14.3 | \|v_ij − v_ji\| ≤ 1e-10·max(1, max \|v\|) | `invalid-value` | the entry rejected |
| Set `occupations` lie within [0, cap] (Section 7.1) | 1e-6 outside either bound | `out-of-range` | the set's `occupations` rejected; the set, its orbitals and its other columns stay, and its electron-count checks become unverified with reason `missing-input` |
| `spinSquared` ≥ 0 | ≥ −1e-8 | `out-of-range` | `spinSquared` rejected |
| Configuration weights lie within [0, 1] | 1e-8 outside either bound | `out-of-range` | the state's `configurations` rejected |
| The `direction` of a gradient probe has unit norm | \|‖d‖ − 1\| ≤ 1e-9 | `invalid-value` | `checks.gradientProbe` rejected; the gradient-probe check becomes unverified with reason `missing-input` |

Every other numerical constraint of Sections 5–13 is exact. That covers integers and counts; values a producer writes rather than computes, such as exponents, masses, thresholds, a gap value, and the 0, 1 or 2 of `determinant` occupations; the non-negative oscillator strength, which is a product of non-negative factors; and the descending order of configuration entries, which the producer establishes by sorting. Constraints that compare several computed values are invariants, with their tolerances in Section 14.3.

### 14.2 Diagnostics, verification and containment

**Two modes.** *Strict* validation, used by the conformance kit and in producer tests, makes a document nonconforming on any error. *Interactive* reading, used by viewers, loads everything that remains trustworthy.

**Fatal errors.** Interactive reading stops only when nothing trustworthy remains. The fatal errors are:

- `invalid-json`;
- `unsupported-version`;
- `unsupported-feature`;
- a missing or malformed `schema`, `version`, `title`, `source`, `units` or `structure`.

Every other error is contained, as described below.

**A fatal report.** After a fatal error a reader validates nothing further. The report holds the diagnostics of the feature and block declarations (Section 2.2), with the blocks they skip, and those of the top-level members `schema`, `version`, `title`, `source`, `units`, `structure`, `requires` and `blockRevisions`. It holds no other diagnostic, and its `checks` and `rejected` lists are empty.

**The diagnostic report.** Every reader and validator, in JavaScript or Python, produces the same report object with the same codes:

```
{
  "conforms":     boolean,                  // true when diagnostics holds no error
  "mode":         "strict" | "interactive",
  "capabilities": [ string, ... ],          // what this reader can check, below
  "diagnostics":  [ {severity, code, path, message}, ... ],
  "checks":       [ {check, path, status, reason?, code?}, ... ],
  "rejected":     [ {path, code}, ... ],
  "skipped":      [ {path, code}, ... ]
}
```

- `severity` is `"error"` or `"warning"`.
- `diagnostics` are in document order, so their order is deterministic and so is the first error. Three keys decide it:
  1. the position of the path in a depth-first walk of the document, with keys in document order. A path that does not exist in the document, such as that of a missing key, sorts at its nearest existing ancestor;
  2. then the kind of rule: the shape, type and relationship rules of Section 14.1 come before the invariants of Section 14.3, which follow the order of the check identifiers;
  3. then the path string.
- `checks` has one entry for each evaluation of an invariant of Section 14.3, named by its check identifier, at the path of the field it tests. `status` is one of the outcomes below. `reason` explains an `unverified` status:
  - `missing-input`: the document lacks a value the check needs;
  - `capability`: the reader cannot run the check, for example analytic overlaps in the browser;
  - `precondition`: the check does not apply, for example a Gaussian nuclear interaction without exponents, a gauge other than length, or omitted occupations that are not exactly known.

  When more than one reason applies, the report gives the first of these:
  1. `precondition`, when the document itself shows that the check does not apply;
  2. `missing-input`;
  3. `capability`.

  Reasons that depend only on the document therefore never differ between readers. A missing AO overlap is `missing-input` even for a reader without `ao-overlap`. A set whose `orthonormal` is false is `precondition` for every reader.

  A value is missing when it is absent, or when the rules of Section 14.1 or the containment rules below reject or drop it. A rejection by a failed invariant (rule 5) counts too, with one exception: the other invariants that test that same field still evaluate it and report their own outcomes. A set whose probes fail is still checked for orthonormality, modes that fail the norm check are still checked for orthogonality, and a gradient rejected by its gradient probe is still checked for invariance.

  Through references, a rejection by a failed invariant acts like any other rejection. Rule 3 rejects the objects that reference the unit structurally. Rule 4 drops the annotations that name it, and a check that would read the rejected value in order to test a different value is unverified with reason `missing-input`. A sector rejected by its bookkeeping check is therefore dropped from its states, and their spectra, configurations, charges and expected electron counts are never compared with its electron count.

  `code` names the diagnostic of a check that ran and failed.
- `rejected` lists the fields and units the reader does not display as results. A rejected value stays in the report, where a user can inspect it. Each path appears in `rejected` at most once.
  - Its code is that of the first diagnostic, in report order, among the causes that reject it.
  - An object rejected through a structural reference counts its target's rejection as one of those causes, with the target's code.
  - A rejection usually follows an error. The one warning that rejects is `ignored-self-transition`, for v1 documents (Section 10).
- `skipped` lists the analysis blocks the reader skipped: undeclared ones (`undeclared-block`) and those whose declared revision it does not implement (`unsupported-block`).

**Outcomes.** Each checked value ends with one of four outcomes:

| Outcome | Meaning | Display |
| --- | --- | --- |
| `verified` | Every check on the value ran and passed | Shown |
| `unverified` | A check on the value could not run | Shown, marked unverified |
| `inconsistent` | A check ran, and the value contradicts other values of the document | Shown flagged, and left out of derived displays such as simulated spectra, sums and averages |
| rejected | The value failed a check of how it must be interpreted, or it is structurally invalid, so showing it would mislead | Not shown as a result |

A value that no check applies to is shown without a mark. The `checks` entries carry the first three outcomes; rejection is recorded in `rejected`.

**Structural references and annotations.** A rejected unit affects other objects only through references, and only through structural ones.

- **Structural references.** The referencing object means nothing without its target:
  - space → set;
  - sector → space; sector limit → subspace;
  - spectrum → its space and its density;
  - embedding → set;
  - property entry → the set and the space it names, and, for a state-owned property, its state;
  - configurations → set;
  - transition → each of its two states;
  - vibrations → its state;
  - probe → set.
- **Annotations.** The target qualifies a value:
  - a set's `density`, `partner` and `stage`;
  - a state's `sector`;
  - ensemble members;
  - the `state` or `ensemble` of a property entry whose owner is not a state;
  - `displayEnergy`, `gradientOf`, `gap` and `vibrations.energy`;
  - every other `stage` reference.

Rules:

1. An error in something a unit cannot be read without rejects that unit: its identity (`id` or `index`), a required key, or a structural reference. The units are:
   - an orbital set;
   - a stage;
   - a space;
   - a sector;
   - an embedding;
   - a spectrum;
   - a state;
   - an ensemble;
   - a transition;
   - a property entry;
   - a state's configurations;
   - the vibrations object.
2. An error in an optional value field rejects that field alone, and its unit stays. A `gradient` of the wrong shape, a `dipole` with two components or a negative `spinSquared` removes that field from its state. The state, its energies and its transitions remain. Checks that need the removed field become unverified with reason `missing-input`, for example the state's gradient probe.
3. When a unit is rejected, every object that references it structurally is rejected too, transitively. Nothing else is. A reference to a rejected unit still resolves: it is never reported as `invalid-reference`, which is only for ids and indices that do not exist in the document. This includes references to the parts of a rejected unit, such as the subspaces of a rejected space.
4. A broken annotation, whose target is missing, rejected or skipped, is dropped. Checks that need it become unverified with reason `missing-input`. No fallback replaces the target: an owner whose annotation was dropped is not treated as one that never had it. The expected electron number of a state whose sector was dropped is unverified, and the molecular charge is not used in its place. The value the annotation qualified stays. For example:
   - a state with a broken `sector` keeps its energy, gradient and dipole, and loses its sector label and bookkeeping;
   - a set with a broken `density` keeps its orbitals; its occupation column is labeled generically and its expected total is unverified;
   - a transition with a broken `gap` keeps its dipole, and its strength is unverified.
5. A failed check acts on the narrowest field, as the column "Code; on failure" of Section 14.3 states.

**Orbital surfaces unavailable.** Three causes make a set's orbital surfaces unavailable, while its energies, occupations and spaces, and every value that does not need AO functions, still load:

1. an angular momentum the reader cannot evaluate (`unsupported-angular-momentum`, naming the shell and the reader's limit);
2. a basis error: any error in `basis`, or a failed AO-overlap check. These make the surfaces of every set unavailable, but they never reject the sets;
3. a failed probe or orthonormality check for that set.

Surfaces have no field of their own, so the report records their rejection at the coefficients that define them, `$.orbitals.sets[k].coefficients`:

- For the second cause, `$.basis` and the coefficients of every set are rejected. After an error in `basis`, the rules that need the basis, such as the row length of coefficients, are not evaluated, and the probes and orthonormality checks are unverified with reason `missing-input`. A failed AO-overlap check is an invariant, so the probes and orthonormality checks still evaluate the basis and report their own outcomes (Section 14.2). Passing probes then point to an error in the stored overlap, while the surfaces stay unavailable either way.
- For the third cause, the coefficients of that set are rejected.
- For the first cause nothing is rejected. The warning names the shell, and the probes are unverified with reason `capability`.

Rejected coefficients disable surfaces only: the set's energies, occupations and other columns stay.

**Capabilities.** A reader lists what it can check in `capabilities`:

| Capability | Meaning |
| --- | --- |
| `ao-evaluation:L` | Evaluates AO functions up to angular momentum L |
| `ao-overlap` | Computes analytic overlap integrals |
| `two-component-evaluation` | Evaluates two-component orbitals |
| `block:NAME@REV` | Implements revision REV of the analysis block NAME |
| `feature:NAME` | Implements the required feature NAME |

A check that needs a capability the reader lacks is `unverified` with reason `capability`. The browser reader starts with `ao-evaluation:4` and without `ao-overlap`. The conformance kit has every capability.

**Display rules.**

- Readers show a state's `energy` by default and offer its energy records, grouped by stage, when present.
- They label an orbital column as a Fock eigenvalue or a natural occupation only when the producer declared it.
- They show a value whose stage reference is missing in a multistage document with its stage marked unavailable.
- They never infer a value for an absent transition, and never pair a spectrum's occupations with orbital rows.
- Two-component sets are accepted and listed even by readers that cannot render them, which warn `two-component-not-rendered`.

**Example.** Take an SA-CASSCF document whose natural-orbital set has `density: {"ensemble": "sa2"}`, and in which state 0 carries a gradient written with the wrong sign, together with a gradient probe.

- The gradient-probe check fails, so `$.states[0].gradient` is rejected with `gradient-probe-mismatch`.
- Everything else still loads: the state and its energy records, the ensemble, the natural-orbital set with its surfaces, the space, the sector, and every transition, including those of state 0.
- The report holds one error and one rejected path.

Two sibling cases behave the same way:

- **A broken `gradientOf`.** The record it names is missing. The gradient stays visible for that state, marked unverified, with its energy target shown as unknown. Strict validation still reports `missing-energy-reference`, so the document does not conform.
- **A malformed `gradient`.** It has the wrong number of rows, for example. `$.states[0].gradient` alone is rejected with `invalid-shape` (rule 2), and the gradient probe becomes unverified. The state and every other value still load.

### 14.3 Invariants, tolerances and failure handling

In the table, ε = 2⁻⁵² is the double-precision unit roundoff.

Every check is evaluated for any finite input. A reader computes so that a representable result does not overflow, for example by scaling a matrix by its largest magnitude before a decomposition or norm. A check whose computed quantity is still not a finite number fails, with the code and effect of its row.

| Invariant | Tolerance | Severity | Code; on failure | Unverified when |
| --- | --- | --- | --- | --- |
| `nuclearRepulsion` recomputed with the interaction of Section 13.1 | \|ΔE\| ≤ 1e-8·max(1, \|E\|) | error | `nuclear-repulsion-mismatch`; `checks.nuclearRepulsion` inconsistent; the reader shows a document-level warning | the interaction is Gaussian and `nuclearExponents` is absent |
| `electronCounts`: sum of exported occupations | ≤ 1e-6 | error | `electron-count-mismatch`; the set's `occupations` inconsistent | — |
| `electronCounts`: expected total (Section 13.2) | ≤ 1e-6 | error | `electron-count-mismatch`; the set's `occupations` inconsistent | N_exp is undefined, or the omitted occupations are not exactly known |
| `probes` | per-point bound, Section 13.3 | error | `certificate-mismatch`; the set's orbital surfaces rejected | the reader cannot evaluate the set (capability); the set has no probes (missing input) |
| `aoOverlap` | ≤ 1e-10 elementwise | error | `overlap-mismatch`; surfaces of every set rejected | no `ao-overlap` capability |
| `gradientProbe` | Section 13.5 | error | `gradient-probe-mismatch`; the state's `gradient` rejected | the probe is absent, or `gradientOf` is broken |
| Display energy: `energy` equals the value of the record named by `displayEnergy`. Ensembles are exempt | exact | error | `display-energy-mismatch`; the state's `energy` inconsistent | — |
| Energy components: a `total` record equals the sum of its n `components` | \|E − Σ_i E_i\| ≤ 1e-10 + 4·(n+1)·ε·(\|E\| + Σ_i \|E_i\|) | error | `energy-sum-mismatch`; that record inconsistent | the component list is invalid and was dropped |
| Oscillator strength, length gauge: f = (2/3)·ΔE·(\|Re μ\|² + \|Im μ\|²), with ΔE from `gap` or, without it, from the two `energy` values (Section 10) | relative 1e-6 when f ≥ 1e-8, otherwise absolute 1e-14 | error | `oscillator-strength-mismatch`; `oscillatorStrength` inconsistent | the gauge is `velocity` or `mixed`; a required `gap` is missing or broken |
| Mode norm: \|‖x‖ − 1\| | ≤ 1e-9 | error | `non-normalized`; `vibrations.modes` rejected | — |
| Mode orthogonality in the mass-weighted metric over real atoms: \|cos\| between M^{1/2}·x_i and M^{1/2}·x_j | ≤ 1e-6 | error | `mode-not-orthogonal`; `vibrations.modes` rejected | — |
| Modes zero on ghost centers | ≤ 1e-12 | error | `invalid-ghost-center`; `vibrations.modes` rejected | — |
| Modes free of translation and rotation, mass-weighted, about the center of mass of the real atoms | ≤ 1e-6 | warning | `mode-contaminated`; nothing rejected | the document has ghost centers and `rigidMotionsProjected` is not `true` |
| Gradient invariance under a joint translation or rotation of all centers, ghost centers included: \|Σ_A g_A\| and \|Σ_A (R_A − R̄) × g_A\|, with R̄ the centroid of all centers | ≤ 1e-6 | warning (integration grids break it slightly) | `gradient-not-invariant`; nothing rejected | — |
| Orthonormality \|C·S·Cᵀ − 1\| (C·S·C† for two-component sets, S block-diagonal), for sets with `orthonormal` true | ≤ 1e-8 | error | `orbitals-not-orthonormal`; the set's orbital surfaces rejected | no `ao-overlap` capability; `orthonormal` is false |
| Sector electron bookkeeping: 0 ≤ N_act ≤ cap·(active orbitals), per channel for an `{alpha, beta}` sector (Section 9.1) | exact (integers) | error | `sector-electron-mismatch`; the sector rejected | — |
| Sector limits: 0 ≤ min ≤ max ≤ cap·(orbitals in the subspace) for each limited subspace, with n_α + n_β in place of cap·(orbitals) for a matched subspace of an `{alpha, beta}` sector; Σ min ≤ N_act ≤ Σ max, taking 0 and the subspace capacity where a bound is absent; cumulative limits non-decreasing and consistent with the per-subspace limits and N_act | exact | error | `invalid-occupation-limits`; the sector's `limits` rejected | — |
| Space type rules: CAS has one active subspace and its sectors carry no limits; RAS has three active subspaces | exact | error | `invalid-space-type`; the space's `type` inconsistent; the reader shows the partition as `other` | — |
| Sector spin: `twiceMs` ≡ `electrons` (mod 2); for a single restricted space, (N_act ± `twiceMs`)/2 are integers between 0 and the number of active orbitals; when `multiplicity` is given, `multiplicity` − 1 ≡ `electrons` (mod 2) and \|`twiceMs`\| ≤ `multiplicity` − 1 | exact | error | `invalid-spin-sector`; the sector's `multiplicity` and `twiceMs` inconsistent; an `{alpha, beta}` sector is rejected | — |
| Spin of a state without a sector: `twiceMs` ≡ the electron count of the structure (mod 2) and, when `multiplicity` is given, \|`twiceMs`\| ≤ `multiplicity` − 1 | exact | error | `invalid-spin-sector`; the state's `multiplicity` and `twiceMs` inconsistent | the parity part, when `charge` is absent |
| Ensemble weights: each ≥ 0; sum = 1 when `complete`, otherwise sum ≤ 1 | 1e-10 | error | `invalid-state-averaging`; the ensemble's weights inconsistent | — |
| Spectrum (analysis block): occupations descending and within [0, cap]; for a state density with a sector, their sum equals N_act; for a complete ensemble whose members all have sectors on the spectrum's space, it equals the weighted average of their N_act | 1e-6 | error | `invalid-spectrum`; the spectrum rejected | the sum part, when the density has no sector |
| Configurations (analysis block): every string has the same electron count; it equals N_act when `rows` are exactly the active rows of the state's sector; n_a − n_b = `twiceMs` when known; `representedWeight` equals the sum of the weights and is at most 1 | exact for counts, 1e-8 for weights | error | `invalid-configurations`; the state's `configurations` rejected | — |
| `quadrupole.traceless` (analysis block): symmetric with zero trace | 1e-8 | error | `invalid-property`; the entry rejected | — |
| `correlation.pair` (analysis block): symmetric with zero diagonal | 1e-10 | error | `invalid-property`; the entry rejected | — |
| `cumulant-norm-v1` (analysis block): every value of a `correlation.total`, `correlation.orbital` or `correlation.pair` entry with this measure is ≥ 0, and, among those entries that agree in state, stage, set, rows and measure, Σ_p M1(p) + Σ_{p<q} M2(p, q) ≤ total, each pair counted once and absent entries contributing 0 | 1e-8 | error | `invalid-property`; the entries of that group inconsistent | the bound, when the total is absent |
| Atomic charges (analysis block) sum to Σ_A Z'_A minus N_exp of the entry's state or ensemble | 1e-6 | warning | `charge-sum-mismatch`; nothing rejected | N_exp is undefined |
| Occupations by role, for sets whose `occupationDefinition` is `determinant`, `natural` or `block-natural`, or whose `kind` is `canonical` or `natural` without a definition: frozen-core and core within 1e-6 of cap; virtual and frozen-virtual within 1e-6 of 0. A correlated density with fractional core occupations draws this warning legitimately | 1e-6 | warning | `unexpected-occupation`; nothing rejected | — |
| Embedding (analysis block): every real atom in some fragment | — | warning | `embedding-incomplete`; nothing rejected | — |

**How the tolerances are measured.** Unless a row says otherwise:

- **Matrix deviations** are the largest absolute element: for orthonormality, max |(C·S·C† − 1)_ij|; for symmetry, max |A_ij − A_ji|.
- **Vector quantities** are Euclidean norms. The two gradient-invariance conditions are separate, |Σ_A g_A| ≤ 1e-6 and |Σ_A (R_A − R̄) × g_A| ≤ 1e-6, with R̄ the unweighted centroid of all centers, ghost centers included.
- **Relative tolerances** compare two values, a stored one and a recomputed one, relative to the larger of their magnitudes. The oscillator-strength condition is |f_stored − f_computed| ≤ 1e-6·max(f_stored, f_computed) when that maximum is at least 1e-8, and |f_stored − f_computed| ≤ 1e-14 otherwise. Nuclear repulsion scales with the stored value.
- **Rigid-motion contamination** is measured per mode in mass-weighted coordinates over the real atoms:
  1. Form the three translations, with components √m_A·e_k, and the three rotations about the center of mass of the real atoms, with components √m_A·e_k × (R_A − R_cm).
  2. Orthonormalize them through a singular value decomposition, keeping the directions whose singular value exceeds 1e-8 times the largest. A linear molecule keeps five and a single atom three.
  3. With q = M^{1/2}·x / ‖M^{1/2}·x‖, the contamination is the Euclidean norm of the projection of q onto that subspace, √(Σ_k (t_k·q)²). It must not exceed 1e-6.

  The norm does not depend on the chosen basis of the rigid-motion subspace, which a componentwise comparison would.
- **Ghost-mode displacements** are the largest absolute component of any mode on any ghost center.

**Check identifiers.** The `check` field of a report entry uses these identifiers, one per row of the table and in the same order:

1. `nuclear-repulsion`
2. `electron-count-sum`
3. `electron-count-total`
4. `probes`
5. `ao-overlap`
6. `gradient-probe`
7. `display-energy`
8. `energy-components`
9. `oscillator-strength`
10. `mode-norm`
11. `mode-orthogonality`
12. `ghost-modes`
13. `mode-rigid-motion`
14. `gradient-invariance`
15. `orthonormality`
16. `sector-bookkeeping`
17. `sector-limits`
18. `space-type`
19. `sector-spin`
20. `state-spin`
21. `ensemble-weights`
22. `spectrum`
23. `configurations`
24. `quadrupole`
25. `correlation-pair`
26. `correlation-bound`
27. `charge-sum`
28. `role-occupations`
29. `embedding-coverage`

For v1 documents (Section 15), the mode norm remains an error, and every other invariant is a warning with no display effect: it rejects, flags and excludes nothing.

Notes:

- On analytic gradients, the invariance is tight. In a Forte2 SA-CASSCF example, |Σ g| ≈ 6e-13 and |Σ R × g| ≈ 5e-13 Eh/bohr.
- The browser reader does not compute overlap integrals. The Python conformance kit (Section 14.4) does, so orthonormality and `aoOverlap` are checked in producers' continuous integration, while probes are checked at every load.
- The oscillator-strength check reads the Hermitian norm, so it is invariant under a common phase of the transition vector.
- The component tolerance is an absolute floor plus an allowance for rounding in a sum of n + 1 numbers of the given magnitudes. At 2·10⁴ Eh with three components it is about 2.4e-10 Eh. A relative tolerance such as 1e-10·|E| would allow 2e-6 Eh there.

### 14.4 The conformance kit and the programming interface

- **Command line.** `python -m vibemol.results check FILE [--strict] [--json] [--interactive]` prints the report of Section 14.2, as JSON with `--json`. It validates in strict mode; `--interactive` prints the interactive report instead, with its rejected and skipped paths, and does not change the exit status.
  - Exit status 0 means the document conforms.
  - `--strict` also fails on warnings, except `gradient-not-invariant` and `probe-coverage`.
- **Independence.** The kit implements every check of Section 14.3 with its own analytic overlap integrals and AO evaluator, independent of every producer.
- **Python interface.** `vibemol.results.check(doc, mode="strict", capabilities=None)` returns the report. Without a capability list it uses every capability of the kit.
- **Capability profiles.** `check(doc, capabilities=...)` accepts a capability list, so the kit can also produce the report that a reader with fewer capabilities, such as the browser, must reproduce.
- **v1 contract.** `vibemol.results.validate(doc)` keeps its v1 contract for both versions: it returns `{"warnings": [...]}`, each warning `{code, path, message}`, and raises `ResultsError(code, path, message)` for the first error in report order.
  - For a v1 document its behavior is unchanged (Section 15).
  - For a v2 document it is a wrapper over `check(doc, mode="strict")`.
  - `dumps` and `save` keep calling `validate`.
- **JavaScript.** The browser reader produces the same report object, with the same codes and paths.

### 14.5 Codes

| Kind | Codes |
| --- | --- |
| Errors shared with v1 | `invalid-schema`, `unsupported-version`, `invalid-units`, `invalid-conventions`, `missing-field`, `invalid-type`, `invalid-value`, `invalid-shape`, `non-finite`, `out-of-range`, `duplicate`, `invalid-reference`, `non-normalized` |
| Errors new in v2 | `invalid-json`, `unsupported-feature`, `missing-required-feature`, `undeclared-block`, `buffer-shape`, `buffer-checksum`, `invalid-ghost-center`, `self-transition`, `certificate-mismatch`, `nuclear-repulsion-mismatch`, `electron-count-mismatch`, `overlap-mismatch`, `gradient-probe-mismatch`, `oscillator-strength-mismatch`, `mode-not-orthogonal`, `orbitals-not-orthonormal`, `invalid-partner`, `invalid-space-partition`, `invalid-space-type`, `invalid-sector`, `sector-electron-mismatch`, `invalid-occupation-limits`, `invalid-spin-sector`, `invalid-stage`, `missing-stage-reference`, `invalid-energy-record`, `missing-energy-reference`, `display-energy-mismatch`, `energy-sum-mismatch`, `invalid-state-averaging`, `invalid-spectrum`, `invalid-configurations`, `invalid-property`, `invalid-embedding` |
| Warnings | `unknown-key` (shared with v1), `deprecated-key`, `ignored-key`, `unknown-property`, `unsupported-block`, `unsupported-angular-momentum`, `ignored-self-transition` (v1), `gradient-not-invariant`, `mode-contaminated`, `two-component-not-rendered`, `unexpected-occupation`, `charge-sum-mismatch`, `embedding-incomplete`, `probe-coverage` (kit only), and any v2 error code downgraded in a v1 document |

The codes shared with v1 keep the names and meanings of the shipped v1 validators (`python/vibemol/results.py` and `assets/app/js/results-format.js`), so both versions use one vocabulary. A specific code is used where this table lists one. Otherwise the generic code carries the problem, and its path locates it: for example, `duplicate` at `$.transitions[3]` for a repeated pair of states, or at `$.properties.entries[5]` for two entries with the same identity.

Unverified outcomes are not diagnostics. They appear in `checks` with their reason.

## 15. Compatibility with v1

v1 documents remain valid and are read as follows:

- `version: 1`, with conventions fixed at the canonical v1 values: pure order m = −l…+l, lexicographic Cartesians, unit normalization, normalized primitives. A v1 `basis.conventions` object is exactly `{"sphericalOrder": "cca", "cartesianOrder": "cca", "primitives": "normalized"}`. In v2 the object has other keys, and `cartesianOrder` is a map (Section 6.6), so readers branch on `version` before reading it.
- v1 limits stay as shipped: l ≤ 4 and atomic numbers up to 100. v2 lifts both (Sections 5 and 6.1).
- v1 orbital sets get `id`s `"restricted"`, `"alpha"` or `"beta"` (their spin), `kind: "other"`, and a shared group. A v1 alpha set and beta set are treated as partners.
- Invariants added in v2 apply to v1 documents only as warnings, so existing files keep loading. The mode norm stays an error, as in v1. Some shipped synthetic v1 fixtures violate the oscillator-strength relation, and some have orbitals that are not orthonormal.
- A failed invariant in a v1 document has no display effect:
  - its check entry is `inconsistent` and its diagnostic is a warning;
  - nothing is rejected, flagged or left out of derived displays.

  A v1 document therefore displays as it does today. For example, a synthetic v1 set whose orbitals are not orthonormal keeps its surfaces.
- A v1 document has no `checks`, so its certificate checks are unverified with reason `missing-input`.
- v1 documents have per-orbital `spaces` labels but no space objects. Readers may build an internal space of type `other` from those labels for display, without sectors or electron bookkeeping.
- A v1 state has one energy and no records. Its transitions use the difference of the state energies as the gap.
- The Python function `validate(doc)` keeps its v1 contract (Section 14.4). For a v1 document it returns exactly what it returns today, the `unknown-key` warnings, and raises the same `ResultsError` codes and paths on the existing fixtures. The v2 invariants that apply to v1 documents as warnings appear only in the report of `check`.

Producers should write v2 once readers that support it are released.

## 16. Producer checklist

1. **Measure every convention of the program; do not rely on its documentation.** Evaluate single basis functions at chosen points to establish pure and Cartesian order, p order and signs. Read the overlap diagonal to establish Cartesian normalization. Check whether stored coefficients include primitive normalization.
2. **Restructure.** Split sp shells and general contractions, and reorder AO columns shell by shell. Transform symmetry-adapted or j-adapted coefficients to the AO basis.
3. **Map conventions.** Either declare the native order (`pureOrder`, `cartesianOrder`, `cartesianNormalization`) or convert to canonical, never both. Divide out primitive normalization.
4. **Use one frame and atomic units, and describe the centers.**
   - Fill `masses` (when there are vibrations), `ecpElectrons` and `nuclearModel`.
   - With Gaussian nuclei, also fill `nuclearExponents` and `nuclearRepulsionInteraction`.
   - Mark ghost centers in `ghost`, give them mass 0 and list `ghost-centers` in `requires`.
   - If the program reorients the molecule for symmetry, write everything in the frame of the orbitals.
5. **Describe the orbital organization from the program's own data structures**, never inferred from occupations. That covers the reference and relativistic treatment, the partition with its subspaces, the rotation constraints, how the active orbitals were selected, and any embedding.
6. **Describe states from the solver's own bookkeeping.**
   - Write one sector per distinct combination of electron number, spin, symmetry and occupation limits.
   - Give each state its sector and its zero-based root ordinal in the producer's ordering of that sector, and keep the ordinal when exporting a subset.
   - Write ensembles with the weights the calculation used, and keep those weights when exporting a subset.
7. **Say which energy and which stage.**
   - In a document with several stages, write every stage reference of Section 4.2.
   - When a state has energy records, copy the value of the display record into `energy`.
   - Name the record behind every gradient, Hessian and oscillator strength.
   - Put averaged energies on the ensemble.
8. **Say what the orbital columns mean** when the program knows: Fock eigenvalues or diagonal expectation values, determinant occupations, density diagonals or natural occupations, and for which state or ensemble.
9. **Do not fill gaps.** Omit a transition the program could not compute, a multiplicity that is only a solver guess, and an orbital energy that has no meaning. A partial set of a density whose omitted occupations are fractional is allowed; readers report its full count as unverified (Section 13.2).
10. **Declare analysis blocks** with their revision in `blockRevisions`, and write a provisional revision only behind an option (Section 2.2).
11. **Write the certificate** from the program's own values: nuclear repulsion, electron counts and probes; optionally the AO overlap and the gradient probe.
12. **Self-check before writing.** Raise an error instead of writing a wrong file. Check:
    - orthonormality, with the program's own overlap matrix;
    - the electron counts;
    - the energy sums;
    - the oscillator-strength relation, with the gap actually used;
    - the symmetry of the Hessian, symmetrizing it when it is not symmetric by construction (Section 11);
    - for correlation entries in rotated orbitals, the orientation of the rotation (Section 8.3).
13. **Test with the conformance kit and the shared corpus**, once they exist (Sections 14.4 and 17.3).
    - Test on a low-symmetry, randomly rotated molecule with the highest l the program supports.
    - Include negative controls: deliberately mis-ordered, sign-flipped, unnormalized, wrong-unit, wrong-frame, wrong-gradient-sign and transposed-rotation copies must each fail.

## 17. Example and acceptance fixtures

### 17.1 The adjacent example

The adjacent file `vibemol-results-v2-example.vibemol.json` was generated from a real PySCF 2.11 RHF/STO-3G calculation on water at a low-symmetry, non-optimized geometry.

- **Declared order.** Its p shells are written in PySCF's native (x, y, z) order and declared with `pureOrder: {"1": ["c1", "s1", "c0"]}`, which exercises the declared-order path.
- **What it lacks.** It is a single-stage SCF calculation, so it has no stages, spaces, sectors, embedding or ensembles. Sections 4.2, 7, 8 and 9 carry annotated examples of those.
- **What it contains:**
  - a structure with masses;
  - a basis;
  - one orbital set;
  - a state with gradient and dipole;
  - vibrations with a Hessian;
  - a certificate with nuclear repulsion, electron counts, three probe orbitals at six points, and a gradient probe.
- **Status.** Every key it uses is unchanged in revision 3, so it should remain a valid document. This has not been re-run through a validator, because none exists yet.

An independent reviewer reports numerical spot checks on the file:

- an occupation sum of 10;
- all 18 probe values within the stated bound;
- a gradient-probe discrepancy of 6.28e-7 hartree/bohr;
- a largest mass-weighted mode overlap of 4.69e-16.

Full v2 conformance remains unverified.

Measured on that file, after converting the declared order to canonical:

- orthonormality 1.1e-15;
- probe ratio 1.3e-9 (1 or less passes);
- nuclear repulsion difference 0;
- occupation sum 10.0;
- gradient probe: finite difference 0.0903115 against g·d = 0.0903109, a difference of 6.3e-7 within a tolerance of 1.0e-4;
- mass-weighted mode overlaps 5e-16.

The vibrations sit at a non-stationary geometry, so the frequencies (2038, 4452 and 4847 cm⁻¹) illustrate the format only.

### 17.2 Acceptance fixtures

The PySCF example is a real-orbital and harmonic baseline. The fixtures below exercise the decisions it leaves open. None exists yet in v2 form.

| Fixture | What the exporter and reader must demonstrate |
| --- | --- |
| Selected CI with two roots and unequal perturbative corrections | Variational, correction and total records per root with verified component sums. The stored oscillator strength is verified with the variational gap while the corrected totals are the display energies |
| Methane GASSCF core hole (Forte2 regression: GAS1 row 0, GAS2 rows 1–8) | The 1s orbital is active, limited to one electron by its sector, and listed in `frozenRows`. The limits validate against ten electrons. The orbital keeps its row identity after an orbital permutation. A ground-state sector shares the space |
| SA2-CASSCF(4,3) cyclopropene, complete | The existing 62-orbital VibeMol fixture rewritten in v2 form: one space, sectors, two states with zero-based root ordinals, one ensemble, and the ensemble named as the density behind the orbital populations. Every stage reference of Section 4.2 is present. Count 22 |
| The same, active-only (derived fixture) | Built from rows 9–11 of the complete file, with indices remapped and `omitted: {"core": 9, "virtual": 50}`. Visible count 4, expected total 22 verified, identical active occupations, stable root ordinals after filtering |
| Partial export of a correlated density | Three active natural orbitals of a density that correlates the core, such as relaxed DSRG-MRPT2. The visible sum is verified, the full count is unverified, and no error is raised |
| SA-CASSCF followed by relaxed DSRG-MRPT2 | Reference roots, relaxed roots and ensemble energies shown separately with the flow parameter and relaxation mode. Transitions computed on the reference name the CASSCF stage, and their `gap` names the records the strength used |
| H₂ mutual correlation (full CI, ten active orbitals) | With measure `cumulant-norm-v1`: `correlation.total` 0.512615148 over all ten rows in both orbital sets, the total written for both. The `correlation.pair` element for rows 0 and 1 is 0.416025017 in the original set and 0.511668631 in the optimized set, as in Forte2's regression test. The producer's orientation check of Section 8.3 passes. Σ M1 + Σ M2 does not exceed the total. Selecting the pair opens the orbitals of the named set |
| H₂ with a transposed rotation (negative, exporter test) | The optimized set built with Qᵀ in place of Q. It passes every reader check, which is why the producer check exists, and the exporter's orientation check rejects it |
| Water charges and quadrupole; a charged dipole | Atom order and charge sum reproduced. The quadrupole is traceless and rotates correctly into the viewer frame. For an ion, moving the origin by d changes the dipole by −q·d |
| Spin–orbit X2C GHF and spinor CI | The four orbital components agree with the producer's own evaluation. A copy with one beta coefficient perturbed fails the probe of its beta component even where the alpha amplitude is large. For a complex transition, f is invariant under a common phase, and the reverse order is the conjugate. A pair the program could not compute is absent, not zero. No multiplicity is asserted. With Gaussian nuclei and `nuclearExponents`, the nuclear repulsion is verified; without the exponents it is unverified |
| Unrestricted doublet (validator test, any code) | An `{alpha, beta}` sector with 3 active electrons and `twiceMs` 1 passes; the per-channel counts are 2 and 1 |
| Cartesian d and f, and a high-l basis | A non-axial AO diagonal, a mixed overlap, an MO norm and a point amplitude are correct after axial-to-unit conversion, including f-xyz at 1/15. On a shell the reader cannot evaluate, the surfaces are reported unavailable and all other results load. Forte2's test suite contains a primary basis with an l = 7 shell, and its values match Appendix A |
| Water Hessian | The reference comes from the existing generator `tools/fixtures/make_water_hessian_reference.py`: PySCF analytic RHF Hessian, cc-pVDZ, density fitting with `def2-universal-jkfit` and auxiliary-basis response, and masses passed explicitly (15.9994, 1.00784, 1.00784). The Forte2 adapter, a finite difference of analytic gradients, uses the same auxiliary basis and masses. Hessians agree elementwise, frequencies recomputed with the document's masses agree, and `vibrations.energy` names the differentiated record |
| Ghost centers (counterpoise) | A water monomer in the basis of a water dimer, from a program that supports ghost atoms, such as PySCF. The fixture demonstrates five things. (1) The basis functions on ghost centers evaluate correctly, and the probes pass. (2) Z' = 0 for ghost centers in the nuclear repulsion and the dipole. (3) The electron count is 10. (4) Ghost masses are 0, and the modes vanish on ghost centers. (5) Gradient rows on ghost centers are nonzero, and translation and rotation invariance hold for a joint motion of all centers. The ghost centers' Mulliken populations are nonzero while their nuclear charge is zero, and the contamination check is unverified unless the producer sets `rigidMotionsProjected`. A reader without `ghost-centers` rejects the document with `unsupported-feature` |
| Combined containment | A Forte2 SA-CASSCF document with three roots, whose natural-orbital set names the ensemble as its density. The gradient of state 1 is written with the wrong sign, with a gradient probe. Exactly one path is rejected, `$.states[1].gradient`. The energy tables, the natural-orbital surfaces, the transition between states 0 and 1, and the transition between states 0 and 2 all load and are verified. Per-code fixtures alone would miss the cascade this fixture guards against |
| Combined containment, malformed gradient (sibling) | The same document with the gradient of state 1 given one row too few. Exactly one path is rejected, `$.states[1].gradient`, with `invalid-shape`, and the gradient probe of state 1 is unverified. Everything listed for the previous fixture still loads and is verified. A third sibling, whose `gradientOf` names a missing record, keeps the gradient visible as unverified and fails strict validation with `missing-energy-reference` |

### 17.3 The shared corpus

One fixture corpus in the VibeMol repository serves the Python kit and the JavaScript reader.

- **Contents of each fixture.** Each fixture is a document together with its expected report: the diagnostics (severity, code and path), the status of each check, and the rejected and skipped paths.
- **Shared and capability-dependent checks.** For checks that both readers implement, the expected diagnostics and statuses are identical. A check that depends on a capability states its expected status for each capability. For example, an AO-overlap check is `verified` with `ao-overlap` and `unverified` (reason `capability`) without it.
- **Coverage.** The corpus holds one minimal negative document for each error and warning code of Section 14.5, the combined fixtures of Section 17.2, and the positive fixtures.
- **Gate.** Both implementations must reproduce the corpus exactly. The corpus gates the first VibeMol release that reads v2.

## 18. Delivery and stability

### 18.1 Implementation order

1. **The Python validator and conformance kit** (Section 14.4), with its own overlap integrals and AO evaluator, the report and the v1-compatible `validate` wrapper, together with the shared corpus.
2. **The Forte2 exporter**, tested against the kit with the Forte2 fixtures of Section 17.2, including the orientation check of Section 8.3 and its transposed negative fixture.
3. **The JavaScript core reader** in VibeMol: every core block, complete core validation, the report object and the unavailable-surfaces state.
4. **The analysis displays**, one analysis block at a time. Each brings its display and its fixture, and the block's revision is then promoted.

### 18.2 The stability rule

- **Core blocks.** Core blocks are stable from the first release that implements them. Once a producer writes a stable field, its scientific meaning stays fixed for existing files.
- **Promotion.** A provisional revision of an analysis block becomes stable when three things hold:
  - at least one producer writes it;
  - at least one reader displays it;
  - its acceptance fixture passes in the shared corpus.

  Promotion is a revision of this specification that marks the block revision stable in the table of Section 2.2. Files keep declaring the same revision in `blockRevisions`, so the wire representation does not change, and readers written before the promotion read the block as before.
- **Evolution.** A block revision never changes meaning, whether provisional or stable. A change of meaning takes a new revision number, so every file keeps the meaning of the revision it declares. Experiments that are not yet specified at all use `x-` property names (Section 8.2), which carry their own definitions.
- **Lightweight readers.** A reader that does not display an analysis block skips it with an `unsupported-block` warning, and still validates everything it uses.

## 19. Decisions and open questions

### 19.1 Decisions on the questions of revision 2

| Question | Decision |
| --- | --- |
| Declared orders or canonical only | Declared orders stay, as signed permutations. The kit ships declared-order fixtures for the conventions seen in practice: PySCF p; Psi4, Gaussian and Molden d; ORCA f and g with signs |
| Label scheme | `c_m`/`s_m` with a sign prefix |
| Cartesian normalization | `unit` and `axial` only. Producers convert anything else |
| Contraction normalization | Readers renormalize. A producer that relies on unnormalized contracted functions fails its probes (Section 6.2) |
| Segmented shells only | Kept. The coefficient matrix dominates the size |
| Two-component layout | Alpha block, then beta block, in the scalar AO basis. `kramersPartner` is reserved (Appendix D) |
| Velocity gauge | Not in v2. `dipoleVelocity` is reserved. Strengths in velocity or mixed gauge are unverified |
| The certificate | Probes are required of conforming producers and optional in the schema. The kit warns about probe coverage (Section 13.3) |
| Gradient probe direction | d = g/\|g\|, omitted below \|g\| = 1e-4 |
| Electron-count semantics | Complete, with the rule for omitted occupations (Section 13.2) |
| Missing physics | Ghost centers are specified (Section 5). External charges are reserved as a required feature. Finite-nucleus parameters beyond Gaussian exponents, ECP parameters and symmetry-adapted bases stay out |
| Checksum | FNV-1a, which guards transport only |
| Schema identity | `vibemol.results` |
| Angular momentum without a ceiling | Labels through l = 7 and reference values in Appendix A |
| How spaces index orbitals | Explicit index lists |
| Occupation limits | Per-subspace and cumulative bounds |
| Unrestricted sectors | A pair of spaces; the channels may differ in active counts (Section 9.1) |
| Embedding generality | Enough for display |
| Redundant role labels | Not written in v2 (Section 7.1) |
| Vocabularies | Unchanged sides. Suggested values for `selection.method` and the selection-score measures |
| Energy records | Sufficient. Components may come from different stages |
| Registry growth | Under the stability rule (Section 18.2) |
| Selection scores | Property entries named `selection.score`, each naming its space (Section 8.2) |
| Configurations | Determinants only. `basis: "csf"` is reserved |
| Incomplete ensembles | `complete: false` with the original weights; omitted members are not listed |

### 19.2 Open questions

1. **Counterpoise as a v2 use case.** Ghost centers are specified and gated behind `ghost-centers`. If counterpoise is not a v2 use case, revision 4 can keep only the reserved identifier and drop the ghost-center fixture.
2. **External charges.** The payload, and whether the nuclear repulsion, dipole and property conventions include charge–nucleus and charge–electron terms, wait for a producer that needs them.
3. **Reserved extensions.** Velocity-gauge moments, Kramers partners and CSF configurations each wait for a producer.
4. **Embedding beyond display.** Projectors, embedding potentials and DMET bath descriptions are out of scope until a display needs them.
5. **Registry candidates.** Spin populations, orbital centroids and second moments, and kinetic and nuclear-attraction expectation values. Each is registered once a producer writes it and a reader displays it.
6. **Excitation-level limits** relative to a reference determinant cannot be expressed by sector limits. They are left to stage `settings`.

## Appendix A. Canonical labels and reference values through l = 7

### A.1 Canonical label lists

| l | Pure (canonical), 2l + 1 functions | Cartesian (canonical), (l + 1)(l + 2)/2 functions |
| --- | --- | --- |
| 0 | c0 | 1 |
| 1 | s1, c0, c1 | x, y, z |
| 2 | s2, s1, c0, c1, c2 | xx, xy, xz, yy, yz, zz |
| 3 | s3, s2, s1, c0, c1, c2, c3 | xxx, xxy, xxz, xyy, xyz, xzz, yyy, yyz, yzz, zzz |
| 4 | s4, s3, s2, s1, c0, c1, c2, c3, c4 | xxxx, xxxy, xxxz, xxyy, xxyz, xxzz, xyyy, xyyz, xyzz, xzzz, yyyy, yyyz, yyzz, yzzz, zzzz |
| 5 | s5, s4, s3, s2, s1, c0, c1, c2, c3, c4, c5 | xxxxx, xxxxy, xxxxz, xxxyy, xxxyz, xxxzz, xxyyy, xxyyz, xxyzz, xxzzz, xyyyy, xyyyz, xyyzz, xyzzz, xzzzz, yyyyy, yyyyz, yyyzz, yyzzz, yzzzz, zzzzz |
| 6 | s6, s5, s4, s3, s2, s1, c0, c1, c2, c3, c4, c5, c6 | xxxxxx, xxxxxy, xxxxxz, xxxxyy, xxxxyz, xxxxzz, xxxyyy, xxxyyz, xxxyzz, xxxzzz, xxyyyy, xxyyyz, xxyyzz, xxyzzz, xxzzzz, xyyyyy, xyyyyz, xyyyzz, xyyzzz, xyzzzz, xzzzzz, yyyyyy, yyyyyz, yyyyzz, yyyzzz, yyzzzz, yzzzzz, zzzzzz |
| 7 | s7, s6, s5, s4, s3, s2, s1, c0, c1, c2, c3, c4, c5, c6, c7 | xxxxxxx, xxxxxxy, xxxxxxz, xxxxxyy, xxxxxyz, xxxxxzz, xxxxyyy, xxxxyyz, xxxxyzz, xxxxzzz, xxxyyyy, xxxyyyz, xxxyyzz, xxxyzzz, xxxzzzz, xxyyyyy, xxyyyyz, xxyyyzz, xxyyzzz, xxyzzzz, xxzzzzz, xyyyyyy, xyyyyyz, xyyyyzz, xyyyzzz, xyyzzzz, xyzzzzz, xzzzzzz, yyyyyyy, yyyyyyz, yyyyyzz, yyyyzzz, yyyzzzz, yyzzzzz, yzzzzzz, zzzzzzz |

The lists follow the rules of Section 6.6 and continue the same way for every l.

### A.2 Reference values of the pure functions

The table gives the value of each canonical real solid harmonic S of Section 6.3, without the factor N(α, l) and the exponential, at the point (x, y, z) = (0.3, −0.7, 0.5) bohr relative to the shell center, to 12 significant digits. The values were computed from the definition of Section 6.3 in exact arithmetic (SymPy). The engines were checked by evaluating a single normalized primitive of each l and dividing by N(α, l)·exp(−α·r²):

- PySCF 2.11 (libcint) differs from these values by at most 2.2e-16 in absolute value, over all 64 functions;
- Forte2 2026.12.3 (libint 2.14.1) differs by at most 1.7e-16.

The comparison divides each shell's largest absolute difference by max(1, largest |value| of the shell), which is 1 at this point, so these are absolute differences. An independent evaluation through the associated Legendre functions reproduces every printed value to its 12 significant digits. The generator is `tools/fixtures/make_solid_harmonics_reference.py`, and its output is `tests/fixtures/results/v2/references/solid_harmonics.json`.

| l | Values in canonical order |
| --- | --- |
| 0 | c0 = 1 |
| 1 | s1 = -0.7; c0 = 0.5; c1 = 0.3 |
| 2 | s2 = -0.363730669589; s1 = -0.606217782649; c0 = -0.04; c1 = 0.259807621135; c2 = -0.346410161514 |
| 3 | s3 = 0.121747689916; s2 = -0.406663251352; s1 = -0.180037496095; c0 = -0.31; c1 = 0.0771589268977; c2 = -0.387298334621; c3 = -0.327295737827 |
| 4 | s4 = 0.24847535089; s3 = 0.161057055108; s2 = -0.216004166626; s1 = 0.204757478496; c0 = -0.24635; c1 = -0.0877532050697; c2 = -0.20571825393; c3 = -0.432971563731; c4 = -0.0121279635554 |
| 5 | s5 = 0.0787712421351; s4 = 0.372713026335; s3 = 0.114350509127; s2 = 0.043037193217; s1 = 0.306217428268; c0 = -0.015875; c1 = -0.131236040686; c2 = 0.0409878030638; c3 = -0.307409810249; c4 = -0.018191945333; c5 = 0.161555411817 |
| 6 | s6 = -0.0856489547156; s5 = 0.130627327216; s4 = 0.320030078586; s3 = 0.0181323351537; s2 = 0.187080050949; s1 = 0.143950159018; c0 = 0.15584; c1 = -0.0616929252933; c2 = 0.178171477094; c3 = -0.04874536853; c4 = -0.0156205157405; c5 = 0.267909341925; c6 = 0.0991956649758 |
| 7 | s7 = -0.0916711535507; s6 = -0.154405848958; s5 = 0.129054686918; s4 = 0.121285499545; s3 = -0.0593419493974; s2 = 0.151151125402; s1 = -0.0819776122166; c0 = 0.1560025; c1 = 0.0351332623785; c2 = 0.143953452763; c3 = 0.159529656172; c4 = -0.00591988747782; c5 = 0.264683944633; c6 = 0.178827528187; c7 = -0.0290971781688 |

An implementation of any l is checked by evaluating its functions at this point. The conformance kit regenerates the table and compares it with the reader's evaluator.


## Appendix B. Background and evidence

### B.1 Convention diversity

These were measured in this work or taken from each program's documentation.

| Program or format | Pure order | Pure p | Cartesian normalization | Notes |
| --- | --- | --- | --- | --- |
| Forte2 (libint) | m = −l…+l | y, z, x | axial | stored coefficients include primitive normalization |
| Psi4 | 0, +1, −1, +2, −2, … | z, x, y | axial | reorients and recenters by default |
| PySCF (libcint) | m = −l…+l for l ≥ 2 | x, y, z | not normalized for l ≥ 2 | |
| ORCA | 0, +1, −1, … | z, x, y | — | minus signs on f±3, g±3, g±4, h±3, h±4 |
| Gaussian fchk and Molden | 0, +1, −1, … | x, y, z | unit (Gaussian) / unspecified (Molden) | Cartesian d: xx, yy, zz, xy, xz, yz |
| TREXIO | 0, +1, −1, … | z, x, y | factors stored explicitly | |
| NVIDIA cuEST | 0, +1, −1, …, called a "CCA variant" | z, x, y | axial | |
| IOData | explicit lists; "CCA" = m = −l…+l | — | primitives L2-normalized | |

Other relevant facts:

- Q-Chem chooses pure or Cartesian per angular momentum: 6-31G* has Cartesian d and pure f.
- NWChem defaults to Cartesian and uses sp shells and general contractions.
- OpenMolcas does not store functions shell by shell.
- QCSchema specifies "CCA as implemented in libint", but libint can be built with either pure order.

### B.2 Evidence that written conventions are not enough

- IOData's Molden reader carries six repairs for files that come out unnormalized: ORCA (normalization and f, g, h signs), Psi4 before 1.0, Turbomole (Cartesian d, f, g), CFOUR 2.1, unnormalized contractions, and Psi4 up to 1.3.2.
- TREXIO changed its pure order between revisions.
- VibeMol's own readers did not renormalize contractions until version 0.10.22.

### B.3 How well the certificate detects errors

A Forte2 2026.12.3 RHF/cc-pVQZ export of water (115 functions, s to g), distorted to C1 and randomly rotated, was checked against PySCF/libcint as an independent engine. Seven typical exporter errors were injected:

| Injected error | Orthonormality max deviation | Probe ratio | AO overlap max deviation | \|Σ R × g\| (Eh) |
| --- | --- | --- | --- | --- |
| none | 2.0e-13 | 8.3e-9 | 1.6e-15 | 9.6e-13 |
| p written x, y, z under canonical order | 2.9e2 | 2.9e7 | 1.6e-15 | 9.6e-13 |
| d, f, g written 0, +1, −1, … under canonical order | 6.9e1 | 3.5e6 | 1.6e-15 | 9.6e-13 |
| ORCA-style sign flips on f and g | 4.5 | 5.4e5 | 1.6e-15 | 9.6e-13 |
| primitive normalization left in coefficients | 9.8e-1 | 1.3e7 | 2.4e-1 | 9.6e-13 |
| coordinates in ångström | 1.4e2 | 5.8e6 | 6.5e-1 | 5.1e-13 |
| coordinates in a rotated frame | 2.4e1 | 3.6e6 | 1.7e-1 | 1.2e-2 |
| forces written as gradient | 2.0e-13 | 8.3e-9 | 1.6e-15 | 9.6e-13 |

What this shows:

- Orthonormality and probes each caught every orbital and basis error.
- The AO overlap caught only basis-block errors, as designed.
- The torque caught the frame error.
- No in-file quantity caught the gradient sign, which is why the gradient probe (Section 13.5) exists.
- In a PySCF Cartesian 6-31G** export, writing PySCF's unnormalized coefficients, or applying axial normalization to every component, broke orthonormality by about 1.1 and 1.4 respectively. The correct export deviated by 2e-15.

## Appendix C. Changes between revisions

### C.1 From revision 2 to revision 3

| Section | Change |
| --- | --- |
| 0 | The "freeze rule" is renamed the required-field rule, to keep it apart from the stability rule of Section 18.2 |
| 2.2, 3 | New top-level `requires` (required features) and `blockRevisions` (the revision of each analysis block, kept in the file after promotion). `ghost-centers` is defined; `external-charges` is reserved, so documents that list it are rejected |
| 4.2 | Stage inference is removed. In a multistage document every set, sector, ensemble, transition, state dipole, property entry and spectrum names its stage, and every state carries energy records (`missing-stage-reference`) |
| 5, 6.1 | Ghost centers (`structure.ghost`) and the effective nuclear charge Z'. Shells sit on atoms or ghost centers. Optional `nuclearExponents` for Gaussian nuclei |
| 6.2 | A producer that relies on unnormalized contracted functions fails its probes |
| 6.3, A | Canonical labels through l = 7, and reference values cross-checked against PySCF and libint |
| 7.1 | Per-orbital `spaces` labels are not written in v2 (`deprecated-key`); roles live only in space objects |
| 7.2, 8.2 | `selection` keeps only `method` and `parameters`. Scores become `selection.score` entries that name their space |
| 7.3, 7.4, 8.2, 9.5 | Embeddings, occupation spectra, property entries and configurations are analysis blocks at revision 1, provisional. Spectra carry `stage` |
| 8.2 | Property identity includes `rows` (as a set), `space` and, for origin-dependent properties, the resolved origin (`duplicate`). The registry states for each property whether picture change applies. Custom definitions gain `originDependent` and `pictureChange` |
| 8.3 | The orientation of rotated orbitals is specified, with the producer check that recomputes M2 through U = C_origᵀ·S·C_exp |
| 9.1 | Symmetry labels follow the producer's axis convention. The two channels of an `{alpha, beta}` sector may differ in active counts |
| 9.2 | `root` is the zero-based ordinal in the producer's ordering of the sector |
| 9.3 | The display energy is copied exactly into `energy`. Component lists are distinct, never self-referential and acyclic |
| 10 | An oscillator strength is verified, inconsistent or unverified; the velocity and mixed gauges are unverified |
| 11 | Ghost centers in vibrations. Harmonic analyses are compared through Hessians, or frequencies with the same masses |
| 13.1 | Nuclear repulsion excludes ghost centers. The Gaussian interaction is verified when exponents are given (`nuclearRepulsionInteraction`) |
| 13.2 | The reconstructed total of a partial set is checked only when the omitted occupations are exactly known; otherwise it is unverified |
| 13.3 | Two-component probes are bounded per spin component, with that component's coefficients. The kit warns about probe coverage |
| 14 | One diagnostic report for every reader; four outcomes (verified, unverified, inconsistent, rejected). Structural references and annotations: rejection cascades only through structural ones. A failed check acts on the narrowest field. One unavailable-surfaces state; reader capabilities. Energy components use an absolute floor plus a rounding allowance. The v1 `validate` contract is kept |
| 17 | New fixtures: partial export of a correlated density, transposed rotation, ghost centers and combined containment. The water Hessian uses the existing reference generator. A shared corpus with capability-dependent expectations |
| 18 | Implementation order and the stability rule |
| 19 | Decisions on the questions of revision 2, and the questions that remain open |

Amendments made when revision 3 was approved:

| Section | Amendment |
| --- | --- |
| 14.2, 17.2 | An error in an optional value field, such as a wrong-shaped `gradient`, rejects that field alone. A broken `gradientOf` keeps the gradient visible as unverified, with its energy target unknown, and still fails strict validation. A sibling fixture with a malformed gradient |
| 4.2, 10 | A gap given as a value names its stage (`gap.stage`) in a multistage document |
| 2.2, 18.2 | `blockRevisions` replaces the earlier `provisional` object. The revision stays in the file after promotion; promotion changes the stability guarantee, not the wire representation. `undeclared-block` replaces `undeclared-provisional-block` |
| 5, 11, 14.3 | Ghost centers keep their electron density and populations. Gradient invariance applies to a joint motion of all centers. The contamination check applies to fixed-ghost modes only when `vibrations.rigidMotionsProjected` is `true` |
| A | The engine comparison is stated as an absolute difference. The generator moves to `tools/fixtures/` without machine-specific paths |
| 9.5, 14.1 | Configurations name a restricted set, a partnered alpha set, a spinor set or a general set; a beta set or an unpartnered alpha set is invalid |
| 14.3 | How each tolerance is measured: largest absolute element for matrices, Euclidean norms for vectors, relative tolerances against the larger magnitude, the gradient torque about the centroid of all centers, and rigid-motion contamination as the norm of the projection onto an orthonormal rigid-motion basis |
| E | The ensemble spectrum is omitted when Forte2 leaves `nat_occs_avg` as `None`, as it does for a single root |
| E | `RelSelectedCISolver` states omit `spinSquared`, because its `spin2_var` holds placeholder zeros, and keep their energy records |
| E | The sectors and states of every two-component solver omit `multiplicity` and `twiceMs`, whether the state object is a `RelState` or a plain `State` |
| E | DSRG ensemble records come from `relax_energies[0, 0]`, `E_relaxed_ref` and, after more than one cycle, `E_dsrg`. The mapping of `relax_reference` to the registered settings is stated |
| E | The adapter refuses Cartesian shells, which Forte2 2026.12.3 can neither use in an SCF nor evaluate at points |
| E | Selected-CI energies come from the solver's flat arrays, and ⟨S²⟩ from its per-state workers, as published in Forte2 2026.12.3 |
| 14.3, 15 | A failed invariant in a v1 document is a warning with no display effect: nothing is rejected, flagged or excluded |
| 14.2 | When several reasons for an unverified check apply, the report gives precondition, then missing-input, then capability |
| 14.2 | A field rejected by a failed invariant is still evaluated by the other invariants on that same field. A failed AO-overlap check still rejects the basis and every set's surfaces, while the probes and orthonormality checks report their own outcomes. Through references, such a rejection acts like any other: structural referrers are rejected, annotations are dropped, and checks that would read the rejected value to test another value are unverified with reason `missing-input`. A dropped annotation has no fallback, such as the molecular charge in place of a dropped sector |
| 14.2 | A reference to a rejected unit, or to a part of one, still resolves and never produces `invalid-reference` |
| 10, 14.2 | Rejected surfaces are recorded at `$.orbitals.sets[k].coefficients`; a basis error or a failed AO-overlap check also rejects `$.basis`. Each rejected path appears once, with the code of its first cause in report order. A v1 self-transition is validated for keys and references, then warned, rejected and not examined further |
| 11, 14.1 | Value constraints on computed floating-point values get tolerances: Hessian symmetry, custom orbital-pair symmetry, occupation bounds, ⟨S²⟩ ≥ 0, configuration weights and the unit norm of the gradient-probe direction. Producers write a symmetrized Hessian. Every other numerical constraint is exact |
| 14.2, 14.3, 14.4 | Diagnostic order is pinned for paths that do not exist, check identifiers are listed, `check` accepts a capability list, and the command line gains `--interactive` |
| 14.5, 6.6, 8.2, 15 | Codes shared with v1 keep the names of the shipped validators (`missing-field`, `invalid-type`, `invalid-shape`, `non-finite`, `duplicate`, `invalid-reference`, `invalid-conventions`, `non-normalized`). The v1 conventions object and limits are stated, and `validate` returns exactly what it does today for v1 documents |
| 2.2, 7.4 | `orbitals.spectra` revision 1 is stable from VibeMol 0.10.26. Producer: `vibemol.forte2.results(..., analysis=("spectra",))`; reader: VibeMol 0.10.26 (browser profile); acceptance fixture: `forte2-h2-analysis`, with `invalid-spectrum` and `spectrum-active-total-mismatch` |
| 8.2, 9.5, 14.3 | The `rows` of a property entry and of a state's configurations must be distinct (`invalid-property`, `invalid-configurations`) |
| 2.2, 9.5 | `states.configurations` revision 1 is stable from VibeMol 0.10.27. Producer: `vibemol.forte2.results(..., analysis=("configurations",))`; reader: VibeMol 0.10.27 (browser profile); acceptance fixture: `forte2-h2-analysis`, with `invalid-configurations`, `configurations-weight-sum-mismatch`, `configurations-duplicate-rows`, `configurations-unrestricted` and `configurations-spinor` |
| 8.2, 14.3 | An entry with an unknown property takes part in no check, identity comparison or display; the `cumulant-norm-v1` bound and sign check apply only to `correlation.total`, `correlation.orbital` and `correlation.pair` entries |
| 14.2 | A fatal report holds only the diagnostics of the declarations and the top-level members; it reports no relationship diagnostics, checks or rejections |
| 14.3 | Checks are evaluated for any finite input; a non-finite computed quantity fails the check |

### C.2 From revision 1 to revision 2

Corrections:

| Section | Change |
| --- | --- |
| 6.5 | The squared norm of an axial Cartesian f-xyz function is 1/15, not 1/9. The general factor is stated |
| 13.4 | The AO overlap converts from axial to unit normalization with the inverse of the coefficient scaling |
| 13.2, 7.2 | `electronCounts` is the sum over exported rows. The full electron number moved to sectors. Complete sets are alternative representations and are never summed; only partnered alpha and beta sets are |
| 14.3 | Spin parity is checked on the joint sector, not on a single spin channel |
| 6.1, 14.2 | No ceiling on l. Parsing is separate from orbital evaluation, and an unsupported shell disables only orbital surfaces |

Structure:

| Revision 1 | Revision 2 |
| --- | --- |
| `source.method` only | `stages` with parent references, solver, settings, convergence and Hamiltonian (Section 4.2) |
| `activeElectrons`, `twiceMs` and occupation limits on the space | `sectors` (Section 9.1). Spaces are partitions only |
| Space types `CAS`, `RAS`, `GAS`, `SCI`, `DMRG`, `other` | `CAS`, `RAS`, `GAS`, `other`; the solver is on the stage |
| — | `optimization.frozenRows` and `interActiveRotations` on spaces |
| `selection: {method, parameters}` | adds `set`, `scores`, `scoreKind` |
| One `energy` per state | `energy` stays as the display energy; optional `energies` records with stage, kind and components; `gradientOf`, `vibrations.energy` and transition `gap` name the record used |
| `states[].space` | `states[].sector` and `states[].root` |
| — | `states[].spinSquared`, `gradientMethod`, `dipoleStage`, `dipolePictureChange`, `configurations` |
| `stateAveraging` entries with `states`, `weights` and `space` | `stateAveraging` entries with member records, `complete`, and ensemble-owned energies; no `space` |
| `sets[].states` | `sets[].density`, naming a state or an ensemble |
| `sets[].kind` includes `natural-transition` | removed (Appendix D) |
| — | `sets[].stage`, `partner`, `energyDefinition`, `occupationDefinition`; `orbitals.spectra` |
| Real `transitions[].dipole` | adds `dipoleImag`, `gap`, `stage`, `pictureChange`; one entry per unordered pair, chosen by the exporter; absent is not zero |
| `properties: {dipoleOrigin}` | adds the property registry and `entries` (Section 8.2), with one normative, state-only correlation measure (Section 8.3) |
| `sets[].relativistic` with default `"none"` | a display label without a default; the stage Hamiltonian takes precedence, and picture-change flags follow the producing stage (Section 4.2) |
| `embeddings[].fragmentPopulations` | adds the required `populationKind` |
| — | `source.basisSets`, `source.integrals`, `source.pointGroup` |

Documents that used none of the removed keys, such as the adjacent SCF example, were unchanged by revision 2.

## Appendix D. Deferred features and reserved names

These are outside v2. The names are reserved so that a later revision can add them without colliding with `x-` extensions or reader assumptions. Producers must not write them in v2 documents.

| Feature | Reserved name | Why deferred |
| --- | --- | --- |
| One-particle density matrices, state and transition; derived density, spin-density, difference-density and transition-density surfaces | `densities` (top level) | Reconstructing a total density from an active-space matrix needs the inactive contribution, the exact orbital set and row order, and the spin convention. These should be specified and tested together. Gridded volumes also conflict with the size limit |
| Natural transition orbitals | `kind: "natural-transition"`, `transitions[].naturalOrbitals` | Needs the transition, the hole–particle pairing and the weight convention together, and no producer exercises them yet |
| Nonadiabatic (derivative) couplings | `transitions[].derivativeCoupling` | Phase-sensitive; the phase relationship to the transition dipole and to the states must be defined with a producer |
| Dyson orbitals and other quantities between electron numbers | `ionizations` (top level) | Needs charge sectors and normalization conventions |
| Two- and three-particle density matrices, cumulants | none | Outside the core format |
| Higher-order correlation measures (three- and four-orbital) | `correlation.triad`, `correlation.tetrad` | Can follow as selected tuples |
| Trajectories, optimization paths, wavefunction and orbital overlaps across geometries, root tracking | a companion format linking single-frame v2 documents | v2 is one geometry in one frame |
| More than one harmonic analysis | `vibrations` as an array | One analysis covers current producers |
| Model Hamiltonians on sites | a separate profile | Nuclei and Gaussian shells are mandatory here |
| CSF-based configuration lists | `configurations.basis: "csf"` | Needs a coupling-scheme convention |
| External point charges | the required feature `external-charges`; the payload key is named by the revision that defines it | Needs a payload and conventions for the energy, dipole and other properties |
| Velocity-gauge transition moments | `transitions[].dipoleVelocity`, `transitions[].dipoleVelocityImag` | Would let velocity-gauge strengths be verified; no producer needs them yet |
| Kramers partners of spinors | `sets[].kramersPartner` | Display aid for two-component sets; no producer needs it yet |

Broadening kernels, widths and normalization of spectra, and polarization or component views of complex transitions, are reader display settings and will not enter the format.

## Appendix E. Mapping from Forte2

This maps Forte2 2026.12.3 objects to v2. Items marked † need a change in Forte2 or in the exporter to retain data that Forte2 currently computes and discards or only prints. A Forte2 document with several stages names the stage of every set, sector, ensemble, transition and dipole (Section 4.2).

| Forte2 | v2 |
| --- | --- |
| `System` atoms; `use_gaussian_charges` | `structure`; `nuclearModel: "gaussian"`, with `nuclearExponents` from the Gaussian charge basis and `nuclearRepulsionInteraction: "gaussian"`. Forte2 has no ghost atoms |
| `System.basis` | `basis`, with primitive normalization divided out. Forte2 2026.12.3 supports only pure shells: an SCF with Cartesian shells fails, and `basis_at_points` rejects them. So the adapter refuses Cartesian shells instead of writing a document it cannot certify. Forte2's Cartesian normalization is axial, so `cartesianNormalization: "axial"` applies once Forte2 supports Cartesian shells |
| `auxiliary_basis_set`, `minao_basis_set` | `source.basisSets` with roles `auxiliary` and `minimal` |
| Density fitting by default; `cholesky_tei`, `cholesky_tol` | `source.integrals` |
| Point group of the symmetry basis | `source.pointGroup`; `"C1"` without symmetry |
| `X2CParams.x2c_type` `sf` / `so` | `hamiltonian.spin` |
| `X2CParams.x2c_model`, `snso_type` | `hamiltonian.decoupling`, `hamiltonian.twoElectronSpinOrbit` |
| Picture change under X2C | Written per property from what Forte2 actually applied. Dipole and transition-dipole operators are transformed unless `skip_picture_change` is set. Quadrupole, kinetic and nuclear-attraction operators are never transformed, so `quadrupole.traceless` carries `pictureChange: false` |
| `RHF`, `ROHF`, `UHF`, `GHF` | one stage and one set (two partnered sets for UHF); `occupationDefinition: "determinant"`, `energyDefinition: "fock-eigenvalue"` |
| SCF `S2` | `spinSquared` |
| `MOSpace` frozen-core, core, GAS spaces, virtual, frozen-virtual | one subspace each, in that order |
| `AVAS` | `selection` with `method: "AVAS"`; per-orbital projector values as `selection.score` entries that name the space, written against the AVAS-step set † |
| `ASET`, `EmbeddingMOSpace` | `embeddings`. ASET retains its projector eigenvalues (`lo_vals`, `lv_vals` in `self.partition`). They belong to the projection-step orbitals, so they are written as `fragmentPopulations` with `populationKind: "projector-eigenvalue"` only against that set. For the final, semicanonicalized orbitals the exporter writes recomputed expectation values with `populationKind: "projector-expectation"` † |
| `State` (`nel`, `multiplicity`, `ms`, symmetry label, `gas_min`, `gas_max`) of a nonrelativistic solver | one sector: `electrons`, `multiplicity`, `twiceMs`, `symmetry`, `limits` |
| Any state of a two-component solver (`RelCISolver`, `RelSelectedCISolver`, or any other subclass of `RelActiveSpaceSolver`), whether a `RelState` or a plain `State` | a sector without `multiplicity` and `twiceMs`. The solver decides, not the class of the state object. Spinor CI places every active electron in one spinor string, so `multiplicity` and `ms` constrain nothing: they are defaults, filled in by `RelActiveSpaceSolver._resolve_states` or `RelState`, or at most initial guesses. `electrons`, `symmetry` and `limits` are written, because the spinor strings use them. States of such a solver carry no spin labels either: no `multiplicity`, no `twiceMs` and no `spinSquared` |
| `StateAverageInfo`: state index and root within it | `states[].sector`, and `states[].root` as the zero-based root within the state, which is how Forte2 numbers roots |
| `StateAverageInfo` weights | one ensemble with member weights |
| `CISolver` eigenvalues per root; averaged energy | state energy records; an ensemble energy record |
| `SelectedCISolver` `evar_flat`, `ept2_var_flat`, `ept2_pt_flat` and `etot_flat`, one value per root in the order of `sa_info.absolute_root_map`. `spin2_var` of each entry of `sub_solvers`, concatenated in the same order, for the nonrelativistic solver only. `RelSelectedCISolver` keeps the four energy arrays, but its `spin2_var` holds placeholder zeros: `_RelSelectedCISingleStateSolver._compute_spin2` returns `np.zeros(nroot)`, because the two-component helper cannot compute ⟨S²⟩. Its states therefore omit `spinSquared`. The unsuffixed names `e_var`, `ept2_var`, `ept2_pt` and `e_tot` belong to those per-state workers, not to the solver | a `total`, two `correction` records and a `total` with `components`; `spinSquared` |
| Selected-CI transition properties, computed with variational energies | `gap` naming the variational records |
| `MCOptimizer.active_frozen_orbitals`, `freeze_inter_gas_rots` | `optimization.frozenRows` (as rows of the exported set), `interActiveRotations: false` |
| `MCOptimizer.final_orbitals` | `kind` and the two column definitions of the exported set |
| `MCOptimizer.gradient(root)` and SCF gradients | `states[].gradient` with `gradientOf` and `gradientMethod: analytic` |
| `FDGradient` step and stencil | `gradientMethod: finite-difference` |
| `transition_dipoles[(i, i)]` | `states[].dipole`, a total dipole about the origin, with `dipoleStage` naming the CI or MCSCF stage |
| `transition_dipoles[(i, j)]`, `oscillator_strengths`, `vertical_transition_energies` | `transitions`, with `stage` naming the CI or MCSCF stage and `dipoleImag` for two-component CI. Forte2 orders each pair so that the gap is positive, so `from` is the lower root. Pairs Forte2 could not compute are omitted, such as two-component pairs across different states |
| `nat_occs` per root, `nat_occs_avg` | `orbitals.spectra`: one per root, and one for the ensemble when Forte2 computes it. `compute_natural_occupation_numbers` sets `nat_occs_avg` only when the calculation has more than one root in total, and leaves it `None` otherwise. The ensemble spectrum is then omitted rather than copied from the single root's spectrum, even though a one-member ensemble describes the same density |
| `get_top_determinants` | `states[].configurations` |
| `DSRG_MRPT2`, `DSRG_MRPT3`, `RelDSRG_MRPT2`: `flow_param`, `relax_reference` | a stage with `settings.flowParameter`, `referenceRelaxation` and `relaxationIterations`. `False` or 0 maps to `"none"`, `"once"` or 1 to `"once"`, `"twice"` or 2 to `"twice"`, and `"iterate"`, `True` or an integer above 2 to `"iterate"`. `relaxationIterations` counts the rows of `relax_energies` that the run filled, which is the number of times Hbar was diagonalized |
| `relax_energies`, whose columns are E_dsrg for a fixed reference, ⟨Ψ_n\|H̄_n\|Ψ_n⟩; E_relaxed, ⟨Ψ_{n+1}\|H̄_n\|Ψ_{n+1}⟩; and E_0, ⟨Ψ_n\|H\|Ψ_n⟩, one row per relaxation cycle n | ensemble energy records of the DSRG stage. Three records are written: `relax_energies[0, 0]`, labeled "fixed reference", the energy with the original reference, which is written always; with relaxation, `E_relaxed_ref`, labeled "relaxed", the final relaxed energy; and after more than one cycle, `E_dsrg`, labeled "fixed reference, final cycle", which is the method's `E`. After a second cycle, `E_dsrg` is no longer the original fixed-reference energy, so it never fills the "fixed reference" record |
| `relax_eigvals` | per-state energy records of the DSRG stage, from the final relaxation |
| `mulliken_population`, `iao_partial_charge` | `charges.mulliken`, `charges.iao` |
| `get_1e_property(..., "quadrupole", unit="au")` | `quadrupole.traceless` |
| `MutualCorrelationAnalysis` `total_correlation`, `M1`, `M2` (one root at a time) | `correlation.total`, `correlation.orbital`, `correlation.pair` with measure `cumulant-norm-v1`. After `optimize_orbitals`, export the rotated set C·Q (AO-major) and name it, after the orientation check of Section 8.3. Forte2 returns Q but not the rotated coefficients; a helper that returns them would remove the hazard at the source † |
| VibeMol adapter `hessian` and `vibrations` (finite differences of Forte2 analytic gradients) | `vibrations` |

Forte2 outputs with no v2 destination: `M3` and `M4`, reduced density matrices and cumulants, `ci_overlap` and `mo_overlap`, `GeometryOptimizer.history`, orbital extents, and kinetic and nuclear-attraction energy expectation values. The last two can be written as `x-` properties.
