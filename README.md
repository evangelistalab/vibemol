# VibeMol

Explore molecular structures, orbitals, and vibrations in your browser or from a Jupyter notebook. [Open VibeMol](https://vibemol.org/)

## Forte2 and Psi4 integrations

Turn a completed Forte2 or Psi4 calculation into a VibeMol results document. Load it into a notebook viewer or save it as a `.vibemol.json` file to open in the browser. The viewer can show orbital surfaces, forces, state and transition dipoles, and animated normal modes with displacement arrows when those data are available. Forte2 exports v2 by default. Psi4 exports v1. [Results v2 format](docs/formats/vibemol-results-v2.md) · [Results v1 format](docs/formats/vibemol-results-v1.md)

### Example notebooks

| Notebook | What it shows |
| --- | --- |
| [Forte2 cyclopropene](https://github.com/evangelistalab/vibemol/blob/main/python/examples/forte2_cyclopropene.ipynb) | A two-state CASSCF calculation with active orbitals, excited-state forces, state and transition dipoles, a comparison of the two wavefunctions, and a C=C stretch. |
| [Psi4 formaldehyde](https://github.com/evangelistalab/vibemol/blob/main/python/examples/psi4_formaldehyde.ipynb) | Geometry optimization and TDA excitations, with lone-pair and π* orbitals, a transition dipole, and a C=O stretch. |

### Install the Python package from GitHub

Run this in the Python environment used by your notebook kernel. Use Python 3.10 or later and install Forte2 or Psi4 separately in the same environment.

```bash
python -m pip install "git+https://github.com/evangelistalab/vibemol.git#subdirectory=python"
```

The distribution is called `vibemol-widget`. In Python, import your adapter with `from vibemol import forte2` or `from vibemol import psi4`. Use `forte2.results(mc)` for an executed Forte2 calculation or `psi4.results(wfn)` for a Psi4 wavefunction. Then display the returned `document` in your notebook.

```python
from vibemol import Viewer

viewer = Viewer()
display(viewer)
viewer.load_results(document)
```

`Viewer()` opens the hosted app by default. Use the adapter’s `save()` to write a file for sharing or opening in the browser. [Notebook widget guide](python/README.md)

### Compare the adapters

Both adapters export geometry, basis functions through g, and orbital energies, occupations, symmetries, and spin.

| Capability | Forte2 (`vibemol.forte2`) | Psi4 (`vibemol.psi4`) |
| --- | --- | --- |
| **Input** | Executed SCF, AVAS, and active-space calculations such as CASSCF. Supports real restricted and spin-separated orbitals and records active, core, virtual, and frozen spaces when available. | RHF, UHF, ROHF, and their DFT equivalents. Use the reference SCF wavefunction for post-SCF calculations. Results v1 excludes ghost atoms. |
| **States and forces** | State energies, multiplicities, and analytic gradients for supported methods, including individual CASSCF roots. | Ground-state energy and, when available, a dipole and gradient. Pass a computed gradient explicitly or read it from the wavefunction. |
| **Excitations** | Neutral-state dipoles, transition dipoles, and oscillator strengths from active-space calculations run with `do_transition_dipole=True`. | TD-SCF/TDA excitation energies, length-gauge transition dipoles, and oscillator strengths. Pass the explicit excitation list to retain triplet labels. Excited-state gradients and state dipoles are unavailable from TD-SCF. |
| **Vibrations** | Computes a finite-difference Hessian from analytic gradients and derives harmonic frequencies and normal modes. | Imports harmonic frequencies, displacements, reduced masses, and IR intensities when available. Use the same atoms and geometry in a separate frequency wavefunction. |
| **Python entry points** | `results()`, `save()`, and helpers for showing orbitals, forces, dipoles, and vibrations. `orbitals_molden()` requires a Forte2 build with the Molden writer. | `results()`, `load()`, and `save()`. Display data with the shared `Viewer` methods. |

## Web Quick Start

Open [vibemol.org](https://vibemol.org/) and drop a file into the viewer, choose **Choose files**, or select **Open sample file**. The interactive water tutorial covers loading, navigation, measurements, panels, and camera controls.

Run a local checkout by serving the repository root and opening [localhost:8000](http://localhost:8000/).

```bash
python3 -m http.server 8000 --bind 127.0.0.1
```

| What you want to open | Formats |
| --- | --- |
| Molecular structures and orbitals | XYZ, Molden, Cube (`.cube`, `.cub`), two-component Cube (`.2ccube`) |
| Calculation results | VibeMol results (`.vibemol.json`), including files from Forte2 and Psi4 |
| Vibrational modes | Sidecar JSON (`.vib.json`, `.vmodes.json`, `.modes.json`), ORCA Hessian (`.hess`), Psi4 output (`.dat`, `.out`, `.output`), CFOUR frequencies (`.freq`) |
| Saved workspaces | VibeMol session (`.vibemol-session`) |

<details>
<summary>XYZ and CFOUR import details</summary>

XYZ files and pasted coordinates share the same import checks. When a structure has two or more atoms and no plausible bonds at angstrom distances, VibeMol offers to convert from bohr. For a trajectory, it checks the first frame and applies the conversion to every frame. The element column accepts symbols, atomic numbers, and numbered labels such as `C1` or `Cl2`. `D` and `T` import as hydrogen with the standard hydrogen mass. `Bq` imports as a dummy atom (`X`, atomic number 0).

A CFOUR `.freq` file includes a title, a `Coordinates (in bohr)` section, and a `Normal Coordinates` section. Geometry rows contain the symbol, nuclear charge, and coordinates. Mode blocks have one to three columns with symmetry labels, frequencies in cm⁻¹, and a `VIBRATION` label per column. Each atom row contains an element symbol and a Cartesian displacement triplet in bohr for each mode, in geometry order. Adjacent signed values can touch in fixed-width output. Imaginary frequencies can use a trailing `i` or a negative value. Open **Frequencies** to animate the modes. [Sample CFOUR file](tests/fixtures/cfour.freq)

</details>

## Features

- **Inspect and edit molecules.** Use Basic, Toon (luminous), or Kit (collar joints). Measure distances and angles, edit structures, and inspect the molecular formula and electron count.
- **Work with orbital surfaces.** Switch between surface and cloud rendering. Select an **Orbitals** group in Scenes to change colors, iso value, Auto-iso, opacity, material, or rendering mode for the group. Individual rows support per-orbital adjustments. Hidden orbitals inherit group settings, and Molden grids are computed when needed. Auto-iso can [enclose a chosen percentage of the electrons](docs/automatic-isovalues.md). **(mixed)** marks differing settings. The two-component Cube display mode applies across loaded two-component files.
- **Keep or refit the camera.** Orbital visibility and ordinary mode switches preserve the view. Use **Reset view** to restore the default view for all visible scenes. Use `view.set({fit: true})` to fit them again. **Frame atoms** is also available in Measure mode. Edit can frame a hidden target when it reveals it.
- **Prepare Forte2 input in the browser.** In **Calculations → Subspace**, select atomic functions, preview MINAO subspaces and π planes, and generate AVAS/CAS input. [Calculations guide](docs/calculations.md) · [Forte2 interchange](docs/forte2-interchange.md)
- **Export figures and structures.** Save a PNG, batch-export views, export XYZ, or compose publication figure grids. [Headless figure runner](docs/figure-runner.md)

## Controls

| Action | Where to find it |
| --- | --- |
| Create a scene or load a structure | **Scenes → +** |
| Choose or customize a look | **Appearance → Preset** or **Style Studio** |
| Switch to View, Measure, or Edit | `V`, `M`, or `E` |
| Open Coordinates or Quick actions | `C` in View or Measure, or `Q` for Quick actions |
| Cycle orbital layers or step a trajectory | Up/Down to cycle orbitals, Left/Right in View to step the trajectory |
| Use the Edit tools | `/` opens Build search, Shift+R moves the center of mass to the origin, `P` aligns principal axes, `O` optimizes, `S` opens Symmetry, and Space previews or applies hydrogen adjustment |
| Copy or paste coordinates | Cmd/Ctrl+C copies XYZ coordinate rows in angstroms without the file header. It uses the selected atoms in Edit or the active structure otherwise. Cmd/Ctrl+V imports XYZ as a new structure or duplicates a selection copied in the same Edit window, including internal bonds. |
| Open Help | `?` for mode-specific shortcuts. Text fields retain their editing shortcuts. |

On desktop, panels open in the right dock by default and respect saved placements. Small screens use the bottom dock. **App settings → Reset all options** resets preferences while preserving loaded data and saved libraries and layouts.

## Sessions and recovery

Use **Save session** to download the entire workspace, including source data, edits, layers, arithmetic dependencies, appearance, and playback settings. **Open session** restores it with playback paused and includes the data needed to reopen the workspace without the original files. Browser autosave keeps two snapshots and offers **Recover session** when you reopen the app. [Session guide](docs/sessions.md)

## Presets

Use **Save Preset** and **Load Preset** to move settings between the web app and the Python client. The shared format uses `kind: "vibemol.preset"`, `presetVersion: 1`, and dot-key settings such as `surface.iso`, `molecule.style`, `render.mode`, and `view.camera.x`. Relaxed mode preserves unknown keys, and the deprecated `fancy` style alias maps to `toon`.

## Browser automation

Use `window.VibeMolCommands` to list commands, inspect parameter schemas, and call supported operations. [Command reference](docs/api/commands.md)

For headless rendering, the Playwright client supports style and iso overrides, preset import and export, and `.vibemolrc` discovery in the current directory and home directory. [Python CLI guide](api/README.md)

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r api/requirements.txt
python -m playwright install chromium
python api/vibemol_client.py assets/data/sample.cube out/sample_toon_cli.png --style toon
```

## Development checks

| Command | What it runs |
| --- | --- |
| `make check` | Static checks, including versioned asset URLs |
| `make test-unit` | Node and Python unit tests |
| `make test-e2e` | Characterization and the browser suites |
| `make test` | All of the above |

The browser suite uses temporary local servers. Full CI also verifies independent capture repetition, checkpoints and cache identity, WebKit, construction order, and the app-state ratchet. [CI guide](docs/ci.md)

| Path | What lives there |
| --- | --- |
| [index.html](index.html) and [assets/app/js](assets/app/js/) | Browser shell, classic-script load order, rendering, file import, sessions, and Edit tools |
| [python](python/) | The notebook widget, adapters, and examples |
| [api](api/) | The Python headless client |
| [tests/unit](tests/unit/) and [tests/e2e](tests/e2e/) | Unit and browser tests |

For development context, see the [roadmap](docs/roadmap.md), [scene architecture](docs/scene-architecture.md), and [agent handoff](NEXT_AGENT_INTRO.md).

## Deployment

GitHub Pages serves the repository root from `main` at [vibemol.org](https://vibemol.org/). Keep `CNAME` and `.nojekyll` in source. To set a release version, run `python3 tools/sync_asset_versions.py --version <release-version>` to update the version and asset URLs together. [Asset versioning](docs/asset-versioning.md) · [Release notes](docs/releases/)
