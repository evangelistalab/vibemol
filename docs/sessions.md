# Sessions and recovery

Use **Save session** to download a `.vibemol-session` file. **Open session**, the ordinary file picker, drag/drop, and embedded file loading can open it. Opening replaces the current workspace after validation. Open one session at a time; add other molecular files afterward.

A session contains the data needed to reopen offline. Original source files do not need to remain on disk. It preserves:

- All loaded sources, including sources retained by copied or moved layers after their original scene was deleted. Duplicate filenames remain separate sources.
- Measurement entries, units, decimal display precision, and dragged label positions (see [Measurements](measurements.md)).
- Edited atoms, explicit/perceived/suppressed bonds and metal styles, annotations, and builder operation logs.
- Scene and layer identity, names, order, membership, visibility, expansion, focus, selection, and individual surface/cloud appearance, including separate color/opacity override flags. Older sessions infer overrides from differences against their saved global defaults.
- Molden basis/MO coefficients, selected orbitals and grid settings. Deleted entries stay deleted. Disposable MO grids are regenerated when needed for visible layers or explicit calculations.
- Arithmetic results and recipes, including dependency chains that can still be edited after reopening.
- Trajectory frames, selected frame, FPS, loop, and synchronization; vibration modes, equilibrium coordinates, selected mode, amplitude, speed, and phase.
- The global appearance preset and camera position, orientation, projection, zoom, target, scene shift, and depth-of-field focus/blur settings. Named look changes preserve these camera settings.

Sessions reopen in View mode with trajectory, vibration, and camera auto-rotation paused. Undo history, active drags/placement previews, temporary atom selections, and floating-window layout are not part of the format. Builder logs are restored with the edited structure; they are not replayed.

When the atom order saved with a vibration differs from its structure, the session opens with a warning and playback for that structure is disabled. The saved modes are retained separately, including in autosaves. Load a vibration file that lists its atoms in the structure's order to restore playback.

Camera depth limits are recomputed from the restored visible geometry with orbital padding. This preserves the saved camera pose and zoom while preventing large structures from reopening with clipped atoms or surfaces.

Appearance settings include independent Style and Color scheme references in `appearance.references`, plus the original definitions of referenced user looks. A session can reopen in a fresh browser with the same names, per-axis modified flags, and Revert baselines without adding entries to that browser's My looks library. Live settings still determine rendering. Legacy sessions carrying `appearance.look` migrate once at load; see [Appearance components and looks](appearance-looks.md#saving-and-preservation). Explicit null references stay null even if their colors or materials match an existing recipe.

## Browser autosave

Autosave uses the same session serializer and writes to IndexedDB. It waits approximately 1.5 seconds after changes settle, or up to 15 seconds during continuous changes. It waits for file loads, calculations, exports, and unfinished placements before taking a snapshot. Encoding numeric buffers yields to the browser between chunks; serialization is not part of the rendering loop.

On reopening the app, **Recover session** explicitly restores the most recent completed autosave offered when the tab opened. The recovery card appears above the workspace and names the active scene, or the scene count and active scene for a multi-scene workspace. New work autosaves while the card is open. The original recovery options remain available in that tab until the user makes a choice or reloads. **Start fresh** remembers that you declined the offered snapshot without deleting it. A newer autosave can still be offered. An empty startup never overwrites a snapshot. Each successful save of a nonempty workspace rotates the two snapshots in browser storage. If the newest offered snapshot is damaged, recovery tries the preceding one.

**Clear files** asks for confirmation before clearing the workspace and its undo history. Confirming also dismisses recovery for the cleared workspace's autosave, while retaining the saved bytes in browser storage.

Recovery opens in View with playback and auto-rotation paused. It reconciles the active source with the focused visible scene so the outliner, Coordinates, and renderer agree. A stale hidden focus in an older snapshot falls back to a visible scene without changing visibility flags. Saved Workbench panels wait until the recovery decision. Layout, theme, and typeface are separate browser preferences.

A failed storage transaction preserves the completed snapshots and displays an error next to the session controls. **Retry autosave** retries a failed write; **Save session** downloads a portable file without relying on browser storage. Concurrent tabs use a revision check: a tab cannot silently replace recovery data updated by another tab.

Browser storage belongs to the current browser profile and origin, including the local server port. Clearing site data removes it. Private browsing, `file://` pages, and embedded webviews can have different persistence policies. The portable download moves work between browsers, machines, webviews, or server addresses. Recovery restores the last *completed* snapshot; closing a tab during a write may leave the preceding snapshot as the newest available one.

Portable sessions allow up to 256 MiB of numeric data; browser recovery allows 64 MiB per snapshot. JSON metadata/text is also bounded. Browser quotas may impose a smaller recovery limit. Only two snapshots are retained. A recent-session browser is a separate future feature.

## Scene colours and styles

