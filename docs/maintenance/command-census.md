# VibeMol command coverage census

<!-- command-census: generated start -->
## Static inventory

The registry contains **36 commands**, of which **12** are API-only. The census found **847** interface action registrations, including static controls without a resolved registration.

| Same path | Divergent | P1 gaps | P2 gaps | P3 gaps |
| ---: | ---: | ---: | ---: | ---: |
| 7 | 42 | 154 | 420 | 224 |

Action rows identify source registrations and factory instances. Repeated rows rendered from data, such as one orbital row per MO, are represented by the shared registration. The JSON includes the static markup controls, the full potential reachability sets and unresolved sites. A fallback control row marks a control without a statically paired listener. Read bindings have no frame-wait check.

A command counterpart is matched by intent. The trace checks every adapter target for a shared function or an identical read binding. The static graph overapproximates calls through conditional branches. It records unresolved callees at their source.

| Command | Adapter targets | Interface counterparts | Frame waits |
| --- | --- | ---: | --- |
| `app.info` | `VibeMolAssets.version` at [`assets/app/js/asset-urls.js:24`](../../assets/app/js/asset-urls.js#L24), `VibeMolCommands.version` at [`assets/app/js/commands.js:234`](../../assets/app/js/commands.js#L234) | 5 | Property read |
| `calculations.configure` | `VibeMolCalculations.state` at [`assets/app/js/app.js:28911`](../../assets/app/js/app.js#L28911), `VibeMolCalculations.configure` at [`assets/app/js/app.js:28917`](../../assets/app/js/app.js#L28917), `VibeMolCalculations.state` at [`assets/app/js/app.js:28911`](../../assets/app/js/app.js#L28911) | 1 | None found |
| `calculations.ready` | `VibeMolCalculations.ready` at [`assets/app/js/app.js:28910`](../../assets/app/js/app.js#L28910) | API-only | None found |
| `calculations.selectShell` | `VibeMolCalculations.state` at [`assets/app/js/app.js:28911`](../../assets/app/js/app.js#L28911), `VibeMolCalculations.selectShell` at [`assets/app/js/app.js:28914`](../../assets/app/js/app.js#L28914), `VibeMolCalculations.state` at [`assets/app/js/app.js:28911`](../../assets/app/js/app.js#L28911) | 1 | None found |
| `calculations.state` | `VibeMolCalculations.state` at [`assets/app/js/app.js:28911`](../../assets/app/js/app.js#L28911) | API-only | None found |
| `edit.clearSelection` | `VibeMolEdit.clearSelection` at [`assets/app/js/app.js:852`](../../assets/app/js/app.js#L852) | 1 | None found |
| `edit.context` | `VibeMolEdit.context` at [`assets/app/js/app.js:33968`](../../assets/app/js/app.js#L33968) | API-only | None found |
| `edit.enter` | `VibeMolEdit.enter` at [`assets/app/js/app.js:33957`](../../assets/app/js/app.js#L33957) | 4 | None found |
| `edit.getSelection` | `VibeMolEdit.getSelection` at [`assets/app/js/app.js:850`](../../assets/app/js/app.js#L850) | API-only | None found |
| `edit.setSelection` | `VibeMolEdit.resolveSelection` at [`assets/app/js/app.js:812`](../../assets/app/js/app.js#L812), `VibeMolEdit.setSelection` at [`assets/app/js/app.js:851`](../../assets/app/js/app.js#L851) | 1 | None found |
| `files.load` | `VibeMolEmbed.loadFiles` at [`assets/app/js/file-loader.js:491`](../../assets/app/js/file-loader.js#L491) | 5 | None found |
| `forte2.export` | `VibeMolForte2.export` at [`assets/app/js/forte2-format.js:136`](../../assets/app/js/forte2-format.js#L136) | 1 | None found |
| `orbitals.configure` | `VibeMolOrbitals.configure` at [`assets/app/js/app.js:34145`](../../assets/app/js/app.js#L34145) | 4 | None found |
| `orbitals.hide` | `VibeMolOrbitals.hide` at [`assets/app/js/app.js:34131`](../../assets/app/js/app.js#L34131) | 1 | None found |
| `orbitals.list` | `VibeMolOrbitals.list` at [`assets/app/js/app.js:34044`](../../assets/app/js/app.js#L34044) | API-only | None found |
| `orbitals.show` | `VibeMolOrbitals.show` at [`assets/app/js/app.js:34108`](../../assets/app/js/app.js#L34108) | 2 | None found |
| `preset.export` | `VibeMolPreset.export` at [`assets/app/js/preset.js:445`](../../assets/app/js/preset.js#L445) | API-only | None found |
| `preset.import` | `VibeMolPreset.import` at [`assets/app/js/app.js:28149`](../../assets/app/js/app.js#L28149) | 1 | None found |
| `results.describe` | `VibeMolResults.describe` at [`assets/app/js/app.js:34357`](../../assets/app/js/app.js#L34357) | API-only | None found |
| `results.hide` | `VibeMolResults.hide` at [`assets/app/js/app.js:34398`](../../assets/app/js/app.js#L34398) | 1 | None found |
| `results.show` | `VibeMolResults.show` at [`assets/app/js/app.js:34394`](../../assets/app/js/app.js#L34394) | 1 | None found |
| `session.export` | `VibeMolSession.exportText` at [`assets/app/js/app.js:33409`](../../assets/app/js/app.js#L33409) | 1 | None found |
| `session.import` | `VibeMolSession.importText` at [`assets/app/js/app.js:33411`](../../assets/app/js/app.js#L33411) | 2 | None found |
| `structure.export` | `VibeMolStructure.exportActiveText` at [`assets/app/js/structure-transport.js:106`](../../assets/app/js/structure-transport.js#L106) | 1 | None found |
| `vectors.clear` | `VibeMolVectors.clear` at [`assets/app/js/app.js:34494`](../../assets/app/js/app.js#L34494) | API-only | None found |
| `vectors.hide` | `vmVectorDisplay.request` at [`assets/app/js/vectors-model.js:70`](../../assets/app/js/vectors-model.js#L70) | 2 | None found |
| `vectors.list` | `VibeMolVectors.list` at [`assets/app/js/app.js:34416`](../../assets/app/js/app.js#L34416) | API-only | None found |
| `vectors.remove` | `VibeMolVectors.remove` at [`assets/app/js/app.js:34490`](../../assets/app/js/app.js#L34490) | 1 | None found |
| `vectors.setArrow` | `VibeMolVectors.setArrow` at [`assets/app/js/app.js:34485`](../../assets/app/js/app.js#L34485) | API-only | None found |
| `vectors.setAtoms` | `VibeMolVectors.setAtoms` at [`assets/app/js/app.js:34480`](../../assets/app/js/app.js#L34480) | API-only | None found |
| `vectors.show` | `vmVectorDisplay.request` at [`assets/app/js/vectors-model.js:70`](../../assets/app/js/vectors-model.js#L70) | 2 | None found |
| `vibrations.list` | `VibeMolResults.listVibrations` at [`assets/app/js/app.js:34299`](../../assets/app/js/app.js#L34299) | API-only | None found |
| `vibrations.set` | `VibeMolResults.setVibration` at [`assets/app/js/app.js:34322`](../../assets/app/js/app.js#L34322) | 5 | None found |
| `view.set` | `VibeMolOrbitals.setView` at [`assets/app/js/app.js:34188`](../../assets/app/js/app.js#L34188) | 3 | None found |
| `view.setMode` | `VibeMolOrbitals.setMode` at [`assets/app/js/app.js:33999`](../../assets/app/js/app.js#L33999) | 12 | None found |
| `view.snapshot` | `VibeMolOrbitals.snapshot` at [`assets/app/js/app.js:34255`](../../assets/app/js/app.js#L34255) | 1 | None found |

## Divergent interface and command pairs

| Source | Action | Interface implementation | Command | Command implementation |
| --- | --- | --- | --- | --- |
| [`assets/app/js/app.js:11625`](../../assets/app/js/app.js#L11625) | click #modeDisplayBtn | setMode | `view.setMode` | `setProductMode` at [`assets/app/js/app.js:33999`](../../assets/app/js/app.js#L33999) |
| [`assets/app/js/app.js:11626`](../../assets/app/js/app.js#L11626) | click #modeMeasureBtn | setMode | `view.setMode` | `setProductMode` at [`assets/app/js/app.js:33999`](../../assets/app/js/app.js#L33999) |
| [`assets/app/js/app.js:11627`](../../assets/app/js/app.js#L11627) | click #modeEditBtn | setMode | `view.setMode` | `setProductMode` at [`assets/app/js/app.js:33999`](../../assets/app/js/app.js#L33999) |
| [`assets/app/js/app.js:11627`](../../assets/app/js/app.js#L11627) | click #modeEditBtn | setMode | `edit.enter` | `enterEditApi` at [`assets/app/js/app.js:33957`](../../assets/app/js/app.js#L33957) |
| [`assets/app/js/app.js:11628`](../../assets/app/js/app.js#L11628) | click #modeCalculationsBtn | setMode | `view.setMode` | `setProductMode` at [`assets/app/js/app.js:33999`](../../assets/app/js/app.js#L33999) |
| [`assets/app/js/app.js:26274`](../../assets/app/js/app.js#L26274) | pointerup #canvas | canvas Edit selection branch | `edit.setSelection` | `resolveSelection` at [`assets/app/js/app.js:812`](../../assets/app/js/app.js#L812), `setSelection` at [`assets/app/js/app.js:851`](../../assets/app/js/app.js#L851) |
| [`assets/app/js/app.js:26274`](../../assets/app/js/app.js#L26274) | pointerup #canvas | canvas Edit selection branch | `edit.clearSelection` | `clearSelection` at [`assets/app/js/app.js:852`](../../assets/app/js/app.js#L852) |
| [`assets/app/js/app.js:26440`](../../assets/app/js/app.js#L26440) | keydown keyboard | setMode | `view.setMode` | `setProductMode` at [`assets/app/js/app.js:33999`](../../assets/app/js/app.js#L33999) |
| [`assets/app/js/app.js:26440`](../../assets/app/js/app.js#L26440) | keydown keyboard | setMode | `edit.enter` | `enterEditApi` at [`assets/app/js/app.js:33957`](../../assets/app/js/app.js#L33957) |
| [`assets/app/js/app.js:26441`](../../assets/app/js/app.js#L26441) | keydown keyboard | setMode | `view.setMode` | `setProductMode` at [`assets/app/js/app.js:33999`](../../assets/app/js/app.js#L33999) |
| [`assets/app/js/app.js:26442`](../../assets/app/js/app.js#L26442) | keydown keyboard | setMode | `view.setMode` | `setProductMode` at [`assets/app/js/app.js:33999`](../../assets/app/js/app.js#L33999) |
| [`assets/app/js/app.js:26442`](../../assets/app/js/app.js#L26442) | keydown keyboard | setMode | `edit.enter` | `enterEditApi` at [`assets/app/js/app.js:33957`](../../assets/app/js/app.js#L33957) |
| [`assets/app/js/app.js:26443`](../../assets/app/js/app.js#L26443) | keydown keyboard | setMode | `view.setMode` | `setProductMode` at [`assets/app/js/app.js:33999`](../../assets/app/js/app.js#L33999) |
| [`assets/app/js/app.js:26444`](../../assets/app/js/app.js#L26444) | keydown keyboard | setMode | `view.setMode` | `setProductMode` at [`assets/app/js/app.js:33999`](../../assets/app/js/app.js#L33999) |
| [`assets/app/js/app.js:26469`](../../assets/app/js/app.js#L26469) | keydown keyboard | setMode | `view.setMode` | `setProductMode` at [`assets/app/js/app.js:33999`](../../assets/app/js/app.js#L33999) |
| [`assets/app/js/app.js:26572`](../../assets/app/js/app.js#L26572) | keydown keyboard | setMode | `view.setMode` | `setProductMode` at [`assets/app/js/app.js:33999`](../../assets/app/js/app.js#L33999) |
| [`assets/app/js/app.js:26573`](../../assets/app/js/app.js#L26573) | keydown keyboard | setMode | `view.setMode` | `setProductMode` at [`assets/app/js/app.js:33999`](../../assets/app/js/app.js#L33999) |
| [`assets/app/js/app.js:26573`](../../assets/app/js/app.js#L26573) | keydown keyboard | setMode | `edit.enter` | `enterEditApi` at [`assets/app/js/app.js:33957`](../../assets/app/js/app.js#L33957) |
| [`assets/app/js/app.js:29603`](../../assets/app/js/app.js#L29603) | click #saveStructureBtn | saveCurrentStructureToFile | `structure.export` | `exportActiveText` at [`assets/app/js/structure-transport.js:106`](../../assets/app/js/structure-transport.js#L106) |
| [`assets/app/js/app.js:29714`](../../assets/app/js/app.js#L29714) | click #vibrationPlayBtn | applyVibrationPanelSettings | `vibrations.set` | `setProductVibration` at [`assets/app/js/app.js:34322`](../../assets/app/js/app.js#L34322) |
| [`assets/app/js/app.js:29728`](../../assets/app/js/app.js#L29728) | click #vibrationModeTableBody | applyVibrationPanelSettings | `vibrations.set` | `setProductVibration` at [`assets/app/js/app.js:34322`](../../assets/app/js/app.js#L34322) |
| [`assets/app/js/app.js:29743`](../../assets/app/js/app.js#L29743) | change #vibrationAmplitude | applyVibrationPanelSettings | `vibrations.set` | `setProductVibration` at [`assets/app/js/app.js:34322`](../../assets/app/js/app.js#L34322) |
| [`assets/app/js/app.js:29752`](../../assets/app/js/app.js#L29752) | change #vibrationSpeed | applyVibrationPanelSettings | `vibrations.set` | `setProductVibration` at [`assets/app/js/app.js:34322`](../../assets/app/js/app.js#L34322) |
| [`assets/app/js/app.js:31924`](../../assets/app/js/app.js#L31924) | drop #drop | handleFileDrop | `files.load` | `loadFiles` at [`assets/app/js/file-loader.js:491`](../../assets/app/js/file-loader.js#L491) |
| [`assets/app/js/app.js:31924`](../../assets/app/js/app.js#L31924) | drop #emptyState | handleFileDrop | `files.load` | `loadFiles` at [`assets/app/js/file-loader.js:491`](../../assets/app/js/file-loader.js#L491) |
| [`assets/app/js/app.js:31924`](../../assets/app/js/app.js#L31924) | drop #emptyStateCard | handleFileDrop | `files.load` | `loadFiles` at [`assets/app/js/file-loader.js:491`](../../assets/app/js/file-loader.js#L491) |
| [`assets/app/js/app.js:31924`](../../assets/app/js/app.js#L31924) | drop #emptyStateDropZone | handleFileDrop | `files.load` | `loadFiles` at [`assets/app/js/file-loader.js:491`](../../assets/app/js/file-loader.js#L491) |
| [`assets/app/js/app.js:31985`](../../assets/app/js/app.js#L31985) | input #iso | isoInput.oninput | `orbitals.configure` | `configureProductOrbitals` at [`assets/app/js/app.js:34145`](../../assets/app/js/app.js#L34145) |
| [`assets/app/js/app.js:31999`](../../assets/app/js/app.js#L31999) | change #iso | isoInput.oninput | `orbitals.configure` | `configureProductOrbitals` at [`assets/app/js/app.js:34145`](../../assets/app/js/app.js#L34145) |
| [`assets/app/js/app.js:32032`](../../assets/app/js/app.js#L32032) | input #opacity | handleOpacityInput | `orbitals.configure` | `configureProductOrbitals` at [`assets/app/js/app.js:34145`](../../assets/app/js/app.js#L34145) |
| [`assets/app/js/app.js:32033`](../../assets/app/js/app.js#L32033) | change #opacity | handleOpacityInput | `orbitals.configure` | `configureProductOrbitals` at [`assets/app/js/app.js:34145`](../../assets/app/js/app.js#L34145) |
| [`assets/app/js/app.js:33010`](../../assets/app/js/app.js#L33010) | click #saveBtn | readViewportPng | `view.snapshot` | `snapshotProductView` at [`assets/app/js/app.js:34255`](../../assets/app/js/app.js#L34255) |
| [`assets/app/js/axis-gizmo.js:83`](../../assets/app/js/axis-gizmo.js#L83) | click <button> | setCameraAxisPreset | `view.set` | `setProductView` at [`assets/app/js/app.js:34188`](../../assets/app/js/app.js#L34188) |
| [`assets/app/js/calculations-panel.js:160`](../../assets/app/js/calculations-panel.js#L160) | click [data-copy] | generate | `forte2.export` | `export` at [`assets/app/js/forte2-format.js:136`](../../assets/app/js/forte2-format.js#L136) |
| [`assets/app/js/calculations-panel.js:49`](../../assets/app/js/calculations-panel.js#L49) | change <select> | field change handler | `calculations.configure` | `state` at [`assets/app/js/app.js:28911`](../../assets/app/js/app.js#L28911), `configure` at [`assets/app/js/app.js:28917`](../../assets/app/js/app.js#L28917) |
| [`assets/app/js/calculations-picker.js:60`](../../assets/app/js/calculations-picker.js#L60) | click <button> | Calculations picker shell toggle | `calculations.selectShell` | `state` at [`assets/app/js/app.js:28911`](../../assets/app/js/app.js#L28911), `selectShell` at [`assets/app/js/app.js:28914`](../../assets/app/js/app.js#L28914) |
| [`assets/app/js/file-loader.js:497`](../../assets/app/js/file-loader.js#L497) | change #fileInput | handleFiles | `files.load` | `loadFiles` at [`assets/app/js/file-loader.js:491`](../../assets/app/js/file-loader.js#L491) |
| [`assets/app/js/file-loader.js:497`](../../assets/app/js/file-loader.js#L497) | change #fileInput | handleFiles | `preset.import` | `import` at [`assets/app/js/app.js:28149`](../../assets/app/js/app.js#L28149) |
| [`assets/app/js/file-loader.js:497`](../../assets/app/js/file-loader.js#L497) | change #sessionFileInput | handleFiles | `session.import` | `importText` at [`assets/app/js/app.js:33411`](../../assets/app/js/app.js#L33411) |
| [`assets/app/js/results-panel.js:57`](../../assets/app/js/results-panel.js#L57) | change <input> | changeProductResult | `results.show` | `showProductResult` at [`assets/app/js/app.js:34394`](../../assets/app/js/app.js#L34394) |
| [`assets/app/js/results-panel.js:57`](../../assets/app/js/results-panel.js#L57) | change <input> | changeProductResult | `results.hide` | `hideProductResult` at [`assets/app/js/app.js:34398`](../../assets/app/js/app.js#L34398) |
| [`assets/app/js/scene-outliner.js:792`](../../assets/app/js/scene-outliner.js#L792) | click <button> | setProductVectorVisibility | `vectors.show` | `request` at [`assets/app/js/vectors-model.js:70`](../../assets/app/js/vectors-model.js#L70) |
| [`assets/app/js/scene-outliner.js:792`](../../assets/app/js/scene-outliner.js#L792) | click <button> | setProductVectorVisibility | `vectors.hide` | `request` at [`assets/app/js/vectors-model.js:70`](../../assets/app/js/vectors-model.js#L70) |
| [`assets/app/js/scene-outliner.js:797`](../../assets/app/js/scene-outliner.js#L797) | click <button> | setProductVectorVisibility | `vectors.show` | `request` at [`assets/app/js/vectors-model.js:70`](../../assets/app/js/vectors-model.js#L70) |
| [`assets/app/js/scene-outliner.js:797`](../../assets/app/js/scene-outliner.js#L797) | click <button> | setProductVectorVisibility | `vectors.hide` | `request` at [`assets/app/js/vectors-model.js:70`](../../assets/app/js/vectors-model.js#L70) |
| [`assets/app/js/scene-outliner.js:797`](../../assets/app/js/scene-outliner.js#L797) | click <button> | removeProductVector | `vectors.remove` | `removeProductVectors` at [`assets/app/js/app.js:34490`](../../assets/app/js/app.js#L34490) |
| [`assets/app/js/scene-outliner.js:862`](../../assets/app/js/scene-outliner.js#L862) | click <span> | orbitals group / layer visibility branch | `orbitals.show` | `showProductOrbitals` at [`assets/app/js/app.js:34108`](../../assets/app/js/app.js#L34108) |
| [`assets/app/js/scene-outliner.js:862`](../../assets/app/js/scene-outliner.js#L862) | click <span> | orbitals group / layer visibility branch | `orbitals.hide` | `hideProductOrbitals` at [`assets/app/js/app.js:34131`](../../assets/app/js/app.js#L34131) |
| [`assets/app/js/vibration.js:437`](../../assets/app/js/vibration.js#L437) | change #vibrationShowArrows | onDisplacementToggle | `vibrations.set` | `setProductVibration` at [`assets/app/js/app.js:34322`](../../assets/app/js/app.js#L34322) |
| [`index.html:2678`](../../index.html#L2678) | native or delegated #projectionPerspectiveBtn | setProjectionMode | `view.set` | `setProductView` at [`assets/app/js/app.js:34188`](../../assets/app/js/app.js#L34188) |
| [`index.html:2679`](../../index.html#L2679) | native or delegated #projectionOrthographicBtn | setProjectionMode | `view.set` | `setProductView` at [`assets/app/js/app.js:34188`](../../assets/app/js/app.js#L34188) |
| [`src/components/VmListPopover.js:581`](../../src/components/VmListPopover.js#L581) | click #moldenInspectorBody | activateMoldenOrbitalRow | `orbitals.show` | `showProductOrbitals` at [`assets/app/js/app.js:34108`](../../assets/app/js/app.js#L34108) |

## Unresolved calls

6556 call sites are unresolved. Each site has a source location, expression and reason in the [JSON inventory](command-census.json).

<!-- command-census: generated end -->

## Dynamic comparison

The one-off browser probe measured **36 commands** and **50 interface–command pairs** using serial fresh contexts.
**5** commands landed in Edit history, **0** landed in Measurements history and **31** landed in neither.
**5** pairs had differing state readbacks and **0** differed in their Undo/Redo behavior.

The [raw measurements](command-census-dynamic.json) record the source commits, browser version, fixture hashes, modes, controls, every returned history label, and the readback differences and hashes.
The comparison keeps the actual values for generated export clocks and treats named live camera readbacks with the existing relative 1e-9 and absolute 1e-12 comparator. Other fields compare exactly.

### Undo findings for Step 6

| Priority | Finding | Evidence |
| --- | --- | --- |
| P1 | The registry exposes neither Undo nor Redo. An MCP client built from the registry cannot undo. | The 36-command inventory contains no history command. |
| P2 | Edit and Measurements have independent histories. The keyboard shortcut selects Measurements in Measure and Edit in other modes. | [Shortcut dispatcher](../../assets/app/js/app.js#L26589) |
| P2 | Edit Undo and Redo are available through the keyboard. Their button state is recorded as `unavailable (no control)`. | The Edit hint records applied labels and the empty-stack message. The Measurements panel exposes its own Undo and Redo buttons. |
| P2 | Append loads preserve Measurements history for the existing record. | The browser reselected the first structure after appending a second. Cmd/Ctrl-Z removed its 0.960 Å distance measurement. Redo restored that row. |

### Command Undo inconsistencies

The table applies one step to mutations and zero steps to display changes. File and session loads deliberately start a new Edit history under the existing load-boundary policy.

| Command | Expected steps | Edit Undo / Redo | Measurements Undo / Redo |
| --- | ---: | --- | --- |
| `calculations.configure` | 1 | 0 / 0 | 0 / 0 |
| `calculations.selectShell` | 1 | 0 / 0 | 0 / 0 |
| `files.load` | 1 | 0 / 0 | 0 / 0 |
| `orbitals.configure` | 1 | 0 / 0 | 0 / 0 |
| `preset.import` | 1 | 0 / 0 | 0 / 0 |
| `session.import` | 1 | 0 / 0 | 0 / 0 |

### Paired state or history differences

| Interface registration | Command | State fields that differ | Undo differs |
| --- | --- | --- | --- |
| [`click:#vibrationPlayBtn`](../../assets/app/js/app.js#L29714) | `vibrations.set` | 19 | no |
| [`click:#vibrationModeTableBody`](../../assets/app/js/app.js#L29728) | `vibrations.set` | 19 | no |
| [`input:#opacity`](../../assets/app/js/app.js#L32032) | `orbitals.configure` | 4 | no |
| [`click:<span>:2`](../../assets/app/js/scene-outliner.js#L862) | `orbitals.hide` | 2 | no |
| [`click:<span>:2`](../../assets/app/js/scene-outliner.js#L862) | `orbitals.show` | 10 | no |

The playback cases retain the geometry sampled at each live playback phase. The focused opacity input and its committed change are separate interface events. The raw measurements identify each affected field.

## Gap priorities by family

| Family | P1 | P2 | P3 |
| --- | ---: | ---: | ---: |
| calculations | 0 | 16 | 1 |
| edit | 0 | 290 | 0 |
| export | 26 | 0 | 10 |
| files | 18 | 0 | 8 |
| history | 2 | 0 | 0 |
| interface | 0 | 0 | 137 |
| looks | 82 | 0 | 10 |
| measurements | 0 | 12 | 1 |
| orbitals | 8 | 0 | 8 |
| results | 0 | 0 | 3 |
| scene | 0 | 102 | 42 |
| session | 2 | 0 | 1 |
| vibrations | 2 | 0 | 3 |
| view | 14 | 0 | 0 |

### Top ten P1 proposals

These proposals group the underlying user tasks across action registrations. They are recommendations for Step 6.

| Rank | Proposed command | Parameters | Mutates | Expected Undo |
| ---: | --- | --- | --- | --- |
| 1 | `history.undo` | `history` (`edit` or `measurements`) | Yes | Move one existing entry to Redo |
| 2 | `history.redo` | `history` (`edit` or `measurements`) | Yes | Replay one entry and move it to Undo |
| 3 | `looks.apply` | Style, colors and optional appearance overrides | Yes | One appearance history step |
| 4 | `view.pose` | Optional position, target, up, zoom or reset-to-fitted-view flag | Yes | None for camera state |
| 5 | `figure.export` | Target layers, optional layout, width and transparency | No | None |
| 6 | `files.importExample` | Example identifier and optional replace flag | Yes | Start a new Edit history |
| 7 | `files.importPubChem` | Compound identifier and optional replace flag | Yes | Start a new Edit history |
| 8 | `session.clear` | No parameters | Yes | Start a new workspace and history |
| 9 | `orbitals.configureGrid` | Grid spacing and padding | Yes | None for orbital presentation settings |
| 10 | `vibrations.reset` | No parameters | Yes | None for playback state |

The static inventory carries the category, family and priority on every unmatched registration and lists every divergent pair and unresolved call site.
