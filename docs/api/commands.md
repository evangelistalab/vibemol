# VibeMol command registry v0

## Authorization and scope

AGENTS.md, NEXT_AGENT_INTRO.md and docs/roadmap.md record that the 0.11 controls program stopped at its gate: **no Phase 0 and no command bus**. Francesco directly authorizes **one bounded exception: an additive command registry v0**, defined below. It is **not** the 0.11 command bus or declarative controls:

- Do **not** route any existing UI handler, control, menu or shortcut through the registry.
- Do **not** add undo, transactions or history.
- Do **not** modify `assets/app/js/app.js` (the 260/260 let-binding ratchet and the construction audit must stay unchanged).
- Do **not** merge, adapt or reference the paused AI-connector prototype. Do **not** widen the Edit API audit allowance.
- Do **not** add product capabilities. Every v0 command forwards to a public API member that exists today.

Francesco subsequently authorized explicit Edit entry, in-app selection resolution, AVAS readiness and shell assignment, and an empty Edit selection expectation after session import.

On 2026-12-17 Francesco authorized twelve Track A commands, their public members,
and shared UI operations for VibeMol 0.10.32. The 0.10.24 shared history
supersedes “Do not add undo”. Step 3b and Track A supersede “Do not modify
`app.js`” for the approved product changes. UI handlers continue to call
product operations directly. The Edit API, command protocol and history kinds
are unchanged.

On 2026-12-19 Francesco authorized six Track A2 commands for VibeMol 0.10.34
(`build.catalog`, `build.sites`, `build.validate`, `build.apply`, `edit.translate`
and `edit.copySelection`), the `files.load` option `options.units` and the
`xyzUnits` receipt field. He also authorized `VibeMolFragments.ready()`
to let the four Build commands wait for the catalog. The Edit API and
the embed bridge's startup signal stay unchanged.

On 2026-12-20 Francesco authorized scene colours for VibeMol 0.12.0,
including `VibeMolScenes.look`, `setLook` and `setVisible`, their registry
commands and the shared inspector and rendering operations. These changes
use the existing Appearance history and keep the Edit API unchanged.

On 2026-12-20 Francesco authorized two public namespaces for VibeMol 0.13.1,
`VibeMolMeasure` and `VibeMolSurfaces`, their eight commands and the matching
widget helpers. They use the measurement model, surface controls and existing
history. No interface action goes through the command registry.

## Discovery and execution

`window.VibeMolCommands` has `kind: 'vibemol.commands'`, `version: 1`, `list()`, `describe(id)` and `run(id, params = {})`. `list()` returns descriptors sorted by ID. `describe(id)` returns a descriptor or `null`. Both return data you can serialize as JSON.

`window.VibeMolCommandRegistry` provides the browserless factory `createCommandRegistry(definitions)` and `validateParams(schema, params)`. A definition has this shape.

```js
{
  id: 'edit.getSelection',
  title: 'Get the current atom selection',
  params: { type: 'object', properties: {}, required: [], additionalProperties: false },
  mutates: false,
  undo: 'none',
  target: 'VibeMolEdit.getSelection',
  outcome: 'envelope',
  run: (params, api) => api.call('VibeMolEdit.getSelection'),
}
```

Descriptors contain `id`, `title`, `params`, `mutates`, `target` and the Undo class `undo`. The factory rejects invalid definitions, duplicate IDs and unsupported schema keywords. Target reads through `api.read(path)` and calls through `api.call(path, ...args)` resolve at execution time.

### Parameter schemas

Every schema specifies a supported `type`. Object and array schemas use `object` and `array`, respectively. Scalar types are `string`, `number`, `integer`, `boolean` and `null`. An array of two or more distinct scalar types forms a union.

- `properties`, `required` and `additionalProperties: false` for objects.
- `items`, `minItems` and `maxItems` for arrays.
- Inclusive `minimum` and `maximum` for numeric values, including numeric members of scalar unions.
- `enum` for exact JSON values.

`validateParams` returns `{ ok: true }` or `{ ok: false, errors: [{ path, message }] }`. Paths start at `$`. The command wrapper takes plain JSON data and clones it before forwarding. The product API still validates domain-specific rules such as file payload alternatives, recursive Edit predicate shapes, preset envelopes and AVAS selections.

### Results

`run` always returns a Promise that resolves to `{ ok: true, value }` or `{ ok: false, error: { code, message, details? } }`. The definition's optional `outcome` selects how its adapter result is interpreted. `value` is the default and returns a structured clone of the result as data, including any `ok` field. `envelope` requires a boolean `ok` with exactly one matching payload field, `value` for success or `error` for refusal. The registry unwraps success once and reports a refusal as `rejected`. Outcome declarations belong to definitions. Discovery descriptors retain the fields described above.

A command’s reply never waits for the page to draw. By the time a command succeeds, its state is applied, and `view.snapshot` renders that state directly. Commands can therefore complete while the viewer is scrolled out of view, in a background tab, or in a hidden panel.

| Code | Meaning |
| --- | --- |
| `unknown-command` | The ID is absent from the registry. |
| `invalid-params` | The request failed validation. `details` contains the paths and messages. |
| `not-available` | A required public namespace or member is missing. |
| `rejected` | The product declined the operation or the requested change could not be confirmed. `details` holds the product error or the applied-state readback. A file batch may have loaded some files before reporting a refusal. |
| `failed` | The target threw or its Promise rejected. `details.name` contains the original error name when available. Malformed envelopes and results that cannot be cloned set `details.code` to `malformed-envelope` and `non-serializable-result`, respectively. |

### Commands

