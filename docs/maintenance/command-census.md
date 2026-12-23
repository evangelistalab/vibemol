# VibeMol command coverage census

<!-- command-census: generated start -->
## Static inventory

The registry contains **68 commands**, of which **18** are API-only. The census found **861** interface action registrations, including static controls without a resolved registration.

| Same path | Divergent | P1 gaps | P2 gaps | P3 gaps |
| ---: | ---: | ---: | ---: | ---: |
| 13 | 96 | 135 | 396 | 221 |

The [committed inventory](command-census.json) identifies registrations by file, enclosing function, event and selector, with an ordinal for otherwise identical keys. Repeated interface rows rendered from data share a registration. Run `make census-full` for source locations, potential reachability sets, frame waits and unresolved call sites in `out/test-artifacts/command-census/command-census-full.json`.

Counterparts are matched by intent. A pair shares a path when the static graph finds a shared function or an identical read binding.

| Command | Adapter targets | Interface counterparts | Mapping | Undo class |
| --- | --- | ---: | --- | --- |
| `app.info` | `VibeMolAssets.version` in [`assets/app/js/asset-urls.js`](../../assets/app/js/asset-urls.js), `VibeMolCommands.version` in [`assets/app/js/commands.js`](../../assets/app/js/commands.js) | 5 | same path | `none` |
| `build.apply` | `VibeMolEdit.applyBuild` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 13 | mixed | `step` |
| `build.catalog` | `VibeMolEdit.listBuildCatalog` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 0 | API-only | `none` |
| `build.sites` | `VibeMolEdit.listBuildSites` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 0 | API-only | `none` |
| `build.validate` | `VibeMolEdit.validateBuild` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 0 | API-only | `none` |
| `calculations.configure` | `VibeMolCalculations.configure` in [`assets/app/js/app.js`](../../assets/app/js/app.js), `VibeMolCalculations.state` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 1 | divergent | `none` |
| `calculations.ready` | `VibeMolCalculations.ready` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 0 | API-only | `none` |
| `calculations.selectShell` | `VibeMolCalculations.selectShell` in [`assets/app/js/app.js`](../../assets/app/js/app.js), `VibeMolCalculations.state` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 1 | divergent | `none` |
| `calculations.state` | `VibeMolCalculations.state` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 0 | API-only | `none` |
| `edit.clearSelection` | `VibeMolEdit.clearSelection` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 1 | divergent | `none` |
| `edit.context` | `VibeMolEdit.context` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 0 | API-only | `none` |
| `edit.copySelection` | `VibeMolEdit.copySelection` in [`assets/app/js/app.js`](../../assets/app/js/app.js), `VibeMolEdit.resolveSelection` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 1 | divergent | `none` |
| `edit.enter` | `VibeMolEdit.enter` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 4 | divergent | `none` |
| `edit.getSelection` | `VibeMolEdit.getSelection` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 0 | API-only | `none` |
| `edit.setSelection` | `VibeMolEdit.resolveSelection` in [`assets/app/js/app.js`](../../assets/app/js/app.js), `VibeMolEdit.setSelection` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 1 | divergent | `none` |
| `edit.translate` | `VibeMolEdit.resolveSelection` in [`assets/app/js/app.js`](../../assets/app/js/app.js), `VibeMolEdit.translate` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 3 | divergent | `step` |
| `figure.export` | `VibeMolFigure.export` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 1 | divergent | `none` |
| `figure.targets` | `VibeMolFigure.targets` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 1 | divergent | `none` |
| `files.importExample` | `VibeMolEmbed.importExample` in [`assets/app/js/file-loader.js`](../../assets/app/js/file-loader.js) | 3 | divergent | `reset` |
| `files.importPubChem` | `VibeMolEmbed.importPubChem` in [`assets/app/js/file-loader.js`](../../assets/app/js/file-loader.js) | 1 | divergent | `reset` |
| `files.load` | `VibeMolEmbed.loadFiles` in [`assets/app/js/file-loader.js`](../../assets/app/js/file-loader.js) | 5 | divergent | `reset` |
| `forte2.export` | `VibeMolForte2.export` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 1 | divergent | `none` |
| `history.redo` | `VibeMolHistory.redo` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 2 | same path | `navigate` |
| `history.state` | `VibeMolHistory.state` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 0 | API-only | `none` |
| `history.undo` | `VibeMolHistory.undo` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 2 | same path | `navigate` |
| `looks.apply` | `VibeMolAppearanceLooks.applyLook` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 4 | divergent | `step` |
| `looks.list` | `VibeMolAppearanceLooks.describe` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 1 | divergent | `none` |
| `measure.add` | `VibeMolMeasure.add` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 1 | divergent | `step` |
| `measure.clear` | `VibeMolMeasure.clear` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 1 | divergent | `step` |
| `measure.configure` | `VibeMolMeasure.configure` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 2 | divergent | `step` |
| `measure.list` | `VibeMolMeasure.list` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 1 | divergent | `none` |
| `measure.remove` | `VibeMolMeasure.remove` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 1 | divergent | `step` |
| `measure.value` | `VibeMolMeasure.value` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 0 | API-only | `none` |
| `orbitals.configure` | `VibeMolOrbitals.configure` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 4 | divergent | `step` |
| `orbitals.configureGrid` | `VibeMolOrbitals.configureGrid` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 6 | divergent | `none` |
| `orbitals.hide` | `VibeMolOrbitals.hide` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 1 | divergent | `none` |
| `orbitals.list` | `VibeMolOrbitals.list` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 0 | API-only | `none` |
| `orbitals.show` | `VibeMolOrbitals.show` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 2 | divergent | `none` |
| `preset.export` | `VibeMolPreset.export` in [`assets/app/js/preset.js`](../../assets/app/js/preset.js) | 0 | API-only | `none` |
| `preset.import` | `VibeMolPreset.import` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 1 | divergent | `step` |
| `results.describe` | `VibeMolResults.describe` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 0 | API-only | `none` |
| `results.hide` | `VibeMolResults.hide` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 1 | divergent | `none` |
| `results.show` | `VibeMolResults.show` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 1 | divergent | `none` |
| `scene.activate` | `VibeMolScenes.activate` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 1 | divergent | `none` |
| `scene.list` | `VibeMolScenes.list` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 1 | divergent | `none` |
| `scene.look` | `VibeMolScenes.look` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 0 | API-only | `none` |
| `scene.setLook` | `VibeMolScenes.setLook` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 4 | divergent | `step` |
| `scene.setVisible` | `VibeMolScenes.setVisible` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 1 | divergent | `none` |
| `session.clear` | `VibeMolSession.clear` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 1 | divergent | `reset` |
| `session.export` | `VibeMolSession.exportText` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 1 | same path | `none` |
| `session.import` | `VibeMolSession.importText` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 2 | mixed | `reset` |
| `structure.export` | `VibeMolStructure.exportActiveText` in [`assets/app/js/structure-transport.js`](../../assets/app/js/structure-transport.js) | 1 | divergent | `none` |
| `surfaces.configure` | `VibeMolSurfaces.configure` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 13 | divergent | `step` |
| `surfaces.list` | `VibeMolSurfaces.list` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 1 | divergent | `none` |
| `vectors.clear` | `VibeMolVectors.clear` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 0 | API-only | `step` |
| `vectors.hide` | `vmVectorDisplay.request` in [`assets/app/js/vectors-model.js`](../../assets/app/js/vectors-model.js) | 2 | divergent | `none` |
| `vectors.list` | `VibeMolVectors.list` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 0 | API-only | `none` |
| `vectors.remove` | `VibeMolVectors.remove` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 1 | divergent | `step` |
| `vectors.setArrow` | `VibeMolVectors.setArrow` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 0 | API-only | `step` |
| `vectors.setAtoms` | `VibeMolVectors.setAtoms` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 0 | API-only | `step` |
| `vectors.show` | `vmVectorDisplay.request` in [`assets/app/js/vectors-model.js`](../../assets/app/js/vectors-model.js) | 2 | divergent | `none` |
| `vibrations.list` | `VibeMolResults.listVibrations` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 0 | API-only | `none` |
| `vibrations.reset` | `VibeMolResults.resetVibration` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 1 | divergent | `none` |
| `vibrations.set` | `VibeMolResults.setVibration` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 5 | divergent | `none` |
| `view.pose` | `VibeMolOrbitals.setPose` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 1 | divergent | `none` |
| `view.set` | `VibeMolOrbitals.setView` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 3 | divergent | `none` |
| `view.setMode` | `VibeMolOrbitals.setMode` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 12 | divergent | `none` |
| `view.snapshot` | `VibeMolOrbitals.snapshot` in [`assets/app/js/app.js`](../../assets/app/js/app.js) | 1 | divergent | `none` |

