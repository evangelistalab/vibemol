# VibeMol product roadmap

Reviewed **2026-12-15** for **0.10.31**. See the [current handoff](../VIBEMOL_CONTEXT.md)
for verification and [AGENTS.md](../AGENTS.md) for release records.

## Current priority

**0.11: an AI agent can drive VibeMol.** 0.11 ships an MCP server (`vibemol-widget[mcp]`, `vibemol-mcp`). It exposes the command registry as tools, returns snapshots and Figure grids as images, and validates Results files offline.

- **Track A, gating, releases as 0.10.32.** Twelve registry commands: `scene.list`, `scene.activate`, `view.pose`, `looks.list`, `looks.apply`, `figure.targets`, `figure.export`, `files.importExample`, `files.importPubChem`, `session.clear`, `orbitals.configureGrid`, `vibrations.reset`.
  - Each shares an internal function with its UI control.
  - No UI handler is routed through the registry, and the command bus stays stopped.
- **Track A2, gating, releases as 0.10.34.** Six commands over the existing Build API: `build.catalog`, `build.sites`, `build.validate`, `build.apply`, `edit.translate` and `edit.copySelection`. `files.load` gains `options.units` (`prompt`, `angstrom` or `bohr`) so unattended clients never see the XYZ unit confirmation.
- **Track B, gating, releases as 0.11.0.** The MCP server, with tools generated from `VibeMolCommands.list()`, and a CI job that drives it through an MCP client against headless Chromium.
- **Track C, not gating.** The Psi4 adapter writes Results v2. A `(set, row)` orbital helper. `properties.entries` becomes stable once Forte2 exports AVAS `selection.score`.

**Decided (Francesco, 2026-12-15):**
- the server starts its own browser through Playwright, with a temporary profile; pairing with the user's open tab is out of 0.11;
- no PyPI publication at 0.11.0; installation is from the `v0.11.0` git tag;
- the server loads production `vibemol.org` by default, guarded by the command-version check, and `--url` selects a local server;
- patch releases continue for Tracks A and A2, and 0.11.0 is the MCP release.

**Decided (Francesco, 2026-12-19):** the Build commands and the `files.load` unit option are 0.11.0 goals (Track A2).

Track B starts after Tracks A and A2 are released. The paused AI connector prototype stays unmerged; the MCP server is new code.

## Delivered