| ID | Public target | Changes workspace |
| --- | --- | --- |
| `app.info` | `VibeMolAssets.version` and `VibeMolCommands.version` | No |
| `scene.list` | `VibeMolScenes.list` | No |
| `looks.list` | `VibeMolAppearanceLooks.describe` | No |
| `figure.targets` | `VibeMolFigure.targets` | No |
| `view.pose` | `VibeMolOrbitals.setPose` | Yes |
| `scene.activate` | `VibeMolScenes.activate` | Yes |
| `measure.list` | `VibeMolMeasure.list` | No |
| `measure.value` | `VibeMolMeasure.value` | No |
| `measure.add` | `VibeMolMeasure.add` | Yes |
| `measure.remove` | `VibeMolMeasure.remove` | Yes |
| `measure.clear` | `VibeMolMeasure.clear` | Yes |
| `measure.configure` | `VibeMolMeasure.configure` | Yes |
| `surfaces.list` | `VibeMolSurfaces.list` | No |
| `surfaces.configure` | `VibeMolSurfaces.configure` | Yes |
| `scene.look` | `VibeMolScenes.look` | No |
| `scene.setLook` | `VibeMolScenes.setLook` | Yes |
| `scene.setVisible` | `VibeMolScenes.setVisible` | Yes |
| `looks.apply` | `VibeMolAppearanceLooks.applyLook` | Yes |
| `figure.export` | `VibeMolFigure.export` | No |
| `files.importExample` | `VibeMolEmbed.importExample` | Yes |
| `files.importPubChem` | `VibeMolEmbed.importPubChem` | Yes |
| `session.clear` | `VibeMolSession.clear` | Yes |
| `orbitals.configureGrid` | `VibeMolOrbitals.configureGrid` | Yes |
| `vibrations.reset` | `VibeMolResults.resetVibration` | Yes |
| `files.load` | `VibeMolEmbed.loadFiles` | Yes |
| `session.export` | `VibeMolSession.exportText` | No |
| `session.import` | `VibeMolSession.importText` | Yes |
| `structure.export` | `VibeMolStructure.exportActiveText` | No |
| `preset.export` | `VibeMolPreset.export` | No |
| `preset.import` | `VibeMolPreset.import` | Yes |
| `history.state` | `VibeMolHistory.state` | No |
| `history.undo` | `VibeMolHistory.undo` | Yes |
| `history.redo` | `VibeMolHistory.redo` | Yes |
| `edit.enter` | `VibeMolEdit.enter` | Yes |
| `edit.context` | `VibeMolEdit.context` | No |
| `edit.getSelection` | `VibeMolEdit.getSelection` | No |
| `edit.setSelection` | `VibeMolEdit.resolveSelection`, then `VibeMolEdit.setSelection` | Yes |
| `edit.clearSelection` | `VibeMolEdit.clearSelection` | Yes |
| `build.catalog` | `VibeMolEdit.listBuildCatalog` | No |
| `build.sites` | `VibeMolEdit.listBuildSites` | No |
| `build.validate` | `VibeMolEdit.validateBuild` | No |
| `build.apply` | `VibeMolEdit.applyBuild` | Yes |
| `edit.translate` | `VibeMolEdit.resolveSelection`, then `VibeMolEdit.translate` | Yes |
| `edit.copySelection` | `VibeMolEdit.resolveSelection`, then `VibeMolEdit.copySelection` | No |
| `calculations.ready` | `VibeMolCalculations.ready` | No |
| `calculations.selectShell` | `VibeMolCalculations.selectShell` | Yes |
| `calculations.state` | `VibeMolCalculations.state` | No |
| `calculations.configure` | `VibeMolCalculations.configure` | Yes |
| `forte2.export` | `VibeMolForte2.export` | No |
| `view.setMode` | `VibeMolOrbitals.setMode` | Yes |
| `vibrations.list` | `VibeMolResults.listVibrations` | No |
| `vibrations.set` | `VibeMolResults.setVibration` | Yes |
| `results.describe` | `VibeMolResults.describe` | No |
| `results.show` | `VibeMolResults.show` | Yes |
| `results.hide` | `VibeMolResults.hide` | Yes |

Enter Edit explicitly before changing atom selection. `edit.setSelection` accepts a documented selection predicate and gives the original resolver result to Edit inside the same call. See [Edit selection](edit-build-api.md) and [forte2 export](../forte2-interchange.md).

`calculations.selectShell` uses a zero-based atom index and toggles whole-shell assignment. Its receipt contains `requested`, `applied` and `assigned`. Calling it twice on the same available shell assigns and then removes it. `calculations.configure` returns the requested patch and applied options. When automatic selection counting is enabled, `total` comes from the Calculations state readback.

`preset.import` preserves the product receipt, including applied keys and warnings from relaxed imports.

