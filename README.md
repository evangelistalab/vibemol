# VibeMol

Static molecular visualization app for `.cube/.cub`, `.2ccube`, `.xyz`, and `.molden` files, with supported automation clients.
It also accepts vibrational data from sidecar JSON (`.vib.json`, `.vmodes.json`, `.modes.json`), ORCA `.hess`, Psi4 `.dat/.out`, and CFOUR `.freq` files.

## Features
- Surface rendering and cloud rendering modes
- 2-component CUBE support with global 2C mode selection across loaded 2C files
- Molecule styles:
  - `Basic`
  - `Toon (luminous)`
  - `Kit (collar joints)` (internal style id: `kit`)
- Edit mode and measurement mode
- [Calculations mode](docs/calculations.md): select atomic functions on the structure, preview MINAO subspaces and π planes, and generate forte2 AVAS input
- Save PNG, batch export, and XYZ export
- Portable preset save/load in the web UI
- Complete session save/open, with browser autosave and recovery
- Shared preset model with CLI (`window.VibeMolPreset` + Python client)
- Vibrational mode playback from sidecar JSON (`.vib.json`), ORCA Hessian files (`.hess`), Psi4 vibration outputs (`.dat`, `.out`), and CFOUR frequency files (`.freq`)
- Publication Figure grids and a [reproducible headless figure runner](docs/figure-runner.md)
- Interactive water tutorial, live molecular formula/electron count, and reset-to-defaults in App settings
- Click a scene's **Orbitals** header to edit all its surfaces together in Appearance: colors, iso value, Auto-iso, opacity, material, and surface/cloud mode. Hidden and uncomputed orbitals receive the settings too; Molden grids are still computed only when needed. Click an individual orbital to adjust it separately. Differing settings are marked **(mixed)**.
- Showing or hiding orbitals and switching interaction modes preserve the camera pose. Use **Reset view**, **Frame atoms**, or `view.set(fit=True)` to refit. Edit can still frame a hidden target when it reveals it.

## Web Quick Start
```bash
python3 -m http.server
```
Open `http://localhost:8000/`.

Startup now shows the empty onboarding card. Use `Choose files` or `Open sample file` to load content.

The water tutorial walks through loading, navigation, measurement, panels, XYZ copy/paste and camera/geometry actions. Panels open on the right on desktop unless a saved placement says otherwise; small screens use the bottom dock. **App settings → Reset all options** resets preferences while preserving loaded data and saved named libraries/layouts.

XYZ files and pasted coordinates share the same import checks. If a structure has at least two atoms but no plausible bonds at angstrom distances, a popup offers conversion from bohr to angstroms. Choose **OK** to convert or **Cancel** to keep the original coordinates as angstroms. For trajectories, the check uses the first frame and conversion applies to every frame.

The element column accepts symbols, atomic numbers, and numbered labels such as `C1` or `Cl2`. `D` and `T` import as hydrogen and use the standard hydrogen mass. `Bq` imports as a dummy atom (`X`, atomic number 0).

Open or drop `cfour.freq` to load the molecule and animate its modes in **Frequencies**. The file contains a title, a `Coordinates (in bohr)` section with one `symbol nuclear-charge x y z` row per atom, and a `Normal Coordinates` section. Each mode block has one to three columns, with rows for symmetry labels, frequencies in cm⁻¹, and a `VIBRATION` entry per column. The atom rows that follow use the same order as the geometry, with one element symbol and a Cartesian displacement triplet in bohr for each column. Adjacent signed displacement values can touch, as in fixed-width CFOUR output. Imaginary frequencies can use a trailing `i` or a negative value. See the [example file](tests/fixtures/cfour.freq).

## Controls
- **Scenes → +**: create an empty editable scene or create scenes from XYZ, Cube, or Molden files
- **Appearance → Preset**: choose a built-in preset or one of your saved looks
- **Appearance → Style Studio**: choose, customize, and save rendering presets
- **Save PNG / Batch export / Camera controls**: use the named controls; the former global bare S/B/I/A shortcuts are retired
- `V`: View mode
- `M`: measurement mode
- `E`: edit mode
- `C` in View/Measure: Coordinates; `Q`: Quick actions
- `Up/Down`: cycle orbital layers in the focused scene; `Left/Right` in View: step the active trajectory
- In Edit: `/` selects Build and focuses search; `Shift+R` moves COM to origin; `P` aligns principal axes; `O` optimizes; `S` opens Symmetry; Space previews/applies hydrogen adjustment
- `?`: detailed Help, including mode-specific keys; text fields keep their editing shortcuts
- `Cmd/Ctrl+C`: copy element and XYZ coordinate rows in angstroms, without the atom-count/comment header. Copies selected atoms in Edit mode, or the active structure otherwise. Text fields and selected page text keep normal copy behavior.
- `Cmd/Ctrl+V`: paste XYZ into a new structure, including in a fresh VibeMol window. Selected atoms copied in the same Edit window retain the existing duplicate-selection behavior, including internal bonds.