| Area | Current capability |
| --- | --- |
| Workspace | Stable multi-scene/layer identity, visibility/appearance, arithmetic dependencies and bounded grid caching. [Architecture](scene-architecture.md). |
| Persistence | Portable sessions, retained sources, autosave/recovery, validation before replacement and applied-state verification. Presets/structure transport remain complementary. [Sessions](sessions.md). |
| Measurements | Persistent distances/angles/dihedrals, live coordinate updates, undo and CSV. [Measurements](measurements.md). |
| Undo and Redo | One history for structure edits, measurements, user vectors and appearance in 0.10.24. [Commands](api/commands.md#undo-and-redo). |
| Playback/export | XYZ trajectories, synchronized playback, vibrations, real cropped WebM from both exporters; PNG/XYZ and batch images. |
| Figures | Publication grids and pinned-browser runner with explicit readiness/environment provenance. [Composer](figure-composer.md), [runner](../api/README.md). |
| Appearance | Shared geometry/material/color/light settings, portable Looks, named libraries, Style Studio and Object/Look inspector. [Looks](appearance-looks.md). |
| Scientific ownership | Private source buffers, copy boundaries, sealing and write-trap checks. [Ownership](maintenance/private-scientific-buffers.md). |
| APIs | The [command registry](api/commands.md) exposes 57 commands through the [embed bridge](api/embed.md) and [notebook widget](../python/README.md). The [Results v2](formats/vibemol-results-v2.md) Python kit and browser reader validate the same scientific record. The twelve-method [Edit API](api/edit-build-api.md) and export-only [Forte2 ASET/AVAS interchange](forte2-interchange.md) remain available. |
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

The original 0.11 paired-control census found **zero same-scope divergences**, superseding the historical five of fourteen. Keep its invariant; it did not justify starting a command bus. [Decision](maintenance/paired-controls-invariant.md).

## Paused or held

- **AI connector:** paused; shell, adapter and consent reverted from main. Preserve local prototypes/designs; keep the prototype unmerged and retain the Edit audit. The 0.11 MCP server is new code under the scope above. [Historical consent design](connector-consent.md).
- **Command bus/declarative controls:** stopped at the measurement gate. No Phase 0 or bus.
- **Testing wrappers after batch 1:** held, including isolated fragment-cue review. Retain `performSelectionMoveDrag` and native-click suites.
- **Browser sharding:** needs new scope and timing analysis; one Looks duration is not a stable allocation basis.
- **Placement policy #55:** justified, not scheduled. The strict guard supplies the checking/data model; runtime placement is missing. Twelve exact latent pairs are not ordinary accepted failures; coverage remains incomplete. [Audit](maintenance/coordinates-placement-policy.md), [0.11 evidence](maintenance/0.11-controls-evidence.md).
- **Runner migration #81:** Ubuntu 24.04 stays pinned. OS-key caches before unpinning, centralize the pin in that pass and recheck Figure CDP classification when moving Chrome.
- **Clamp/relocations:** preserve branches/evidence. Write-only bindings ride with the first authorized relocation, not this handoff.

### Carried into 0.11

- [#118](https://github.com/evangelistalab/vibemol/issues/118) moves to 0.11. Exact framing for notebook figures uses the planned `view.pose` and `figure.export` commands.
- [#141](https://github.com/evangelistalab/vibemol/issues/141) tracks the upstream Forte2/libint race on the first threaded three-center derivative. The issue includes a standalone Forte2 reproduction and ThreadSanitizer evidence from the libint header.
- [#81](https://github.com/evangelistalab/vibemol/issues/81) stays on the pinned runner plan. [#71](https://github.com/evangelistalab/vibemol/issues/71) stays carried and unaccepted.
- [#70](https://github.com/evangelistalab/vibemol/issues/70) and [#42](https://github.com/evangelistalab/vibemol/issues/42) stay open, unclassified, uncarried and unaccepted. [#43](https://github.com/evangelistalab/vibemol/issues/43) remains the record for the responsive budget and environmental runner failures.
- [#55](https://github.com/evangelistalab/vibemol/issues/55) through [#67](https://github.com/evangelistalab/vibemol/issues/67) retain their placement dispositions in the [overlap inventory](maintenance/coordinates-placement-policy.md) and [carried-defects ledger](../tests/baselines/carried-defects.json).
- [#40](https://github.com/evangelistalab/vibemol/issues/40) remains open as a camera-pose precision issue. The 0.11 scope allows it when `view.pose` supplies a stable reference.
- [#5](https://github.com/evangelistalab/vibemol/issues/5) remains open for element identity and clamp maintenance. [#4](https://github.com/evangelistalab/vibemol/issues/4) remains the historical umbrella. Its shipped Axis Escape and Coordinates repairs are recorded under #52 and #53.

## Candidate work awaiting selection

These extend working features rather than introduce missing foundations:

- **Editing:** bounded local heavy-atom relaxation after attachment/substitution, with affected-region feedback, preview/cancel and one undo action; broader clash/valence/force-field fixtures. Whole-structure UFF and hydrogen cleanup already exist.
- **Chemistry-aware starting bond distances (Build review A6).** Deferred. Build places CO on an octahedral Fe site at 2.026 Å using the generic UFF Fe–C single-bond estimate, which it also uses for bare carbon. The goal is a versioned reference library keyed by donor, binding mode, and metal environment, with measured distances and their sources. Start with terminal carbonyls and gather octahedral Fe–CO references before selecting a default for that geometry. Use one lookup for the halo preview, click and drag placement, and the Edit API, with UFF or covalent-radius estimates as fallbacks. Validate placement against independent structures. [Gas-phase Fe(CO)₅ measurements](https://pubmed.ncbi.nlm.nih.gov/11300842/)
- **Integration:** Web/CLI/notebook/VS Code compatibility, packaging provenance, schema compatibility and automation use cases. Connector restart/interchange import require separate scope.
- **Scientific validation/performance:** repeatable timing/memory and chemistry measurements, repeated disposal checks and accuracy documentation. UFF heteroaromatic equalization is a known approximation.
- **Analysis/export:** physical trajectory time, stable-mapping RMSD, trajectory reports, deterministic frame sequences/CLI movies, general synchronized comparisons and recent-session access. Persistent measurements, CSV, Figure grids and real WebM completion already exist.

Reaction Guess Camera and VibeDJ remain unscheduled ideas. No old phase label or unchecked item selects a release scope.

## Delivery discipline

Report the mechanism before product changes. Keep units below 15 dependencies; audit construction order on extraction. Run every local audit before pushing a product candidate. The first CI run must pass 39/0/39 with an empty accepted set, all completion counts, 102 captures twice with an exact repeat, cache identities in eight contexts, units, WebKit, construction, the applicable compatibility jobs, the widget suite and the 260-binding AST ratchet.

Preserve failures and log comparands. Retries, accepted failures and capture changes require authorization. Capture approvals enumerate exact changes with zero residual difference. Enumerate intended visible changes individually, holding everything else to the accepted captures; the old 0.10.0 zero-visible-change promise does not describe a feature release.

Pushing main publishes production; beta is retired. Follow local merge/tree and deployment verification in [AGENTS](../AGENTS.md) and [asset versioning](asset-versioning.md).