For unattended XYZ loads, set [`options.units`](#xyz-units) to `angstrom` or `bohr`.

`view.set({fit: true})` frames every visible scene, whichever scene has focus.
It centres the view on the visible atoms, or on the visible content if there are no atoms.

`view.set` uses the native axis gizmo's snap. On the +z and −z axes, OrbitControls applies a pole guard of at most 1 × 10⁻⁶ radians. The lateral camera offset is at most the distance to the target multiplied by 1 × 10⁻⁶.

`view.setMode` accepts `view`, `measure`, `edit` or `calculations`. It returns `{mode, surfacesSuppressed}` once the native mode switch is applied. Switching modes preserves the camera pose unless Edit reveals a hidden target. Calculations requires the Workbench interface.

While the current mode suppresses surfaces, `orbitals.show` and `orbitals.configure` return `not-available` with `{mode, surfacesSuppressed: true}` and leave the scene unchanged. Call `view.setMode` with `mode: 'view'` before showing or configuring orbitals. Listing and hiding orbitals work in every mode.

`orbitals.list` reports the active Molden or VibeMol results source and its orbitals, including one-based
indices and occupations. `orbitals.show` accepts one to eight distinct indices and
defaults to exclusive visibility. `orbitals.hide` hides all when indices are
omitted. `orbitals.configure` applies iso and opacity and returns the applied values.
Its `enclosedPercent` works as in [`surfaces.configure`](#surfaces). Each returned
orbital includes `enclosedPercent` and `enclosedMeasured`.

`view.snapshot` returns an image/png payload with `width`, `height` and `dataBase64`.
Optional dimensions range from 1 to 4096 pixels per side. Use `transparent: true`
for an alpha background. Encoded responses over 40 MB return `failed`.

A change from `vectors.setAtoms`, `vectors.setArrow`, `vectors.remove` or
`vectors.clear` adds one **Vectors** entry for the affected structure. Undo and Redo restore
the complete vector state. Unchanged commands preserve history, including Redo.
The [vector guide](../xyz-vectors.md) covers
atom order, shared scales and free-arrow anchors.

`vectors.list` reports `visible` for each set or free arrow. Use
`vectors.show({ names })` and `vectors.hide({ names })` with a nonempty list of
names. Omit `names` to show or hide all sets on the active structure. Both
return the same readback as `vectors.list`. An unknown name rejects the whole
request with `invalid-params`. Visibility is saved with the session and does
not create an Undo step. Setting a vector set or arrow makes it visible.

The 0.10.16 release records 19 named members across `VibeMolOrbitals`,
`VibeMolVectors` and `VibeMolVectorsModel`. History uses the model's
`restore` method.

`files.load` recognizes [VibeMol results](../formats/vibemol-results-v1.md) by
content. The load receipt includes `warnings` for unrecognized fields and
ignored self-transitions from older widget exports.

`results.describe` returns `{source, units, structure: {atomicNumbers},
orbitalCount, modeCount, states, transitions, scales}` for the active results
file. States retain their file labels, energies and any stored dipoles.
Their `vectors` object lists available `forces` and `dipole` sets as
`{name, exists, visible}`. Each transition includes
`vectors.transitionDipole`, `excitationEnergyEv` and `wavelengthNm`. A
zero-energy transition has a null wavelength. Energies and wavelengths use
CODATA 2018 constants. State gradients remain in the document and session.
Counts are totals across spin sets and all vibrational modes.

For [v2 Results](../formats/vibemol-results-v2.md), `files.load` includes
interactive diagnostics in `warnings`, with `severity`, `code`, `path`,
`message` and `filename`. A fatal result returns its diagnostic code and
message and preserves the workspace, including on a replacement load.

`results.describe` also returns `version: 2`, `stages`, the full interactive
`report`, and each state's surviving `energies`, `displayEnergy` and
`sector`. States and transitions include `marks` by field, with a
`status` of `unverified`, `inconsistent` or `rejected` and an optional
`reason` or `code`. Rejected values are omitted. A v2 transition's
`excitationEnergyEv` and `wavelengthNm` use the same non-negative gap
that verifies its strength. A missing or broken required gap yields null
for those two fields. The v1 excitation retains its sign.

For v2 documents, `results.describe` includes `spectra` in document order.
Each spectrum has `{id, density, space, stage?, label?, occupations, marks}`.
The occupations are full-precision eigenvalues of the active density block.
They do not identify rows in `orbitals.list`. A rejected spectrum is omitted,
and its diagnostic is in `report`.

Each v2 state with usable leading configurations includes
`configurations: {set, rows, orbitalIndices, basis, entries, representedWeight,
truncation, totalCount?, marks}`. `orbitalIndices` gives the corresponding
one-based `orbitals.list` indices in the stored row order. The Results panel
uses those indices to open the surfaces through `orbitals.show`. When a
configuration block is rejected, its state remains in the description.

For v2 documents, `results.describe` includes `properties` in document order.
Each entry has `{property, owner, shape, unit, convention, custom, values,
state?, ensemble?, stage?, set?, rows?, orbitalIndices?, space?, origin?,
pictureChange?, measure?, label?, marks}`. The registry or custom definition
supplies `owner`, `shape`, `unit` and `convention`. The full-precision
`values` preserve their stored order and shape. An origin-dependent entry
gives its resolved `origin` in bohr. `orbitalIndices` are the one-based
`orbitals.list` indices of `rows` in the same order. The Results panel uses
them to show one orbital or both orbitals of a pair exclusively.

Unknown properties, skipped blocks and rejected entries are omitted from
`properties`. Their diagnostics remain in `report`. A retained value that
fails a check stays visible with its mark under `marks`. Version 1
descriptions keep their existing fields.

The browser's JavaScript validation interface is
`VibeMolResultsFormat.check(doc, {mode, capabilities})`. The mode defaults to
`"strict"`. With no capability list, version 2 uses `BROWSER_CAPABILITIES`.
Version 1, a missing version, and unsupported versions use
`BROWSER_CORE_CAPABILITIES`. An explicit subset of `BROWSER_CAPABILITIES`
overrides the default for any version. An unsupported capability throws
`RangeError`. `VibeMolResultsCore.read` uses the same version-based profile in
interactive mode.

`orbitals.list` adds `set`, `row` (zero-based within the set), and
`surface: {available, code?}` to v2 orbital rows. Unavailable surface
rows keep their valid energies and occupations. `orbitals.show` returns
`not-available` with the underlying diagnostic code when a selected
surface is unavailable. `results.show` returns the same fault type for a
rejected value. Complex transition dipoles have a magnitude and no arrow.

`results.show({quantity, state})` and `results.hide({quantity, state})` accept
`forces` or `dipole`. For `transitionDipole`, supply `from` and `to` in
place of `state`. All three commands return the same description.
They report `not-available` without an active Results file. State dipoles
also return `not-available` for charged structures because they depend on the
origin. Invalid quantities, state indices, unavailable data and conflicting
vector names return `invalid-params` without changes.

Forces use the negative gradient. State and transition dipole arrows are
anchored at the center of mass. Transition arrows have two heads. Named sets
use the state label, with default labels such as `Root 1` displayed as `S1`.
The `scales` values are Å per source unit and use the entire file. The longest
force, dipole and transition dipole in the file draw at 1, 1.5 and 2.4 Å,
respectively. A quantity with only zero vectors uses a scale of 1.

Showing and hiding Results sets leave history unchanged. Hiding preserves the
set. Loading a Results file leaves its vectors off until requested.

`vibrations.list` returns `{modes, modeIndex, amplitude, speed, playing,
showArrows, enabled}`. Each mode has `{index, label, frequencyCm1}`.
`vibrations.set({mode, amplitude, speed, playing, arrows})` applies the supplied
fields through the Vibrations panel's actions and returns the same readback.
`mode` is a zero-based index. Selecting a mode hidden by the low-frequency
filter reveals it in the table. Amplitude ranges from 0 to 8 and speed from
0.1 to 30 cycles per second. An invalid field rejects the entire request with
`invalid-params`. Both commands return `not-available` if the active file has
no modes. Vibration changes add no Edit history step and resolve as soon as the
settings are applied.

### Build

Use `edit.enter({tool: 'build'})` before writing. For an existing molecule,
call `edit.context` and copy its `systemId` and `fingerprint` into `system`.
For a new molecule, use `system: {new: true}` even in an empty workspace.
Only this exact object requests a new system. Structural writes require a
static molecule. A trajectory, vibration, cube or Molden source gives
`SOURCE_NOT_EDITABLE`.

1. Send the request to `build.validate`. It predicts the result without
   allocating permanent IDs or adding an Undo step.
2. Inspect the prediction, then send the same request to `build.apply`.
   The Edit API checks it again and reads back the applied structure.
3. Use the successful receipt's `context` for the next request. A write
   can invalidate the old fingerprint. After Undo or Redo, read
   `edit.context` again.

| Command | Parameters and receipt | Undo |
| --- | --- | --- |
| `build.catalog` | No parameters. `receipt.value` lists `entryId`, `entryKind`, `name`, `attachModes` and `fusion` for each entry. | `none` |
| `build.sites` | Supply an existing `system`, an `anchor` predicate for one atom, `bondOrder` (1–4) and either `element` or `entryId`. Optional fields are `entryKind`, `geometryId` and `frameQuaternion`. `receipt.value` includes open sites with directions, replacement hydrogens and geometry choices. | `none` |
| `build.validate` | Supply the Build request below. `receipt.value.predicted` contains the candidate structure. | `none` |
| `build.apply` | Supply the same request. The receipt includes created and removed IDs in `value`, the applied structure and the new context. | `step` |
| `edit.translate` | Supply `selector` and `delta: [x, y, z]` in Å. The receipt includes the applied coordinates and the new context. | `step` |
| `edit.copySelection` | Supply `selector`. Pass `receipt.value`, a version 1 selection envelope, to `insertSelection`. This leaves the OS clipboard alone. | `none` |

The four `build.*` commands wait up to 10 seconds for
`VibeMolFragments.ready()` before calling the Edit API. If the manifest
fails or the wait expires, they use the catalog currently available.
`ready()` itself resolves to `{loaded, count}` when the latest attempt
settles. A skipped external load in a local file uses the built-ins and
counts as loaded. Translation and copying proceed immediately.

Pass Build fields directly as command parameters. Every request supplies
`system`, `operation`, `hydrogens` (`preserve` or `adjust`) and `warnings`
(`reject` or `allow`). See [Build transactions](edit-build-api.md#build-transactions)
for placement and attachment rules.

| Operation | Required in addition to the four common fields | Optional |
| --- | --- | --- |
| `placeAtom` | `element`, `position` | `coordination` |
| `placeCatalog` | `entryId`, `entryKind`, `position`, `quaternion` | — |
| `growAtom` | `element`, `anchor`, `direction` or `position`, `bondOrder`, `attachPolicy` | `coordination`, `ligandType` |
| `attachFragment` | `entryId`, `anchor`, `direction`, `bondOrder`, `attachPolicy` | `entryKind`, `spinAngle`, `ligandType` |
| `replaceHydrogen` | `anchor`, `hydrogen`, `bondOrder`, `element` or `entryId` | `spinAngle`, `coordination` |
| `fuseFragment` | `entryId`, `host`, `bondOrder` | `spinAngle` |
| `insertSelection` | `envelope`, `position`, `quaternion` | — |

For `growAtom` on a nonmetal, an exact `position` can supply the direction
from the anchor. If you supply both, `direction` selects the site and
`position` sets the coordinates. A metal needs `direction`. For
`replaceHydrogen`, choose exactly one of `element` and a fragment `entryId`.
Omit `entryKind`. Use `spinAngle` for a fragment and `coordination` for an atom.

`validateBuild` and `applyBuild` return `value.summary` with `atoms` (the
atom count), `formula` (Hill order) and `charge` (the sum of formal charges)
for the entire predicted or applied system. For example, ethanol gives
`{"atoms":9,"formula":"C2H6O","charge":0}`.

The product names missing or unexpected fields in the error message and in
`details.actual.missing` or `details.actual.unexpected` on the Edit error.
Use selection [predicates](edit-build-api.md#calls-and-authority) for `anchor`, `hydrogen`,
`host` and `selector`. The viewer resolves selections in the same call.

On success, read `reply.value` to get the Edit receipt. It retains every
field except `ok`, including `value`, `context`, `requested`, `applied`,
`changed` and `mutation` when present. The older Edit commands return only
the product's `value`. Build clients need the fingerprint and mutation
status to decide what to do next.

A product refusal has `error.code` equal to `rejected`. Its `error.details`
contains the product's `code`, `path`, `message`, `details` and `mutation`.
For example, `MODE_REQUIRED` means enter Edit first. If the code is
`STALE_CONTEXT`, inspect the current molecule before preparing a new
request. Never automatically retry `APPLY_FAILED` or `APPLIED_MISMATCH`.
A schema error such as `bondOrder: 5` gives `invalid-params` before the
Edit API runs.

### Measurements

Use the focused structure's atom IDs from `edit.context`. Pass two for a
distance, three for an angle at the middle atom or four for a signed dihedral
about the middle bond. The commands work in every mode. The viewer draws
measurement labels only in Measure mode and never switches mode on your behalf.

```js
const { value: { atoms } } = await commands.run('edit.context', {});
const atomIds = [atoms[1].id, atoms[0].id, atoms[2].id];
const result = await commands.run('measure.value', { atomIds });
if (result.ok) console.log(result.value.value, result.value.label);
```

- `measure.value({atomIds})` computes an entry without storing it.
  Each entry has `id`, `type`, `atomIds`, `value` and `label`. The unrounded
  value is in ångströms or degrees. Undefined geometry gives `null`.
- `measure.add({atomIds})` stores exactly one entry and returns it with
  `added: true`. Repeating the measurement, including in reverse order,
  returns the stored entry with `added: false`. Unknown or repeated IDs and
  additions beyond 200 entries return `rejected`.
- `measure.list({})` returns `{entries, units, decimals}`.
  `measure.remove({id})`, `measure.clear({})` and
  `measure.configure({units?, decimals?})` return the updated list.
  Choose `angstrom` or `bohr` and 0–6 decimal places. Formatting changes
  the label and leaves the numeric value unchanged.

### Surfaces

`surfaces.list({})` returns `{surfaces}` across all scenes. Each surface
has its `figure.targets` ID, `name`, `sceneKey`, `kind` (`cube`, `molden`,
`results` or `arithmetic`), `visible`, `iso`, `autoIso`, `quantity`, `enclosedPercent`,
`enclosedMeasured`, `opacity`, `colorScheme`,
`posColor`, `negColor` and `grid` dimensions `[nx, ny, nz]`. Visibility is
the layer switch. A hidden parent or a mode that suppresses surfaces can
still hide the layer. Listing hidden orbitals does not evaluate their grids.

```js
const { value: { surfaces } } = await commands.run('surfaces.list', {});
await commands.run('surfaces.configure', {
  id: surfaces[0].id, iso: 0.03, opacity: 0.7, posColor: '#28a745'
});
```

- `quantity` says what the grid holds: `orbital`, `density` or `signed` (spin and
  difference densities). VibeMol reads it from the values. It is `null` when an
  arithmetic surface has no valid grid.
- `enclosedPercent` is the percentage that Autoiso encloses, or would enclose when
  switched on: 85 by default for orbitals and signed grids, 95 for densities.
- `enclosedMeasured` is the percentage that the current isovalue encloses, whether
  Autoiso is on or off. It is `null` when the grid is not in memory, as for an
  orbital that has not been shown, and while an isovalue is pending.

[Automatic isovalues](../automatic-isovalues.md) explains what is counted.

`surfaces.configure` requires an `id` and returns the updated surface.
An unknown ID gives `invalid-params` with valid IDs in `details.expected`.
Supply just the fields you want to change.

- `visible` and `autoIso` are booleans. A positive `iso` selects a manual
  threshold and turns Autoiso off. Combining it with `autoIso: true` is invalid.
- `enclosedPercent`, a number from 1 to 99, sets the isovalue through Autoiso and
  turns it on. `null` restores the default. Combining it with `iso` or with
  `autoIso: false` is invalid.
- Opacity ranges from 0.05 to 1. Choose `emory`, `national`, `bright`,
  `electron`, `tableau`, `orbital`, `orbital-bright` or `custom` for `colorScheme`.
  The two `orbital` palettes give each surface a pair of colours that few others use. Setting either
  `posColor` or `negColor` to a `#rrggbb` colour selects `custom`. Do not
  combine an explicit colour with a named palette. Changed colours and
  opacity override later Look defaults, just as in the inspector.
- An effective manual threshold or percentage change records one **Isovalue**
  step. A colour or opacity edit records one **Appearance** step, including
  any simultaneous threshold or percentage change. Visibility and Autoiso
  switches happen before that step. Undo leaves both switches as set, even if
  enabling Autoiso recalculated the threshold. When a percentage turned Autoiso
  on, Undo turns it off again. An unchanged request creates no entry.

### Scenes

`scene.list({})` returns `{scenes}` in outliner order. Each scene includes
`key`, `name`, `active`, `visible`, `atoms` (a count), `sources` (each with
`id`, `name` and `kind`), `hasOrbitals`, `hasResults` and `hasVibrations`.
Pass the key to `files.load` as `options.targetSceneKey` to target an existing scene.

`scene.activate({key, solo?})` returns the selected entry. It follows the outliner
scene click outside Edit mode. In Edit mode it returns `not-available` with
`details.mode` set to `"edit"` and leaves the scene unchanged. Leave Edit
first, for example with `view.setMode({mode: "view"})`. Set `solo` to
true to show only that scene. Unknown keys return `invalid-params` with the
valid keys in `details.expected`. Both commands have Undo class `none`.

`scene.setVisible({key, visible})` uses the outliner eye to show or hide a
single scene. It returns the updated `scene.list` entry and preserves the
other scenes, focus, selection, camera and Undo history. Follow it with
`view.set({fit: true})` to frame the result. It has the same
Edit refusal as `scene.activate`. Use `scene.list` to get valid keys for
all three scene operations. Unknown keys return `invalid-params` with
`details.expected` listing the keys.

### Scene looks

A Look sets the workspace defaults. In **Properties → Structure → Scene
look**, choose a built-in or saved style, adjust atom and bond sizes, or
pin colours for individual elements. Load molecules from separate files
to style them independently. Molecules in one file share a look.

For example, with two structures loaded, reveal the second and give it
Kit bonds, smaller atoms and green carbons. Use `view.snapshot` to capture the combined view.

```js
const commands = VibeMolCommands;
const { value: { scenes } } = await commands.run('scene.list');
const { key } = scenes[1];
await commands.run('scene.setVisible', { key, visible: true });
await commands.run('scene.setLook', {
  key, style: 'kit', atomScale: 0.8, elementColors: [{ element: 'C', color: '#00ff00' }]
});
const snapshot = await commands.run('view.snapshot', { width: 960, height: 640 });
```

`scene.look({key})` returns the scene key and `structureLayerId` along with
the effective settings. Reading them adds no Undo step.

- `styleRef` is the copied style's `{kind, id, name}` or `null` when inherited.
  `kind` is `builtin` or `user`. `styleSource` is `scene` or `workspace`.
  `styleModified` is true when the saved style has changed or disappeared.
  The chooser keeps its original name and marks it **(copy)**.
- `atomScale` and `bondScale` each report `{value, source}`. Each source
  independently names `scene` or `workspace`.
- `elementColoring` reports whether element colours are enabled.
  `elements` lists each element and its swatch.

`colorsRef` is
the scene's built-in scheme ID or `null`. `colorsSource` is `scene` or
`workspace`. Each `{element, Z, atoms, color, source, active}` gives the
symbol, atomic number, count, effective colour before lighting, origin
(`workspace`, `scene-colors` or `scene-element`) and whether element
colouring is active. Pinned elements absent from the molecule have zero atoms.

`scene.setLook({key, style?, atomScale?, bondScale?, colors?, elementColors?})`
accepts one or more changes and returns the same readback. These operations work in View, Measure,
Calculations and Edit. The entire request is validated before applying it.
One call makes one **Appearance** step. An unchanged request preserves both
Undo and Redo. Ctrl-click or Cmd-click several Structure rows to edit them together
in one step. Mixed values are labelled **Mixed**.

1. Set `style` to an ID from the `looks` or `saved` list in `looks.list`.
   The scene copies the geometry, finish, effects and both sizes, and the
   finish and opacity for its surfaces. Colours stay as they were. Editing or deleting a saved look leaves the scene
   unchanged. Set `style: null` to inherit the workspace style and keep
   the scene's current sizes.
2. Supply `atomScale` or `bondScale` from 0.60 to 1.60. Explicit sizes
   apply after the style. Use `null` to inherit either size independently.
3. Set `colors` to a built-in ID from `looks.list` to replace the palette,
   element-colouring switch, scheme swatches and surface colours for this scene. An unknown
   scheme gives `invalid-params` with the valid IDs in `details.expected`.
   Use `colors: null` to inherit the current workspace scheme.
4. Each `elementColors` item takes `element` (symbol or atomic number 1–118)
   and `color` (`#rrggbb` or `null` to inherit). Explicit colours win even
   if they match the current default. Turning off element colouring masks
   them until it is enabled again.

**Surfaces** follow their scene from VibeMol 0.16. Each surface shows its own
colours and opacity if `surfaces.configure` or the panel set them, then those
of its scene, then those of the workspace look. The finish comes from the
scene's style, or from the workspace look. A session saved by an older version
opens as it was: a style copied there says nothing about surfaces. Choose
**Inherit** and then the style again to let its surfaces follow.

Background, lighting, exposure, fog and shadows remain shared. So a finish
made for one kind of light can look weaker under another. The IBOView finish
has its own light and ignores exposure and tone mapping. Its clear surfaces are
blended in display colours. While one is visible, all transparent surfaces
in the view are blended in that way. Applying a
workspace Look or preset retains the scene overrides. A full display reset
clears them. Sessions and recovery preserve the overrides. Named Looks,
presets and startup defaults do not store them. Both Figure modes preserve
scene styles, sizes and colours.

### View pose

`view.pose({position?, target?, up?, zoom?, orbit?, reset?})` uses the same
three-component coordinates as the Camera and Target fields in View. It returns
`{projection, position, target, up, near, far, zoom}` like `view.set`.
A nonpositive zoom, a zoom outside the controls' limits, coincident position
and target, and a zero or parallel up vector give `invalid-params`.

`view.pose({reset: true})` restores the default view for the scenes now visible.
If the visible set differs from the one remembered for the focused scene,
Reset fits all visible scenes and remembers that view. Supply no absolute
fields with a reset. The optional `orbit` runs last and takes both `azimuth`
and `elevation` in degrees from −360 to 360. Positive azimuth turns
counterclockwise as seen from the tip of the up vector. Positive elevation
turns the camera toward up about its right axis, rotating up with it.
The camera change has Undo class `none`.

### Looks

`looks.list({})` returns `{looks, saved, active}`. Each built-in look in
`looks` has `id`, `name` and `experimental`. The `saved` array lists the
user's saved looks as `{id, name}` pairs. The active readback
contains `styleRef`, `colorsRef`, `styleModified`, `colorsModified` and
`label`. Listing has Undo class `none`.

`looks.apply({style?, colors?})` returns `{active}`. Supply at least one
built-in ID. An unknown ID gives `invalid-params` with the valid IDs in
`details.expected` before either component changes. A style alone keeps the
current colors. Matching IDs apply a complete gallery tile as one Look step.
Mixed IDs make one step per component that changes, style first, then color
scheme. Unchanged settings add no step. Undo class is `step`.

### Figure

`figure.targets({})` returns `{targets, limits}` from the Figure composer.
`figure.export` uses all targets by default or accepts an ordered `targets`
array of distinct `{id, label?}` objects. It leaves the Figure panel open or
closed as it found it. Both commands have Undo class `none`.

| Option | Accepted values |
| --- | --- |
| `cols`, `gutter`, `border` | 1–12 columns, 0–1000 pixels and a boolean |
| `camera`, `sharedIso`, `iso`, `sharedLook` | `current` or `fit`, a boolean, a positive isovalue and a boolean |
| `widthIn`, `dpi`, `width` | 0.1–40 inches and 36–2400 dpi, or an explicit width of 16–32767 pixels |
| `background`, `format` | `transparent`, `look`, `white` or `scene` and `png` or `svg` |
| `labelPosition`, `fontPt` | `below` or `overlay` and 4–48 points |

With `background: 'scene'`, each panel has the background and lights of its
scene's own look. Gutters, and scenes without a look of their own, keep those
of the workspace.

The reply has `mime`, `width`, `height`, `dataBase64` and `panels`. Each
panel has `id`, `label`, `position`, `quaternion` and `zoom`. Decode SVG
as UTF-8. A request exceeding 128 panels, 64 megapixels or the device's
panel limit gives `invalid-params`. No targets gives `not-available`. An
active preview, composition, load, calculation or export gives `not-available`
with `details.busy` true. The command leaves a running preview alone.
An encoded payload over 40 MB gives `failed`.

### Files and session

All three commands have Undo class `reset`. Success clears Undo and Redo.

- `files.importExample({id, clearFirst?})` opens `sample-cube`,
  `methane-valence-orbitals` or `two-component-cubes`. It replaces the
  workspace by default and returns the `files.load` receipt. A failed
  load reports `failed`.
- `files.importPubChem({query?, cid?, clearFirst?})` accepts exactly one
  name of 1–200 characters or a positive integer CID. It appends by default
  and returns `{cid, query, title, atoms, sceneKey, metadata}`. A missing
  3D match gives `rejected` with `details.reason` set to `no-match`.
  HTTP failures give `failed` with `details.status`. An import already
  in progress gives `not-available` with `details.busy` true.
- `session.clear({})` clears files and recovery state, closes transient
  controls and returns to View without a confirmation dialog. It reports
  `{cleared: {scenes, structures}}`.

### Orbital grid

`orbitals.configureGrid({spacing?, padding?})` accepts at least one value
in Å. Spacing ranges from 0.12 to 1.20 and padding from 0.5 to 8.0.
The result gives the applied `spacing` and `padding`, `grid` dimensions
`[nx, ny, nz]`, the number of `points` and whether the selected orbital
was regenerated (`rendered`). Missing Molden or Results orbitals give
`not-available`. Undo class is `none`.

Molden and Results grids use at most 256 points per axis. If the grid
would exceed 2,500,000 points, VibeMol increases the step by the cube root
of the ratio of the point count to that limit, then rounds each axis up.
A coarsened grid can exceed 2,500,000 points by a few percent.
The returned `spacing` is the requested setting. Use `grid` and `points`
for the actual dimensions and size. Screened grid values agreed with
full evaluation to within 10⁻⁷ on the tested orbitals.

Selecting an orbital in the Orbitals panel can send a large grid to a worker.
`orbitals.show` and `orbitals.configureGrid` still finish computing the
selected grid before returning, if one is needed.

### Vibrations

`vibrations.reset({})` stops playback, clears the step clock, restores
equilibrium geometry and returns the `vibrations.list` readback. It gives
`not-available` without active modes. Undo class is `none`.

Across these commands, invalid fields and values give `invalid-params`.
Operations that require an idle workspace give `not-available` during a
conflicting operation. Unexpected execution failures give `failed`.

### Undo and Redo

The toolbar, keyboard shortcuts and `history.*` commands use one chronological
history of up to 200 entries. It includes structure edits, measurements, user
vectors and appearance changes. A new edit clears Redo. An entry for a specific
structure activates it when applied and preserves the camera pose.

| Undo class | Effect | Commands |
| --- | --- | --- |
| `step` | One entry for an effective change | `build.apply`, `edit.translate`, `vectors.setAtoms`, `vectors.setArrow`, `vectors.remove`, `vectors.clear`, `orbitals.configure`, `preset.import`, `looks.apply`, `scene.setLook`, `measure.add`, `measure.remove`, `measure.clear`, `measure.configure`, `surfaces.configure` (one Isovalue or Appearance step for manual threshold or style edits, none for visibility or Autoiso alone) |
| `reset` | Clear Undo and Redo on successful load or clear | `files.load` (including append), `session.import`, `files.importExample`, `files.importPubChem`, `session.clear` |
| `navigate` | Move one entry between Undo and Redo | `history.undo`, `history.redo` |
| `none` | Leave both stacks unchanged | All other commands |

`history.state()` returns `{undo, redo, nextUndo, nextRedo}`. The first two
fields are stack depths. The last two hold the next labels or `null`.
`history.undo()` and `history.redo()` return `{label}`, with `null` for an
empty stack. The same actions are available in every mode with Cmd/Ctrl+Z,
Shift+Cmd/Ctrl+Z or Ctrl+Y for Redo.

Loading a file starts a new Undo history. A preset dropped together with a
structure is part of the load. A standalone `preset.import` creates one
**Preset** step. Undo restores the full preset, including the camera settings,
vibration settings and builder options that the import applied. It also restores
the active surface's local settings. The Look library stays available, and
autosave follows the restored state. Standalone camera, mode, selection,
visibility, playback and Calculations changes leave history alone.

### XYZ units

Set `options.units` in `files.load` to choose how to read XYZ positions.
Other formats ignore the option.

| Value | Behavior |
| --- | --- |
| `prompt` (default) | Ask only for an XYZ with at least two atoms, no vector declaration and no bond candidates at ångström distances. Accept to convert from bohr or dismiss to keep ångströms. |
| `angstrom` | Keep coordinates as supplied without asking. |
| `bohr` | Multiply every atom position and every trajectory frame by 0.529177210903 to convert to ångströms without asking. |

For XYZ inputs the load receipt includes `xyzUnits`, one
`{name, units, converted, prompted}` entry per file. The unit is the input
unit, `bohr` or `angstrom`. The two flags say whether conversion happened
and whether the confirmation appeared. A vector declaration fixes the
positions in ångströms. With `bohr`, the viewer names the conflicting file
and refuses the batch before loading or clearing anything, even with
`clearFirst: true`. The file picker, drops and legacy `vibemol:load-files`
messages keep their interactive behavior.

## Browser console example

Run this in a fresh VibeMol workspace served over HTTP. Loading the bundled water file replaces the current workspace by default. The example opens a second tab for the session import, so allow the popup when running it.

```js
await (async () => {
  const opened = window.open(location.href, '_blank');
  if (!opened) throw new Error('Allow the example to open a new tab.');

  const run = VibeMolCommands.run;
  const assert = (condition, message) => {
    if (!condition) throw new Error(message);
  };
  const value = result => {
    if (!result.ok) throw new Error(JSON.stringify(result.error));
    return result.value;
  };
  const canonical = value => {
    if (Array.isArray(value)) return value.map(canonical);
    if (!value || typeof value !== 'object') return value;
    return Object.fromEntries(Object.keys(value).sort().map(key => [key, canonical(value[key])]));
  };
  const same = (a, b) => JSON.stringify(canonical(a)) === JSON.stringify(canonical(b));

  console.log(value(await run('app.info')));
  const response = await fetch(VibeMolAssets.url('./assets/fragments/water.xyz'));
  assert(response.ok, 'Could not fetch the bundled water file');
  assert(value(await run('files.load', {
    files: [{ name: 'water.xyz', text: await response.text() }],
  })).ok, 'Water did not load');

  value(await run('edit.enter', { tool: 'transform' }));
  const { atoms } = value(await run('edit.context'));
  const expected = { atomIds: [atoms[0].id, atoms[1].id], indices: [0, 1], count: 2 };
  const selected = value(await run('edit.setSelection', {
    selector: { kind: 'labels', labels: ['O1', 'H1'] },
  }));
  assert(same(selected, expected), 'Edit did not apply the requested selection');
  assert(same(value(await run('edit.getSelection')), expected), 'Edit selection differs');

  value(await run('calculations.ready'));
  value(await run('calculations.selectShell', { index: 0, shell: '2p' }));
  value(await run('calculations.configure', { method: 'cumulative', sigma: 0.9 }));
  const state = value(await run('calculations.state'));
  assert(state.selections[0].shells['2p'] === 'all', 'Oxygen 2p is missing');
  assert(state.options.method === 'cumulative' && state.options.sigma === 0.9, 'AVAS options differ');
  const forte2 = value(await run('forte2.export', { avas: {} }));
  const { subspace, selection_method, sigma, diagonalize } = forte2.avas.arguments;
  assert(same(subspace, ['O(2p)']) && selection_method === 'cumulative' && sigma === 0.9 && diagonalize,
    'AVAS arguments differ');

  const structure = JSON.parse(value(await run('structure.export'))).volume;
  const text = value(await run('session.export'));
  const deadline = Date.now() + 15000;
  while (!opened.VibeMolCommands && !opened.closed && Date.now() < deadline) {
    await new Promise(resolve => setTimeout(resolve, 50));
  }
  assert(opened.VibeMolCommands, 'The new app tab did not finish loading');
  const fresh = opened.VibeMolCommands.run;
  const imported = value(await fresh('session.import', { text }));
  assert(imported.ok && imported.sceneCount === 1 && imported.sourceCount === 1, 'Session did not open');
  assert(same(JSON.parse(value(await fresh('structure.export'))).volume, structure), 'Restored structure differs');
  assert(same(value(await fresh('edit.getSelection')), { atomIds: [], indices: [], count: 0 }),
    'Expected an empty Edit selection after opening the session');

  const invalid = await run('edit.setSelection');
  const unknown = await run('app.unknown');
  assert(!invalid.ok && invalid.error.code === 'invalid-params', 'Expected invalid-params');
  assert(!unknown.ok && unknown.error.code === 'unknown-command', 'Expected unknown-command');
  console.log('Command workflow passed', forte2.avas.arguments);
})();
```
