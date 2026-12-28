# VibeMol product roadmap

Reviewed **2026-12-28** for **0.17.1**. See the [current handoff](../VIBEMOL_CONTEXT.md)
for the state of the release and [AGENTS.md](../AGENTS.md) for standing rules and release records.

The 0.11 to 0.17 plans are complete: the MCP server and its commands, scene looks,
enclosed percentages, the IBOView looks, background surface meshes and Figures
with scene looks. [Delivered](#delivered) lists each release.

## Current priority

Francesco selects the work. The order below is a proposal, with the most useful items
first. Items 4 to 8 are small or wait for something. Start an item only when he asks for it.
**Needs a decision** marks what to ask him first.

### 1. Psi4 exports Results v2

`vibemol.psi4.results()` still writes format v1. Forte2 has written v2 by default
since widget 0.8.0, and the panel shows checks, stages and properties only for v2.

- **Needs a decision:** which Psi4 calculations to cover. Proposal: first the same
  set as today (RHF, UHF, ROHF and their DFT equivalents, TD-SCF/TDA excitations,
  harmonic frequencies). Charges and post-SCF natural occupations can follow.
- Start from [psi4.py](../python/vibemol/psi4.py), the Forte2 v2 writer in
  `python/vibemol/`, and the [v2 format](formats/vibemol-results-v2.md).
  Keep the [Psi4 normalization findings](maintenance/psi4-molden-conformance.md).
- Keep `version=1` available, as `forte2.results()` does.
- Done when `results.check` reports no rejected field for each supported
  calculation, the orbital probes are verified, the formaldehyde notebook runs on v2
  with the same published numbers, and `psi4-compat` covers it.

### 2. Shorter browser tests

A full CI run takes 34 to 40 minutes. Three entries that cannot be divided set the limit:

| Entry | Median time |
| --- | ---: |
| `looks_presets.py` | 1,596 s |
| `premerge.py`, part `structure-and-imports` | 1,531 s |
| `look_references.py` | 1,471 s |

- Split them into parts, as `premerge.py` and the three Looks suites were split.
  Every original case must run exactly once. Then refresh the plan with
  `tools/ci/refresh_shard_plan.py`. The limit is 12 browser machines.
- **Needs a decision:** a split changes the suite manifest and the join checks,
  so ask before changing them.
- Done when the gate still counts every case and the longest shard is below 20 minutes.

### 3. Clearer Results panel tables

0.17.1 made the numbers readable. These points were seen in the same tables, and
**need a decision** before work starts:

- Leading configurations open inside the Energy column and stretch it.
- Column headings show raw names such as `charges.iao · S0 · mcoptimizer`.
- With several orbital sets, labels such as `Orbital 72 in max-correlated-0` are long.
- The exact value needs a mouse. Touch screens have no hover.

### 4. Notebook framing ([#118](https://github.com/evangelistalab/vibemol/issues/118))

The excited-state pictures leave more white space than needed. `view.pose` and
`figure.export` now exist, so the notebook can set one camera and magnification for
each comparison. Keep every arrow tip visible.

### 5. Unused Auto-iso worker

`applyAutoIsoToIsoInput` in `app.js` has no caller. It is the only way into the
asynchronous part of `autoiso.js` and into `autoiso-worker.js`. Remove all three
after a reachability check. `asset_cache.py` lists the worker file.

### 6. Forte2 race ([#141](https://github.com/evangelistalab/vibemol/issues/141))

The fix, forte2 PR 340, was merged on 2026-12-14. The newest conda-forge package
is still 2026.12.3, without the fix. When a newer package appears, run
`forte2-compat` once and close the issue if it passes.

### 7. Stable Results properties

The `properties` block of v2 stays provisional until the Forte2 adapter exports the
AVAS values as `selection.score`. Forte2 computes them but does not keep them
for each orbital. A helper that opens an orbital by `(set, row)` belongs to the same work.

### 8. Tests for record commits

A commit that changes only `AGENTS.md` and `VIBEMOL_CONTEXT.md` still runs all tests
on main. Skipping them **needs a decision**, because it changes the CI workflow.

### For Francesco

- Write to Gerald Knizia. Two looks carry the name of his program IboView.
- Decide when to publish `vibemol-widget` on PyPI. Until then, users install it from GitHub.

## Delivered

| Area | Current capability |
| --- | --- |
| Workspace | Stable multi-scene/layer identity, visibility/appearance, arithmetic dependencies and bounded grid caching. [Architecture](scene-architecture.md). |
| Persistence | Portable sessions, retained sources, autosave/recovery, validation before replacement and applied-state verification. Presets/structure transport remain complementary. [Sessions](sessions.md). |
| Measurements | Persistent distances/angles/dihedrals, live coordinate updates, undo and CSV. [Measurements](measurements.md). |
| Undo and Redo | One history for structure edits, measurements, user vectors and appearance in 0.10.24. [Commands](api/commands.md#undo-and-redo). |
| Playback/export | XYZ trajectories, synchronized playback, vibrations, real cropped WebM from both exporters; PNG/XYZ and batch images. |
| Figures | Publication grids, optionally with the background and lights of each scene's look, and a pinned-browser runner with explicit readiness/environment provenance. [Composer](figure-composer.md), [runner](../api/README.md). |
| Appearance | Shared geometry/material/color/light settings, a look for each scene that its orbitals follow, exact front-to-back transparency, portable Looks, named libraries, Style Studio and Object/Look inspector. [Looks](appearance-looks.md). |
| Scientific ownership | Private source buffers, copy boundaries, sealing and write-trap checks. [Ownership](maintenance/private-scientific-buffers.md). |
| APIs | The [command registry](api/commands.md) exposes 68 commands through the [embed bridge](api/embed.md) and [notebook widget](../python/README.md). The [Results v2](formats/vibemol-results-v2.md) Python kit and browser reader validate the same scientific record. The twelve-method [Edit API](api/edit-build-api.md) and export-only [Forte2 ASET/AVAS interchange](forte2-interchange.md) remain available. |
| 0.10.3–0.10.8 | Live formula/electron count, mode badges/Help, water tutorial, parser/recovery repairs, conjugated bond matching, UFF aromatic typing, import camera fitting and Edit target/drag/placement repairs. |
| 0.10.9 | Transition-metal site-based building, ligand/charge/bond controls, XYZ vector arrows and corrected diffuse-basis Molden normalization. [Vectors](xyz-vectors.md). |
| 0.10.10 | App-settings reset, COM/alignment/gizmo tutorial steps, compact panel tabs with close/add/options. |
| 0.10.11 | CFOUR `.freq` geometry/modes including touching signed fields; all desktop panels default right, saved placements win, compact screens retain bottom presentation. [Workbench](experiments/workbench/README.md). |
| [0.10.12](https://github.com/evangelistalab/vibemol/pull/108) | Fixed Build placement, fragment handling and automatic hydrogen adjustment. |
| [0.10.13](https://github.com/evangelistalab/vibemol/pull/109) | Repaired trajectory editing and scientific display, and disabled mismatched vibrations when opening sessions. |
| [0.10.14](releases/v0.10.14.md) | Shipped the command registry, opt-in embed bridge and first Jupyter viewer. |
| [0.10.15](releases/v0.10.15.md) | Preserved the camera orientation when showing the first Molden orbital surface. |
| [0.10.16](releases/v0.10.16.md) | Added notebook orbital, view and vector commands, Molden g shells, fractional orbital groups and Undo for vector commands. |
| [0.10.17](releases/v0.10.17.md) | Kept the camera pose when changing modes or orbital visibility. |
| [0.10.18](https://github.com/evangelistalab/vibemol/pull/124) | Ran widget commands in order and let orbital commands reply when the scene state applied, even in an offscreen embed. |
| [0.10.19](releases/v0.10.19.md) | Added vector visibility controls to the outliner and displacement arrows to the Vibrations panel. |
| [0.10.20](releases/v0.10.20.md) | Opened VibeMol Results files from Forte2 calculations and saved those sources with the workspace. |
| [0.10.21](releases/v0.10.21.md) | Added the Results panel for energies, transitions and vector overlays. |
| [0.10.22](releases/v0.10.22.md) | Added Psi4 Results export and normalized contracted Gaussian shells in both orbital readers. |
| [0.10.23](releases/v0.10.23.md) | Moved Clear files to the Scenes header beside Add files. |
| [0.10.24](releases/v0.10.24.md) | Shipped a single Undo and Redo history with toolbar controls and registry commands. |
| [0.10.25](releases/v0.10.25.md) | Shipped the Results v2 browser core reader, conformance report and version 3 session round trip. |
| [0.10.26](releases/v0.10.26.md) | Displayed natural-occupation spectra in the Results panel and in `results.describe`. |
| [0.10.27](releases/v0.10.27.md) | Displayed leading configurations with links to their orbitals. |
| [0.10.28](releases/v0.10.28.md) | Displayed charges, quadrupoles, orbital properties and orbital-pair matrices. |
| [0.10.29](releases/v0.10.29.md) | Deferred Figure previews while the user interacts with a control. |
| [0.10.30](releases/v0.10.30.md) | Hardened both Results v2 readers and checked their agreement with deterministic input mutations. |
| [0.10.31](releases/v0.10.31.md) | Evaluated far-off orbital probes as zero, revealed orbitals from their rows, labelled frontiers by spin and refreshed the in-app What's new list. |
| [0.10.32](releases/v0.10.32.md) | Added twelve commands for scenes, poses, looks, Figures, imports and grids (Track A). |
| [0.10.33](releases/v0.10.33.md) | Computed orbital grids in background workers, 15.7 times faster for the measured large molecule. |
| [0.10.34](releases/v0.10.34.md) | Added the Build and Edit commands and explicit XYZ units (Track A2). |
| [0.10.35](releases/v0.10.35.md) | Rebalanced the browser tests. |
| [0.11.0](releases/v0.11.0.md) | Shipped the MCP server, so an AI agent can drive VibeMol (Track B). |
| [0.11.1](releases/v0.11.1.md) | Made Build errors specific and completed automatic hydrogens. |
| [0.12.0](releases/v0.12.0.md) | Gave each scene its own colours. |
| [0.12.1](releases/v0.12.1.md) | Framed all visible molecules with Fit and Reset view. |
| [0.12.2](releases/v0.12.2.md) | Rebalanced the browser tests. |
| [0.13.0](releases/v0.13.0.md) | Gave each scene its own drawing style and sizes. |
| [0.13.1](releases/v0.13.1.md) | Added measurement and surface commands. |
| [0.13.2](releases/v0.13.2.md) | Built large surface meshes in the background. |
| [0.14.0](releases/v0.14.0.md) | Let users choose the percentage that an automatic surface encloses, and corrected it for densities. |
| [0.15.0](releases/v0.15.0.md) | Added the Glass finish, two looks after IboView and exact front-to-back order for transparent surfaces. |
| [0.15.1](releases/v0.15.1.md) | Repaired two drawing errors of 0.15.0. |
| [0.15.2](releases/v0.15.2.md) | Renamed the two looks to IBOView and IBOView, shiny. |
| [0.15.3](releases/v0.15.3.md) | Gave exported Figures the colors of the screen in every look. |
| [0.16.0](releases/v0.16.0.md) | Made orbitals and other surfaces follow the look of their scene. |
| [0.17.0](releases/v0.17.0.md) | Let a Figure draw each scene with the background and lights of its own look. |
| [0.17.1](releases/v0.17.1.md) | Showed readable numbers in the Results panel, with the exact value on hover. |

The original 0.11 paired-control census found **zero same-scope divergences**, superseding the historical five of fourteen. Keep its invariant; it did not justify starting a command bus. [Decision](maintenance/paired-controls-invariant.md).

## Paused or held

- **AI connector** ([#96](https://github.com/evangelistalab/vibemol/pull/96)): paused. The shell, adapter and consent were reverted from main. Preserve the prototypes and designs, never merge the prototype, and keep the Edit audit. The MCP server replaced its purpose with new code. [Historical consent design](connector-consent.md).
- **Command bus and declarative controls:** stopped at the measurement gate.
- **Material sliders for each scene:** not planned. Save a look and choose it for the scene. On screen, all scenes share one background and one set of lights.
- **Testing wrappers after batch 1:** held, including the review of the fragment cue. Retain `performSelectionMoveDrag` and the native-click suites.
- **Placement policy [#55](https://github.com/evangelistalab/vibemol/issues/55) to [#67](https://github.com/evangelistalab/vibemol/issues/67):** justified, not scheduled. The strict guard supplies the data model; runtime placement is missing. Twelve exact latent pairs are not accepted failures. [Audit](maintenance/coordinates-placement-policy.md), [0.11 evidence](maintenance/0.11-controls-evidence.md), [ledger](../tests/baselines/carried-defects.json).
- **Runner migration [#81](https://github.com/evangelistalab/vibemol/issues/81):** Ubuntu 24.04 stays pinned. Add the OS version to the browser cache keys before unpinning, keep the pin in one place, and recheck the Figure runner's four browser messages when Chrome changes.
- **Clamp and relocations:** preserve the branches and evidence. Write-only bindings go with the first authorized relocation.

### Open defects

| Issue | State |
| --- | --- |
| [#71](https://github.com/evangelistalab/vibemol/issues/71) | Clearing a selection can report no change after it cleared a bond-center target. Affects only a hint. Carried, not accepted. |
| [#70](https://github.com/evangelistalab/vibemol/issues/70), [#42](https://github.com/evangelistalab/vibemol/issues/42) | Two test timeouts without a known cause. Open and unclassified. Later passes do not close them. |
| [#43](https://github.com/evangelistalab/vibemol/issues/43) | Record for environmental CI failures. Add new ones there and do not rerun. |
| [#40](https://github.com/evangelistalab/vibemol/issues/40) | `camera_depth.py` compares a camera pose exactly and can fail on rounding. |
| [#5](https://github.com/evangelistalab/vibemol/issues/5) | Unknown elements and clamping behave differently in duplicated helpers. Read the issue against today's code first: the element catalog and parsers changed since. |
| [#4](https://github.com/evangelistalab/vibemol/issues/4) | Historical umbrella of the refactoring. Its shipped repairs are recorded under #52 and #53. |

## Candidate work awaiting selection

These extend working features rather than introduce missing foundations:

- **Editing:** bounded local heavy-atom relaxation after attachment/substitution, with affected-region feedback, preview/cancel and one undo action; broader clash/valence/force-field fixtures. Whole-structure UFF and hydrogen cleanup already exist.
- **Chemistry-aware starting bond distances (Build review A6).** Deferred. Build places CO on an octahedral Fe site at 2.026 Å using the generic UFF Fe–C single-bond estimate, which it also uses for bare carbon. The goal is a versioned reference library keyed by donor, binding mode, and metal environment, with measured distances and their sources. Start with terminal carbonyls and gather octahedral Fe–CO references before selecting a default for that geometry. Use one lookup for the halo preview, click and drag placement, and the Edit API, with UFF or covalent-radius estimates as fallbacks. Validate placement against independent structures. [Gas-phase Fe(CO)₅ measurements](https://pubmed.ncbi.nlm.nih.gov/11300842/)
- **Integration:** Web/CLI/notebook/VS Code compatibility, packaging provenance, schema compatibility and automation use cases. Connector restart/interchange import require separate scope.
- **Scientific validation/performance:** repeatable timing/memory and chemistry measurements, repeated disposal checks and accuracy documentation. UFF heteroaromatic equalization is a known approximation.
- **Analysis/export:** physical trajectory time, stable-mapping RMSD, trajectory reports, deterministic frame sequences/CLI movies, general synchronized comparisons and recent-session access. Persistent measurements, CSV, Figure grids and real WebM completion already exist.
- **Results format:** densities, natural transition orbitals, derivative couplings, Dyson orbitals, paths and more are named in [Appendix D](formats/vibemol-results-v2.md#appendix-d-deferred-features-and-reserved-names) of the v2 format. Each needs a producer first.

Reaction Guess Camera and VibeDJ remain unscheduled ideas. No old phase label or unchecked item selects a release scope.

## Delivery discipline

Report the mechanism before product changes. Keep units below 15 dependencies; audit construction order on extraction. Run every local audit before pushing a product candidate. The first CI run must pass 39/0/39 with an empty accepted set, all completion counts, 102 captures twice with an exact repeat, cache identities in eight contexts, units, WebKit, construction, the applicable compatibility jobs, the widget suite and the 260-binding AST ratchet.

Preserve failures and log comparands. Retries, accepted failures and capture changes require authorization. Capture approvals enumerate exact changes with zero residual difference. Enumerate intended visible changes individually, holding everything else to the accepted captures; the old 0.10.0 zero-visible-change promise does not describe a feature release.

Pushing main publishes production; beta is retired. Follow local merge/tree and deployment verification in [AGENTS](../AGENTS.md) and [asset versioning](asset-versioning.md).
