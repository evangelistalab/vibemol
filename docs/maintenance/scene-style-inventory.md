# Scene style inventory for 0.13.0

**Status, 2026-12-28: complete.** Scene colours shipped in 0.12.0, scene styles and sizes in 0.13.0, surfaces in 0.16.0, and backgrounds and lights in Figures in 0.17.0. This is the record of the code before 0.13.0. For today's design, see [Scene architecture](../scene-architecture.md#scene-looks-and-drawing).

Part A traces the 0.12.2 release record [`953aa87e`](https://github.com/evangelistalab/vibemol/tree/953aa87ed6b3d657967e0c851c0fc994dbb78a39). All line numbers refer to that tree under `assets/app/js/`. Each row identifies a reader by its declaration or a specific read inside a callback. The last column describes a proposal.

**335 inventory rows.** Start with the drawing and interaction paths. The later sections separate incidental calculations, shared settings and workspace controls from per-scene rendering.

- [A. Resolve the look and its dimensions](#a-resolve-the-look-and-its-dimensions) (18) · [B. Atom bodies, labels and material creation](#b-atom-bodies-labels-and-material-creation) (17) · [C. Bonds, connectors and material sharing](#c-bonds-connectors-and-material-sharing) (26) · [D. Building, updating and refreshing scenes](#d-building-updating-and-refreshing-scenes) (22)
- [E. Edit previews and ghost reuse](#e-edit-previews-and-ghost-reuse) (30) · [F. Coordination, halo and selection bounds](#f-coordination-halo-and-selection-bounds) (25) · [G. Mesh picking, hover and overlays](#g-mesh-picking-hover-and-overlays) (22)
- [H. Incidental reads during topology and diagnostics](#h-incidental-reads-during-topology-and-diagnostics) (16) · [I. Fit, Figure and Batch](#i-fit-figure-and-batch) (12) · [J. Surface finishes and shared view settings](#j-surface-finishes-and-shared-view-settings) (40)
- [K. Structure inspection, history and persistence](#k-structure-inspection-history-and-persistence) (12) · [L. Workspace Look sources and editing](#l-workspace-look-sources-and-editing) (51) · [M. Workspace component controls](#m-workspace-component-controls) (44)

**One ownership check needs care.** In `app.js:10901`, a record that matches no Structure layer may still select the active groups if it equals `volumes[currentIndex]`. The current record can be a surface record (`getSceneFocusRecord`, line 10875). The fallback alone cannot establish that the moving record owns those groups. Verify the scene, its designated Structure record and the actual group references before updating them. If ownership cannot be established, update coordinates only. This recommendation follows from reading the code. No runtime failure was reproduced in Part A.

The inventory follows each draw, update, preview or inspection boundary through the helpers that choose a size, shape, effect or material. The tables also identify the consumers of the resulting meshes and the callers that calculate radii they never use. A button that only requests a redraw inherits the redraw owner's row. Generic Three.js operations and chemistry beyond that boundary have no style decision.

- **Layer** means the Structure layer of the scene being built, including an unfocused scene. **Record** means the Structure layer belonging to the record being updated. **Target** means the Structure layer that would receive an edit. **None** means a workspace setting, a standalone preview with no destination yet, or a calculation with no drawing.
- Resolve once per owner at the boundary through `getMoleculeDisplay` and `resolveScene`. Pass that effective look or values derived from it to helpers. Keep the Stage 1 colour rules. Read copied style fields from the layer even when the saved look has changed or disappeared. Resolve each size independently.
- **Key risk** marks a material or a group of meshes that could be reused with the wrong look. **Local** marks a cache whose lifetime already isolates one draw. Sharing identical effective descriptors is safe. A connector name, a layer id or the identity of a previous material alone cannot establish equality.

## A. Resolve the look and its dimensions

The workspace starts with `appearanceState` at `app.js:39`, `moleculeStyle` at line 2872 and the two radius multipliers at lines 3271–3272. The current profile has only two connector keys. Toon and Basic can both say `basic`. The argument supplied to `getMoleculeStyleProfile(styleKey)` has no effect on its zero-argument definition.

| Owner at `953aa87e` | Current read | Scene | Proposed source |
| --- | --- | --- | --- |
| `appearance-looks.js:240` `validateSceneLook` | Admissible scene settings and colouring patch | Layer | Validate copied geometry, material, effects, style and independent scales alongside colours. Keep lighting and surface finish out. |
| `appearance-looks.js:267` `resolveScene` | Workspace rendering plus a colour overlay | Layer | Overlay the copied style and each present size on workspace defaults. Keep the colour scheme independent of style. |
| `appearance-looks.js:280` `patchSceneLook` | Existing references and element patches | Layer | Change only the requested fields. The colour path currently deletes all of appearance.rendering. Preserve sibling style fields and apply copied sizes before explicit sizes. |
| `app.js:10057` `getMoleculeDisplay` | Rendering and palette for render, preview and inspect. Preview currently substitutes focus. | Layer or Target | Add style and both workspace multipliers to the resolver inputs. Supply the actual preview target. At line 10074 infer colour provenance from colouring or colorsRef. A geometry-only patch also has appearance.rendering. |
| `app.js:3263` `getMoleculeStyleProfile` | Geometry, connector, curved multiples, highlights and aromatic palette | Layer or Target | Take geometry, effects and colouring from the same effective rendering. |
| `app.js:3582` `useStylizedMoleculeStyle` | Profile highlight flag | Layer | Read the effective effects through the profile. |
| `app.js:3590` `useKitMoleculeStyle` | Profile connector key | Record | Use the moving layer's connector. |
| `app.js:3704` `getMoleculeAtomRadiusScale` | Global atom multiplier | Layer, Target or None | Use the resolved size when drawing. Preserve the workspace getter for controls and persistence. |
| `app.js:3714` `getMoleculeBondRadiusScale` | Global bond multiplier | Layer, Target or None | Use the independent resolved bond size when drawing. |
| `app.js:4009` `getAtomRenderScaleFactor` | Main or transition-metal scale, per-element radius and atom multiplier | Layer or Target | Use one resolved geometry and atom multiplier. Keep the covalent radius as the physical reference. |
| `app.js:4024` `getRenderedBondRadius` | Default molecule style, profile bond radius and multiplier | Layer or Target | Multiply the effective profile radius by the effective bond scale. |
| `app.js:4036` `getRenderedAtomDisplayRadius` | Half the covalent radius times the atom render factor | Layer or Target | Pass the same look as the atom builder to the factor helper. |
| `app.js:4044` `getPreviewBondRadius` | Rendered bond radius | Target | Forward the destination look. |
| `app.js:4058` `getPreviewBondSegmentPlacement` | Requested or default radius, two atom radii and sphere segments | Layer or Target | Use the caller's look for both ends and the cylinder, including metal bonds in a final draw. |
| `bond-geometry.js:17` `sphereFitRadius` | Tessellation correction to a supplied radius | Layer or Target | Keep pure. Supply the layer's sphere segments. |
| `bond-geometry.js:23` `seatDepth` | Sphere radius, lateral offset and rim radius | Layer or Target | Use the caller's fitted values. |
| `bond-geometry.js:35` `fitBond` | Radii, order, sphere segments and contours | Layer or Target | Pass all inputs from the same effective profile. |
| `app.js:5222` `computeBondSegmentPlacement` | Trim lengths derived from the fit | Layer or Target | Keep placement arithmetic independent of scene selection. |

## B. Atom bodies, labels and material creation

The atom sphere has radius 0.5 before scaling. Its mesh, the bond endpoint record and every projected radius must agree. Stage 1 already supplies a look to the colour helpers.

| Owner at `953aa87e` | Current read | Scene | Proposed source |
| --- | --- | --- | --- |
| `app.js:3598` `isElementColoringEnabled` | Palette switch and element data availability | Layer or Target | Keep the caller's resolved colour switch. |
| `app.js:3858` `getActiveElementHexColor` | Overrides and fallback element colour | Layer or Target | Use the same Stage 1 map as the body material. |
| `app.js:3916` `getElementBaseColor` | Active element colour or fallback | Layer or Target | Retain the explicit look. |
| `app.js:3936` `getAtomRenderColor` | Palette, explicit swatch and element adjustments | Layer or Target | Preserve palette provenance independently of the copied connector. |
| `app.js:3983` `getBondRenderColor` | Per-end palette, swatch and element-bond switch | Layer or Target | Use the atom's resolved colouring. |
| `appearance-model.js:139` `resolvedMaterial` | Main descriptor for atoms and bonds, optional surface descriptor for surfaces | Caller | Pass effective rendering for molecules and workspace rendering for surfaces. |
| `appearance-model.js:193` `createMaterial` | Model, optical parameters, colour, gradient and vertex flags | Caller | Keep descriptor-driven construction. |
| `app.js:3536` `getToonGradientTexture` | Ramp by slot and serialized steps | Caller | Texture key already covers the input. Pass the effective descriptor's steps. |
| `app.js:4095` `createAtomMaterial` | Global atom descriptor, gradient, RGB and atomic number | Layer or Target | Accept the owner's rendering. Preserve the refresh metadata. |
| `app.js:4194` `createAtomHighlightMaterial` | Metal class selects fixed Phong parameters | Layer or Target | Caller decides whether highlights apply. Keep the elemental variant. |
| `app.js:5057` `buildAtoms` | Sphere segments, style, atom factor, hydrogen reference thickness, effects, label lift and materials | Layer | Use display.look throughout. **Local** body, highlight and label maps and outline material are created per invocation. |
| `app.js:4791` `getReadableLabelDarkenedHex` | Stroke derived from body colour | Layer | Use the layer's final atom colour. |
| `app.js:4906` `getAtomLabelText` | Symbol and optional numbering | Layer | Keep the display flag from the owning layer. |
| `app.js:4824` `makeAtomLabelTexture` | Glyph and stroke inputs | Layer | Continue passing the resolved label colours. |
| `app.js:4918` `getAtomLabelCapGeometry` | One fixed cap reused across draws | Layer | Keep unit geometry shared. Parent scale and per-label lift supply size. |
| `app.js:4950` `createAtomLabelSurfaceMaterial` | Label texture from text and colours | Layer | Use the per-build label cache. This is independent of surface finish. |
| `app.js:5170` `updateTrackedAtomLabelOrientation` | Label mesh, parent transform and camera | All visible layers | Retain per-parent billboarding and repopulate the tracking list on rebuild. |

## C. Bonds, connectors and material sharing

Use one effective profile for the two atom ends, fitted connector and every piece of a multiple bond. The molecule-wide bond cache outlives a single layer build.

| Owner at `953aa87e` | Current read | Scene | Proposed source |
| --- | --- | --- | --- |
| `app.js:5188` `buildBondAtomRecords` | Optional colours and unconditional display radius | Layer or Record | Use options.look for size as well as colour. Separate topology-only reads in section H. |
| `app.js:3808` `getDisplayedMetalBondStyle` | Chemical metadata and displayed connector category | Layer | Keep the record's metadata. Apply the look when drawing that connector. |
| `app.js:4218` `getBondMaterial` | Global descriptor, optional colouring fallback, options and ramp | Layer or Target | **Key risk** across layers. Keep the serialized tuple, supplying resolved material and colouring even for fixed-colour calls. Save reproducible options. |
| `app.js:4235` `getStylizedBondOutlineMaterial` | Outline fraction or width, then connector plus outline suffix | Layer | **Key risk** for equal connectors with different finishes or effects. Include resolved descriptor and outline inputs. |
| `app.js:4257` `getStylizedBondHighlightMaterial` | Highlight flag and constant toon:highlight key | Layer | **Key risk** for every enabled style. Include the effective descriptor and relevant effects. |
| `app.js:4280` `getAromaticRingMaterial` | Palette dash tint, bond colour and shared bond getter | Layer | **Key risk** inherited from the shared getter. Pass effective rendering with the tint. |
| `app.js:4295` `addAromaticDashedRing` | Rendered bond radius, radial segments and dash material | Layer | Thread the enclosing build's look through all ring pieces. |
| `app.js:5257` `buildBonds` | Profile, colour, outline and highlight, Kit collar scale, fitted radii, tessellation, multiple bonds and hydrogen contacts | Layer | Resolve from display.look. Pass the same profile to nested builders and material calls. |
| `app.js:5325` `addBondComponent` | Captured connector, fitted radius, collar, segment counts, colours, material and trim metadata | Layer | Close over the build's resolved values. Forward radial segments to Kit. |
| `app.js:5358` `decorateBondMesh` | Captured outline and highlight materials, fit scale | Layer | Attach the shells selected for this component. |
| `bond-geometry.js:58` `createCylinder` | Radius, segment counts and optional endpoint colours | Layer | Keep the explicit inputs from addBondComponent. |
| `app.js:4660` `createKitCollaredBondGeometry` | Shaft and end radii plus global radial segments | Layer or Record | Pass radial segments on creation and regeneration. |
| `app.js:5410` `addKitCurvedBondComponent` | Fitted seats, offset, shaft, flanges, tint and captured bond material | Layer | Use the build's geometry and descriptor for every piece. |
| `app.js:4703` `getSphereSectionAxisDistance` | Sphere and collar section radii | Layer | Keep pure geometry using the fitted radii. |
| `app.js:4722` `getCurvedConnectorSeatPoint` | Seat distance, sphere radius and lateral spread | Layer | Keep inputs from the same curved connector. |
| `app.js:4778` `isMirrorSymmetryEligible` | Endpoint radii and trims | Layer | Use the same fit for both ends. |
| `app.js:4463` `createKitFlangeGeometry` | Two radii plus global radial segments | Layer | Pass segments from the curved component's profile. |
| `app.js:4491` `createTransportTubeGeometry` | Tube dimensions and segment counts | Layer | Retain explicit shaft geometry inputs. |
| `app.js:4366` `applyBondGradient` | Endpoint colours on straight geometry | Layer or Record | Feed both colours from the same resolved records, including motion. |
| `app.js:4400` `applyTubeRingGradient` | Tube segmentation and endpoint gradient | Layer | Use the shaft's actual segments and colours. |
| `app.js:4431` `applySolidVertexColor` | Solid flange colour | Layer | Use its end's effective bond colour. |
| `app.js:5586` `resolveMetalConnectorColor` | Captured bond tint, endpoint and metal colours | Layer | Use colouring from display.look. |
| `app.js:5596` `addMetalStyledBond` | Trimmed placement, radii and tint for solid or dashed metal bonds | Layer | Pass the build look even to the shared preview placement helper. |
| `app.js:19882` `createWorldSegmentBondMesh` | Profile segments and shared material when useAppearance is true | Layer or Target | Pass the metal owner's look. Keep the halo's fixed cue material for the false branch. |
| `app.js:19911` `createWorldSegmentBondInstances` | Global radial segments, instance colour choice and shared bond finish | Layer | Pass the effective profile with the existing colouring. |
| `hydrogen-bonds.js:92` `updateGraphics` | Caller-supplied material for an instanced contact mesh | Layer or Record | **Local** to the group. An existing mesh with enough capacity retains its material. Refresh it on descriptor changes and supply the resolved finish on allocation. |

## D. Building, updating and refreshing scenes

A volume index can denote a surface source. Match its scene and verify the Structure record before using the active groups. In particular, `applyAtomCoordinateFrame` already delegates the fallback to `getMoleculeRenderTargetsForRecord`. A matched layer with no groups yields no meshes. The compatibility fallback applies only to an unmatched current record.

| Owner at `953aa87e` | Current read | Scene | Proposed source |
| --- | --- | --- | --- |
| `app.js:33103` `rebuildScene` | Visible scenes, molecule records and surface materials | Each visible layer | Retain the loop over graph scenes. Resolve per moleculeLayer even when asActive is false. |
| `app.js:33027` `applyPostGeometry` | Display shared by atom and bond builds | Layer | Resolve at this boundary. Retain group references on the owning layer. |
| `app.js:10901` `getMoleculeRenderTargetsForRecord` | Layer by record identity, then active groups if unmatched and current | Record | Check the graph's current moleculeRecord and group identity before taking the fallback. Do not borrow the focused style or move its atoms for a different record. |
| `app.js:6650` `applyAtomCoordinateFrame` | Record or volume lookup, atom meshes, dynamic rebuild or bond update | Record | Propagate the matched owner in either branch. Still update hidden coordinates without touching another layer's groups. |
| `app.js:5743` `updateBondsInPlace` | Kit decision, atom records, contact finish, stored fit and Kit regeneration | Record | Resolve on targets.layer. Reuse its radii and segments. Pass the record through metal, dynamic, aromatic and curved rebuilds. |
| `app.js:5866` `rebuildBondsFromAtoms` | Previous group, display, visibility, rebuilt bonds and guides | Record | Use the verified target for removal and replacement. Keep selection guides tied to their own selection. |
| `trajectory-playback.js:131` `applyTrajectoryFrameForInfo` | Frame and info.record passed to coordinate update | Record | Retain the explicit record, including synchronized playback. |
| `vibration.js:432` `syncVibrationControls` | Equilibrium frame restore at line 489 | Record | Keep info.record through the frame call. |
| `vibration.js:554` `restoreActiveVibrationEquilibrium` | Equilibrium coordinates and record | Record | Resolve at frame application. |
| `vibration.js:565` `applyActiveVibrationPhase` | Displacement frame and record | Record | Resolve at frame application for the actual vibrating scene. |
| `vibration.js:396` `refreshDisplacementArrows` | Molecule rebuild on arrow change | All visible layers | Use the full per-layer rebuild. Arrow settings remain separate. |
| `edit-transform.js:110` `applyRotateQuaternion` | Bond update after rotating atoms | Target | Use the edited record for the in-place pass. |
| `edit-transform.js:145` `setSelectionPosition` | Bond reconstruction after translation | Target | Rebuild from the edited record. |
| `edit-transform.js:235` `updateMoveDrag` | Bond rebuild during a drag | Target | Keep the drag's record and group paired. |
| `app.js:26070` `updateTransformDragFromEvent` | In-place bonds and selection guides | Target | Use the edited layer for both. |
| `app.js:11586` `setMode` | Bond rebuild and selection guide update during mode changes | Target | Retain current record ownership through the existing helpers. |
| `app.js:35103` `refreshProductVectorDisplay` | Rebuild of visible molecules | All visible layers | Keep vector visibility independent. Resolve each structure on rebuild. |
| `app.js:3404` `clearSceneMeshes` | Shared bond cache, render groups and tracked resources | All layers | Clear group references and dispose the shared cache once across the redraw. |
| `app.js:28859` `refreshAppearanceMaterials` | Surface filter by layer, molecule refresh by old RGB, Z, options and material identity | All visible layers | **Key risk** in replacements.get(old) at lines 28862–28876. Visit each layer's groups, partition replacements by effective descriptor and inputs, then dispose only unreferenced materials. |
| `app.js:28886` `rebuildAppearanceMolecules` | Global cache disposal and all visible molecule groups | All visible layers | Retain per-layer applyPostGeometry. Refresh label tracks, contacts, halos and guides without fitting. |
| `app.js:28911` `finishLookChange` | Choice of full rebuild or material refresh, plus live preview refresh | All visible layers and Target | Resolve each layer even on a material-only edit. Refresh previews from their own destinations. |
| `app.js:12665` `setMoleculeStyle` | Workspace legacy style and dependent preview rebuilds | None, then Target | Keep the setter global. Re-resolve previews after changing the default. |

## E. Edit previews and ghost reuse

Trace the operation that would commit the preview. `edit-state.js:333` returns the existing current record if there is one and creates a record otherwise. `edit-placement.js:493,924,955` use that rule for a molecule, an atom and an attached fragment. Hovering over empty canvas does not imply a new structure. Inspect the prospective destination without invoking a record-creating function while hovering. A pending placement has no independently stored destination. Resolve from the current commit target again on redraw.

| Owner at `953aa87e` | Current read | Scene | Proposed source |
| --- | --- | --- | --- |
| `app.js:4105` `applyGhostPreviewMaterialOpacity` | Mutates the supplied preview material | Target or None | Apply opacity after constructing or cloning a private material. |
| `app.js:4121` `createGhostAtomPreviewMaterial` | Normal atom finish and ghost opacity | Target or None | Pass the destination rendering into the atom factory. |
| `appearance-model.js:229` `cloneMaterial` | Base material and shader compilation hooks | Target or source mesh | Clone only after resolving the source, including transparent ghost bonds. |
| `app.js:4127` `createGhostBondPreviewMaterial` | Shared bond material cloned for opacity | Target or None | Resolve the descriptor before the cache lookup. Keep the clone private. |
| `app.js:4136` `syncGhostAtomPreviewMeshMaterial` | Connector, global rendering, Z, colour and opacity | Target or None | **Key risk** for identical colours and different finishes. Key by resolved rendering and atom inputs. |
| `app.js:4164` `syncGhostBondPreviewMeshMaterial` | Connector, global rendering, colouring and opacity | Target or None | **Key risk** for equal colours. Use the same effective descriptor as the clone source. |
| `app.js:16372` `renderAutoHydrogenPreview` | Record-based colour, global H radius, ghost material and fitted parent bond | Record | Extend the existing record lookup to H size, finish and trim. Keep the guide's own tint. |
| `app.js:16434` `ensureGestureVoidPreviewMesh` | Focus colour and cached ghost sphere | Target or None | Resolve for the prospective atom destination. Refresh the reused mesh on look changes. |
| `app.js:16448` `showGestureVoidPlacementPreview` | Atom radius or dispatch to a catalog ghost | Target or None | Choose the record that would receive the atom or template before sizing. |
| `app.js:16474` `refreshGestureVoidPreviewForLoadedElement` | Reused atom material and radius | Target or None | Repeat the same destination lookup for the new element. |
| `app.js:16482` `refreshActiveAddPreview` | Template or grow refresh by current intent | Target or None | Forward the applicable destination to the active branch. |
| `app.js:16597` `ensureAddGrowPreviewMeshes` | Focus colour and two reusable ghost materials | Target | Use the anchor record for both signatures and construction. |
| `app.js:16625` `updateAddGrowPreviewMeshes` | New atom radius and endpoint trim | Target | Use the anchor's look when sizing both pieces. |
| `app.js:16651` `updateAddGrowTargetBondPreview` | Target connector placement and reused preview bond | Target | Use the host structure for both endpoints. |
| `edit-tools.js:236` `setEditAddMode` | Injected refresh of an active grow preview | Target | Use the current anchor when re-entering the grow path. |
| `app.js:16778` `refreshActiveAddGrowPreview` | Recomputes the current grow preview | Target | Route refresh through the active anchor's owner. |
| `app.js:16797` `updateAddGrowPreviewFromEvent` | Pointer-based grow placement | Target | Propagate the anchor volume to the shared placement path. |
| `app.js:16821` `updateAddGrowPreviewFromWorldPos` | World-position grow placement | Target | Use the same anchor record as pointer placement. |
| `app.js:16837` `updateGrowPlacementPreview` | Volume, attachment and derived atom and bond previews | Target | Resolve at the volume boundary and pass through to both meshes. |
| `app.js:25277` `updateGestureGrowDrag` | Target bond preview during a gesture | Target | Keep the drag's owner when switching between targets. |
| `app.js:16934` `rebuildCatalogTemplatePreviewMeshes` | Optional look or focus, segment counts, two radii, trims and ghost finishes | Target or None | Use the prospective destination for the entire template. Keep geometry reuse local to this build. |
| `app.js:16980` `rebuildMoleculePlacementPreviewMeshes` | Template builder and transform | Target or None | Read the destination used by commitMoleculePlacement. Use workspace defaults for a new record. |
| `edit-placement.js:333` `startMoleculePlacementAtWorld` | Template placement and injected mesh builder | Target or None | Resolve against the current destination, including a fragment placed in space. |
| `app.js:17017` `catalogVoidPreview.resumeIfCurrent` | Resumes existing template through showAtWorld | Target or None | Re-evaluate the key against the current destination. |
| `app.js:17033` `catalogVoidPreview.showAtEvent` | Template kind, point and showAtWorld | Target or None | Preserve the prospective destination through delegation. |
| `app.js:17052` `catalogVoidPreview.refresh` | Redisplay of a visible template | Target or None | Recompute resolved inputs before reuse. |
| `app.js:17055` `catalogVoidPreview.showAtWorld` | Template id, layer id, colour fields, connector key and opacity | Target or None | **Key risk** on same-layer style or size edits. Include resolved geometry, material, effects and both scales with existing colour inputs. |
| `edit-placement.js:575` `startFuseRingPlacementFromBondHit` | Host bond, saved record and preview rebuild | Target | Keep the captured host as the owner. |
| `edit-placement.js:612` `updateFuseRingPlacementRotationFromEvent` | Repeat rebuild of a pending fuse | Target | Retain that same stored record. |
| `app.js:17254` `rebuildFuseRingPreviewMeshes` | Focus look, profile, sphere and cylinder segments, atom size, bond trim and ghost finish | Target | Use addFusePreviewState.record as commitFuseRingPlacement does. Keep fixed guide tint separate. |

## F. Coordination, halo and selection bounds

Use the same record for world position, projected size and the mesh that receives a click. Fixed pixel padding, open-site markers and helper colours are separate from molecular radii.

| Owner at `953aa87e` | Current read | Scene | Proposed source |
| --- | --- | --- | --- |
| `app.js:19846` `createCoordinationCuePreviewAtomGroup` | Focus colour, ghost finish, radius and fixed highlight | Target | Take the selected atom's effective look with the caller's thumbnail radius. Keep cue decoration separate. |
| `app.js:19862` `createCoordinationCuePreviewBond` | Supplied radius and fixed cue material | Target | Keep the schematic cue dimensions and finish local to the thumbnail. |
| `app.js:19983` `renderSelectionCoordinationCuePreviewCanvases` | Clamped centre radius from the displayed atom and preview helpers | Target | Resolve the selected atom once per set of previews. Keep thumbnail camera and lights local. |
| `app.js:20132` `renderSelectionCoordinationCuePopover` | Caches canvases by charge, atom index, Z, geometry and choices | Target | **Key risk** in selectionCoordinationCuePopoverRenderKey. Include the layer and resolved inputs or explicitly invalidate on a look change. |
| `app.js:20870` `renderEditHaloGhostPreview` | Ghost state, cached layer and colours, sphere and bond segments, ghost material, trim and H shell | Target | **Key risk** in editHaloGhostRenderKey. Include the anchor's resolved style and scales, even when its id and colours persist. |
| `app.js:20760` `pickEditHaloGhostHit` | Ray intersection with built ghost geometry | Target | Pick the refreshed preview group for the anchor. |
| `app.js:20807` `pickEditHaloReplaceTargetHit` | Shell hit and fallback projected H radius | Target | Resolve the anchor layer's H radius for the fallback. Keep hit padding. |
| `app.js:20853` `updateEditHaloPreviewHoverState` | Replacement hit through the halo picker | Target | Use the owner of the current halo. |
| `app.js:21032` `handleAtomManipulationControllerPointerDown` | Replacement hit on pointer down | Target | Use the same halo owner as hover. |
| `app.js:21174` `commitAtomAtHaloGhost` | Replacement hit at commit | Target | Use the destination of the selected ghost. |
| `app.js:21191` `handleFragmentIntentControllerPointerDown` | Replacement hit for fragment attachment | Target | Use the selected host atom's layer. |
| `app.js:20330` `getEditSelectionClientBounds` | Projected mesh or coordinate, atom radius plus 0.08 Å | Target or Record | Use the group belonging to vol and the same resolved atom radius with or without a mesh. |
| `app.js:20362` `getBondCenterSelectionClientBounds` | Projected endpoints, atom radii and midpoint fallback | Target | Use both ends from the selected bond's structure. |
| `app.js:20404` `getEditHaloGhostClientBounds` | Open-site marker and scaled H replacement extent | Target | Use the anchor layer for H. Preserve fixed site extent. |
| `app.js:20557` `renderEditSelectionTranslateCue` | Union of selection, bond centre and halo rectangles | Target | Pass the selected record to all three bounds readers. |
| `app.js:2410` `measurementRecord` | Focused or active molecule record, with current record fallback | Record | Use this record to bind Calculations bounds to the measured molecule. |
| `app.js:12504` `calculationsPicker.getSelectionBounds` | World-transformed bounds via measurementRecord | Record | Pair that record's volume with its layer and group. |
| `calculations-picker.js:18` `reposition` | Selection rectangle supplied by the picker dependency | Record | Use the updated rectangle with existing placement rules. |
| `app.js:23192` `updateTransformSelectionGuides` | Mean displayed radius of selected atoms sets pivot size | Target | Compute with the selected volume's resolved scales. |
| `app.js:23100` `addTransformGuideSphere` | Radius supplied by the guide owner | Target | Keep the explicit radius and helper material. |
| `app.js:23022` `setTransformSelection` | Refresh of guide dimensions | Target | Use the newly selected atoms' structure. |
| `app.js:23036` `clearTransformSelection` | Refresh or removal of guides | Target | Keep refresh scoped to the edited record. |
| `app.js:15656` `clearTransformState` | Guide update while leaving a transform | Target | Resolve against the surviving selection. |
| `app.js:24337` `pickSelectedAtomDragFallback` | Displayed atom radius projected into the pointer hit area | Target | Use the selected atom's layer even when the direct ray missed. |
| `app.js:24361` `pickGestureAtom` | Direct hit followed by selected-atom fallback | Target | Keep ray and projected radius on the same group. |

## G. Mesh picking, hover and overlays

These consumers use the already styled groups, carrier metadata or projected geometry. They need the correct group and current geometry revision. They do not need a second style lookup.

| Owner at `953aa87e` | Current read | Scene | Proposed source |
| --- | --- | --- | --- |
| `app.js:24539` `getMoleculePickKey` | Group identity, bond pick revision, transforms and pointer | Target | Rebuild groups or invalidate the pick on shape changes. |
| `app.js:24563` `pickMoleculeHitUncached` | Nearest atom or bond and displayed-span fallback | Target | Keep the active hit groups paired with their owner. |
| `app.js:24324` `pickAtom` | Atom selection from the shared hit | Target | Use the rebuilt atom group. |
| `app.js:24333` `pickAtomHit` | Cached atom intersection | Target | Retain owner and revision through the shared hit. |
| `app.js:24551` `pickBondHit` | Cached bond intersection | Target | Retain the current bond group and revision. |
| `app.js:24582` `pickBondHitUncached` | Physical bond, composite and instance hits | Target | Keep carrier metadata on the scene's actual segments. |
| `app.js:24424` `getBondCarrierObject` | Parent carrier of a picked piece | Target | Use the owning composite for Kit and grouped pieces. |
| `app.js:24433` `classifyBondHitSection` | Position along the carrier's interaction span | Target | Use the same volume and fitted carrier. |
| `app.js:24451` `getBondCarrierInteractionSegment` | Endpoint or displayed-segment geometry | Target | Keep the current record aligned with the carrier. |
| `app.js:24470` `pickBondHitFromDisplayedSpan` | Screen-space segment and pixel capture radius | Target | Use the refreshed carrier geometry. Retain the pixel tolerance. |
| `app.js:22864` `getBondInteractionContext` | Plane data cached by bond group, volume and pick revision | Target | Retain the owning group's identity when computing component offsets. |
| `app.js:22843` `getBondCarrierDisplayedSegment` | Transformed visual endpoints for the bond | Target | Use stored shape and trims from this layer's build. |
| `app.js:18872` `ensureSelectHalo` | Parent sphere scale and halo dimensions | Target or Record | Use the atom's own mesh and keep the overlay thickness rule. |
| `app.js:18904` `updateSelectedHalos` | Selected atoms on the active group | Target or Record | Regenerate on the selected structure's replacement meshes. |
| `app.js:23818` `setHover` | Sphere geometry radius and scale | Target | Follow the hit mesh's actual scale. |
| `app.js:22638` `buildBondOverlayClone` | Cloned carrier geometry and radial scale | Target | Build from the selected styled carrier. |
| `app.js:22730` `buildBondSectionOverlayForMesh` | Straight carrier geometry for sectional highlighting | Target | Retain fitted mesh geometry and local offsets. |
| `app.js:22786` `buildBondSectionOverlayForGroup` | Composite carrier and volume geometry | Target | Use the matching record and styled group. |
| `app.js:22901` `ensureBondOverlay` | Cached overlay on the carrier | Target | Keep carrier-local reuse. Rebuild when the underlying geometry changes. |
| `app.js:23054` `updateTransformBondSelectionHalos` | Current bond carriers for selection feedback | Target | Refresh from the edited group. |
| `app.js:23072` `updateBondCenterSelectionOverlay` | Bond-centre selection on current carriers | Target | Use that structure's generated pieces. |
| `app.js:23868` `setBondHover` | Hovered bond or section overlay | Target | Follow the actual hit carrier. |

## H. Incidental reads during topology and diagnostics

`buildBondAtomRecords` at `app.js:5188` computes `displayRadius` even with `includeRenderColor: false`. None of the following consumers needs it. Avoid calculating a display radius for these requests. Do not infer this solely from the colour flag, since the moving bond path also disables colour generation.

| Owner at `953aa87e` | Current read | Scene | Proposed source |
| --- | --- | --- | --- |
| `app.js:13087` `buildPerceivedBondRecords` | Fallback atom records for perception | None | Use positions and chemical data. |
| `app.js:13110` `inferVolumeBonds` | Atom records for inference | None | Keep inference independent of style. |
| `app.js:13230` `getVolumeBondEdges` | Fallback records for edge discovery | None | Use chemical records when none were provided. |
| `app.js:14392` `findAnchorReplaceableHydrogen` | Records for anchor neighbours | None | Use host topology. |
| `app.js:14430` `resolveFragmentAnchorPlacementHit` | Records for attachment choice | None | Keep the host graph separate from ghost dimensions. |
| `app.js:14658` `cleanupTransformedBondLengths` | Records for physical lengths | None | Use coordinates and bond rules. |
| `app.js:14815` `evaluateBuilderPlacementWarnings` | Records for structural warnings | None | Keep physical checks independent of scale. |
| `app.js:15008` `getEditAddNeighborDirections` | Bonded neighbours and directions | None | Use positions. |
| `app.js:15075` `getMoleculeComponentIndices` | Component connectivity | None | Use adjacency. |
| `app.js:15113` `getBondSideComponentIndices` | Connectivity after splitting a bond | None | Use adjacency. |
| `app.js:15280` `resolveTransformBondReferenceArm` | Neighbours for a reference arm | None | Use structural positions. |
| `app.js:24380` `resolveGestureGrowDragAnchorIndex` | Host graph for grow gestures | None | Use topology to choose an anchor. Size the ghost later. |
| `app.js:24712` `collectHydrogenAdjustmentEnvironment` | Bond environment for automatic H | None | Keep valence independent of display. |
| `app.js:25150` `resolveGestureTerminalHydrogenReplacement` | Terminal hydrogen neighbours | None | Use connectivity. |
| `app.js:25926` `countSelectedAtomComponents` | Selected subgraph | None | Count components from edges. |
| `app.js:29436` `getBondCarrierSnapshots` | Optional atom records for end-to-atom cap distances plus actual mesh data | Target | Use positions for the probe and carrier metadata for the drawn fit. |

## I. Fit, Figure and Batch

Bounds already include the visible layer groups outside the focused scene. A style or size edit needs fresh geometry for the next requested fit and the same camera pose immediately after the edit.

| Owner at `953aa87e` | Current read | Scene | Proposed source |
| --- | --- | --- | --- |
| `app.js:6449` `collectVisibleSceneBounds` | Content and atom boxes from meshes, active groups and other renderable layers | All visible layers | Measure the actual rebuilt groups, including an unfocused sole visible structure. |
| `app.js:6516` `computeSceneFitCenter` | Centre from visible bounds | All visible layers | Use the same collected boxes. |
| `app.js:6532` `computeSceneFitGeometry` | Bounds, centre, aspect and field of view | All visible layers | Keep projection math independent of the style. |
| `app.js:6579` `fitCameraToScene` | Bounds and computed fit | All visible layers | Keep explicit fit triggers. Do not fit on a style edit. |
| `scene-export.js:26` `activateTarget` | Scene and layer visibility for one export target | Panel layer | Use the target's scene to locate its Structure layer, even for a surface panel. |
| `scene-export.js:53` `exportTargets` | Per-target activation, render, capture and restoration | Panel layer | Retain the graph owner across each draw. |
| `app.js:33262` `batchBtn.onclick` | Activates each target and rebuilds, then restores and rebuilds the original graph | Panel layer | Resolve the activated scene on each pass. Preserve all copied layer settings. |
| `figure-composer.js:76` `compose` | Per-panel activation, rebuild, bounds and pixels | Panel layer | Use the same layer look on bounds and capture passes under both sharedLook values. |
| `app.js:33341` `activateFigureTarget` | Surface iso and shared opacity and colour overrides on a cube-like target | Panel layer | Keep sharedLook limited to surface fields. Use the target scene for molecule styling. |
| `app.js:33368` `rebuildFigureScene` | Normal scene rebuild for the temporary target | Panel layer | Resolve the panel's structure via applyPostGeometry. |
| `app.js:33374` `renderFigurePixels` | Already built meshes and common post-processing | Panel layer | Render the resolved geometry under the shared view. |
| `app.js:33434` `Figure restoreApp` | Restores temporary target state and the previous view | Restored layers | Redraw the original structures from their own layers. |

## J. Surface finishes and shared view settings

Surfaces use the workspace’s `surfaceMaterial` when present and its main material otherwise. `getSurfaceMaterialDescriptor` takes no parameter even where callers pass a layer. Surface colour, opacity, overrides and legacy preset tags have separate storage. `getAllLookLayers` at `app.js:28761` filters for cube-like layers, so it cannot enumerate the molecule owners for material refresh.

| Owner at `953aa87e` | Current read | Scene | Proposed source |
| --- | --- | --- | --- |
| `app.js:3504` `applyMoleculeStyleLighting` | Workspace lighting and renderer settings | None | Retain a single view lighting setup. |
| `app.js:3925` `getMoleculeFogDepth` | Common fog depth | None | Keep view-wide. |
| `app.js:1996` `updateSceneShadowBounds` | Visible geometry for shared shadow bounds | All visible layers | Use current styled meshes in one view. |
| `app.js:27292` `applyShadowParticipation` | Shared shadow policy on groups | None | Apply to all rebuilt groups. |
| `app.js:27311` `applySurfaceShadowParticipation` | Surface shadow flags | None | Keep the shared light and surface policy. |
| `app.js:5947` `getSurfaceMaterialDescriptor` | Surface or fallback main descriptor | None | Always resolve against workspace rendering. |
| `app.js:3574` `useToonSurfaceStyle` | Surface descriptor model | None | Use the workspace surface descriptor. |
| `app.js:5948` `createSurfaceMaterial` | Descriptor, surface ramp, colour, opacity and material tag | None | Keep the workspace finish with supplied surface inputs. |
| `app.js:5958` `createIsoMaterial` | Positive or negative surface colour and finish | None | Use the cube layer's colours and workspace material. |
| `app.js:5962` `createIsoMaterial2C` | Phase vertex colours and surface finish | None | Retain the surface descriptor. |
| `app.js:32844` `renderTwoComponentSurfaces` | Phase surface materials | None | Use createIsoMaterial2C for each surface. |
| `app.js:6045` `getSurfacePresetValue` | Clamped numerical parameter of the surface descriptor | None | Keep workspace descriptor lookup. |
| `app.js:6053` `getSurfaceRoughnessValue` | Roughness via getSurfacePresetValue | None | Leave the surface readback independent. |
| `app.js:6061` `getSurfaceMetalnessValue` | Metalness via getSurfacePresetValue | None | Use the surface readback. |
| `app.js:6069` `getSurfaceReflectivityValue` | Reflectivity via getSurfacePresetValue | None | Use the surface readback. |
| `app.js:6077` `getSurfaceEmissiveIntensityValue` | Emission via getSurfacePresetValue | None | Use the surface readback. |
| `app.js:6121` `cloneMeshMaterialForWboit` | Rendered source material for transparency passes | Source mesh | Clone the correct surface or mesh material. |
| `app.js:6353` `syncWboitMeshPassMaterial` | Optical parameters from the source material | Source mesh | Keep pass uniforms tied to the source. |
| `app.js:6389` `ensureWboitRenderablePassMaterials` | Per-renderable pair cached by source identity | Source mesh | Safe per renderable when refresh invalidates replaced sources. |
| `app.js:9980` `getSurfaceDefaultsForNewLayer` | Initial material and preset tag | None | Clone the workspace surface descriptor. |
| `app.js:10314` `copyCubeLayerAppearance` | Surface settings and descriptor copy | None | Keep the copied cube settings separate. |
| `scene-sources.js:10` `appearanceFromState` | Injected surface defaults merged with record state | None | Use workspace surface defaults for missing fields. |
| `scene-sources.js:36` `addOrbital` | Stored orbital settings with default fill | None | Keep the orbital descriptor separate from molecular style. |
| `scene-sources.js:51` `reconcile` | Source layer appearance and designated molecule record | Each scene | Preserve the Structure layer as the molecule owner. Apply surface defaults only to cube layers. |
| `app.js:10573` `makeCopiedCubeLayerProps` | Surface appearance and defaults for a copy | None | Keep the source surface appearance. |
| `app.js:10604` `duplicateLayerBlockToScene` | Cloned cube settings and defaults | None | Use the cube path even across scenes. |
| `app.js:10697` `duplicateCubeLayer` | Source surface appearance and defaults | None | Retain surface semantics at the destination. |
| `scene-outliner.js:1239` `saveCombinedLayerFromPopover` | First operand's appearance or cube defaults | None | Keep the arithmetic layer on the surface path. |
| `app.js:12490` `calculationsRenderer.createMaterial` | MINAO surface colour and finish | None | Retain the workspace surface factory. |
| `minao-renderer.js:69` `sync` | Injected sign-specific material factory | None | Preserve the calculation's geometry and surface finish. |
| `app.js:12507` `syncCalculations` | Selection and workspace material in the redraw signature | None | Keep MINAO surfaces on the workspace path. Resolve atom bounds separately. |
| `app.js:19547` `renderSymmetryAxisElement` | Guide surface material | None | Use the existing workspace surface finish for the guide. |
| `app.js:26957` `syncSurfaceMaterialControlState` | Physical versus Toon surface controls | None | Keep surface mode and workspace material. |
| `app.js:27218` `applySurfaceControlsToActiveCubeLayerFromUi` | Material copied into the active cube layer | None | Keep surface controls independent of Structure look. |
| `app.js:28809` `refreshSurfaceStyle` | Surface-only refresh for a set of cube layers | None | Retain the existing surface filter. |
| `app.js:32185` `persistActiveCubeLayerState` | Surface material stored with a record | None | Keep cube-layer persistence separate. |
| `app.js:33248` `updateOpacityAndColors` | Surface material refresh | None | Keep the refresh limited to the requested surface inputs. |
| `app.js:29169` `getSceneGraphSnapshot` | Plain molecule flags and cloned cube descriptor at line 29195 | None | Retain the plain display path. Use the cube descriptor on cube layers only. |
| `app.js:29271` `getWboitSnapshot` | Surface parameters and legacy preset | None | Keep the workspace surface readback. |
| `app.js:29416` `getLookMaterialSnapshot` | Traversed meshes and material targets | Owner of each mesh | Observe the actual materials after each per-layer refresh. |

## K. Structure inspection, history and persistence

Inspect each selected layer separately. A saved reference identifies the source of a copy. Only the inspector and readback need to compare it with the current library. No live library lookup is required to draw a restored session.

| Owner at `953aa87e` | Current read | Scene | Proposed source |
| --- | --- | --- | --- |
| `properties-inspector.js:166` `syncSceneLook` | Inspected look per selected Structure layer | Selected layers | Extend the existing map to resolved style and effective sizes, preserving mixed values. |
| `app.js:10100` `editMoleculeDisplay` | Per-layer patch, equality check and redraw | Selected layers | Prepare each complete patch before applying the selection in one history step. |
| `app.js:34259` `readProductSceneLook` | Inspected display by scene key | Layer | Use the addressed scene's moleculeLayerId, including when hidden. |
| `app.js:34271` `setProductSceneLook` | Patch and readback on the addressed layer | Layer | Use the same layer for validation, edit and resolved readback. |
| `app.js:28709` `resetSceneDisplayOptions` | Clears per-layer display flags and sceneLook | Each layer | Preserve the reset boundary. Subsequent draws inherit workspace values. |
| `app.js:29047` `captureLookUndo` | Workspace settings, each Structure display and sceneLook, plus cube fields | Each layer | Keep raw copies so inherited values remain absent. Keep the surface snapshot at line 29061 separate. |
| `app.js:29066` `restoreLookUndo` | Stored workspace and layer settings with identity guard | Each layer | Restore the original owner and re-resolve all visible structures. |
| `app.js:33549` `getSessionState` | Graph plus workspace preset | Each layer | Keep the snapshot split between graph and defaults. |
| `session.js:91` `capture` | Layer keys including sceneLook, with empty-copy pruning at line 134 | Each layer | Keep copied fields and provenance on the structure. Preserve omission on older sessions. |
| `session-format.js:152` `validate` | Layer sceneLook at line 238 and workspace descriptor at line 303 | Each layer and None | Validate each patch independently of available saved looks and normalize the global preset separately. |
| `session.js:188` `hydrate` | Layer data reconstructed from the session | Each layer | Keep the stored patch with its Structure layer. |
| `app.js:33555` `applySessionState` | Nested install resets global rendering, applies saved preset and restores the graph | Each restored layer | Resolve copies after graph restoration. Use the same route on rollback. |

## L. Workspace Look sources and editing

These are readers of the defaults, saved settings and recipes. A change here can refresh all visible layers. Each layer still decides which fields it inherits. The editor's repeated control registrations are identified by the field or callback they read.

| Owner at `953aa87e` | Current read | Scene | Proposed source |
| --- | --- | --- | --- |
| `appearance-model.js:55` `legacy` | Legacy style to geometry, effects, lighting and material | None | Use for workspace defaults and constructing recipes. |
| `appearance-model.js:82` `normalize` | Geometry, effects, material and optional surface finish | None | Keep full rendering validation for defaults. Validate copied components without importing excluded fields. |
| `appearance-model.js:114` `fromLegacy` | Legacy molecule style and material settings | None | Keep legacy preset conversion global. |
| `appearance-model.js:17` `validateMaterial` | Descriptor constraints | None | Reuse descriptor validation independently of focus. |
| `appearance-model.js:140` `patchMaterial` | Partial changes over the existing finish | None | Keep workspace editing separate from copied values. |
| `appearance-model.js:152` `materialParameters` | Active model fields | None | Drive workspace controls from their descriptor. |
| `appearance-model.js:170` `materialEqual` | Effective descriptor comparison | None | Compare like descriptors for recipe state. |
| `appearance-looks.js:98` `settings` | Known keys, both scales and normalized rendering | None | Keep workspace Look validation. Select only permitted fields for a copy. |
| `appearance-looks.js:112` `studioRecipe` | Built-in shape, finish and outline construction | None | Use the recipe's stored values at selection time. |
| `appearance-looks.js:138` `builtins` | Legacy and studio Look settings | None | Keep as copy sources. |
| `appearance-looks.js:166` `materialCatalog` | Material and optional surface finish of each built-in | None | Keep both for workspace recipes. |
| `appearance-looks.js:183` `materialRecipe` | Cloned pair of descriptors | None | Keep the pair in the workspace. A structure style copies only the main finish. |
| `appearance-looks.js:188` `normalizeLook` | Saved Look settings | None | Validate the source before copying. |
| `appearance-looks.js:198` `equal` | Rendering comparison with material-aware equality | None | Retain workspace comparison semantics. |
| `appearance-looks.js:218` `styleEqual` | Style comparison with colour differences removed | None | For scene provenance compare only the copied fields. |
| `appearance-looks.js:219` `baseline` | Combines style and colour settings | None | Keep workspace reference composition. |
| `appearance-looks.js:328` `migrate` | Matches legacy live settings to library styles | None | Leave old workspace migration independent of layer copies. |
| `appearance-looks.js:343` `project` | Reference baseline and modified flags | None | Keep workspace readback distinct from layer provenance. |
| `appearance-looks.js:359` `exportLook` | Normalized named Look and colour settings | None | Preserve workspace Look export. |
| `appearance-looks.js:366` `importLook` | Imported named Look settings | None | Keep library import independent of stored scene copies. |
| `app.js:27007` `syncMoleculeFeatureControlsState` | Atom and bond slider values | None | Show workspace multipliers. |
| `app.js:27022` `syncMoleculeStyleChipState` | Global moleculeStyle | None | Show the workspace choice. |
| `app.js:27336` `bindAppearanceNumber` | Injected size getters at lines 27490 and 27491 | None | Keep bindings to workspace sizes. |
| `app.js:27490` `bindAppearanceNumber atom registration` | Atom scale getter | None | Wire the existing workspace getter. |
| `app.js:27491` `bindAppearanceNumber bond registration` | Bond scale getter | None | Wire the existing workspace getter. |
| `app.js:27478` `applyMoleculeStyleUiState` | Style chip, multipliers, surface controls, lighting and shadows | None | Keep view controls global. |
| `app.js:27500` `appearanceInspectorController.getActiveStyle` | Global style passed into inspector controller | None | Retain workspace selection. |
| `app.js:27562` `moleculeStyleSel initialization` | Style fallback and selector value | None | Initialize only the workspace, including the selector readback at line 27563. |
| `appearance-ui.js:67` `syncStyleState` | Provided or injected active style | None | Keep workspace chip state. |
| `appearance-ui.js:103` `syncAll` | Delegates workspace style synchronization | None | Use the same active style. |
| `app.js:27771` `normalizeSettings` | Rendering clone and legacy style or surface conversion | None | Normalize imported workspace defaults separately from graph settings. |
| `app.js:27794` `normalizeImportedSettingValue` | Imported molecule.style aliases | None | Preserve workspace alias mapping. |
| `app.js:28129` `molecule.style preset getter` | Global moleculeStyle | None | Export the workspace value. |
| `app.js:28133` `molecule.atomRadiusScale preset getter` | Workspace atom multiplier | None | Read the global default. |
| `app.js:28133` `molecule.atomRadiusScale preset setter` | Current and clamped atom multiplier | None | Retain the workspace fallback and slider update. |
| `app.js:28138` `molecule.bondRadiusScale preset getter` | Workspace bond multiplier | None | Read the global default. |
| `app.js:28138` `molecule.bondRadiusScale preset setter` | Current and clamped bond multiplier | None | Retain the workspace fallback and slider update. |
| `app.js:28284` `appearance.rendering preset getter` | Complete appearanceState clone | None | Keep the workspace preset independent of scene patches. |
| `app.js:28395` `prepareAppearanceAutosaveRestore` | Saved descriptor, style aliases, template and legacy defaults | None | Restore only workspace settings here. |
| `app.js:28769` `captureLookSettings` | Preset settings for active Look | None | Keep a workspace capture. |
| `app.js:28928` `applyLookSettings` | Rendering settings and surface descriptor for cube layers | None | Update workspace and existing surface state. Leave structure copies intact. |
| `app.js:28943` `applyNamedLook` | Named settings with optional colour inheritance | None | Keep the workspace action and redraw every layer. |
| `app.js:28953` `applyNamedColorScheme` | Combined rendering with new palette | None | Preserve the independent style axis. |
| `app.js:28967` `resetLookReference` | Workspace reference and baseline | None | Reset defaults, then re-resolve inherited fields. |
| `app.js:28978` `editAppearanceSettings` | Preset comparison, size keys and refresh selection | None | Rebuild visible molecules on a scale edit. |
| `app.js:33737` `editAppearanceComponent` | Rendering clone, patch, previous descriptor and surface preset match | None | Keep global edits and pass material-only changes through per-layer refresh. |
| `app.js:33774` `looksUi.getRendering` | Workspace rendering clone | None | Keep the editor's input global. |
| `app.js:33835` `VibeMolAppearanceLooks.material` | Workspace material clone | None | Retain the workspace readback. |
| `app.js:33838` `VibeMolAppearanceLooks.snapshot` | Captured Look and projected references | None | Keep the active workspace snapshot. |
| `app.js:34320` `activeProductLook` | Snapshot references and modified flags | None | Keep the active Look global. |
| `app.js:34325` `listProductLooks` | Built-in list and active Look | None | Supply saved choices from the library separately from a scene's copied values. |

## M. Workspace component controls

The Look editor reads the settings captured for the workspace or its baseline. The Structure inspector in section K is the place to show the selected scenes’ effective values.

| Owner at `953aa87e` | Current read | Scene | Proposed source |
| --- | --- | --- | --- |
| `looks-ui.js:62` `state` | Projected reference and captured settings | None | Keep workspace comparison. |
| `looks-ui.js:93` `snapshotLook` | Normalized capture for a saved Look | None | Save workspace settings as the copy source. |
| `looks-ui.js:105` `choose` | Lookup and application of a named Look | None | Continue using the workspace action. |
| `looks-ui.js:112` `chooseColors` | Colour-only application with current rendering | None | Preserve the style during a palette change. |
| `looks-ui.js:128` `sync` | Workspace references, library and editor state | None | Retain the workspace baseline. |
| `looks-ui.js:192` `saveName` | Look capture for saving or renaming | None | Keep library changes independent of existing scene copies. |
| `looks-ui.js:269` `getBaseline` | Projected settings and name | None | Compare workspace fields against the workspace baseline. |
| `appearance-editor.js:70` `baseState` | Baseline rendering and main descriptor | None | Use the editor's workspace settings. |
| `appearance-editor.js:79` `multiplier binding` | Atom and bond multipliers from settings | None | Keep these as workspace values. |
| `appearance-editor.js:118` `appearanceConnector` | Connector | None | Read workspace geometry. |
| `appearance-editor.js:120` `appearanceAtomSize` | Main atom scale | None | Read workspace geometry. |
| `appearance-editor.js:122` `appearanceMetalSize` | Transition metal scale | None | Read workspace geometry. |
| `appearance-editor.js:124` `appearanceBondRadius` | Base radius | None | Read workspace geometry. |
| `appearance-editor.js:127` `appearanceCollarRadius` | Joint radius and Kit visibility | None | Read workspace geometry. |
| `appearance-editor.js:129` `appearanceCurvedBonds` | Curve flag and connector | None | Read workspace geometry. |
| `appearance-editor.js:134` `radius` | Element override or covalent default | None | Read the workspace radius map. |
| `appearance-editor.js:136` `appearanceElementRadius edit` | Cloned radius map for element replacement | None | Patch only the workspace map. |
| `appearance-editor.js:140` `appearanceRadiusReset.onclick` | Current override map before deletion | None | Remove only the workspace override. |
| `appearance-editor.js:142` `radius status callback` | Overridden elements and reset availability | None | List the workspace overrides. |
| `appearance-editor.js:150` `mesh detail binding` | Sphere and bond segment fields and connector visibility | None | Use workspace geometry. |
| `appearance-editor.js:155` `appearanceMaterialFamily` | Model and family's default recipe | None | Apply the workspace material recipe. |
| `appearance-editor.js:164` `swatchSelect` | Saved or built-in finish and surface companion | None | Apply to the workspace. |
| `appearance-editor.js:172` `material recipe getter` | Baseline main and surface descriptors | None | Read both workspace fields. |
| `appearance-editor.js:173` `material recipe reset` | Main and surface descriptors to restore | None | Restore the workspace pair. |
| `appearance-editor.js:174` `material recipe comparison` | Equality of both finishes | None | Compare the workspace pair. |
| `appearance-editor.js:175` `appearanceUseSurfaceMaterial.onclick` | Separate surface finish | None | Use the workspace surface descriptor. |
| `appearance-editor.js:189` `material parameter binding` | Per-model scalar parameters | None | Use the active workspace material. |
| `appearance-editor.js:191` `appearanceToonBands` | Toon ramp length | None | Read the workspace ramp. |
| `appearance-editor.js:192` `appearanceToonTone` | Band values, visibility and cloned steps | None | Read and edit the workspace ramp. |
| `appearance-editor.js:195` `iridescence range binding` | Both thickness limits | None | Keep limits on the workspace material. |
| `appearance-editor.js:198` `appearanceSpecularColor` | Specular colour | None | Use the workspace material. |
| `appearance-editor.js:199` `appearanceMaterialEmission` | Emission intensity | None | Use the workspace material. |
| `appearance-editor.js:200` `appearanceMaterialTint` | Tint | None | Use the workspace material. |
| `appearance-editor.js:201` `appearanceEmissionUsesColor` | Emission colour switch | None | Use the workspace material. |
| `appearance-editor.js:202` `appearanceEmissionColor` | Emission colour | None | Use the workspace material. |
| `appearance-editor.js:237` `relativeContours` | Width and both relative contour fractions | None | Read workspace effects. |
| `appearance-editor.js:238` `appearanceContourMode` | Relative contour predicate | None | Keep workspace contour mode. |
| `appearance-editor.js:240` `appearanceContours` | Fixed outline width | None | Read workspace effects. |
| `appearance-editor.js:242` `appearanceAtomContours` | Atom outline fraction | None | Read workspace effects. |
| `appearance-editor.js:244` `appearanceBondContours` | Bond outline fraction | None | Read workspace effects. |
| `appearance-editor.js:246` `appearanceHighlights` | Highlight shell flag | None | Read workspace effects. |
| `appearance-editor.js:273` `currentMaterial` | Main descriptor | None | Keep editor input global. |
| `appearance-editor.js:276` `sync` | Live rendering, surface finish, swatches and active controls | None | Synchronize the workspace controls. |
| `appearance-editor.js:296` `matchesRecipe` | Equality of both descriptors | None | Match the workspace finish pair. |