## Divergent interface and command pairs

| Source | Enclosing function | Action | Interface implementation | Command | Command implementation |
| --- | --- | --- | --- | --- | --- |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback> > buildEditAddControls > bindAddAtomOperatorCoordInput` | keydown #editAddAtomOperatorX | finalizeAddAtomOperatorSession | `build.apply` | `applyBuild` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback> > buildEditAddControls > bindAddAtomOperatorCoordInput` | keydown #editAddAtomOperatorY | finalizeAddAtomOperatorSession | `build.apply` | `applyBuild` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback> > buildEditAddControls > bindAddAtomOperatorCoordInput` | keydown #editAddAtomOperatorZ | finalizeAddAtomOperatorSession | `build.apply` | `applyBuild` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback> > buildEditAddControls > bindMoleculeOperatorInput` | keydown #editAddMoleculeOperatorRotX | commitMoleculePlacement | `build.apply` | `applyBuild` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback> > buildEditAddControls > bindMoleculeOperatorInput` | keydown #editAddMoleculeOperatorRotY | commitMoleculePlacement | `build.apply` | `applyBuild` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback> > buildEditAddControls > bindMoleculeOperatorInput` | keydown #editAddMoleculeOperatorRotZ | commitMoleculePlacement | `build.apply` | `applyBuild` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback> > buildEditAddControls > bindMoleculeOperatorInput` | keydown #editAddMoleculeOperatorX | commitMoleculePlacement | `build.apply` | `applyBuild` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback> > buildEditAddControls > bindMoleculeOperatorInput` | keydown #editAddMoleculeOperatorY | commitMoleculePlacement | `build.apply` | `applyBuild` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback> > buildEditAddControls > bindMoleculeOperatorInput` | keydown #editAddMoleculeOperatorZ | commitMoleculePlacement | `build.apply` | `applyBuild` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | blur #moldenGridPadding | applyMoldenGridSettings | `orbitals.configureGrid` | `configureProductGrid` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | blur #moldenGridStep | applyMoldenGridSettings | `orbitals.configureGrid` | `configureProductGrid` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | change #autoIsoBtn | setLayerAutoIsoEnabled | `surfaces.configure` | `configureProductSurface` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | change #iso | isoInput.oninput | `orbitals.configure` | `configureProductOrbitals` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | change #iso | isoInput.oninput | `surfaces.configure` | `configureProductSurface` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | change #negColor | editSurfaceStyle | `surfaces.configure` | `configureProductSurface` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | change #opacity | handleOpacityInput | `orbitals.configure` | `configureProductOrbitals` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | change #opacity | handleOpacityInput | `surfaces.configure` | `configureProductSurface` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | change #posColor | editSurfaceStyle | `surfaces.configure` | `configureProductSurface` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | change #schemeSelect | editSurfaceStyle | `surfaces.configure` | `configureProductSurface` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | change #surfBtn | setActiveSurfaceToggleState | `surfaces.configure` | `configureProductSurface` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | change #vibrationAmplitude | applyVibrationPanelSettings | `vibrations.set` | `setProductVibration` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | change #vibrationSpeed | applyVibrationPanelSettings | `vibrations.set` | `setProductVibration` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | change input[name="enclosedPercent"] | editSurfaceIsovalue | `surfaces.configure` | `configureProductSurface` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | click #clearBtn | clearWorkspace | `session.clear` | `clearProductSession` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | click #emptyState2cBtn | loadProductExample | `files.importExample` | `importProductExample` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | click #emptyStateMethaneBtn | loadProductExample | `files.importExample` | `importProductExample` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | click #emptyStateSampleBtn | loadSampleCube | `files.importExample` | `importProductExample` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | click #measurementsPanelBtn | sync | `measure.list` | `listProductMeasurements` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | click #modeCalculationsBtn | setMode | `view.setMode` | `setProductMode` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | click #modeDisplayBtn | setMode | `view.setMode` | `setProductMode` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | click #modeEditBtn | setMode | `edit.enter` | `enterEditApi` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | click #modeEditBtn | setMode | `view.setMode` | `setProductMode` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | click #modeMeasureBtn | setMode | `view.setMode` | `setProductMode` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | click #saveBtn | readViewportPng | `view.snapshot` | `snapshotProductView` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | click #saveStructureBtn | saveCurrentStructureToFile | `structure.export` | `exportActiveText` in [`assets/app/js/structure-transport.js`](../../assets/app/js/structure-transport.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | click #surfBtn | setActiveSurfaceToggleState | `surfaces.configure` | `configureProductSurface` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | click #vibrationModeTableBody | applyVibrationPanelSettings | `vibrations.set` | `setProductVibration` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | click #vibrationPlayBtn | applyVibrationPanelSettings | `vibrations.set` | `setProductVibration` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | click #vibrationResetBtn | resetVibrationPlayback | `vibrations.reset` | `resetProductVibration` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | click #viewReset | resetFocusedView | `view.pose` | `setProductPose` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | click <button> | choose | `looks.apply` | `applyProductLook` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | click [data-export] | compose | `figure.export` | `exportProductFigure` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | copy window | copyEditSelectionToClipboard | `edit.copySelection` | `resolveSelection` in [`assets/app/js/app.js`](../../assets/app/js/app.js), `copySelection` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | drop #drop | handleFileDrop | `files.load` | `loadFiles` in [`assets/app/js/file-loader.js`](../../assets/app/js/file-loader.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | drop #emptyState | handleFileDrop | `files.load` | `loadFiles` in [`assets/app/js/file-loader.js`](../../assets/app/js/file-loader.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | drop #emptyStateCard | handleFileDrop | `files.load` | `loadFiles` in [`assets/app/js/file-loader.js`](../../assets/app/js/file-loader.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | drop #emptyStateDropZone | handleFileDrop | `files.load` | `loadFiles` in [`assets/app/js/file-loader.js`](../../assets/app/js/file-loader.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | input #iso | isoInput.oninput | `orbitals.configure` | `configureProductOrbitals` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | input #iso | isoInput.oninput | `surfaces.configure` | `configureProductSurface` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | input #moldenGridPadding | applyMoldenGridSettings | `orbitals.configureGrid` | `configureProductGrid` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | input #moldenGridStep | applyMoldenGridSettings | `orbitals.configureGrid` | `configureProductGrid` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | input #negColor | editSurfaceStyle | `surfaces.configure` | `configureProductSurface` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | input #opacity | handleOpacityInput | `orbitals.configure` | `configureProductOrbitals` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | input #opacity | handleOpacityInput | `surfaces.configure` | `configureProductSurface` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | input #posColor | editSurfaceStyle | `surfaces.configure` | `configureProductSurface` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | keydown #moldenGridPadding | applyMoldenGridSettings | `orbitals.configureGrid` | `configureProductGrid` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | keydown #moldenGridStep | applyMoldenGridSettings | `orbitals.configureGrid` | `configureProductGrid` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | keydown keyboard | setMode | `view.setMode` | `setProductMode` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | keydown keyboard | setMode | `edit.enter` | `enterEditApi` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | keydown keyboard | setMode | `view.setMode` | `setProductMode` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | keydown keyboard | setMode | `view.setMode` | `setProductMode` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | keydown keyboard | setMode | `edit.enter` | `enterEditApi` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | keydown keyboard | setMode | `view.setMode` | `setProductMode` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | keydown keyboard | setMode | `view.setMode` | `setProductMode` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | keydown keyboard | setMode | `view.setMode` | `setProductMode` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | keydown keyboard | setMode | `edit.enter` | `enterEditApi` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | keydown keyboard | setMode | `view.setMode` | `setProductMode` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | keydown keyboard | setMode | `view.setMode` | `setProductMode` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | keydown window | finalizeAddAtomOperatorSession / commitMoleculePlacement | `build.apply` | `applyBuild` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | paste window | pasteEditClipboardSelection | `build.apply` | `applyBuild` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | pointerup #canvas | canvas Edit selection branch / handleUnifiedEditControllerPointerUp / addEditSelection | `edit.clearSelection` | `clearSelection` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | pointerup #canvas | canvas Edit selection branch / handleUnifiedEditControllerPointerUp / addEditSelection | `edit.setSelection` | `resolveSelection` in [`assets/app/js/app.js`](../../assets/app/js/app.js), `setSelection` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | pointerup #canvas | canvas Edit selection branch / handleUnifiedEditControllerPointerUp / addEditSelection | `edit.translate` | `resolveSelection` in [`assets/app/js/app.js`](../../assets/app/js/app.js), `translate` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/app.js`](../../assets/app/js/app.js) | `<callback>` | pointerup #canvas | canvas Edit selection branch / handleUnifiedEditControllerPointerUp / addEditSelection | `measure.add` | `addProductMeasurement` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/axis-gizmo.js`](../../assets/app/js/axis-gizmo.js) | `<callback> > create > <callback> > <callback>` | click <button> | setCameraAxisPreset | `view.set` | `setProductView` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/calculations-panel.js`](../../assets/app/js/calculations-panel.js) | `<callback> > create > field` | change <select> | field change handler | `calculations.configure` | `state` in [`assets/app/js/app.js`](../../assets/app/js/app.js), `configure` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/calculations-panel.js`](../../assets/app/js/calculations-panel.js) | `<callback> > create` | click [data-copy] | generate | `forte2.export` | `export` in [`assets/app/js/forte2-format.js`](../../assets/app/js/forte2-format.js) |
| [`assets/app/js/calculations-picker.js`](../../assets/app/js/calculations-picker.js) | `<callback> > create > sync` | click <button> | Calculations picker shell toggle | `calculations.selectShell` | `state` in [`assets/app/js/app.js`](../../assets/app/js/app.js), `selectShell` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/edit-ui.js`](../../assets/app/js/edit-ui.js) | `<callback> > createSelectionPositionController` | change input | commit / setSelectionPosition | `edit.translate` | `resolveSelection` in [`assets/app/js/app.js`](../../assets/app/js/app.js), `translate` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/edit-ui.js`](../../assets/app/js/edit-ui.js) | `<callback> > createSelectionPositionController` | keydown input | commit / setSelectionPosition | `edit.translate` | `resolveSelection` in [`assets/app/js/app.js`](../../assets/app/js/app.js), `translate` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/figure-panel.js`](../../assets/app/js/figure-panel.js) | `<callback> > create` | click [data-refresh] | sync | `figure.targets` | `listProductFigureTargets` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/figure-panel.js`](../../assets/app/js/figure-panel.js) | `<callback> > create` | click [data-refresh] | sync | `surfaces.list` | `listProductSurfaces` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/file-loader.js`](../../assets/app/js/file-loader.js) | `<callback> > createFileLoader > installFileInput` | change #fileInput | handleFiles | `files.load` | `loadFiles` in [`assets/app/js/file-loader.js`](../../assets/app/js/file-loader.js) |
| [`assets/app/js/file-loader.js`](../../assets/app/js/file-loader.js) | `<callback> > createFileLoader > installFileInput` | change #fileInput | handleFiles | `preset.import` | `import` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/file-loader.js`](../../assets/app/js/file-loader.js) | `<callback> > createFileLoader > installFileInput` | change #sessionFileInput | handleFiles | `session.import` | `importText` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/looks-ui.js`](../../assets/app/js/looks-ui.js) | `<callback> > createController` | change #appearanceLookPreset | choose | `looks.apply` | `applyProductLook` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/looks-ui.js`](../../assets/app/js/looks-ui.js) | `<callback> > createController` | change $('lookColorPreset') | chooseColors | `looks.apply` | `applyProductLook` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/looks-ui.js`](../../assets/app/js/looks-ui.js) | `<callback> > createController` | change $('lookPreset') | choose | `looks.apply` | `applyProductLook` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/measurements-panel.js`](../../assets/app/js/measurements-panel.js) | `<callback> > create > sync` | click <button> | remove | `measure.remove` | `removeProductMeasurement` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/measurements-panel.js`](../../assets/app/js/measurements-panel.js) | `<callback> > create` | change select | configure | `measure.configure` | `configureProductMeasurements` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/measurements-panel.js`](../../assets/app/js/measurements-panel.js) | `<callback> > create` | click action('clear') | clear | `measure.clear` | `clearProductMeasurements` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/measurements-panel.js`](../../assets/app/js/measurements-panel.js) | `<callback> > create` | click action('units') | configure | `measure.configure` | `configureProductMeasurements` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/properties-inspector.js`](../../assets/app/js/properties-inspector.js) | `<callback> > createController > <callback>` | click button | editMoleculeDisplay | `scene.setLook` | `setProductSceneLook` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/properties-inspector.js`](../../assets/app/js/properties-inspector.js) | `<callback> > createController > elementRow` | change input | editMoleculeDisplay | `scene.setLook` | `setProductSceneLook` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/properties-inspector.js`](../../assets/app/js/properties-inspector.js) | `<callback> > createController > elementRow` | click button | editMoleculeDisplay | `scene.setLook` | `setProductSceneLook` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/properties-inspector.js`](../../assets/app/js/properties-inspector.js) | `<callback> > createController` | change .vm-scene-scheme | editMoleculeDisplay | `scene.setLook` | `setProductSceneLook` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/pubchem.js`](../../assets/app/js/pubchem.js) | `<callback> > createPubChemController > bindControls` | click els.pubchemLoadBtn | loadPubChemCompound | `files.importPubChem` | `importProductPubChem` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/results-panel.js`](../../assets/app/js/results-panel.js) | `<callback> > addSwitch` | change <input> | changeProductResult | `results.hide` | `hideProductResult` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/results-panel.js`](../../assets/app/js/results-panel.js) | `<callback> > addSwitch` | change <input> | changeProductResult | `results.show` | `showProductResult` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/scene-outliner.js`](../../assets/app/js/scene-outliner.js) | `<callback> > createSceneOutliner > renderOutlinerLayer` | click <span> | orbitals group / layer visibility branch | `orbitals.hide` | `hideProductOrbitals` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/scene-outliner.js`](../../assets/app/js/scene-outliner.js) | `<callback> > createSceneOutliner > renderOutlinerLayer` | click <span> | orbitals group / layer visibility branch | `orbitals.show` | `showProductOrbitals` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/scene-outliner.js`](../../assets/app/js/scene-outliner.js) | `<callback> > createSceneOutliner > renderOutlinerVectors` | click <button> | setProductVectorVisibility | `vectors.hide` | `request` in [`assets/app/js/vectors-model.js`](../../assets/app/js/vectors-model.js) |
| [`assets/app/js/scene-outliner.js`](../../assets/app/js/scene-outliner.js) | `<callback> > createSceneOutliner > renderOutlinerVectors` | click <button> | setProductVectorVisibility | `vectors.show` | `request` in [`assets/app/js/vectors-model.js`](../../assets/app/js/vectors-model.js) |
| [`assets/app/js/scene-outliner.js`](../../assets/app/js/scene-outliner.js) | `<callback> > createSceneOutliner > renderOutlinerVectors` | click <button> | setProductVectorVisibility | `vectors.hide` | `request` in [`assets/app/js/vectors-model.js`](../../assets/app/js/vectors-model.js) |
| [`assets/app/js/scene-outliner.js`](../../assets/app/js/scene-outliner.js) | `<callback> > createSceneOutliner > renderOutlinerVectors` | click <button> | setProductVectorVisibility | `vectors.show` | `request` in [`assets/app/js/vectors-model.js`](../../assets/app/js/vectors-model.js) |
| [`assets/app/js/scene-outliner.js`](../../assets/app/js/scene-outliner.js) | `<callback> > createSceneOutliner > renderOutlinerVectors` | click <button> | removeProductVector | `vectors.remove` | `removeProductVectors` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/scene-outliner.js`](../../assets/app/js/scene-outliner.js) | `<callback> > createSceneOutliner > renderSceneOutliner` | click <div> | setSceneHeaderActive | `scene.activate` | `activateProductScene` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/scene-outliner.js`](../../assets/app/js/scene-outliner.js) | `<callback> > createSceneOutliner > renderSceneOutliner` | click <span> | renderSceneOutliner | `scene.list` | `listProductScenes` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/scene-outliner.js`](../../assets/app/js/scene-outliner.js) | `<callback> > createSceneOutliner > renderSceneOutliner` | click <span> | toggleVisibility | `scene.setVisible` | `setProductSceneVisible` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/style-studio.js`](../../assets/app/js/style-studio.js) | `<callback> > createController` | click #styleStudioBtn | sync | `looks.list` | `listProductLooks` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`assets/app/js/vibration.js`](../../assets/app/js/vibration.js) | `<callback> > createVibrationController > syncVibrationControls` | change #vibrationShowArrows | onDisplacementToggle | `vibrations.set` | `setProductVibration` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`index.html`](../../index.html) | `<markup>` | native or delegated #projectionOrthographicBtn | setProjectionMode | `view.set` | `setProductView` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`index.html`](../../index.html) | `<markup>` | native or delegated #projectionPerspectiveBtn | setProjectionMode | `view.set` | `setProductView` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |
| [`src/components/VmListPopover.js`](../../src/components/VmListPopover.js) | `<callback> > createListPopoverController` | click #moldenInspectorBody | activateMoldenOrbitalRow | `orbitals.show` | `showProductOrbitals` in [`assets/app/js/app.js`](../../assets/app/js/app.js) |

