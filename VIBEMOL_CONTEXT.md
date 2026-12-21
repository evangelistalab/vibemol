# VibeMol — current handoff

Reviewed **2026-12-20** for **0.12.0**. [AGENTS.md](AGENTS.md) holds standing
instructions and release evidence. The [roadmap](docs/roadmap.md) records
Tracks A, A2 and B. See the [MCP guide](docs/api/mcp.md) for installation.

## Release and verification state

| Item | Verified reference |
| --- | --- |
| Runtime version in this handoff | **0.12.0**, covering [colours for individual scenes](docs/releases/v0.12.0.md). |
| Release merge | [PR #160](https://github.com/evangelistalab/vibemol/pull/160) merged as [`db732cfc55746f8f0325ac915862feb1bce4b330`](https://github.com/evangelistalab/vibemol/commit/db732cfc55746f8f0325ac915862feb1bce4b330). |
| Tested head and tree | [`f028db7837e5ff386412c8087239830280cee023`](https://github.com/evangelistalab/vibemol/commit/f028db7837e5ff386412c8087239830280cee023) and the merge share tree `3d660c6b21c60b5e60da64036490170051670e57`. |
| Annotated tag | [`v0.12.0`](https://github.com/evangelistalab/vibemol/releases/tag/v0.12.0) points to the merge. Tag object `a86692f288e0f8806a5274fa731dea14b5f5859d`. |
| Pages deployment | [Run 50717012379](https://github.com/evangelistalab/vibemol/actions/runs/50717012379) deployed the release merge. |
| Automatic main CI | [Run 50717013947](https://github.com/evangelistalab/vibemol/actions/runs/50717013947) is tracked separately under the merge rule. |
| Live verification | Both index routes and all 152 checked versioned assets, including the grid worker, matched the merge byte-for-byte. Embed `ready` and `app.info` returned 0.12.0 and command version 1. All 60 command IDs matched. `build.catalog` returned the same 50 entries at `ready` and ten seconds later. |
| Tagged MCP installs | Clean pip and uvx installs from `v0.12.0` passed `vibemol-mcp --check` on vibemol.org with 60 commands and 50 catalog entries. In two visible scenes, benzene kept its grey carbons and pyridine alone received green carbons. |
| Release base | [0.11.1 release record](https://github.com/evangelistalab/vibemol/commit/dbe7687a7637224941132525888182104f48b827), with [acceptance run 50671657718](https://github.com/evangelistalab/vibemol/actions/runs/50671657718). |
| [Candidate acceptance 50706771660](https://github.com/evangelistalab/vibemol/actions/runs/50706771660) | **39 passing / 0 failing / 39** across 12 shards, empty accepted set, 115/26 Edit API records, both exporters, all completion records, 68 Forte2 cases, 102 captures twice with exact repeat, eight identity contexts with all minima, units, WebKit, 36 construction stages, 636 widget tests, 38 MCP tests with zero skips and applicable compatibility checks. The scene-colour module took 55.654 s against 150 s. |
| Version projection | [Recording 50689744776](https://github.com/evangelistalab/vibemol/actions/runs/50689744776) added three scene API members per capture. The [projection receipt](tests/baselines/version-projection-0.12.0.json) records 204 version leaves in 102 captures. |

Documentation-only commits can follow the runtime commit. Check refs before
starting a branch. Keep existing tags at their release commits.

## Current product choices

**Panels.** All 12 catalog panel types default right on desktop, including Coordinates, Trajectory and Frequencies. Valid saved right/bottom/floating placements win. Storage does not distinguish automatic persistence from a deliberate placement, so existing layouts are preserved without migration. Compact screens present panels at the bottom while retaining desktop choices. Tabs contain the vertical grip, title and small close control in one selected surface, followed by add-panel/options controls on the same rail. See [Workbench](docs/experiments/workbench/README.md).

**CFOUR frequencies.** `.freq` imports geometry and Cartesian mode vectors from one file. Both convert bohr to Å once; no extra mass-unweighting. One to three modes per block, D exponents, imaginary frequencies and touching signed displacement fields are supported. Symmetry labels survive. Malformed input fails before replacing a scene. See [the format](README.md#web-quick-start) and [sample](tests/fixtures/cfour.freq).

**Settings/tutorial.** App settings includes reset-to-defaults, preserving loaded data and saved named libraries/layouts. The reusable water tutorial follows panel positions and covers loading, navigation/panning, Properties Object/Look, Coordinates, measurement, XYZ copy/paste, COM, principal-axis alignment and the camera gizmo. COM/alignment changes geometry; gizmo clicks change the camera.

**Edit and chemistry.** Build and Transform are tools within Edit. Transform-only floating controls disappear in Build; hint labels distinguish the tools. The edit target must be visible. Atom drags create one appropriately named undo action; Escape cancels an active drag. Metal building exposes and snaps to open coordination sites, respects capacity, and supports donor attachment, X/L ligand choices, formal charges and metal-bond styles. UFF is approximate: resonant typing avoids gross aromatic distortion but can equalize five-membered heteroaromatic bonds by about 0.05 Å. Do not promise quantum-geometry accuracy.

**Scientific input.** Cube parsing separates datasets, honors signed voxel units, rejects invalid tokens and accepts D exponents. XYZ accepts atomic numbers, D/T as ordinary hydrogen, numbered labels and Bq as dummy. Molden normalization was corrected using independent diffuse-basis cube comparisons; retain those tests for AO evaluation. XYZ supports [vector arrows](docs/xyz-vectors.md). Properties → Object → Structure shows a live subscript formula and electron count, with “neutral assumed” when charge is absent.

**Results v2.** The [format](docs/formats/vibemol-results-v2.md) preserves the
calculation and its orbital sets, state energies, transitions and vibrations.
The panel displays validation findings, natural occupations, leading
configurations and properties. Spectra and configurations are stable at
revision 1. Properties remain provisional pending the Forte2 AVAS score
export. Forte2 exports v2 by default. Psi4 exports v1.

**Undo and Redo.** One history follows edits, measurements, user vectors and
appearance. The toolbar and keyboard shortcuts work in every mode. File
loads, including appends, clear both stacks. Results visibility and camera
changes create no steps. [Undo and Redo](docs/api/commands.md#undo-and-redo)

**Command clients.** The [registry](docs/api/commands.md) describes 39 commands
with parameter schemas, error codes and Undo classes. The [opt-in embed bridge](docs/api/embed.md)
uses command protocol 1. The [Python widget](python/README.md) queues commands
in order and returns command futures.

**Shortcuts.** `V` selects View, `E` Edit and `M` Measure. In View/Measure, `C` opens Coordinates and `Q` Quick actions; Camera is a panel, not the V shortcut. The old global bare S/B/I/A bindings were retired. In Edit, `Shift+R` moves COM to origin, `P` aligns principal axes, `O` optimizes, `S` opens Symmetry, `/` selects Build/focuses search, and Space previews/applies hydrogen adjustment. Text-entry and clipboard guards take precedence. Live Help is the detailed reference.

## Already delivered — do not schedule as new features

- Portable [sessions/recovery](docs/sessions.md), retained sources and validate-before-commit restoration with requested/applied readbacks. Presets and single-structure exports are narrower formats.
- Persistent [measurements](docs/measurements.md), undo, CSV and trajectory-linked updates.
- One [Undo and Redo history](docs/api/commands.md#undo-and-redo) with visible controls and three history commands.
- Results v2 from the Forte2 producer through the [Python conformance kit and browser reader](docs/formats/vibemol-results-v2.md), with version 3 sessions retaining the original document.
- The [39-command registry](docs/api/commands.md), [embed bridge](docs/api/embed.md) and [notebook widget](python/README.md).
- Publication [Figure grids](docs/figure-composer.md) and a supported [headless runner](api/README.md). Explicit readiness waits for a stable presented view including depth limits; jobs pin/record browser, viewport, scale, theme and typeface. One teardown owner and an explicit completion boundary are required.
- Private scientific-buffer ownership and standing write traps, including [session-capture independence](docs/maintenance/private-scientific-buffers.md).
- Twelve-method validated [Edit API](docs/api/edit-build-api.md). Selection writes validate the whole request; builds reject unsupported sources. Testing functions were requirements evidence, not an API to expose wholesale.
- Export-only [forte2 interchange](docs/forte2-interchange.md); **CAS is default**. ROHF includes singly occupied orbitals in both CAS totals for either sign of ms. GHF CAS counts spinors directly; other methods retain spatial-pair counting. GHF input uses `System(x2c=X2CParams(x2c_type="so"))`. Francesco signed off these conventions. No execution or interchange import.
- Native trajectory/vibration WebM export, PNG/XYZ and batch images. Both video completion paths are mandatory in Smoke.

## Architecture and checks

- **Classic scripts in fixed order, no bundler or ES modules.** Globals are deliberate contracts; inspect `index.html` before moving scripts.
- Source/scene/layer identity is stable, not filename-based. Per-layer grid keys include source/orbital/geometry/settings. Stored topology/annotations remain authoritative after import; perception is explicit, not a render-loop operation. Stored conjugated matching is separate from decorative aromatic-ring detection.
- Keep selection, editing and playback per scene. Trajectories synchronize to the scene master frame with loop/clamp policy, not normalized time fractions. Update drag targets in place rather than rebuilding controls mid-gesture.
- Scientific buffers use private copy boundaries, transfer/detach sealing and shared-buffer rejection. Session capture owns buffers and metadata before returning.
- Keep units **below 15 dependencies**, counted from their actual inputs. Audit earliest callback activation and construction order on extraction; a null guard does not repair initialization order.
- Do not introduce a second setting owner or revive rejected Glass/composable-Abs proposals.

The complete requirement is **39 passing / 0 failing / 39**, accepted set **intentionally empty**: all suites once, both exporters, both Looks paths, 102 captures twice/exact repeat, cache identities in eight contexts/all minima, units, WebKit and construction. Suite/worker/join enforce completion counts; exit zero with missing work fails. Native-click suites stay native unless separately authorized.

The app.js ratchet counts AST variable-let bindings and caps them at **260**. The measured close-out count is 258 against the cap of 260. The legacy statement audit keeps its original base and exact fingerprinted removal list. The overlap baseline is separate from accepted ordinary failures.

Run `make check`, the unit suites and **every local audit** before pushing a product candidate. [Makefile](Makefile), [CI](.github/workflows/ci.yml), [checkpoint notes](docs/maintenance/checkpoint-counts.md) and AGENTS define the contracts. Log actual/expected comparands before assertions on both outcomes. Preserve failures; do not retry or relax them without permission. Diagnostics do not replace acceptance.

Capture recording requires prior approval of exact changes, post-record verification and zero residual difference. Version updates normally change 204 saved fields across 102 captures; each update needs its own approval. No version tolerance/mapping remains.

Pushing `main` publishes **vibemol.org** through Pages independently of ordinary CI. Beta is retired. When the merge tree equals the tested tree, the first PR run supplies acceptance and the automatic main run is monitored separately. Verify Pages and the served bytes. See [asset versions](docs/asset-versioning.md).

## Paused and unscheduled work

The selected work is 0.11, beginning with Track A in the [roadmap](docs/roadmap.md#current-priority). These dispositions remain in force:

| Work | Disposition |
| --- | --- |
| AI connector | **Paused/reverted from production.** Preserve the designs and keep the prototype unmerged. The 0.11 MCP server is new code. [Consent document](docs/connector-consent.md) is historical. |
| 0.11 controls/command bus | **Stopped at the measurement gate:** zero same-scope divergences across nine pairs/12 cases; four orbital/default distinctions are explicit. Keep the [invariant](docs/maintenance/paired-controls-invariant.md), no Phase 0/bus. |
| Testing wrappers 2+ | Held, including separate fragment-cue review. Keep `performSelectionMoveDrag`; no native-suite API conversions. |
| Browser profiling/sharding | New sharding work stays held. Looks duration varies too much to allocate from one sample. |
| Placement #55 | Justified, not scheduled. Guard covers 18 contexts/112 signatures, twelve exact latent pairs; coverage incomplete. Shrinks freely, grows only with permission. Floating UI experiment closed without execution: no obstacle avoidance. [Audit](docs/maintenance/coordinates-placement-policy.md). |
| Runner #81 | Keep Ubuntu 24.04 pin. OS-key caches **before** unpinning; centralize pin in that pass. Recheck Figure's four CDP message strings on a Chrome bump; it fails closed. |
| Clamp/relocations | Preserve held clamp branch. `adaptivePopoverController` and `addGrowNeighborDirs` belong with the first authorized relocation using the exact-removal allowance. |

[Carried findings](tests/baselines/carried-defects.json) retain their classifications: **#42 and #70 open/unclassified, not carried/accepted; #71 carried, unaccepted**. Its inaccurate clear-result flag affects a hint; its mock omitted the callback side effect. Later passes do not classify these findings. Historical `relativeBatchPriority` text for closed #53 is not a new work order.

## Local material and starting point

At review, repo-root main had unrelated `.gitignore` edits and untracked `COMMANDS_AND_CONTROLS_PLAN.md`, `docs/connector-pilot/`, `out/connector-reference/`. Preserve them; this update does not publish them. The contract bundle is not guaranteed in a fresh clone.

Preserved branches include `prototype` (`9e909f65`), `codex/connector-prototype` (`2ee3daf5`), `codex/finite-clamp-contract` (`8e69a99b`), `codex/browser-test-profiling` (`281317c7`) and `feat/palette-close-on-select` (`9a962d5c`). These are snapshots, not prune/reset instructions. **Never merge the prototype into main**: its broad AgentSeam bypasses the product audit. A connector restart needs new scope; intended clients include Claude, ChatGPT and Codex, with empirical compatibility checks.

Read the current branch status, release records and roadmap before starting.
Follow Francesco's Track A prompt when it arrives.