## Sessions and recovery

Use **Save session** to download the entire workspace, including source data, edited structures, layers, arithmetic dependencies, appearance, and playback settings. **Open session** restores it with playback paused; the original molecular files are not required.

Browser autosave retains two snapshots and offers **Recover session** after reopening the app. See [Sessions and recovery](docs/sessions.md) for format details, storage limits, and the automation API.

## Presets
Use `Save Preset` / `Load Preset` in the web toolbar.

Preset envelope:
- `kind: "vibemol.preset"`
- `presetVersion: 1`
- `settings` as dot-keys (for example `surface.iso`, `molecule.style`, `render.mode`, `view.camera.x`)

Compatibility notes:
- `fancy` is accepted as a deprecated alias and mapped to `toon`.
- Unknown preset keys are preserved in relaxed mode for round-trip safety.

## Browser automation

The [command registry](docs/api/commands.md) exposes `window.VibeMolCommands` for listing commands, inspecting parameter schemas and calling supported file, session, structure, preset, Edit, Calculations and forte2 operations.

## Forte2 and Psi4 integrations

With VibeMol 0.10.22 and vibemol-widget 0.7.0, both Python adapters turn completed calculations into [VibeMol results files](docs/formats/vibemol-results-v1.md). Load a `.vibemol.json` file in the notebook viewer or drop it into the browser. Both adapters export geometry, basis functions through g, and orbital energies, occupations, symmetries, and spin. The viewer displays orbital surfaces, forces, dipoles, and animated normal modes with displacement arrows when those data are available.

| Capability | Forte2 (`vibemol.forte2`) | Psi4 (`vibemol.psi4`) |
| --- | --- | --- |
| Calculation inputs | Executed SCF, AVAS, and active-space calculations such as CASSCF. Supports real restricted and spin-separated orbitals, with active, core, virtual, and frozen spaces when available. | RHF, UHF, ROHF, and their DFT equivalents. For post-SCF calculations, pass the reference SCF wavefunction. Results v1 excludes ghost atoms. |
| States and forces | State energies, multiplicities, and analytic gradients for supported methods, including individual CASSCF roots. | Ground-state energy and, when available, dipole and gradient. Pass a computed gradient explicitly or read it from the wavefunction. |
| Excitations and dipoles | Neutral-state dipoles, transition dipoles, and oscillator strengths from active-space calculations run with `do_transition_dipole=True`. | TD-SCF/TDA excitation energies and length-gauge transition dipoles and oscillator strengths. Pass the explicit excitation list for triplet labels. Excited-state gradients and state dipoles are unavailable from TD-SCF. |
| Vibrations | Builds a finite-difference Hessian from analytic gradients and derives harmonic frequencies and normal modes. | Imports harmonic frequencies, displacement modes, reduced masses, and IR intensities when available. A separate frequency wavefunction must use the same atoms and geometry. |
| Python entry points | `results()`, `save()`, and helpers for showing orbitals, forces, dipoles, and vibrations. `orbitals_molden()` requires a Forte2 build with the Molden writer. | `results()`, `load()`, and `save()`. Display uses the shared `Viewer` methods. |

The browser also prepares [Forte2 AVAS/CAS input](docs/forte2-interchange.md) in Calculations → Subspace. It opens Psi4-exported Molden orbitals and imports harmonic vibrations from Psi4 `.dat` and `.out` files.

