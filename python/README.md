# VibeMol notebook widget

`vibemol.Viewer` embeds VibeMol in a notebook, sends commands to the viewer, and mirrors Edit selection and Calculations state back to the Python kernel.

To drive VibeMol from an AI client, see the [MCP server guide](../docs/api/mcp.md). The optional `vibemol-widget[mcp]` extra needs Python 3.11 or later. It runs a private browser for rendering and editing, or validates Results files offline.

Install from the repository root in the environment used by your notebook kernel.

```bash
pip install -e python
```

The [embed bridge](../docs/api/embed.md) requires VibeMol 0.10.14 or later. `Viewer()` defaults to `https://vibemol.org/`. An older deployment never sends `ready`, so the widget stays pending. To run this checkout locally, serve the repository root in a separate terminal.

```bash
python3 -m http.server 8000 --bind 127.0.0.1
```

Then create and display the widget.

```python
from vibemol import Viewer

viewer = Viewer(source="local")
display(viewer)
loading = viewer.load("assets/fragments/water.xyz")
```

The file path above is relative to a notebook opened at the repository root. You can pass paths, `{"name": ..., "text": ...}` or `{"name": ..., "base64": ...}` dictionaries, `(name, text)` pairs or lists of these forms. Use `local_port` for a different local port, or `url` for an explicit HTTP(S) VibeMol address.

### Commands run in order

Starting with vibemol-widget 0.2.0, each `Viewer` sends one command at a time in the order issued. Adapters can check `Viewer.sequential_commands is True` for this guarantee. These three commands can run in the same cell, including with Run All.

```python
viewer.load("python/tests/data/cyclopropene_sa2cas43.molden")
viewer.show_orbitals([10])
viewer.snapshot(width=640, height=480).display()
```

`future.display()` shows a placeholder and updates it with the result or command error when the reply arrives. There is no timeout. A command that never replies holds the queue.

### Read a result in a later cell

The kernel processes the browser's responses and selection updates asynchronously after the current cell finishes. A blocking wait in the cell would prevent its reply from arriving. Run the following in a later cell after the molecule appears.

```python
print(viewer.ready, viewer.app_info["appVersion"])
print(loading.result())
```

`viewer.run(command, **params)` and `viewer.load(...)` return a `CommandFuture`. Call `.done()` to check whether the reply arrived, or use `.add_done_callback(fn)` to react when it arrives. `.result()` raises `PendingResult` while the request is pending and `CommandError` for a command or transport error. See the [command reference](../docs/api/commands.md).

After making a selection in Edit mode, read `viewer.selection` from the next cell. `viewer.calculations` mirrors the Calculations state. Each widget instance displays one live viewer.

### Build a molecule

With vibemol-widget 0.10.0 and VibeMol 0.10.34, start a new molecule by
asking the viewer to check a carbon placement. Each method returns a
`CommandFuture`.

```python
viewer.run("edit.enter", tool="build")
request = dict(system={"new": True}, operation="placeAtom", element="C",
               position=[0, 0, 0], hydrogens="adjust", warnings="reject")
prediction = viewer.validate_build(**request)
```

Inspect `prediction.result()["value"]` in a later cell. When the prediction
looks right, run `applied = viewer.apply_build(**request)`. The carbon and
its hydrogens form one Undo step. In a subsequent cell, use the returned
context to inspect the carbon's attachment options.

```python
context = applied.result()["context"]
system = {key: context[key] for key in ("systemId", "fingerprint")}
carbon = {"kind": "labels", "labels": ["C1"]}
sites = viewer.build_sites(system=system, anchor=carbon, element="O", bondOrder=1)
catalog = viewer.build_catalog()
```

