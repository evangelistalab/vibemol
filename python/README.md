# VibeMol notebook widget

`vibemol.Viewer` embeds VibeMol in a notebook, sends commands to the viewer, and mirrors Edit selection and Calculations state back to the Python kernel.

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

vibemol-widget 0.4.0 adds `vibemol.forte2` for visualizing results from Forte2
calculations. Install Forte2 in the same environment as the notebook kernel.

```bash
conda install -c conda-forge forte2
```

For orbital export, use a build from Forte2's `molden` branch until a release
ships the Molden writer from [Forte2 #227](https://github.com/evangelistalab/forte2/pull/227).

Given an executed two-state CASSCF calculation `mc` with
`do_transition_dipole=True`, display its second active orbital. Use a common
scale for both state dipoles. Clear the arrows between views if you want to
inspect each quantity separately.

```python
from vibemol import Viewer
from vibemol.forte2 import (
    show_dipole,
    show_forces,
    show_orbitals,
    show_transition_dipole,
)

viewer = Viewer()
display(viewer)
second_active = int(mc.mo_space.active_indices[1]) + 1
show_orbitals(viewer, mc, indices=[second_active], title="Cyclopropene")
show_forces(viewer, mc, root=1, max_length=1.0)  # longest arrow is 1 Å
s1 = show_dipole(viewer, mc, root=1, name="S1 dipole")
show_dipole(viewer, mc, root=0, scale=s1.scale, name="S0 dipole")
show_transition_dipole(viewer, mc, 0, 1)
```

Open [the cyclopropene tutorial](examples/forte2_cyclopropene.ipynb) in
JupyterLab and choose **Run → Run All Cells**. It includes the calculation,
four snapshots and the oscillator strength. The default notebook smoke tests
exclude this tutorial because it needs Forte2.