[Forte2 cyclopropene notebook](https://github.com/evangelistalab/vibemol/blob/v0.10.22/python/examples/forte2_cyclopropene.ipynb) · [Psi4 formaldehyde notebook](https://github.com/evangelistalab/vibemol/blob/v0.10.22/python/examples/psi4_formaldehyde.ipynb) · [Notebook widget guide](python/README.md)

## Python API Prototype
See `api/README.md` for full usage.

Setup:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r api/requirements.txt
python -m playwright install chromium
```

Example:
```bash
python api/vibemol_client.py assets/data/sample.cube out/sample_toon_cli.png --style toon
```

The CLI supports:
- Style and iso overrides
- Preset import/export
- `.vibemolrc` auto-discovery (`./` then `$HOME`)

## Project Layout
- `Makefile`: local check/test entrypoints (`check`, `test-unit`, `test-e2e`, `test`)
- `index.html`: UI shell and script order
- `assets/app/js/app.js`: core app orchestration
- `assets/app/js/parsers.js`: file parsers
- `assets/app/js/rendering.js`: rendering/stat helpers
- `assets/app/js/interaction.js`: shortcut/input helpers
- `assets/app/js/ui.js`: coords/XYZ formatting helpers
- `assets/app/js/structure.js`: normalized structure schema helpers for atoms, bonds, and structure export/import
- `assets/app/js/volume-geometry.js`: pure atom/voxel/world coordinate conversion and marching-cubes isosurface helpers
- `assets/app/js/volume-2c.js`: 2C phase and total/Bloch-colored isosurface builders
- `assets/app/js/bond-inference.js`: covalent bond candidate generation, bond-order inference, and aromatic six-ring detection
- `assets/app/js/auto-hydrogen.js`: auto-hydrogen planning heuristics and edit-mode hydrogenation controller
- `assets/app/js/autoiso.js`: auto-iso estimation, cache, and worker orchestration controller
- `assets/app/js/cloud-rendering.js`: standard and two-component cloud geometry builders
- `assets/app/js/preset.js`: preset registry, import/export controller, and builder-extension preset state helpers
- `assets/app/js/structure-transport.js`: reproducible structure envelope export/import controller and `window.VibeMolStructure` public API
- `assets/app/js/session-format.js`, `session.js`, and `session-recovery.js`: portable workspace format, save/open, and browser autosave/recovery
- `assets/app/js/file-loader.js`: file ingestion, onboarding sample loads, drag/drop, and embed file-loading controller
- `assets/app/js/edit-state.js`: edit-history and editable-record controller
- `assets/app/js/edit-placement.js`: add/placement workflows for atoms, fragments, and molecules
- `assets/app/js/edit-tools.js`: edit tool and selection coordination
- `assets/app/js/edit-gizmos.js`: move/rotate gizmo creation, hover, and picking helpers
- `assets/app/js/edit-transform.js`: shared move/rotate transform-session and pointer-routing controller
- `assets/app/js/edit-gestures.js`: gesture-first edit interaction controller and gesture HUD coordinator
- `assets/app/js/edit-ui.js`: adaptive edit UI and operator-panel helpers
- `api/vibemol_client.py`: Playwright automation client
- `tests/unit/`: Node built-in unit tests for browserless logic modules
- `tests/e2e/`: Playwright smoke/E2E tests for the web app
- `.github/workflows/ci.yml`: CI workflow for checks, unit tests, and browser smoke tests

## Development Checks
```bash
make check
make test-unit
make test-e2e
make test
```

`make test-e2e` runs characterization and the 37-suite browser inventory with temporary local servers. Set `VIBEMOL_TEST_ARTIFACT_DIR` to choose an artifact directory. Full CI also requires independent capture repetition, checkpoint/cache checks, units, WebKit, construction and the app-state ratchet; one smoke run is not the complete gate.

For an agent handoff, start with [NEXT_AGENT_INTRO.md](NEXT_AGENT_INTRO.md) and [current context](VIBEMOL_CONTEXT.md). The connector is paused and absent from production; no next product increment is selected.

See the [Product roadmap](docs/roadmap.md) for implemented features, remaining work, and priorities. See [Scene architecture](docs/scene-architecture.md) for data ownership, the shared import pipeline, and arithmetic execution limits.

Relevant browserless syntax checks include:

```bash
node --check assets/app/js/volume-geometry.js
node --check assets/app/js/volume-2c.js
node --check assets/app/js/bond-inference.js
node --check assets/app/js/auto-hydrogen.js
node --check assets/app/js/autoiso.js
node --check assets/app/js/cloud-rendering.js
node --check assets/app/js/edit-gizmos.js
node --check assets/app/js/edit-transform.js
node --check assets/app/js/preset.js
node --check assets/app/js/structure-transport.js
node --check assets/app/js/file-loader.js
node --check assets/app/js/app.js
```

If Playwright is not installed yet in your current Python environment:

```bash
pip install -r api/requirements.txt
python -m playwright install chromium
```

## Deployment
- Current release **v0.10.15** keeps your view orientation when you show the first Molden orbital. [Release notes](docs/releases/v0.10.15.md)
- Control the viewer from a notebook through the opt-in embed bridge. [Notebook guide](python/README.md)
- Static deployment from repository root (`index.html`)
- Release versions live in `assets/app/js/asset-urls.js`. Run `python3 tools/sync_asset_versions.py --version <release-version>` (replace the placeholder with the intended version) to update the version and committed asset URLs together. `make check` rejects stale URLs. See [asset versioning](docs/asset-versioning.md).
- `.nojekyll` is required for GitHub Pages compatibility
- GitHub Pages publishes the repository root from `main` at `vibemol.org`. Pushing main publishes production independently of ordinary CI; keep `CNAME` in source. Beta deployment and its channel plumbing are retired.