`viewer.copy_selection(carbon)` returns the selection envelope in its
receipt's `value`. `viewer.translate(carbon, [1, 0, 0])` moves the selected
atom by 1 Å along x and records an Undo step. See the
[Build command reference](../docs/api/commands.md#build) for the seven
operations, the catalog wait and how to handle refusals.

For unattended XYZ loads, pass `viewer.load("water.xyz", units="angstrom")`
or use `units="bohr"` to convert all frames. The default `"prompt"` can
open a confirmation. The receipt's `xyzUnits` records the choice per file.

### Scene, camera and Figure commands

With vibemol-widget 0.9.0 and VibeMol 0.10.32, queue a pose and export a
Figure directly in the notebook. Each method returns a `CommandFuture`.

```python
viewer.load_example("methane-valence-orbitals")
viewer.set_pose(reset=True, orbit={"azimuth": 30, "elevation": 15})
viewer.apply_look(style="opal", colors="basic")
viewer.export_figure(cols=4, width=1200, format="svg").display()
```

| Method | Behavior |
| --- | --- |
| `scenes()`, `activate_scene(key, solo=False)` | List scenes with their keys, then focus one. Use `solo=True` to hide the others. |
| `scene_look(key)` | Read the effective scheme, swatches, sources and atom counts. |
| `set_scene_look(key, *, colors=..., element_colors=...)` | Set a built-in scheme or a list of element swatches. Omit either option to leave it unchanged. Use `colors=None` or a swatch with `"color": None` to inherit. |
| `set_scene_visible(key, visible)` | Show or hide one scene outside Edit mode without changing focus. |
| `set_pose(position=None, target=None, up=None, zoom=None, orbit=None, reset=False)` | Set a pose or reset the fitted view, then optionally orbit in degrees. |
| `looks()`, `apply_look(style=None, colors=None)` | List built-in IDs and the active look, or change either component. |
| `figure_targets()`, `export_figure(targets=None, **options)` | List panels and limits, then export all panels or selected `{"id": ..., "label": ...}` entries. Options use the [Figure command names](../docs/api/commands.md#figure). The result displays as an IPython PNG image or SVG. |
| `load_example(id, clear_first=True)` | Choose `sample-cube`, `methane-valence-orbitals` or `two-component-cubes`. |
| `load_pubchem(query=None, cid=None, clear_first=False)` | Append a 3D compound by name or CID, for example `viewer.load_pubchem(cid=241)`. |
| `clear()` | Clear files and both history stacks without confirmation. |
| `configure_grid(spacing=None, padding=None)` | Set orbital grid spacing or padding in Å. |
| `reset_vibration()` | Stop playback and restore equilibrium geometry. |

With vibemol-widget and VibeMol 0.12.0, load two files as separate scenes.
Request the keys in the same cell.

```python
viewer.load("substrate.xyz", "catalyst.xyz", units="angstrom")
listing = viewer.scenes()
```

In a later cell, use the second key to give just that molecule green
carbons in the shared view.

```python
key = listing.result()["scenes"][1]["key"]
viewer.set_scene_visible(key, True)
viewer.set_scene_look(key, element_colors=[{"element": "C", "color": "#00ff00"}])
viewer.scene_look(key).display()
```

### Measure geometry and edit surfaces

With vibemol-widget 0.12.2 and VibeMol 0.14.0, start with water loaded,
oxygen first. Run each block in a separate notebook cell after the previous
one has returned its results.

```python
context = viewer.run("edit.context")
```

```python
atoms = context.result()["atoms"]
ids = [atoms[i]["id"] for i in (1, 0, 2)]
viewer.measure_value(ids).display()
saved = viewer.add_measurement(ids)
viewer.configure_measurements(units="bohr", decimals=4)
viewer.measurements().display()
```

```python
viewer.remove_measurement(saved.result()["id"])
```

`viewer.clear_measurements()` clears the entire list. Values are always in
ångströms or degrees. The display settings control label formatting.

For a cube file or an orbital surface, use the layer ID from the listing.

```python
listing = viewer.surfaces()
```

```python
surface = listing.result()["surfaces"][0]
viewer.configure_surface(surface["id"], iso=0.03, opacity=0.7, pos_color="#28a745")
```

To set the isovalue from the share of the electrons inside the surface, pass
a percentage. `None` restores the default: 85 for an orbital, 95 for a density.

```python
viewer.configure_surface(surface["id"], enclosed_percent=90)
```

The other optional fields are `visible`, `auto_iso`, `color_scheme` and
`neg_color`. See the [surface options](../docs/api/commands.md#surfaces).

### Notebook environments

Open the notebook with widget support enabled. anywidget supports JupyterLab, Jupyter Notebook 7, VS Code notebooks and Colab. In Colab, enable its custom widget manager before displaying the Viewer. An HTTPS notebook may block an HTTP VibeMol frame as mixed content. Use an HTTPS VibeMol URL from an HTTPS notebook, or run both the notebook and VibeMol locally in the same browser. [anywidget documentation](https://anywidget.dev/)

### Demo

Open [viewer_demo.ipynb](examples/viewer_demo.ipynb) with the local server running. The fixture is a cyclopropene CASSCF(4,3)/STO-3G calculation exported with `forte2.write_molden`, retaining the three active orbitals. The demo reads a two-carbon selection, then uses all three carbons and their whole 2p shells to prepare the forte2 π-plane AVAS arguments.


With vibemol-widget 0.3.0 and VibeMol 0.10.19 or later, use
`viewer.show_vectors(["forces"])` and `viewer.hide_vectors(["forces"])`
to change visibility. Omit the names to apply the command to all vector sets
and free arrows on the active structure. Both methods return a command future
with the same readback as `vectors.list`. Visibility is saved with the session.

## Forte2

vibemol-widget 0.8.0 exports [Results v2](../docs/formats/vibemol-results-v2.md)
by default from Forte2 2026.12.3 or later. Open these files in VibeMol
0.10.25 or later. Pass `version=1` to `vibemol.forte2.results()` for an
older viewer. Install Forte2 in the same environment as the notebook kernel.

```bash
conda install -c conda-forge forte2
```

Given an executed two-state CASSCF calculation `mc` with
`do_transition_dipole=True`, create a results document
and show its second active orbital. Reuse the document to visualize forces
and dipoles and to save a file you can drop onto VibeMol.

```python
from vibemol import Viewer
from vibemol import forte2 as vmf

document = vmf.results(mc, title="Cyclopropene")
vmf.save(document, "cyclopropene.vibemol.json")

viewer = Viewer()
display(viewer)
second_active = int(mc.mo_space.active_indices[1]) + 1
vmf.show_orbitals(viewer, document, indices=[second_active])
vmf.show_forces(viewer, document, root=1, max_length=1.0)
s1 = vmf.show_dipole(viewer, document, root=1, name="S1 dipole")
vmf.show_dipole(viewer, document, root=0, scale=s1.scale, name="S0 dipole")
vmf.show_transition_dipole(viewer, document, 0, 1)
```

Use `Viewer.load_results(document)` to load a document directly.
Pass the exported document to `vmf.show_orbitals` to use v2. Passing an
executed Forte2 method to that helper still loads a v1 document.
`viewer.show_result("forces", state=1)` and
`viewer.show_result("transitionDipole", transition=(0, 1))` use the same
scales and actions as the Results panel. Inspect the available quantities
with `viewer.describe_results()` and hide a set with `viewer.hide_result(...)`.
For v2 files, the description includes the calculation stages, energy
records, and validation report. These methods return command futures. Use `Viewer.list_vibrations()` or
`Viewer.set_vibration(mode=0, arrows=True)` to inspect normal modes. `vmf.show_vibration(viewer, mode=0)` selects
the mode and shows displacement arrows. `vmf.orbitals_molden` is an optional
export helper for builds with the [Molden writer](https://github.com/evangelistalab/forte2/pull/227).

Open [the cyclopropene tutorial](examples/forte2_cyclopropene.ipynb) in
JupyterLab and choose **Run → Run All Cells**. It shows the orbitals, forces,
state and transition dipoles, how the wavefunctions and charges of the two
states differ, and the ground-state C=C stretch. It saves a
complete Results file with orbitals, states, transitions, analysis, and vibrations. The default notebook smoke tests use the demo notebooks. The
tutorial runs a live Forte2 calculation.

## Psi4

vibemol-widget 0.7.0 exports RHF, UHF, ROHF, and their DFT equivalents
directly from Psi4 wavefunctions. `vibemol.psi4.results()` continues to
export v1. Install Psi4 in the notebook kernel.

```bash
conda install -c conda-forge psi4
```

Given a computed Psi4 SCF wavefunction `wfn`, use the viewer and save the
same [results document](../docs/formats/vibemol-results-v1.md) for drag and
drop into VibeMol.

```python
from vibemol import Viewer
from vibemol import psi4 as vmpsi

viewer = Viewer()
display(viewer)
loading = vmpsi.load(viewer, wfn)
document = vmpsi.results(wfn)
vmpsi.save(document, "calculation.vibemol.json")
```

Pass `gradient=` for a computed Cartesian gradient, `frequencies=` for a
frequency wavefunction at the same geometry, and `excitations=` for the
list returned by `tdscf_excitations`. The adapter reads stored gradients
and frequency data when available. TDSCF transition moments and oscillator
strengths use the length gauge. The adapter also reads globally numbered
stored TDSCF roots from the wavefunction. Pass the explicit list for triplets
because Psi4's stored TD variables omit spin labels. Excited-state gradients
and excited-state dipoles are unavailable from TDSCF. Use the reference
SCF wavefunction for a post-SCF calculation. Results v1 rejects ghost atoms.

Open the [formaldehyde tutorial](examples/psi4_formaldehyde.ipynb) in
JupyterLab and choose **Run → Run All Cells**. It optimizes the geometry,
computes six TDA singlets, and shows the oxygen lone pair and π* orbital, the
strongest transition dipole, and the C=O stretch with displacement arrows.