## Gaps by family

| Family | P1 | P2 | P3 |
| --- | ---: | ---: | ---: |
| calculations | 0 | 16 | 1 |
| edit | 0 | 273 | 0 |
| export | 27 | 0 | 11 |
| files | 15 | 0 | 8 |
| interface | 0 | 0 | 136 |
| looks | 72 | 0 | 10 |
| measurements | 0 | 7 | 0 |
| orbitals | 5 | 0 | 6 |
| results | 0 | 0 | 3 |
| scene | 0 | 100 | 42 |
| session | 2 | 0 | 1 |
| vibrations | 1 | 0 | 3 |
| view | 13 | 0 | 0 |

<!-- command-census: generated end -->

## Dynamic comparison

Measured on December 4, 2026 against product commit [`7664e466`](https://github.com/evangelistalab/vibemol/tree/7664e4664b572b16a60557f293849c7554fd3e7f).

The one-off browser probe measured **36 commands** and **50 interface–command pairs** using serial fresh contexts.
**5** commands landed in Edit history, **0** landed in Measurements history and **31** landed in neither.
**5** pairs had differing state readbacks and **0** differed in their Undo/Redo behavior.

The [raw measurements](command-census-dynamic.json) record the source commits, browser version, fixture hashes, modes, controls, every returned history label, and the readback differences and hashes.
The comparison keeps the actual values for generated export clocks and treats named live camera readbacks with the existing relative 1e-9 and absolute 1e-12 comparator. Other fields compare exactly.

### Undo findings for Step 6

VibeMol 0.10.24 resolves the P1 finding and all three P2 findings below and folds Looks into the same history.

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

**2026-12-17.** VibeMol 0.10.24 delivered `history.*`. VibeMol 0.10.32 covers the remaining proposals and adds `scene.list` and `scene.activate`. Like the other envelope commands, the new commands classify as divergent under the census root rule. The rule checks whether the UI reaches the public command target directly or transitively. Calling a shared internal function alone does not qualify.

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