From VibeMol 0.12.0, a Structure (molecule) layer may have a `sceneLook`
alongside `moleculeDisplay`. Its optional `colorsRef` names a built-in colour
scheme. The sparse `settings` map accepts `global.elementColors`,
`global.elementColorOverrides` and only the `coloring` part of
`appearance.rendering`. Element keys are atomic numbers 1–118 and colours
are lower-case `#rrggbb`. For example, one pinned swatch looks like this.

```json
{"sceneLook":{"settings":{"global.elementColorOverrides":{"6":"#00ff00"}}}}
```

A layer with no overrides omits the field and follows the workspace Look.
Recovery uses the same representation. VibeMol 0.11 readers ignore this
field and drop it when re-saving. The session version stays unchanged.
See [Scene looks](api/commands.md#scene-looks) for the order of precedence.

From 0.13.0 the same layer can also have a `sceneStyle` field alongside
`sceneLook`. When a style is copied, `styleRef` records its kind, ID and
name. Its `settings` store `molecule.style` and the geometry, material and
effects from `appearance.rendering`. The copy travels with the session,
even when the original saved look is unavailable. The optional settings
`molecule.atomRadiusScale` and `molecule.bondRadiusScale` can also appear
on their own. Missing sizes follow the workspace independently.

VibeMol 0.12 reads the colours and ignores `sceneStyle`. Saving there
drops the per-scene styles and sizes. The session version is unchanged.

From 0.16.0 the `settings` of `sceneStyle` can also hold the surfaces' part of
the look. `surfaceMaterial` in `appearance.rendering` and `surface.opacity`
belong to the style. `surface.colorScheme`, `surface.posColor` and
`surface.negColor` belong to the colour scheme, and are present together or not
at all. Without them, the scene's surfaces follow the workspace look. Versions
0.13 to 0.15 ignore these fields and draw all surfaces in the workspace look.
Saving there drops them.

## Session versions

The file is JSON with `kind: "vibemol.session"`. Sessions without Results sources
use `sessionVersion: 1`. Sessions with [v1 Results](formats/vibemol-results-v1.md)
use version 2 and retain their Results metadata. Sessions with any
[v2 Results](formats/vibemol-results-v2.md) source use version 3.

Version 3 stores each original v2 Results document in `volume.results`. On
open, VibeMol runs the interactive browser-core reader again to rebuild the
orbital record, display values and diagnostic report. Derived records and
reports are omitted from the saved file. Opening a version 3 session in
VibeMol 0.10.24 or earlier reports an unsupported version and preserves the
current workspace. Each session contains:

| Field | Contents |
| --- | --- |
| `sources` | Stable IDs, names, scene keys, record settings, and parsed molecular data. Payloads are stored once per source. |
| `records`, `activeSourceId` | Source order and active source, independent of filenames. |
| `graph` | Ordered scenes/layers, source references, arithmetic dependencies/results, focus/selection, and synchronization controls. |
| `preset`, `view` | Existing preset settings plus camera pose/zoom. Builder data is restored per source, without filename-based preset merging. |
| `buffers` | Referenced numeric arrays, encoded as base64 little-endian bytes with type, length, and an FNV-1a checksum for accidental corruption detection. Shared references are stored once. |

Renderer objects, functions, GPU resources, derived component caches, and Molden grid caches are excluded. `session-format.js` checks versions, sizes, buffer integrity, molecular/grid shapes, source and layer references, group membership, and arithmetic cycles before `session.js` stages a replacement graph. `app.js` binds it to the existing renderer and preset controls. New IDs are reserved above restored IDs so later imports do not collide.

The asynchronous public API is:

```javascript
const text = await VibeMolSession.exportText();
const envelope = await VibeMolSession.export();
await VibeMolSession.validateText(text); // does not replace the workspace
await VibeMolSession.importText(text);
await VibeMolSession.import(envelope);
```

`kind` and `version` describe the supported format. Successful imports return `{ ok, name, sceneCount, sourceCount }`, with an optional `vibrationWarning` when playback was disabled. Failures reject with an error. Session opening and ordinary file imports share a queue. Existing `VibeMolPreset` and `VibeMolStructure` contracts remain available for narrower exports.

`VibeMolRecovery` exposes `getState()`, `flush({ force? })`, `recover()`, and `startFresh()`. Storage failure is reported through state/UI and a `false` flush result. Recovery controls are intentionally outside presets because they describe browser-local storage.

## Validation

Run `make check`, `make test-unit`, and `make test-e2e`. `tests/e2e/sessions.py` covers fresh-page round-trips, failed imports leaving the workspace intact, lazy Molden grids, arithmetic dependency edits, vibrations/topology, downloads/2C data, retained sources, automatic saving, quota errors, corrupt recovery, and concurrent tabs. The existing smoke and focused regressions remain required.
