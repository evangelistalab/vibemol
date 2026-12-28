# AGENTS.md

## 0.17.1 release — 2026-12-28

- **VibeMol 0.17.1** shipped in [PR #175](https://github.com/evangelistalab/vibemol/pull/175).
  Merge `f8ff14c2f132939184f46b5150e9d464d5894c6b` and tested head
  `558bcf61bcffb29bc2631839c77eb84b2dff1e3d` share tree
  `0cf657651d9365661a9e08866954a081125d8285`. The annotated tag `v0.17.1`
  points to the merge. [Release notes](docs/releases/v0.17.1.md)
- The Results panel shows rounded numbers, with the exact value on hover.
  Results files, sessions and `results.describe` keep every digit. The same
  pull request brought the roadmap and the handoff documents up to date.
- [Acceptance run 52388461797](https://github.com/evangelistalab/vibemol/actions/runs/52388461797) passed on
  attempt 1. All 39 browser suites passed with an empty accepted set. 1,098
  Node and 273 Python unit tests, WebKit, 41 construction stages, 648 widget
  tests and 38 MCP tests passed. The
  [projection](tests/baselines/version-projection-0.17.1.json) changed 204
  version leaves. `balanced-5` and `balanced-6` ran over 25% longer than
  planned: 2,135 s and 2,166 s against 1,589 s and 1,588 s.
- [Pages run 52397180508](https://github.com/evangelistalab/vibemol/actions/runs/52397180508) deployed the merge.
  Both index routes and the 125 versioned assets they link matched it
  byte-for-byte. The live `app.info` returned 0.17.1 and command version 1,
  with 68 commands. `pip install` from the tag gave vibemol-widget 0.12.2, and
  `vibemol-mcp --help` ran.
- [Main run 52397184037](https://github.com/evangelistalab/vibemol/actions/runs/52397184037) found that run 52388461797 had tested
  the same tree and skipped the other jobs.

## 0.17.0 release — 2026-12-28

- **VibeMol 0.17.0** shipped in [PR #172](https://github.com/evangelistalab/vibemol/pull/172).
  Merge `499fdded2096ce3b01a23f6b6aaa50dbf32ac1e8` and tested head
  `e736bb24c91c3a495496c5a459dff63cd90bb29a` share tree
  `8c6547670bb8c48c229a0eb08c0f864e74219c78`. The annotated tags `v0.16.0` and
  `v0.17.0` are on GitHub.
  [Release notes](docs/releases/v0.17.0.md)
- A Figure can draw each scene with the background and lights of its own look:
  **Background → Each scene's look**, or `background: 'scene'` in
  `figure.export`. The default is unchanged. `activateFigureTarget` returns
  what undoes the scene's view. The Figure renderer runs it before the next
  panel and before it restores the workspace. See the
  [Figure composer](docs/figure-composer.md).
- [Acceptance run 52320480189](https://github.com/evangelistalab/vibemol/actions/runs/52320480189) passed all 23 test jobs on
  attempt 1. All 39 browser suites passed with an empty accepted set. 1,098
  Node and 273 Python unit tests, WebKit, 41 construction stages, 647 widget
  tests and 38 MCP tests passed. The
  [projection](tests/baselines/version-projection-0.17.0.json) changed 204
  version leaves. `looks_presets` took 1,747 s against 684 s in the plan, and
  1,135 to 1,445 s in the three runs before.
- [Pages run 52328416356](https://github.com/evangelistalab/vibemol/actions/runs/52328416356) deployed the merge.
  Both index routes and the 125 versioned assets they link matched it
  byte-for-byte. The live `app.info` returned 0.17.0 and command version 1,
  with 68 commands. Before the merge, the same drawing code drew six looks in
  one Figure on an M1 Max. Each panel had the exact background of its look.
  Five matched the look alone in every pixel, and Kit differed in 3 colour
  values. `pip install` from both tags gave vibemol-widget 0.12.2, and
  `vibemol-mcp --help` ran.
- [Main run 52328420599](https://github.com/evangelistalab/vibemol/actions/runs/52328420599) found that run 52320480189 had tested
  the same tree and skipped the other jobs. The full run of the 0.16.0 record,
  [52313422804](https://github.com/evangelistalab/vibemol/actions/runs/52313422804), passed.

## 0.16.0 release — 2026-12-28

- **VibeMol 0.16.0** shipped in [PR #171](https://github.com/evangelistalab/vibemol/pull/171).
  Merge `f2c1d5b1b4151c041a7e53f7a01bcc4c3e1208b6` and tested head
  `99d202ae762ee91dc1f7b0d4fcbd81d0d3413850` share tree
  `5b0e30c995504ff2137513416832b14807efb1f6`. The annotated tag `v0.16.0`
  is pending: the session that made this release may push branches only, so
  the maintainer pushes the tag. [Release notes](docs/releases/v0.16.0.md)
- Surfaces follow the look of their scene. A surface shows its own colours
  and opacity, else those of its scene, else those of the workspace look. The
  finish comes from the scene's style. A style copied before 0.16 has no
  surface part, and leaves its surfaces to the workspace look. See
  [scene looks](docs/api/commands.md#scene-looks).
- While a Glass surface is visible, each material maps its own tones, so Glass
  and the background keep their colours in the ACES looks. Other views keep
  the drawing of 0.15.3: 30 pictures were identical in every pixel.
- [Acceptance run 52230758760](https://github.com/evangelistalab/vibemol/actions/runs/52230758760) passed all 23 test jobs on
  attempt 1. All 39 browser suites passed with an empty accepted set. 1,096
  Node and 273 Python unit tests, WebKit, 41 construction stages, 647 widget
  tests and 38 MCP tests passed. The
  [projection](tests/baselines/version-projection-0.16.0.json) changed 204
  version leaves. Three browser shards ran over 25% longer than planned.
  `balanced-5` took 2,174 s against 942 s.
- [Pages run 52313030051](https://github.com/evangelistalab/vibemol/actions/runs/52313030051) deployed the merge.
  Both index routes and the 125 versioned assets they link matched it
  byte-for-byte. The live `app.info` returned 0.16.0 and command version 1,
  with 68 commands. Before the merge, the same drawing code ran on an M1 Max:
  Kit, Porcelain and IBOView side by side in Basic, Opal and Ink workspaces,
  on exact backgrounds. The tagged pip and uvx checks are pending with the
  tag. The widget is unchanged at 0.12.2.
- [Main run 52313034197](https://github.com/evangelistalab/vibemol/actions/runs/52313034197) found that run 52230758760 had tested
  the same tree and skipped the other jobs. [PR #170](https://github.com/evangelistalab/vibemol/pull/170) added
  that check. See [CI](docs/ci.md).

## 0.15.3 release — 2026-12-27

- **VibeMol 0.15.3** shipped in [PR #169](https://github.com/evangelistalab/vibemol/pull/169).
  Merge `7ccba03a180b41e7508359b139b855d4e082db65` and tested head
  `484dfb72be20098d580d662ac1b45adc5b74796f` share tree
  `9c2d174b3f40252d40529547b7dd8b2475b341fe`. The annotated tag `v0.15.3`
  points to the merge. [Release notes](docs/releases/v0.15.3.md)
- three.js maps tones only on the way to the window. Figure draws into a
  render target, so it left out the tone mapping of Ink, Opal and Porcelain.
  Both final passes now map the tones first and add the background after, so
  tone mapping never changes the chosen background. `figure_colours` in
  `tests/e2e/ordered_surfaces.py` compares figures with snapshots.
- [Acceptance run 52147747395](https://github.com/evangelistalab/vibemol/actions/runs/52147747395) passed all 23 jobs on
  attempt 1. All 39 browser suites passed with an empty accepted set. 1,095
  Node and 267 Python unit tests, WebKit, 41 construction stages, 647 widget
  tests and 38 MCP tests passed. The
  [projection](tests/baselines/version-projection-0.15.3.json) changed 204
  version leaves.
- [Pages run 52184537580](https://github.com/evangelistalab/vibemol/actions/runs/52184537580) deployed the merge.
  Both index routes and the 125 versioned assets they link matched it
  byte-for-byte. The live `app.info` returned 0.15.3 and command version 1,
  with 68 commands. Before the merge, the same drawing code ran on an M1 Max:
  figures and snapshots agreed within 1 level in Basic, Ink, Opal, Porcelain
  and both IBOView looks. The tagged pip and uvx checks have not run. The
  widget is unchanged at 0.12.2. The automatic
  [main run 52184539949](https://github.com/evangelistalab/vibemol/actions/runs/52184539949) passed.

## 0.15.2 release — 2026-12-24

- **VibeMol 0.15.2** went straight to `main` at the owner's request, without a
  pull request and without CI. Its release commit is
  `3658d81004abcc2ac1e6c4932ab424648b749f98`. The annotated tag
  `v0.15.2` points to it. [Release notes](docs/releases/v0.15.2.md)
- The looks `glass` and `glass-shiny` are now named IBOView and IBOView,
  shiny. Their ids and the Glass material family are unchanged.
- Lint, 1,095 Node and 267 Python unit tests, `style_studio.py` and
  `look_tiles.py` passed locally. The
  [projection](tests/baselines/version-projection-0.15.2.json) changed 204
  version leaves. The code last passed the full CI as 0.15.1.

## 0.15.1 release — 2026-12-24

- **VibeMol 0.15.1** shipped in [PR #168](https://github.com/evangelistalab/vibemol/pull/168).
  Merge `5c501f35bc998045075107ad886e8a8090650830` and tested head
  `4d0343d680bd578e6b21eef98000543a0a70045d` share tree
  `27d5fb86f8a019d40d5309e2141bc42713c231e2`. The annotated tag `v0.15.1`
  points to the merge. [Release notes](docs/releases/v0.15.1.md)
- 0.15.0 drew dark dots on transparent surfaces on real graphics cards, and
  with Glass it left out everything outside the area around the orbitals.
  CI draws without a graphics card and missed the first error. Look at each
  change to the drawing on a real graphics card before its release.
- [Acceptance run 51665472858](https://github.com/evangelistalab/vibemol/actions/runs/51665472858) passed all 23 jobs on
  attempt 1. All 39 browser suites passed with an empty accepted set. 1,095
  Node and 267 Python unit tests, WebKit, 41 construction stages, 647 widget
  tests and 38 MCP tests passed. The
  [projection](tests/baselines/version-projection-0.15.1.json) changed 204
  version leaves.
- [Pages run 51684979000](https://github.com/evangelistalab/vibemol/actions/runs/51684979000) deployed the merge.
  Both index routes and the 125 versioned assets they link matched it
  byte-for-byte. The live `app.info` returned 0.15.1 and command version 1,
  with 68 commands. On an M1 Max, the live Glass and Glass, shiny looks drew
  two overlapping orbitals without dots and with the background over the whole
  view. The tagged pip and uvx checks have not run. The widget is
  unchanged at 0.12.2. The automatic
  [main run 51684981406](https://github.com/evangelistalab/vibemol/actions/runs/51684981406) is monitored separately.

## 0.15.0 release — 2026-12-24

- **VibeMol 0.15.0** shipped in [PR #167](https://github.com/evangelistalab/vibemol/pull/167) and was
  replaced by 0.15.1 on the same day. Merge
  `fe982811f55c594b4624a7088a5b898c7286a068` and tested head
  `f0db3f6ba2ca3a30ed0d2cd6ad3b26024f390644` share tree
  `659cf7df635c2e466b8850eec89e52aae4368acc`. The annotated tag `v0.15.0`
  points to that merge. [Release notes](docs/releases/v0.15.0.md)
- Transparent surfaces blend in true front-to-back order by depth peeling.
  Glass and Glass, shiny are new looks with colours per orbital. See
  [appearance looks](docs/appearance-looks.md).
- The 102 reference captures were recorded twice in
  [run 51535997058](https://github.com/evangelistalab/vibemol/actions/runs/51535997058) for the new namespace
  `VibeMolDepthPeeling`, with the owner's approval.
- [Acceptance run 51655056637](https://github.com/evangelistalab/vibemol/actions/runs/51655056637) passed all 23 jobs. One
  browser action may take 60 seconds in the browser suites, with the owner's
  approval. Runs [51603278287](https://github.com/evangelistalab/vibemol/actions/runs/51603278287), [51621985682](https://github.com/evangelistalab/vibemol/actions/runs/51621985682), [51635804881](https://github.com/evangelistalab/vibemol/actions/runs/51635804881)
  remain failed: a list of colour schemes was out of date, and actions passed
  the former limit of 30 seconds without a graphics card.
- [Pages run 51663241885](https://github.com/evangelistalab/vibemol/actions/runs/51663241885) deployed the merge, and its
  files matched. [Main run 51663244787](https://github.com/evangelistalab/vibemol/actions/runs/51663244787) passed.

## 0.14.0 release — 2026-12-24

- **VibeMol 0.14.0 and vibemol-widget 0.12.2** shipped in [PR #166](https://github.com/evangelistalab/vibemol/pull/166).
  Merge `3bc21599d2bbf74d004fdd61a0dc5074d2dd1b15` and tested head
  `4367371b5b0bdd1ee80356aee291c5ffc1f58cc2` share tree
  `856853c876a87fc0364300173970191b02094964`. Annotated tag `v0.14.0`
  (object `e118d63df10072ec8aacc37d08692f48850875a3`) points to the merge.
  [Release notes](docs/releases/v0.14.0.md)
- Automatic isovalues take a percentage per surface, by default 85 for
  orbitals and 95 for densities. Densities count the electrons outside the
  surface. Orbital isovalues are unchanged. See
  [automatic isovalues](docs/automatic-isovalues.md).
- [Acceptance run 51503790594](https://github.com/evangelistalab/vibemol/actions/runs/51503790594) passed all 23 jobs on
  attempt 1. All 39 browser suites passed with an empty accepted set,
  both exporters, all completion records, 115 Edit API comparisons,
  26 atomic rejections and 68 Forte2 cases. The two workers matched 102
  captures exactly with eight identity contexts. 1,089 Node and 265 Python
  unit tests, WebKit, 39 construction stages, 647 widget tests and 38 MCP
  tests passed. The [projection](tests/baselines/version-projection-0.14.0.json)
  changed 204 version leaves.
  [Run 51498674689](https://github.com/evangelistalab/vibemol/actions/runs/51498674689) remains failed. Two tests
  compared the `orbitals.configure` readback without its two new fields.
- [Pages run 51507429687](https://github.com/evangelistalab/vibemol/actions/runs/51507429687) deployed the merge.
  Both index routes and the 124 versioned assets they link matched it
  byte-for-byte. The live `app.info` returned 0.14.0 and command version 1,
  with 68 commands. For a hydrogen 1s density on a 0.2 bohr grid, the live
  isovalues at 90, 95 and 98% were within 1.2% of the exact ones. The tagged
  pip and uvx checks were not made. The automatic
  [main run 51507431881](https://github.com/evangelistalab/vibemol/actions/runs/51507431881) is monitored separately.

## 0.13.2 release — 2026-12-23

- **VibeMol 0.13.2** shipped in [PR #165](https://github.com/evangelistalab/vibemol/pull/165).
  Merge `1b8975d2fef09eae3fe4fb32bff1d6335e559979` and tested head
  `0829c5bf092ca5ca0e2d58e083ff2ee1958a4888` share tree
  `606ee1005dca575dfaa06c69073461de9db016b1`. Annotated tag `v0.13.2`
  (object `bed5f8e59b68eb33de7ba094c5b875e6262a69b5`) points to the merge.
  [Release notes](docs/releases/v0.13.2.md)
- Interactive isovalue meshes of large grids are built in
  `surface-mesh-worker.js`. The surfaces are identical to 0.13.1.
- [Acceptance run 51450813753](https://github.com/evangelistalab/vibemol/actions/runs/51450813753) passed all 23 jobs on
  attempt 1. All 39 browser suites passed with an empty accepted set,
  both exporters, all completion records, 115 Edit API comparisons,
  26 atomic rejections and 68 Forte2 cases. The two workers matched 102
  captures exactly with eight identity contexts. 1,077 Node and 265 Python
  unit tests, WebKit, 38 construction stages, 644 widget tests and 38 MCP
  tests passed. The [projection](tests/baselines/version-projection-0.13.2.json)
  changed 204 version leaves.
- [Pages run 51496187817](https://github.com/evangelistalab/vibemol/actions/runs/51496187817) deployed the merge.
  Both index routes and the 124 versioned assets they link matched it
  byte-for-byte. The live `app.info` returned 0.13.2 and command version 1,
  with 68 commands. On a synthetic 90³ grid the live page started the mesh
  worker, and the surface followed the Iso slider. The tagged pip and uvx checks
  were not made. The widget is unchanged at 0.12.1. The automatic
  [main run 51496190013](https://github.com/evangelistalab/vibemol/actions/runs/51496190013) is monitored separately.

## 0.13.1 release — 2026-12-23

- **VibeMol 0.13.1 and vibemol-widget 0.12.1** shipped in [PR #164](https://github.com/evangelistalab/vibemol/pull/164).
  Merge `42c109c89e205ea0a8269151cf40de7ccc990551` and tested head
  `dd2d403187e3a73ff1862430272c6cf21ef4a2bb` share tree
  `49b80aa897becf4699700149ff21e9fad85c2791`. Annotated tag
  `v0.13.1` (object `c253b0d3c432d15aad7631cb509e0eecd37ee8c8`)
  points to the merge. [Release notes](docs/releases/v0.13.1.md)
- Six measurement commands and two surface commands expose the existing
  controls to the registry, the widget and MCP. Assigning a pending
  orbital's fallback isovalue explicitly creates one Isovalue step.
  Undo restores the pending state. An already assigned equal value adds no step.
- [Acceptance run 51380303045](https://github.com/evangelistalab/vibemol/actions/runs/51380303045) passed all 23 jobs on
  attempt 1. All 39 browser suites passed with an empty accepted set,
  both exporters, all completion records, 115 Edit API comparisons,
  26 atomic rejections and 68 Forte2 cases. The two workers matched 102
  captures exactly with eight identity contexts meeting all minima.
  Units, WebKit, 37 construction stages, 644 widget tests and 38 MCP
  tests passed. The module took 4.403 s locally and 70.465 s in CI.
  [Run 51364709700](https://github.com/evangelistalab/vibemol/actions/runs/51364709700) remains failed. Its Look References
  observer used the old editSurfaceStyle signature. All 500 readbacks
  passed after updating that signature.
- [Recording 51356359364](https://github.com/evangelistalab/vibemol/actions/runs/51356359364) added only VibeMolMeasure
  and VibeMolSurfaces with eight members in total. Four serializations
  agreed. The [projection](tests/baselines/version-projection-0.13.1.json)
  changed 204 version leaves.
- [Pages run 51394456737](https://github.com/evangelistalab/vibemol/actions/runs/51394456737) deployed the merge.
  Both index routes, 151 linked assets and the grid worker matched it
  byte-for-byte. Live embed `ready` and `app.info` returned 0.13.1 and
  command version 1. All 68 command IDs matched. The 50 Build entries
  at ready matched the later read. Clean pip and uvx checks from
  `v0.13.1` passed against vibemol.org. The automatic
  [main run 51394458587](https://github.com/evangelistalab/vibemol/actions/runs/51394458587) is monitored separately.

## 0.13.0 release — 2026-12-23

- **VibeMol 0.13.0** shipped in [PR #163](https://github.com/evangelistalab/vibemol/pull/163).
  Merge `080bd23db4222ec38a94624ceb0ed84aeb65a7ed` and tested head
  `58c63e5d7b2482a40639fee11677a97a3741d08f` share tree
  `39204d5aff89073a7626f1158e291412dac3c2d7`. Annotated tag
  `v0.13.0` (object `cd64f30c62b01bee627d7b891af2d525691bf49b`)
  points to the merge. [Release notes](docs/releases/v0.13.0.md)
- Each Structure can copy a built-in or saved drawing style and set atom
  and bond sizes independently. Lighting, exposure and background remain
  shared. The inspector and `scene.setLook` use the same Appearance history.
  Visibility changes no longer accumulate empty groups.
  [Reader inventory](docs/maintenance/scene-style-inventory.md)
- Sessions keep colours in `sceneLook` and write styles and sizes beside
  it in `sceneStyle`. The session version is unchanged. VibeMol 0.12
  keeps the colours and drops the per-scene styles on re-save. Before
  adding a built-in, decide how to handle a copied style whose built-in
  ID is unknown to the reader. The 0.13.0 reader rejects it.
- [Acceptance run 51257495352](https://github.com/evangelistalab/vibemol/actions/runs/51257495352)
  passed all 23 jobs on attempt 1. All 39 browser suites passed with an
  empty accepted set, both exporters, every completion record, 115 Edit
  API comparisons, 26 atomic rejections and 68 Forte2 cases. Both workers
  matched 102 captures exactly, with all minima met in eight identity
  contexts. Units, WebKit, 36 construction stages, 636 widget tests and
  38 MCP tests passed. The [projection receipt](tests/baselines/version-projection-0.13.0.json)
  records exactly 204 version leaves. Capture provenance stayed unchanged.
- The scene style module took 5.014 s locally against 40 s and 55.732 s
  on `balanced-5` in CI. Both runs restored byte-identical Figure output
  after returning to inheritance. The two timing warnings were on
  `balanced-4` and `balanced-7`. The shard plan stayed unchanged.
- [Pages run 51341375190](https://github.com/evangelistalab/vibemol/actions/runs/51341375190)
  deployed the merge. Both index routes, 151 linked versioned assets and
  the grid worker matched it byte-for-byte. Live embed `ready` and
  `app.info` reported 0.13.0 and command version 1. All 60 command IDs
  matched. The 50 Build entries at `ready` matched a second call ten
  seconds later.
- Clean pip and uvx installs from `v0.13.0` passed `vibemol-mcp --check`
  against vibemol.org. The Python package remains at 0.12.0. Through the
  tagged server, benzene inherited both sizes at 1.0 and pyridine used
  Kit with atom scale 0.8 and bond scale 1.0. A 1440 × 960 snapshot
  after `view_set` with `fit` true showed both molecules in frame.
  The automatic [main run 51341378049](https://github.com/evangelistalab/vibemol/actions/runs/51341378049)
  is monitored separately under the merge rule.

## 0.12.2 release — 2026-12-22

- **VibeMol 0.12.2** shipped in [PR #162](https://github.com/evangelistalab/vibemol/pull/162).
  Merge `1def067f66880cae08b3aeb6a6ee07b55ffe01a5` and tested head
  `6b9090b85e218f04444b09d9000d4baa7d687259` share tree
  `765fb71b67529c211d880b86436c96dfbdbfa23d`. Annotated tag
  `v0.12.2` (object `98e44733bb7b8a6037ff036fe4c270c476e011a2`)
  points to the merge. [Release notes](docs/releases/v0.12.2.md)
- The unchanged browser planner used timings from [50730441214](https://github.com/evangelistalab/vibemol/actions/runs/50730441214),
  [50799485817](https://github.com/evangelistalab/vibemol/actions/runs/50799485817) and [50801197543](https://github.com/evangelistalab/vibemol/actions/runs/50801197543).
  Each of the 42 entries has three direct measurements. Look References
  sets the target at 945.43 s across 12 shards. The four Premerge parts,
  checkpoint counts and app behaviour are unchanged.
- [Acceptance run 50827467335](https://github.com/evangelistalab/vibemol/actions/runs/50827467335)
  passed all 23 jobs on attempt 1. All 39 browser suites passed with an
  empty accepted set, both exporters, every completion record, 115 Edit
  API comparisons, 26 atomic rejections and 68 Forte2 cases. Both workers
  matched 102 captures exactly, with all minima met in eight identity
  contexts. Units, WebKit, all 36 construction stages, 636 widget tests
  and 38 MCP tests passed. The [projection receipt](tests/baselines/version-projection-0.12.2.json)
  records the 204 version leaves. Capture provenance stayed unchanged.
- The new medians put the longest planned shard at 945.43 s, down from
  1,144.83 s for the previous layout. The longest actual job took 23:39
  against 21:46 in the 0.12.1 acceptance run. The only warning was
  `balanced-7` at 1,371.41 s against 935.40 s planned. Orbitals and Scenes
  accounted for 387.40 s of the excess. The scene colour module on
  `balanced-5` took 73.60 s against its 150 s limit.
- [Pages run 51229272662](https://github.com/evangelistalab/vibemol/actions/runs/51229272662)
  deployed the release merge. Both index routes, 151 linked versioned
  assets and the grid worker matched it byte-for-byte. Live embed
  `ready` and `app.info` returned 0.12.2 and command version 1. All
  60 command IDs matched. The 50 Build entries at `ready` matched a
  second call ten seconds later.
- Clean pip and uvx installs from `v0.12.2` passed `vibemol-mcp --check`
  against vibemol.org. The Python package remains at 0.12.0.
  The automatic [main run 51229275051](https://github.com/evangelistalab/vibemol/actions/runs/51229275051)
  is monitored separately under the merge rule.

## 0.12.1 release — 2026-12-21

- **VibeMol 0.12.1** shipped in [PR #161](https://github.com/evangelistalab/vibemol/pull/161).
  Merge `63df9024764a8809d4f524b5ff83fc035a79adbe` and tested head
  `158e61d49adf8584cbef22e32d91ef6aff2a2440` share tree
  `05990ebb53aa9f45987507c42c1e74301aa3e8e7`. Annotated tag
  `v0.12.1` (object `c4b1f7805faf8a5050d911e855c948ef00f8164e`)
  points to the merge. [Release notes](docs/releases/v0.12.1.md)
- Fit frames every visible scene, even when focus stays on a hidden
  scene. Reset remembers the visible scene IDs with the default view
  and refits when that set changes and is nonempty. Changing visibility
  alone leaves the camera in place. The session format is unchanged.
  Both projections retained the exact single-scene control poses.
  Figure and Batch produced the same PNG bytes as 0.12.0.
- [Acceptance run 50730441214](https://github.com/evangelistalab/vibemol/actions/runs/50730441214)
  passed all 23 jobs on attempt 1. All 39 browser suites passed with an
  empty accepted set, both exporters, every completion record, 115 Edit
  API comparisons, 26 atomic rejections and 68 Forte2 cases. Both workers
  matched 102 captures with an exact repeat and eight identity contexts
  meeting all minima. Units, WebKit, all 36 construction stages, 636
  widget tests and 38 MCP tests passed. The [projection receipt](tests/baselines/version-projection-0.12.1.json)
  records exactly 204 version leaves. The API surface stayed unchanged.
- The scene module took 123.316 s in CI against its 150 s limit, up
  from 55.654 s. Locally it took 13.356 s, up from 10.941 s. Watch
  its runtime in the next release.
- [Pages run 50799483299](https://github.com/evangelistalab/vibemol/actions/runs/50799483299)
  deployed the merge. Both index routes, 151 linked versioned assets and
  the grid worker matched it byte-for-byte. Live embed `ready` and
  `app.info` returned 0.12.1 and command version 1. All 60 command IDs
  matched. The 50 Build entries at `ready` matched a second call ten
  seconds later.
- Clean pip and uvx installs from `v0.12.1` passed `vibemol-mcp --check`
  against vibemol.org. The Python package remains at 0.12.0. Through
  the tagged server, `scene_setVisible` showed benzene and pyridine
  6.5 Å apart. `view_set` with `fit: true` targeted [3.250001, 0, 0].
  The 1440 × 960 snapshot showed both complete molecules.
  The automatic [main run 50799485817](https://github.com/evangelistalab/vibemol/actions/runs/50799485817)
  is monitored separately under the merge rule.

## 0.12.0 release — 2026-12-20

- **VibeMol and vibemol-widget 0.12.0** shipped in [PR #160](https://github.com/evangelistalab/vibemol/pull/160).
  Merge `db732cfc55746f8f0325ac915862feb1bce4b330` and tested head
  `f028db7837e5ff386412c8087239830280cee023` share tree
  `3d660c6b21c60b5e60da64036490170051670e57`. Annotated tag
  `v0.12.0` (object `a86692f288e0f8806a5274fa731dea14b5f5859d`)
  points to the merge. [Release notes](docs/releases/v0.12.0.md)
- The Structure inspector and `scene.setLook` set a colour scheme or
  individual element colours per scene. Overrides survive workspace Look
  changes, Undo and session restore. Lighting and the background stay
  shared. `scene.look` reads the effective colours and `scene.setVisible`
  shows or hides a scene without changing focus or history.
- [Acceptance run 50706771660](https://github.com/evangelistalab/vibemol/actions/runs/50706771660)
  passed all 23 jobs on attempt 1. All 39 browser suites passed with an
  empty accepted set, both exporters, all completion records, 115 Edit API
  comparisons, 26 atomic rejections and 68 Forte2 cases. Both workers
  matched 102 captures exactly with all minima met in eight identity
  contexts. Units, WebKit, all 36 construction stages and published
  Forte2 compatibility passed. The Psi4 path check found no applicable
  changes. The widget job passed 636 widget tests and 38 MCP tests with
  zero MCP skips. The scene-colour module took 55.654 s against 150 s.
- [Recording 50689744776](https://github.com/evangelistalab/vibemol/actions/runs/50689744776) produced four identical
  serializations. Each capture gained only `VibeMolScenes.look`,
  `VibeMolScenes.setLook` and `VibeMolScenes.setVisible`. Projection
  changed exactly 204 version leaves. [Run 50692451939](https://github.com/evangelistalab/vibemol/actions/runs/50692451939)
  remains failed on the earlier head. The new test observer assumed
  session import supplied controller options. The repair changed only
  the test module.
- [Pages run 50717012379](https://github.com/evangelistalab/vibemol/actions/runs/50717012379)
  deployed the merge. Both index routes, 151 linked versioned assets and
  the grid worker matched the merge byte-for-byte. Live embed `ready` and
  `app.info` returned 0.12.0 and command version 1. All 60 command IDs
  matched. The 50 Build entries at `ready` matched a second call ten
  seconds later.
- Clean pip and uvx installs from `v0.12.0` passed `vibemol-mcp --check`
  against vibemol.org. Through the tagged server, `scene_setVisible`
  showed benzene and pyridine together. After `scene_setLook` on
  pyridine, `scene_look` reported six workspace carbons in benzene
  (`#7f7f7f`) and five scene-specific carbons in pyridine (`#00ff00`).
  Hydrogen and nitrogen retained their workspace colours.
  The automatic [main run 50717013947](https://github.com/evangelistalab/vibemol/actions/runs/50717013947)
  is monitored separately under the merge rule.

## 0.11.1 release — 2026-12-20

- **VibeMol and vibemol-widget 0.11.1** shipped in [PR #159](https://github.com/evangelistalab/vibemol/pull/159).
  Merge `359ac05aaf6b95aa968824350d1342c4e7e93b00` and tested head
  `f5da8a6a4ed1d4d6de66d6c54fb18e5978a6fe69` share tree
  `1fd34c1504584c9dbd0bb4b312f978b9e52f466d`. Annotated tag
  `v0.11.1` (object `10a58e86d3e1f34dcbed4116621d656b5f6dac2f`)
  points to the merge. [Release notes](docs/releases/v0.11.1.md)
- Build names missing and unexpected fields. Grow and replace operations
  adjust hydrogens on newly created atoms. Validation predicts the atom
  count, Hill formula and charge that the applied operation returns.
- [Acceptance run 50671657718](https://github.com/evangelistalab/vibemol/actions/runs/50671657718)
  passed all 23 jobs on attempt 1. All 39 browser suites passed with an
  empty accepted set, both exporters, all command, embed, grid and Build
  completion records, 115 Edit API comparisons, 26 atomic rejections,
  seven catalog sites and 68 Forte2 cases. Both workers matched 102
  captures exactly, with all minima met in eight identity contexts.
  Units, WebKit, all 35 construction stages and published Forte2
  compatibility passed. The Psi4 path check found no applicable changes.
  The widget job passed 632 widget tests and 37 MCP tests with zero
  MCP skips. The projection changed only 204 version leaves.
- The Build module took 150.042 s in CI. Francesco accepted the 0.042 s
  overrun as runner variation. Locally, the module grew from 31.016 s
  to 32.950 s (one-minute load 6.24–7.20 and 8.42–9.75, respectively).
- [Pages run 50676878063](https://github.com/evangelistalab/vibemol/actions/runs/50676878063)
  deployed the merge. Both index routes, all 151 linked versioned assets
  and the grid worker matched the merge byte-for-byte. Live embed `ready`
  and `app.info` reported 0.11.1 and command version 1. All 57 command
  IDs matched. The 50 catalog entries at `ready` matched the second call
  ten seconds later.
- Clean pip and uvx installs from `v0.11.1` both passed `vibemol-mcp --check`
  against vibemol.org with 57 commands and 50 catalog entries. Using the
  tagged server with `hydrogens: "adjust"`, `placeAtom` gave `CH4`,
  `replaceHydrogen` gave `C2H6` and `growAtom` along a replaceable
  hydrogen direction from `build_sites` gave `C2H6O`. Validation matched
  all three receipts. The final bonds confirmed ethanol.
  The automatic [main run 50676879379](https://github.com/evangelistalab/vibemol/actions/runs/50676879379)
  is monitored separately under the merge rule.

## 0.11.0 release — 2026-12-20

- **VibeMol and vibemol-widget 0.11.0** shipped in [PR #158](https://github.com/evangelistalab/vibemol/pull/158).
  Merge `ea901ff6119007838acc543f2f9cac868ee211c2` and tested head
  `521fcaf039d0acc6a4e0684480e65f78c4149554` share tree
  `0d042b3f71db1abd0a90599de29dc1a7f0848caf`. Annotated tag
  `v0.11.0` (object `31cf9c8c1cedd46964d265365bd2ef86ab5eafed`)
  points to the merge. [Release notes](docs/releases/v0.11.0.md)
- The [MCP server](docs/api/mcp.md) starts its own Chromium profile and
  exposes 57 registry tools and four local tools. In `--offline` mode it
  starts no browser and exposes only `results_check` and `results_summary`.
  Install the optional extra from Git with Python 3.11 or newer.
  [Results session](docs/api/mcp-sessions/analysis.md) ·
  [Build session](docs/api/mcp-sessions/build.md)
- [Acceptance run 50586585414](https://github.com/evangelistalab/vibemol/actions/runs/50586585414)
  passed all 23 jobs on attempt 1. All 39 browser suites passed once with
  an empty accepted set, both exporters, all command, embed and grid
  completions, 115/26 Edit API records and 68 Forte2 cases. The two
  workers matched 102 captures exactly, with eight identity contexts
  meeting all minima. Units, WebKit, 35 construction stages and published
  Forte2 compatibility passed. The Psi4 path check found no applicable
  changes. The projection changed only 204 version leaves and preserved
  capture provenance.
- The [widget job](https://github.com/evangelistalab/vibemol/actions/runs/50586585414/job/156091079801)
  passed 632 existing tests. Its separate MCP command passed 37 tests
  with zero skips in 39.24 s, within the 180 s budget.
  [Run 50581675078](https://github.com/evangelistalab/vibemol/actions/runs/50581675078) remains failed on
  attempt 1. The compatibility job collected the optional MCP modules
  before filtering by marker. They now guard imports with `pytest.importorskip`.
- [Pages run 50632333089](https://github.com/evangelistalab/vibemol/actions/runs/50632333089)
  deployed the merge. Both index routes, all 151 linked versioned assets
  and the grid worker matched the merge byte-for-byte. Live embed `ready`
  and `app.info` returned 0.11.0 and command version 1. All 57 command
  IDs matched. The 50 Build entries at `ready` matched a second call
  ten seconds later. A clean pip install and a separate uvx install
  from `v0.11.0` both passed `vibemol-mcp --check` on vibemol.org,
  reporting 0.11.0, command version 1, 57 commands and 50 catalog entries.
  Both used MCP 2.4.0, Playwright 1.66.1 and Chromium 161.0.8219.4.
  The automatic [main run 50632334166](https://github.com/evangelistalab/vibemol/actions/runs/50632334166)
  is monitored separately under the merge rule.

## 0.10.35 release — 2026-12-19

- **VibeMol 0.10.35** shipped in [PR #157](https://github.com/evangelistalab/vibemol/pull/157).
  Merge `45747efdb383566069da0315c1f953798dba09d5` and tested head
  `110da9349ac4f629f05c09298f6175664ca8c7bc` share tree
  `513d02975038266f9259f74020b045ba85fec5b5`. Annotated tag
  `v0.10.35` (object `87197d29debf6f402b490fcddc876d19cfea79bd`)
  points to the merge. This maintenance release changes browser test
  scheduling. The runtime changes only version strings.
- The unchanged refresh tool used [50551023846](https://github.com/evangelistalab/vibemol/actions/runs/50551023846),
  [50553454064](https://github.com/evangelistalab/vibemol/actions/runs/50553454064) and
  [50553707414](https://github.com/evangelistalab/vibemol/actions/runs/50553707414).
  Each of the 42 entries has three direct measurements. The 12 shards
  have a target of 819.31 s. Premerge keeps all four parts and their
  original sections and checkpoint counts.
- [Acceptance run 50562274294](https://github.com/evangelistalab/vibemol/actions/runs/50562274294)
  passed all 23 jobs on attempt 1. All 39 suites passed once with an empty
  accepted set, both exporters, all command, embed and grid completions,
  115/26 Edit API records and 68 Forte2 cases. The two workers matched
  102 captures exactly, with eight identity contexts meeting all minima.
  Units, WebKit, 35 construction stages and 632 widget tests passed.
  The compatibility path checks found no applicable changes. App-scope
  let bindings stayed at 258/260. The projection changed exactly 204
  version leaves and preserved capture provenance.
- The longest browser job was `balanced-3` at 22 min 24 s. The largest
  contributors to the three warnings above 25% were Calculations on
  `balanced-3`, Orbitals and Scenes on `balanced-5` and Camera Depth on
  `balanced-10`. Francesco accepted the variation across runs and kept
  the generated plan unchanged.
- [Pages run 50564949844](https://github.com/evangelistalab/vibemol/actions/runs/50564949844)
  deployed the merge. Both index routes, 151 linked versioned assets and
  the grid worker matched the merge byte-for-byte. Live embed `ready` and
  `app.info` returned 0.10.35 and command version 1. All 57 command IDs
  matched. `build.catalog` at `ready` returned the same 50 entries as ten
  seconds later. The automatic [main run 50564951188](https://github.com/evangelistalab/vibemol/actions/runs/50564951188)
  is monitored separately under the merge rule.
  [Release notes](docs/releases/v0.10.35.md)

## 0.10.34 release — 2026-12-19

- **VibeMol 0.10.34** shipped in [PR #156](https://github.com/evangelistalab/vibemol/pull/156).
  Merge `c50a28b59c862cd9d1cee034406bc5c2e10705fa` and tested head
  `26f9896126fef91c21217ce8b49b4395168cd0cc` share tree
  `46fd755aa69494b6c095c84610f86fb1b1728f9e`. Annotated tag
  `v0.10.34` (object `2eef71dd80d3cc812ff63d392dfc65302b4b73d3`)
  points to the merge. Six Build and Edit commands bring the registry
  to 57. `files.load` accepts explicit XYZ units. The matching notebook
  helpers are in vibemol-widget 0.10.0.
- [Acceptance run 50551023846](https://github.com/evangelistalab/vibemol/actions/runs/50551023846)
  passed all 22 jobs on attempt 1. It verified 39/0/39 with an empty
  accepted set, both exporters, all command, embed and grid completions,
  115/26 Edit API records and 68 Forte2 cases. Both workers matched
  102 captures with an exact repeat and eight identity contexts meeting
  all minima. Units, WebKit, 35 construction stages and 632 widget tests
  passed. Published Forte2 passed 59 tests with two skips. The Psi4
  path check found no applicable changes. App-scope let bindings stayed
  at 258/260.
- [Recording 50533606569](https://github.com/evangelistalab/vibemol/actions/runs/50533606569)
  produced four identical serializations. The only addition in each of
  102 captures was `VibeMolFragments.ready`. The version projection
  changed 204 leaves and preserved capture provenance.
- After [run 50545095751](https://github.com/evangelistalab/vibemol/actions/runs/50545095751),
  the Build checks moved to `imports` immediately after the grid checks.
  They took 113.69 s against a 150 s limit. `structure-and-imports` took
  442.04 s and `commands-and-embed` took 671.09 s. Francesco accepted
  the 4 min 18 s lead against the 5 min target because `balanced-6`,
  which now runs Build, finished with the middle group of shards.
  `balanced-7` remained the longest shard. The plan was unchanged.
- [Pages run 50553452651](https://github.com/evangelistalab/vibemol/actions/runs/50553452651)
  deployed the merge. Both index routes, 151 linked versioned assets
  and the grid worker matched the merge byte-for-byte. Live embed
  `ready` and `app.info` reported 0.10.34 and command version 1.
  `VibeMolCommands.list()` matched all 57 expected IDs. A `build.catalog`
  request sent directly in the `ready` handler returned all 50 entries,
  identical to the catalog ten seconds later. The automatic
  [main run 50553454064](https://github.com/evangelistalab/vibemol/actions/runs/50553454064)
  is monitored separately under the merge rule.
  [Release notes](docs/releases/v0.10.34.md)

## 0.10.33 release — 2026-12-18

- **VibeMol 0.10.33** shipped in [PR #155](https://github.com/evangelistalab/vibemol/pull/155).
  Merge `a34d1d5c3be600edc3d7ac8b948f36fa06244f2c` and tested head
  `a47327201e8f56057a80f1dcab8c582c09a054ce` share tree
  `7ea1b4c8226ff627a246dec01a2d6d3cf0be407e`. Annotated tag
  `v0.10.33` (object `a51058f13eb0c5bd53d80f14c4656c22b7169eb3`)
  points to the merge. Molden and Results now share a screened grid
  evaluator. Large interactive selections use a worker. Commands remain
  synchronous, and the main thread still builds the surface mesh.
- [Acceptance run 50432145075](https://github.com/evangelistalab/vibemol/actions/runs/50432145075)
  passed all 22 jobs on attempt 1. It verified 39/0/39 with an empty
  accepted set, both exporters, all command and embed completion records,
  one grid completion, the 115/26 Edit API matrix and 68 Forte2 cases.
  Both workers matched 102 captures exactly, with eight identity contexts
  meeting all minima. Units, WebKit, all 35 construction stages and 625
  widget tests passed. The Forte2 and Psi4 path checks found no applicable
  changes. App-scope let bindings stayed at 258/260.
- [Recording 50363647906](https://github.com/evangelistalab/vibemol/actions/runs/50363647906)
  produced four identical serializations of 102 captures. The only API
  addition was `VibeMolMoldenGrid` with five members. Projection changed
  exactly 204 version leaves and preserved capture provenance.
- The grid cases moved to `imports` after [run 50370052955](https://github.com/evangelistalab/vibemol/actions/runs/50370052955).
  Against [base run 50230494116](https://github.com/evangelistalab/vibemol/actions/runs/50230494116),
  `orbitals-and-scenes` took 1,037.45 s vs 1,036.46 s. The approved
  comparison uses the raw increase of 0.99 s. Edit Picking fell from
  403.11 s to 383.52 s, inflating the normalized increase to 53.98 s.
  `structure-and-imports` added 149.38 s after normalization, within
  240 s. Its shard finished 12 min 54 s before the longest browser shard.
- [Pages run 50441654207](https://github.com/evangelistalab/vibemol/actions/runs/50441654207)
  deployed the merge. Both index routes, 151 linked versioned assets and
  the grid worker matched the merge byte-for-byte. Live embed `ready` and
  `app.info` returned 0.10.33 and command version 1. The registry listed
  all 51 expected commands. For the water lattice, the worker returned
  102,600 floats with the same hash as CI. The first orbital appeared
  without synchronous fallback. The automatic [main run 50441655539](https://github.com/evangelistalab/vibemol/actions/runs/50441655539)
  is monitored separately under the merge rule.
  [Release notes](docs/releases/v0.10.33.md)

## 0.10.32 release — 2026-12-18

- **VibeMol 0.10.32** shipped in [PR #154](https://github.com/evangelistalab/vibemol/pull/154).
  Merge `627fda3da4623925e2accb39bd94bcb5f8503e69` and tested head
  `fc83043a5e3a69d70ae575078145a92ed413ccac` share tree
  `64639304ca321fd6d35097b85222e5f3dd81fb28`. Annotated tag
  `v0.10.32` (object `44c8ae573731f2906c3be6ad06bdca220093c96c`)
  points to the merge. The command registry grew from 39 to 51 commands.
  The twelve additions have matching helpers in vibemol-widget 0.9.0.
- [Acceptance run 50226241043](https://github.com/evangelistalab/vibemol/actions/runs/50226241043)
  passed all 22 jobs on attempt 1. It verified 39/0/39 with an empty
  accepted set, both exporters, all five command and embed completion
  records, the 115/26 Edit API matrix and 68 Forte2 cases. Both workers
  matched 102 captures with an exact repeat and eight identity contexts
  with all minima. Units, WebKit, all 34 construction stages, 625 widget
  tests and published Forte2 compatibility passed. The Psi4 path check
  found no applicable changes. App-scope let bindings stayed at 258/260.
- [Recording 50217536196](https://github.com/evangelistalab/vibemol/actions/runs/50217536196)
  produced four identical serializations. Each capture gained the twelve
  declared members, including both members of `VibeMolScenes`, with zero
  other changes. The projection changed 204 version leaves and preserved
  capture provenance. Review restored the original View Reset reason
  alongside the Track A reason in the Edit API ledger.
- The `run_commands` section took 622.960 s after normalization against
  [base run 50152682753](https://github.com/evangelistalab/vibemol/actions/runs/50152682753),
  a change of +165.493 s against the 240 s budget. Smoke now waits for the
  bond order, orbit and distance cues to be visible before reading their
  boxes ([#153](https://github.com/evangelistalab/vibemol/issues/153)).
- [Pages run 50229803216](https://github.com/evangelistalab/vibemol/actions/runs/50229803216)
  deployed the merge. Both index routes and all 150 linked versioned
  assets matched the merge byte-for-byte. Live embed `ready` and
  `app.info` returned 0.10.32 and command version 1.
  `VibeMolCommands.list()` returned all 51 expected command IDs.
  The automatic [main run 50229805052](https://github.com/evangelistalab/vibemol/actions/runs/50229805052)
  is monitored separately under the merge rule.
  [Release notes](docs/releases/v0.10.32.md)

## 0.10.31 release — 2026-12-17

- **VibeMol 0.10.31** shipped in [PR #152](https://github.com/evangelistalab/vibemol/pull/152).
  Merge `57146ebe5258b19b91f846df4ccbe2f0fee9ed49` and tested head
  `588a105dd8c53c7f040a12282b54b0658fa45988` share tree
  `7a55cc48ca524cc9507db2fc6c8d9a1c72830a49`. Annotated tag
  `v0.10.31` (object `590fd5f86f09f44b018bb3fb05b51bc0260e7d53`)
  points to the merge.
- [Acceptance run 50127139401](https://github.com/evangelistalab/vibemol/actions/runs/50127139401)
  passed all 22 jobs on attempt 1. It passed 39/0/39 with the accepted set
  empty, all completion records, the 115/26 Edit API matrix, 68 Forte2
  cases, 102 captures twice with an exact repeat, eight identity contexts
  with all minima, units, WebKit, all 34 construction stages, 609 widget
  tests and both published-package compatibility jobs. The projection
  changed 204 version leaves and preserved capture provenance.
- [Run 49596458531](https://github.com/evangelistalab/vibemol/actions/runs/49596458531)
  stays failed on attempt 1. Smoke expected a divider between rows in
  different spin channels. A divider requires a visible occupied and a
  visible virtual row in the same channel. The corrected check covers
  the two visible rows and the absence of a divider.
- For the Premerge budget, divide the changed sections' candidate times by
  the candidate/base ratio of the summed times of the unchanged sections
  in the same part. Against [run 49367788693](https://github.com/evangelistalab/vibemol/actions/runs/49367788693),
  the four unchanged sections took 282.837 / 193.827 = 1.459224 times as
  long. The two changed sections added 32.6 s after normalization, or
  47.7 s at a ratio of 1.41, within the 60 s budget.
- [Pages run 50151715105](https://github.com/evangelistalab/vibemol/actions/runs/50151715105)
  deployed the merge. Both live index routes and all 150 linked versioned
  assets matched it byte-for-byte. Embed `ready` and `app.info` reported
  0.10.31 and command version 1. The live reader verified the far-point
  probes in `probes-far-point-zero` and `probes-far-point-zero-pure`
  with no diagnostics. The automatic [main run 50151717274](https://github.com/evangelistalab/vibemol/actions/runs/50151717274)
  is monitored separately under the merge rule.
  [Release notes](docs/releases/v0.10.31.md)

## 0.10.30 release — 2026-12-15

- **VibeMol 0.10.30** shipped in [PR #151](https://github.com/evangelistalab/vibemol/pull/151).
  Merge `09a7d6771bf2b17281fd3bc5f0b4a62d9405c25a` and tested head
  `6f2f3a3f0c96620ad68f8b4d6f8f2d382b5261ba` share tree
  `b1debba9c70958a03eac2ee7c999b7c9440e50a2`. Annotated tag object
  `ffa5bd274a9692688a41a6cd65b0fb92cbd6396a` points to the release merge.
- [Acceptance run 49367788693](https://github.com/evangelistalab/vibemol/actions/runs/49367788693)
  passed all 22 jobs on attempt 1. It passed 39/0/39 with an empty accepted
  set, all completion records, the 115/26 Edit API matrix, 68 Forte2 cases,
  102 captures twice with an exact repeat, eight identity contexts, units,
  all 34 construction stages, WebKit, both published compatibility jobs and
  603 widget tests. The version projection changed 204 leaves and preserved
  capture provenance.
- [Pages run 49555521373](https://github.com/evangelistalab/vibemol/actions/runs/49555521373)
  deployed the merge. Both index routes and all 150 linked versioned assets
  matched it byte-for-byte. Embed ready and `app.info` reported 0.10.30 and
  command version 1. Loading `rigid-motion-extreme-mode` through the live
  embed returned `mode-rigid-motion` as `inconsistent` at
  `$.vibrations.modes` with code `mode-contaminated` and projection norm 1.
  The automatic [main run 49555523948](https://github.com/evangelistalab/vibemol/actions/runs/49555523948)
  is monitored separately under the merge rule.
- The local 15,812-recipe sweep returned reports throughout, with exact
  agreement between the readers across 31,624 browser-profile comparisons.
  CI checks 2,100 recipes, 100 per base document, and ten fixed document
  digests. The mutation tests took 139.553 s in Python and 26.873 s in Node
  on the CI runners. All 119 existing corpus cases and 140 existing report
  entries per browser profile stayed byte-identical.
  [Release notes](docs/releases/v0.10.30.md)

## 0.10.29 release — 2026-12-12

- **VibeMol 0.10.29** shipped in [PR #149](https://github.com/evangelistalab/vibemol/pull/149).
  The release merge `179bf87e1e2083545d2ca672656022ec05d58631` and tested head
  `32f3eddaf1b0298d754da9ebf4070c332e4676bf` share tree
  `4f6667de154241cb2d331a911fcbe367c739df10`. Annotated tag object
  `d6aedcde906bd28a4a666dcd0bf35fbd84a082f1` points to the release merge.
- [Acceptance run 49052809204](https://github.com/evangelistalab/vibemol/actions/runs/49052809204)
  passed on attempt 1 at 39/0/39 with an empty accepted set, both exporters,
  all completion records, the 115/26 Edit API matrix and 68 Forte2 cases.
  It passed 102 captures twice with an exact repeat, eight identity contexts
  with all minima, units, 34 construction stages, WebKit and the widget suite.
  The version projection changed exactly 204 leaves and preserved capture provenance.
- [Run 49042094616](https://github.com/evangelistalab/vibemol/actions/runs/49042094616)
  reproduced the interruption against the unchanged main runtime. The preview
  started at 1.022 s and the Figure dock became inert at 1.037 s.
  [The first candidate run 49049161168](https://github.com/evangelistalab/vibemol/actions/runs/49049161168)
  stays failed. Its test checked for an idle preview in a separate browser task,
  allowing an earlier preview's blob to arrive during the hold. The corrected
  test waited 885.5 ms for Refresh to enable in the same task that started the
  Format hold. All six interaction holds passed in acceptance CI.
- [Pages run 49056985209](https://github.com/evangelistalab/vibemol/actions/runs/49056985209)
  deployed the merge. Both index routes and all 150 linked versioned assets
  matched it byte-for-byte. Embed ready and `app.info` reported 0.10.29 and
  command version 1. In the live Figure check, Width changed from 6.5 to 3 in.
  Background retained focus for 1.402 s with zero inert mutations and zero
  preview changes. Choosing Transparent produced a fresh 720 × 404 preview.
  The automatic [main run 49056986451](https://github.com/evangelistalab/vibemol/actions/runs/49056986451)
  is monitored separately under the merge rule.
  [Release notes](docs/releases/v0.10.29.md)

## 0.10.28 release — 2026-12-12

- **VibeMol 0.10.28** shipped in [PR #148](https://github.com/evangelistalab/vibemol/pull/148).
  The release merge `e52e24d67b52f24955bb3297e7ba20343fbc1814` and tested head
  `59de3791d3e207788942265024bebf68eae7feee` share tree
  `989a0f5171c28408fe50a8b4841aa35a2784305b`. Annotated tag object
  `def14beab542411f2140c41e37464ee538d96e40` points to the release merge.
- [Acceptance run 49028084152](https://github.com/evangelistalab/vibemol/actions/runs/49028084152)
  passed on attempt 1 at 39/0/39 with an empty accepted set, both exporters,
  the 115/26 Edit API matrix, all 68 Forte2 cases and every completion record.
  It passed 102 captures twice with an exact repeat, eight identity contexts
  with all minima, units, 34 construction stages, WebKit and 580 widget tests.
  Published Forte2 passed 59 tests with two optional skips. Published Psi4 passed
  all eight tests. The version projection changed exactly 204 leaves and
  preserved capture provenance.
- [Pages run 49035008146](https://github.com/evangelistalab/vibemol/actions/runs/49035008146)
  deployed the release merge. Both index routes and all 150 linked versioned
  assets matched it byte-for-byte. Embed ready and `app.info` reported
  0.10.28 and command version 1. The live H₂ fixture showed both 10 × 10
  correlation pair matrices. Clicking cell (0, 1) opened only orbitals 1
  and 2 for `active-space`, then only 11 and 12 for `max-correlated-0`.
  The automatic [main run 49035009678](https://github.com/evangelistalab/vibemol/actions/runs/49035009678)
  is monitored separately under the merge rule.
- The kit and browser agree on 119 cases and 21 base documents. Unknown
  properties warn and stay out of the checks and displays. Repeated rows
  reject the affected property entry. `properties.entries` revision 1 remains
  provisional under Step 4 decision 11. Promotion awaits the Forte2 adapter's
  AVAS `selection.score` export.
  [Release notes](docs/releases/v0.10.28.md) · [Format](docs/formats/vibemol-results-v2.md)

## 0.10.27 release — 2026-12-11

- **VibeMol 0.10.27** shipped in [PR #147](https://github.com/evangelistalab/vibemol/pull/147).
  The release merge `573c8eae3691b98769e59fddc214f7dda358f631` and tested head
  `bab6facb2f366612c36e4cef9539bb1e3fdd1089` share tree
  `83b1117c863708102a02dbd58a44a0104114f53f`. Annotated tag object
  `868e38ece92fbffb9241a9602578a6d9aa22e6ba` points to the release merge.
- [Acceptance run 48912272711](https://github.com/evangelistalab/vibemol/actions/runs/48912272711)
  passed on attempt 1 at 39/0/39 with an empty accepted set, both exporters,
  the 115/26 Edit API matrix, all 68 Forte2 cases and every completion record.
  It passed 102 captures twice with an exact repeat, eight identity contexts,
  units, 34 construction stages, WebKit and 555 widget tests.
  Published Forte2 and Psi4 compatibility passed. The release projection
  changed exactly 204 version leaves and kept the existing capture provenance.
- [Pages run 48917230527](https://github.com/evangelistalab/vibemol/actions/runs/48917230527)
  deployed the release merge. Both index routes and all 113 versioned runtime
  assets matched it byte-for-byte. The embed's ready and `app.info` reported
  0.10.27 and command version 1. The live H₂ fixture returned five verified
  configurations and matching orbital indices. A version 3 session round trip
  preserved the readback. A repeated row rejected only the configuration block.
  The automatic [main run 48917231558](https://github.com/evangelistalab/vibemol/actions/runs/48917231558)
  is monitored separately under the merge rule.
- `states.configurations` revision 1 is stable from 0.10.27. The published
  Forte2 compatibility suite exercises `vibemol.forte2.results(..., analysis=("configurations",))`.
  The kit and Browser profile agree on `forte2-h2-analysis` and the five
  configuration cases listed in Appendix C.1. Repeated property rows are
  rejected by the kit. Their browser validation belongs to Step 4c.
  [Release notes](docs/releases/v0.10.27.md) · [Format](docs/formats/vibemol-results-v2.md)

## 0.10.26 release — 2026-12-11

- **VibeMol 0.10.26** shipped in [PR #146](https://github.com/evangelistalab/vibemol/pull/146).
  The release merge `f52d4e2d9d5e196281dd6cef89f4b75086bb514c` and tested head
  `6f30f258da2a72f043471768f2b79cc15d46e0dc` share tree
  `831cdc117d72957e50319606810c9ea6c541ddfa`. Annotated tag object
  `fb44c18671b4c95fb5b4c3e8e677c11bbad9e6a3` points to the release merge.
- [Acceptance run 48625772059](https://github.com/evangelistalab/vibemol/actions/runs/48625772059)
  passed on attempt 1 at 39/0/39 with an empty accepted set, both exporters,
  the 115/26 Edit API matrix, all 68 Forte2 cases and every completion record.
  It passed 102 captures twice with an exact repeat, eight identity contexts
  with all minima, units, 34 construction stages, WebKit and 536 widget tests.
  Published Forte2 passed 59 tests with two skips. Published Psi4 passed eight.
- [Recording 48620545633](https://github.com/evangelistalab/vibemol/actions/runs/48620545633)
  produced four identical serializations of 102 captures. Each added exactly
  `BROWSER_CAPABILITIES` to ResultsReport, ResultsCore and ResultsFormat.
  The projection changed exactly 204 version leaves and retained capture provenance.
- [Pages run 48848229749](https://github.com/evangelistalab/vibemol/actions/runs/48848229749)
  deployed the release merge. Both index routes and all 113 versioned runtime
  assets matched it byte-for-byte. The embed's ready and `app.info` reported
  0.10.26 and command version 1. The live H₂ fixture returned ten full-precision
  occupations and a verified spectrum check. Version 3 session restore
  reproduced the same readback. The automatic
  [main run 48848232092](https://github.com/evangelistalab/vibemol/actions/runs/48848232092)
  is monitored separately under the merge rule.
- `orbitals.spectra` revision 1 is stable from 0.10.26. The published Forte2
  compatibility suite exercises `vibemol.forte2.results(..., analysis=("spectra",))`.
  The kit and Browser profile agree on `forte2-h2-analysis`,
  `invalid-spectrum` and `spectrum-active-total-mismatch`. The Browser profile
  is the default for v2 reports. Other versions keep the core profile.
  [Release notes](docs/releases/v0.10.26.md) · [Format](docs/formats/vibemol-results-v2.md)

## 0.10.25 release — 2026-12-09

- **VibeMol 0.10.25** shipped in [PR #144](https://github.com/evangelistalab/vibemol/pull/144).
  Release merge `56a8324145eaa292fdd8f7e4e0cb6519deea0365` and tested head
  `5895aa2eb36266893ee091925907ea21ae38a485` share tree
  `1dda31d0799d215afe4ac3b7e9ee96d2eb0ac2c7`. Annotated tag object
  `2c76c12a2bc57363f209a42d0745686e03de8429` points to the release merge.
- [Acceptance run 48392058514](https://github.com/evangelistalab/vibemol/actions/runs/48392058514)
  passed on attempt 1 at 39/0/39 with an empty accepted set, both exporters,
  the 115/26 Edit API matrix, 68 Forte2 cases and all completion records.
  It passed 102 captures twice with an exact repeat, eight identity contexts
  with all minima, 34 construction stages, 833 Node and 265 Python units,
  WebKit, and 422 widget tests. The original candidate's
  [run 48342798392](https://github.com/evangelistalab/vibemol/actions/runs/48342798392)
  remains failed on attempt 1 after the
  [Ubuntu mirror incident](https://github.com/evangelistalab/vibemol/issues/43#issuecomment-7563936225).
- [Recording 48336746988](https://github.com/evangelistalab/vibemol/actions/runs/48336746988)
  produced four identical serializations of 102 captures. The only recorded
  additions were `VibeMolResultsCore.read`, `VibeMolResultsFormat.check` and
  `VibeMolResultsFormat.BROWSER_CORE_CAPABILITIES`. The release projection
  changed exactly 204 version leaves and preserved capture provenance.
- [Pages run 48396762938](https://github.com/evangelistalab/vibemol/actions/runs/48396762938)
  deployed the release merge. Both index routes and 113 versioned runtime assets
  matched the merge byte-for-byte. Embed ready and `app.info` reported 0.10.25
  and command version 1. The automatic
  [main run 48396764244](https://github.com/evangelistalab/vibemol/actions/runs/48396764244)
  is monitored separately under the merge rule.
- Live cyclopropene Results v2 showed all 62 renderable orbitals and returned
  a 320 × 240 PNG with 7,709 non-background pixels. Reversing the transition
  kept 8.808266721258109 eV, 140.75890564709337 nm and verified strength.
  Session version 3 preserved the original v2 document and rebuilt the same
  Results readback. The v1 control saved a version 2 session.
  [Release notes](docs/releases/v0.10.25.md) · [Format](docs/formats/vibemol-results-v2.md)

## 0.10.22 release — 2026-12-04

- **VibeMol 0.10.22** and **vibemol-widget 0.7.0** shipped in
  [PR #129](https://github.com/evangelistalab/vibemol/pull/129). The merge
  `634bd10cc53f234b0eada700cb2cf4c1dd35d796` and the tested head
  `6efce6de8c8793f42a9450ee306a16176d67b088` both have tree
  `4237f039202ef5d74b4d32a3316d6e96af8e28fe`.
- [First PR run 47269526726](https://github.com/evangelistalab/vibemol/actions/runs/47269526726)
  passed 39/0/39 with an empty accepted set, the 115/26 Edit API matrix,
  both exporters, the embed and Step 3b completion records, and 68 Forte2
  cases. It passed 102 captures twice with an exact repeat, eight identity
  contexts with all minima, all 33 construction stages, units, WebKit, and
  118 widget tests. [Published Psi4 compatibility](https://github.com/evangelistalab/vibemol/actions/runs/47269526726/job/144828427646)
  passed all eight tests with conda-forge Psi4 1.11.
- [Pages run 47272465852](https://github.com/evangelistalab/vibemol/actions/runs/47272465852)
  deployed the merge. Annotated tag object `0b6247a38f2008a3f7786382e076092f6b40a385` points to it.
  The post-merge [main run 47272467294](https://github.com/evangelistalab/vibemol/actions/runs/47272467294)
  is monitored separately. The tested PR tree supplies release acceptance.
- The live index, bootstrap, application, and both readers matched the
  merge byte-for-byte. The embed returned 0.10.22 and command version 1
  for ready and app.info. Native drops of the two Psi4 water files
  agreed within 2.14e-11 across 24 orbitals and 200 sample points per
  orbital. Their 640 × 460 PNGs were identical and non-blank.
- The version projection changed exactly 204 leaves in 102 captures.
  Molden and results readers now normalize contractions, preserving the
  exact coefficients of already-normalized fixtures. The capture inputs
  contain no Molden basis.
  [Molden conformance](docs/maintenance/psi4-molden-conformance.md) ·
  [Release notes](docs/releases/v0.10.22.md)
- JupyterLab Run All produced three non-blank 640 × 460 gallery images
  with Psi4 1.11, widget 0.7.0 and live VibeMol 0.10.21. The strongest
  transition was S0→S6 at 0.42492083 Eh with oscillator strength
  0.48671278. The C=O stretch was mode 4 at 1832.68 cm⁻¹.
  [Formaldehyde tutorial](python/examples/psi4_formaldehyde.ipynb)

## 0.10.20 release — 2026-12-03

- **VibeMol 0.10.20** and **vibemol-widget 0.5.0** shipped in
  [PR #127](https://github.com/evangelistalab/vibemol/pull/127).
  Merge `489fe7e7dc12acb71aeb3df20ba9d2eaf78172a6` equals tested head
  `1682894c807ab35334653f34fcd06a29a13d80e5` in tree
  `76611377342b43d5834dcfdeacc21bce9b3f9ca7`. Annotated tag object
  `d7d9e5bc19364265daf401fa9ada81d7a1698b6e` points to the merge.
- [Recording 47176758503](https://github.com/evangelistalab/vibemol/actions/runs/47176758503)
  produced four identical raw serializations of 102 captures with six
  declared additions and zero other differences. The release projection
  changed 204 version leaves and preserved capture provenance. The
  CI-only recording branch was deleted.
- [PR CI 47186112293](https://github.com/evangelistalab/vibemol/actions/runs/47186112293)
  passed on attempt 1 at 39/0/39 with an empty accepted set, 68 Forte2 cases,
  115/26 Edit API records, both exporters and the embed and Step 3b records.
  It passed 102 captures twice with an exact repeat, eight identity contexts,
  all 31 construction stages, units, WebKit and 83 widget tests. Published
  Forte2 2026.12.3 passed 26 tests and skipped the optional Molden writer.
- [Pages 47192360976](https://github.com/evangelistalab/vibemol/actions/runs/47192360976)
  deployed the merge. Live index, asset bootstrap and results reader matched
  it byte-for-byte. Embed ready and app.info reported 0.10.20 and command
  version 1. The dropped cyclopropene file matched all 62 Molden orbital
  rows to within 7.14e-12 Eh and 8.66e-14 electrons, with exact discrete
  fields. The water frequencies matched the fixture exactly.
  [Automatic main CI 47192363323](https://github.com/evangelistalab/vibemol/actions/runs/47192363323)
  is monitored separately.
- JupyterLab Run All on vibemol.org produced six non-blank 640 × 460 images
  at widget 0.5.0 and Forte2 2026.12.3. It reported oscillator strength
  0.278215 and a C=C stretch at 1779.66 cm⁻¹. VibeMol 0.10.19 refused
  session version 2 and preserved the open scene and buffers.
  [Tutorial](python/examples/forte2_cyclopropene.ipynb) ·
  [Release notes](docs/releases/v0.10.20.md)

## 0.10.17 release — 2026-11-25

- **0.10.17** is live at merge `eddee08d9e045223a0323171e25b978506a47f6d` from
  [PR #121](https://github.com/evangelistalab/vibemol/pull/121).
  Annotated tag object `b43553f3520e9617f4c81f7d891cbc6dc7d59492` points to the merge.
  The merge tree equals the tree of tested head `993eb0bf2463d7f9bedd856d50471f3ee64046cd`.
  [PR run 45629444270](https://github.com/evangelistalab/vibemol/actions/runs/45629444270)
  passed 39/0/39 with an empty accepted set, 68 forte2 cases, the 115/26
  Edit API matrix, both exporters, the embed and Step 3b completion records,
  102 captures twice with exact repeat, eight identity contexts with all
  minima, units, WebKit, construction, and the notebook widget suite.
- [Original PR run 45545769227](https://github.com/evangelistalab/vibemol/actions/runs/45545769227)
  stays failed. Removing the Calculations-entry refit exposed a camera-dependent
  test expectation for popup placement. Francesco approved measuring the popup
  from the picker's selection bounds. The first run of the corrected head
  measured 14.011622 px against the 14 ± 0.5 px contract.
- [Pages run 45633649348](https://github.com/evangelistalab/vibemol/actions/runs/45633649348) deployed the merge. Live
  `index.html` and `asset-urls.js` matched the merge byte-for-byte and
  served 0.10.17. The embed `ready` and successful `app.info` reported
  app version 0.10.17 and command version 1. The panel row, outliner eye and
  Measure round-trip preserved the camera in perspective and orthographic
  projections (30/30 live comparands).
  [Main run 45633650662](https://github.com/evangelistalab/vibemol/actions/runs/45633650662) is monitored separately.
- Orbital visibility and ordinary mode switches preserve position, target,
  up and zoom. Explicit view actions, new-scene fits, the Edit hidden-target
  fit, session restore and export framing retain their existing behavior.
  The app-scope let count is 258, within the 260 cap. Projecting 0.10.17
  changed 204 version leaves across 102 captures and preserved capture provenance.
  [Camera refit inventory](docs/maintenance/camera-refit-inventory.md) ·
  [Release notes](docs/releases/v0.10.17.md) ·
  [Hidden Orbitals group follow-up](https://github.com/evangelistalab/vibemol/issues/122)

## 0.10.16 release — 2026-11-24

- **0.10.16** is live at merge `082bc6b6b3c4ef2b404b20bd79ff4be71025336b`
  from [PR #115](https://github.com/evangelistalab/vibemol/pull/115). Its
  tree matches tested head `13789e92`. [PR run
  45501886299](https://github.com/evangelistalab/vibemol/actions/runs/45501886299)
  passed 37/0/37 with an empty accepted set, the 115/26 Edit API matrix,
  all completion records, 102 captures twice with exact repeat, eight identity
  contexts with all minima, units, WebKit, construction, and 32 widget tests.
  [Pages run 45510050986](https://github.com/evangelistalab/vibemol/actions/runs/45510050986)
  deployed the merge. The automatic [main run
  45510051314](https://github.com/evangelistalab/vibemol/actions/runs/45510051314)
  is monitored separately.
- Live `index.html`, `asset-urls.js` and `vectors-model.js` matched the merge
  byte-for-byte and served 0.10.16. The embed's `ready` and successful
  `app.info` reported app version 0.10.16 and command version 1. The
  cyclopropene SA2-CAS fixture returned three active occupations of 1.989,
  1.480 and 0.530 to three decimals. `view.snapshot` returned a 640 × 460
  PNG with 40,708 non-background pixels. App Undo removed the arrow added
  through `vectors.setArrow` and restored the previous empty vector list.
- The three Step 3b namespaces contain 19 named members. [Restore recording
  45469321152](https://github.com/evangelistalab/vibemol/actions/runs/45469321152)
  added only `VibeMolVectorsModel.restore` to the previous #115 captures.
  All four serializations matched across 102 captures.
- Vector mutations add one **Vectors** step to Edit history. Undo and Redo
  restore complete vector state. Unchanged commands preserve Redo.
  A 0.10.16 session opened in 0.10.15 or earlier keeps per-atom vectors
  and drops free arrows. [Release notes](docs/releases/v0.10.16.md)

## Verification tiers (standing rule, 2026-11-24)

- **Tier 1 — inner loop, every change.** Run `make check`, `make test-unit`,
  every source audit, the browser suites selected by `make test-affected`,
  and any suite that failed in the latest CI run.
- **Tier 2 — targeted diagnostics.** Run the local characterization pair
  when changes can affect captured sessions, DOM, geometry, cameras or APIs,
  or when diagnosing a CI characterization failure. Use
  `tools/run_browser_shards_parallel.py` for full local browser diagnostics.
  Only one session runs local browser suites on a machine at a time.
  The runner defaults to two parallel shards and samples the one-minute host
  load at launch and every 30 seconds. Samples above the logical core count
  mark the run contended and invalidate its timings. Use `--max-load N` to
  refuse to start above N.
- If the load guard holds a local browser run for more than 5 minutes, skip
  the local browser tier, record the load in the PR body, and use the first
  CI run as the gate. Tier 1 is still required.
- Refresh the browser shard plan with `tools/ci/refresh_shard_plan.py` when the browser join reports a shard more than 25% over its planned time.
- **Tier 3 — acceptance.** Require the complete CI conjunction on the
  candidate's first run. Only Tier 3 supplies acceptance evidence.
- **Forte2 compatibility.** The PR gate requires `forte2-compat` for changes
  to the adapter, the results and vibration modules, or their tests. It runs
  against the published conda-forge package and also runs nightly and on dispatch.
  The optional Molden exporter tests skip with a reason when the writer is absent.
- **Psi4 compatibility.** `psi4-compat` tests the published conda-forge
  Psi4 package nightly, on dispatch, and on pull requests that touch the
  adapter, results or vibration code, or Psi4 test files. The aggregate PR
  gate requires it to pass. The default widget job exercises the basis
  conversion and lazy import with no Psi4 dependency.
- **Merge rule.** If the merge tree equals the tested PR tree, use the PR run
  as acceptance evidence and monitor the automatic main run while release
  verification proceeds. If the trees differ, require a new CI run.
- **Version bumps.** Use `tools/project_version_goldens.py` to project exactly
  204 version leaves and record a receipt. Verify the projection in candidate
  CI. Record in CI when captures genuinely change, for example for new API
  members or DOM changes. Preserve capture provenance.
- **Hardware WebGL.** Tier 1 may use `VIBEMOL_LOCAL_GL=hardware` locally.
  CI uses SwiftShader and supplies the result for pixel-dependent assertions.
- **Edit API record mode.** Use the recorder for authorized edits and
  deletions. It derives original fingerprints from the pinned base commit.
  The under-15 rule applies to new or declared helper units. Existing
  functions being edited keep their listed units. For authorized changes to
  Edit API functions themselves, record both function fingerprints and a
  one-line reason in `editApiChanges`. The audit pins the names and checks
  both the release base and the current source.
- **Rule A and existing stop conditions remain in force.** Correct a newly
  written test only when logged comparands show correct product behavior and
  the replacement expectation is derived from a shared comparator or a
  documented constant. Record the original expectation, replacement and
  evidence. Stop for inherited failures, unexplained behavior, or a change
  outside the authorization.

## Current handoff — 2026-12-28

[NEXT_AGENT_INTRO.md](NEXT_AGENT_INTRO.md), [VIBEMOL_CONTEXT.md](VIBEMOL_CONTEXT.md)
and [the roadmap](docs/roadmap.md) are current as of 0.17.1. Read them before
starting. The work queue is in the roadmap. The receipts below, up to the end of
this section, are history from 0.10.15 and earlier. They preserve their actual
counts and rejected candidates, and their holds count only where the roadmap repeats them.

- **0.10.15 camera fix.** The first visible Molden surface preserves the view
  direction and camera up vector in perspective and orthographic projection.
  Reset view restores the diagonal at the new fit distance. Premerge requires
  four native-drag cases across the Orbitals panel and outliner.
  [Release notes](docs/releases/v0.10.15.md)
- [Recording 45472030305](https://github.com/evangelistalab/vibemol/actions/runs/45472030305)
  reproduced exactly 204 version leaves in 102 captures on both workers and
  both repetitions, with zero other changes. PR #115 targets the later 0.10.16 release.
- **0.10.14** is released at `5537d9810b8691820c7f8e2893c6786501c13732`
  (PR #111). It includes [command registry v0](docs/api/commands.md), the
  [opt-in embed bridge](docs/api/embed.md), and the [notebook widget](python/README.md)
  at package version 0.1.0. The in-app What's new text is intentionally unchanged.
  [Release notes](docs/releases/v0.10.14.md)
- Recording [45231609802](https://github.com/evangelistalab/vibemol/actions/runs/45231609802)
  reproduced 204 exact version changes across 102 captures in all four
  serializations, with zero residual differences. Candidate run
  [45238180013](https://github.com/evangelistalab/vibemol/actions/runs/45238180013)
  passed 37/0/37 and all 14 widget tests. Pages
  [45246657068](https://github.com/evangelistalab/vibemol/actions/runs/45246657068)
  deployed the release merge. Live asset bytes matched it and the embed
  returned command version 1 and app version 0.10.14 for both ready and app.info.
- First main run [45246657200](https://github.com/evangelistalab/vibemol/actions/runs/45246657200)
  stays failed on attempt 1. Its notebook smoke timed out before the first viewer
  output, with the first cell prompt still `[ ]`. The notebook had yet to accept
  the first execution. The historical log did not capture keyboard delivery.
  Local instrumentation showed that the toolbar can report idle
  while the status bar still says No Kernel | Initializing.
- Harness [PR #112](https://github.com/evangelistalab/vibemol/pull/112), merged
  as `ca5faf772c419a48e9c2954884f82e1eada58a2a`, waits for the connected idle
  kernel and records one accepted Shift+Enter per cell before testing outputs.
  It checks both the presented canvas and the pixels in the saved PNG. Its first
  [PR run](https://github.com/evangelistalab/vibemol/actions/runs/45254365009)
  and [main run](https://github.com/evangelistalab/vibemol/actions/runs/45260662764)
  each passed 37/0/37, all completion checks, exact goldens twice, eight identity
  contexts and minima, units, WebKit, construction, and 14 widget tests. Kernel
  readiness took 2,811 ms in PR CI and 2,746 ms in main CI, with no dialogs and
  three trusted keystrokes advancing their prompts in each run. Both PNGs
  measured 1,220 non-background pixels out of 4,096. Pages
  [45260661630](https://github.com/evangelistalab/vibemol/actions/runs/45260661630)
  redeployed the same runtime bytes and the served bootstrap read back 0.10.14.
  The release tag points to the original release merge.
- Previous release runtime **0.10.13** was deployed from PR #110 merge
  `1ab735dc990ccde03e9a4da96259432fe9f0723c`.
- **0.10.11** right-panel patch, PR #107 merge
  `297e608fa88038151fa73edc10362281fc6103db`. Documentation-only commits may follow.
  Tested head `042a319a2cbf8378e96288c9e0a9085f0081c893` passed the complete
  [44562324565](https://github.com/evangelistalab/vibemol/actions/runs/44562324565)
  checks at **37/0/37**, accepted set intentionally empty, both exporters and
  both Looks material-family paths. Pages
  [44569217520](https://github.com/evangelistalab/vibemol/actions/runs/44569217520)
  published the identical merge tree. The separate post-push main run
  [44569217313](https://github.com/evangelistalab/vibemol/actions/runs/44569217313)
  was still running at handoff preparation; check its actual result, never retry
  a failure on the strength of this note.
- `v0.10.11` remains at the original release `2d594bb6be90fd2893e3df8abbaf11c422616962`.
  The right-panel update was explicitly approved as a same-version patch; its
  model script uses `?patch=right-dock&v=0.10.11`. Do not move tags.
- CFOUR `.freq` geometry/mode import is shipped, including adjacent signed
  displacement fields. Both coordinates and Cartesian mode vectors convert
  bohr to Å once; no extra mass-unweighting. See README and the fixture.
- All 12 desktop panel types default right. Saved per-panel placements win;
  do not migrate existing saved layouts, whose automatic/user provenance is
  unknown. Compact screens still present a bottom dock and preserve desktop
  choices. Select the actual visible tab before native row actions: Measure
  activates Measurements in the shared right dock.
- The authorized panel recording changed exactly **1,214 values in 102 captures**
  (844 DOM/control, 268 viewport dimensions, 102 projection entries), zero other
  differences. [44555184151](https://github.com/evangelistalab/vibemol/actions/runs/44555184151)
  reproduced it four times. Original failure **44402656735 stays failed**.
  This is completed evidence, not authorization to record another delta.
- Sessions/recovery, persistent measurements, Figure runner, private scientific
  buffers, validated Edit API, forte2 export/CAS default, water tutorial,
  reset-to-defaults, live formula/electron counts, metal editing and vector
  arrows are implemented. The roadmap's old missing-feature list is superseded.
- **AI connector paused and reverted from production.** Preserve designs and
  local prototype refs. Never merge the prototype into main or widen the Edit
  API allowance for it. `docs/connector-consent.md` describes historical design.
- **0.11 controls program stopped at its zero-divergence gate.** No Phase 0 or
  command bus. General undo stays design-only. Testing wrappers 2+, native-suite
  API conversions, browser sharding, #55 placement policy and #81 migration
  remain held/unscheduled. Do not infer authorization from an old work list.
- Product candidates still require classic scripts/fixed order/no bundler,
  units below 15 dependencies, construction-order audit, every local audit
  before pushing, and the complete **37/0/37** conjunction. The app.js ratchet
  caps **260 AST variable-let bindings**; fresh measurement is 260/260.
  Keep all mandatory completion counts, 102 captures twice/exact repeat, cache
  identities/eight contexts/minima, units and WebKit. Accepted failures are
  intentionally empty. Preserve failures, log comparands and report without
  retries or relaxed expectations unless separately authorized.

## API matrix completion and unreachable-code checks

PR87's historical API-only scope was twelve methods,42 Testing members unchanged,
zero wrappers and zero retirements; the later first risk batch is recorded below.
The rejected first run41384810185 had37/0/37
but omitted the new matrix after an early return; it is not complete acceptance.
Premerge must run the matrix after original browser retirement and before return.
The manifest/worker/join require exactly115 API comparisons and26 atomic-rejection
records, plus the existing58 exporter activation/two completion/eight Spinor
readbacks. Missing, zero, extra or malformed evidence blocks even on exit0.
Preserve process exit separately; collect every other assigned suite once.

`make check` includes ESLint `no-unreachable:error` and Python Pylint `W0101`;
the Python rule is not supplied by Ruff/Pyflakes. Historical evidence and vendors
are excluded. The exact rejected premerge source is a negative linter control.
The five ordinary cardinality gaps are closed with actual completion records:
registry500, native Escape62, Metal28, atomic-identity24 and retired-cache4. Each
matrix, worker and join asserts its declared counts. The audit history remains
in`tests/baselines/checkpoint-count-audit.json`; these are not accepted failures.
The37/0/37 expectation, intentionally empty accepted set, runtime/capture bytes,
construction gate and all existing native-input contracts remain unchanged.

## Refactor and 0.10.0 release status

**Current post-release gate — #52/#53 repaired:** exactly **37 passing /0 failing /37**. The accepted set is **intentionally empty**; matcher/join machinery stays. Both repaired Axis and Coordinates workflows are must-pass; no workflow is accepted. Any failure, omission, repetition or other arithmetic stops. Smoke must complete BOTH exporters and all activation paths. Require102 goldens twice/exact repeat,48 slots/eight contexts/all minima, units/WebKit/construction. Diagnostics never supply acceptance. #42 stays open/unclassified/not carried/not accepted; #43 responsive budget is directly human-authorized, including heartbeat gaps; own complete gate remains required. Latent surface-pair allowances are a separate category, never accepted ordinary failures. Historical observations below retain their actual values.

Post-release projection #3 is fixed by PR41, merged as `9a038a99` from tested head `981386f`/run `39442788498`: complete34/3/37,102x2/exact repeat,52 slots/eight contexts/all minima,433JS/60Python,WebKit/construction; tracked lets251 unchanged. Direct human review excludes the historical Figure timeout as a PR41 effect from the three-source zero normal-owner matrix readbacks while paused and the existing render-loop return during Figure capture. **#42 remains open and unclassified, carried:false, acceptedCiFailure:false.** Do not rerun Figure diagnostics to classify it or close it through the separate deadline repair. The suite now records prelude/wait long tasks, a scheduled deadline image snapshot with its actual timestamp/lateness, image history and readback elapsed time. A delayed snapshot must never be presented as the exact deadline state. Direct human authorization released the budget half of#43 after PR72 measured a24.681s poll gap against18.5s longtask time, with correct final viewport values; #50 measured correct arrivals and42 later had a blob. This does not classify or close42. The authorized diagnostic half observes long-task overlap at all six former short-deadline sites through their shared owners; it logs raw entries, overlap duration, deadline crossings, actual timestamps/lateness and missing observations, without changing any budget or tolerance. Direct human#50 authorization separately releases measured-arrival Smoke budget repairs and the six-site shared-helper consolidation; measure before changing600ms. Its proposed shared numeric/timing assertion helper would discount the union of wait-overlapping long tasks and monotonic-heartbeat interval gaps, retain nominal responsive accounting and an independent hard wall ceiling (the later confirmed limitation below means this is not a performance detector), and expose missing observations. A blob that genuinely never arrives requires a product diagnosis, not a more tolerant deadline. The initial evidence collector preserves the original30000ms ceiling and exact blob predicate, with no accepted-failure change. The collector PR uses its first automatic run only: merge on the complete standing conjunction including Figure; on a Figure timeout read the new evidence and report, without retrying or adding it to the accepted set.

Stage 5 is complete. The shipped 0.10.0 commit is `44bcb5d534cecba27fd0ccfc60f74324a0920b73`; the release tag is corrected to that commit. The historical published-baseline captures were made at `3425e0231b71eeb8b8a11523806990f553265cba` and remain pinned to that SHA. No user-facing changes or production defect fixes were included. The three groups were: 5a PR #26 trajectory shadows 262 → 260 lets, 8 used dependencies, construction 29 app / 129 module bindings; 5b #27 vibration 260 → 256, 13 dependencies, 16/161; 5c #28 symmetry 256 → 249, 11 dependencies, 27/125. Final app count is 249 (16 below Stage 3's accepted 265). Periodic-table has 11 used inputs; PubChem 13. Continuous vibration phase advancement and its 0.2s cap remain unchanged. The duplicated-clock hypothesis for #11 is refuted.

The ordinary gate is **37 passing /0 failing /37**, with an **intentionally empty accepted set**. Axis52 and Coordinates53 are must-pass; semantic workflow identity and all negative controls remain. The first-pass conjunction is unchanged beyond removal of the repaired workflow. Do not change expectations to observed results. Both exporter completion records are mandatory; Workbench identity47live+1legacy-only known-absence and legacy48live+0absent retain eight contexts/all minima. The strict surface guard ships separately; its incomplete latent baseline cannot excuse a failing suite.

[Diagnostic 39154813750](https://github.com/evangelistalab/vibemol/actions/runs/39154813750) observed the hint auto-hide fade: tagged 3/3 original-suite passes, accepted PR tree 2/3, main 1/3. Actual compositor frames refuted a pre-canvas-paint cause in the failures; the hint theme-background transition had finished. Separate harness PR #32 waits for `document.fonts.ready`, completed CSS transitions and two frames before every axe scan. Preserve the original incomplete baseline. The named set in `accessibility_contract.py` covers only light/dark Calculations `#hint` with exact `color-contrast`/`imgNode` and related `#canvas`; incomplete remains incomplete. New unresolved targets, changed reasons/canvases and violations still fail. Assertions log comparands on both outcomes. Diagnostics never supply acceptance; the retrospective records why case classification deferred the specified class fix twice.

The temporary 0.9.5 → 0.10.0 projection is **expired and removed**, including both immutable tree scopes, helper/call and 19 temporary tests. Published-tag CI [run 39161918761](https://github.com/evangelistalab/vibemol/actions/runs/39161918761) recorded 102 captures twice on each of two independent workers; all four serializations match exactly. Exactly 204 approved full-path version leaves and zero residual difference were verified. The new 0.10.0 goldens include all six extracted namespaces, so the additive API list is empty. Future version values compare exactly; no version tolerance remains. Permanent negative controls cover both `session.appVersion` and `session.preset.appVersion`.

Historical release completion record: the native release matrix completed all four modes, both themes and 1512/1280/1024 with 204 session Save/Open pairs and 816 mode observations. The deployed beta also resolves all six namespaces and its runtime source hashes. No standalone HTML exporter exists; it remains an unbuilt 0.11+ candidate and was not a release gate. #25 is repaired by PRs #34/#35 and guarded by #36; the later post-release repairs closed#17/#3/#11 and split#4 into52/53. Maintenance#5 remains open;14/15 are closed by PR75; current53 status is described above. #21 is closed as test synchronization. The material-preset intermittent remains open; every ordinary run reports Looks duration and both material-family paths, while diagnostics/recordings state when coverage was not exercised.

First ordinary main baseline after the repair is40157081954, attempt1, push oncc38c87 with no PR merge ref: independently verified35/2/37, exactlyaxis/mode, BOTH exporter completion records/58activation readbacks,102x2/exactrepeat,52slots/eightcontexts/allminima,450JS/80Python/WebKit/construction. Looks1088.79s completed BOTH material-family paths with no appearanceMaterialPreset timeout in that covered run; risk remains open. Whole1927s/32.1167min,8cache hits/0misses. Record: tests/baselines/ordinary-main-35-2-baseline.json. #11/#45 are merged/closed, not pending candidates.

Harness PR49 merged as `aef7e63` from head53282d8 after own first ordinary40151630268: exact34/3/37 (Smoke11 trajectory),102x2/exact repeat,52x8/all minima,442JS/75Python/WebKit/construction. Looks1057.16s completed BOTH material paths; total38.62min,8cache hits. Bypassed diagnostic40151626637 independently verified20 native plus1 clipboard receipts, zero repairs/recoveries/unknown failures; its2 old exporter close-count failures and20 blocked exporter statements remain failures/unexecuted, not acceptance.47/48/50 harness repairs are closed. #50 is synchronized on completed native input: arm before click, latch authoritative selection after the app pointerup handler, require that completed receipt with exact values; no post-click polling/RAF race remains. A later correct state cannot repair a wrong completed-event receipt. The original50 missed poll remains historically unexplained; closure rests on structural removal, unlike still-unclassified42. PR46 merged ascc38c87 from unchanged exporter bytes after its first rebased run40154406166 independently passed35/2/37, both exporter completion records/58activation readbacks,102x2/exactrepeat,52x8/allminima,450JS/80Python/WebKit/construction. #11/#45 are closed. Small summary: tests/baselines/smoke-native-input-ci.json.

The standing Smoke input diagnostic is `.github/workflows/smoke-input-diagnostic.yml`, with immutable source/harness references and separate full-prefix or complete-trajectory-region entry. It may bypass only the two named issue11 idle checks under direct authorization; every bypass and other failed assertion remains recorded. It never supplies the ordinary gate. Native-input repair validation requires no selection repair or launcher recovery, complete target coverage, and no unknown failed checkpoint. The exact source-hashed exporter remainder may be blocked only after the two separately recorded close-count findings; those statements remain unexecuted, not passes, and never supply ordinary-gate evidence. The two previously measured close-during-record download-count findings stay failed observations, not accepted Smoke failures. Diagnostic40149272378 measured5 native arrivals at138.7–264.8ms (0.8–1.5ms after pointerup capture), with the original600ms wait passing in all5 samples; the original failed missed poll remains unclassified. Keep600ms: shared assertion_contract records the value at completed native pointerup instead of waiting for a later RAF. Missing, wrong or late receipts fail. The three duplicate750ms selection guards/repairs are removed, native clipboard retains5000ms with fail-loud DOM-backed arrival, and100ms remains the intentional false-predicate control. Numeric comparisons use the shared helper with exactly the former tolerances and type/structure checks. Figure retains30000ms responsive time; the later43 release adds union stall accounting and180000ms hard wall. Ordinary CI and standing diagnostics consume the same api/requirements-ci.lock (Playwright1.64.1/Python3.12.15), including browser-cache keys. That measured Smoke timing work is explicitly released independently of#42; The later direct human43 release now authorizes Figure responsive/heartbeat accounting, with its exact blob predicate retained. Diagnostics40129183912/40130635514 invalidate the former leaf-visibility/additive-inclusion expectations for47/48; atom clicks now require DOM hit eligibility, exact toggle readbacks and fail loudly without nonempty selection injection.

The original#4 umbrella is split into Axis Escape#52 and Coordinates#53.52 merged asb2eb6ca from corrected first-run40237309034:36/1/37,62native/1248table cases, both exporters,102x2/52x8/all minima,459JS/101Python/WebKit/construction54app/26provider,251lets. Looks1688.90s completed BOTH material paths; whole1743s/29.05min.53 merged as91e9fb6 from own first run40241618214 (37/0/37); first automatic main40244964729 also reported37/0/37. The accepted set is intentionally empty. Semantic classifiers remain for attribution/negative tests, never as an allowance. The bypassed Coordinates-region diagnostic preserves native failures and explicit continuations and never supplies acceptance.

The app-state metric is reconciled against tagged `v0.9.5-pre-refactor`: **313 declaration lines / 324 variable-let bindings**. Published 0.10.0 has **249 lines / 260 variable bindings** (64 removed, 19.7531%); accepted main after PR76 has **250 lines / 261 variable bindings** (63 removed, 19.4444%). The earlier 263 figure included two unchanged class declarations (`VmNumberInput` / `VmSlider`), which Babel labels `kind: "let"`; exclude those from variable-let counts. Three multi-declarator statements add nine bindings beyond one per statement, and one line contains three separate let statements (+2); all are unchanged from tagged base. Historical 313/249/251 figures remain line counts. Future state headlines must identify their scope and use binding counts; declaration-line counts are formatting metrics. These are app-IIFE metrics, not total mutable state across extracted modules. See `tests/baselines/app-state-metric.json` and `docs/maintenance/app-state-metric.md`.

## 0.11 paired-control decision gate

The direct-human Step1 measurement on main `dde75ac` found **0 same-scope divergences**: nine legacy Appearance/Studio pairs (12 change/input cases), with four explicitly different selected-orbital/defaults pairs; Workbench already has no same-scope duplicates and retains three Object/Look scope distinctions. Multiplier rows are shared DOM nodes, not duplicate owners. The historical14/5 claim is superseded by this runtime measurement. **Stop the program at this gate; do not start Phase0 or the command bus.** The present declarative-controls case rests on maintenance cost rather than active duplication defects. There is no production change in this increment.

`tests/e2e/paired_controls.py` runs within `look_references.py`, preserving37 suites and the intentionally empty accepted set. Its committed census enumerates actual DOM/factory bindings and explicit scope distinctions; neither a missing pair nor an unregistered field may masquerade as zero divergence. Compare canonical JSON types, full requested/applied state and actual mutation/Undo traces; log every comparand on either outcome. Discovery is not acceptance. Retire the parent before serial fresh contexts and assert zero residual contexts. See `docs/maintenance/paired-controls-invariant.md` and `tests/baselines/paired-controls.json`. No production controller or extraction is introduced; the standing construction audit still runs. Any later authorized0.11 work enumerates intended visible changes individually and holds everything else to unchanged goldens;0.10.0's zero-visible-change invariant is not silently reused for new behavior.

## Purpose
This repository contains `VibeMol`, a static browser app for molecular visualization, plus a Python automation client.

Supported molecular file types:
- `.cube` / `.cub`
- `.2ccube` (two-component)
- `.xyz`
- `.molden`
- `.vib.json` / `.vmodes.json` / `.modes.json` (vibrational mode sidecar data)
- `.hess` (ORCA Hessian vibrational mode source)
- `.freq` (CFOUR geometry and normal modes)
- `.dat` / `.out` / `.output` (Psi4 text output with harmonic analysis)
- `.vibemol-session` (complete saved workspace)

Primary capabilities:
- Iso-surface rendering and cloud rendering
- Atom/bond rendering with multiple molecule styles
- Edit mode, transform mode, and measurement mode
- Calculations mode: structure-first MINAO selection and forte2 AVAS input generation (no execution)
- Fragment attachment and standalone molecule placement in the editor
- Multi-frame XYZ trajectory playback (play/pause, frame slider, FPS, loop)
- Vibrational mode playback (mode table, amplitude, speed, hide-small-frequencies filter)
- PNG export, XYZ export, and cropped WebM export for trajectories and vibrational modes
- Portable preset save/load (web and CLI compatible)
- Complete portable session save/open, browser autosave, and explicit recovery
- Molden molecular-orbital parsing, grid generation, and rendering

## Project Layout
- `Makefile`: local check/test entrypoints (`check`, `test-unit`, `test-e2e`, `test`).
- `index.html`: UI shell, controls, and required script loading order.
- `src/styles/tokens.css`: shared design tokens and theme variables.
- `src/styles/vm-tooltip.css`: shared tooltip presentation.
- `src/styles/vm-list-popover.css`: shared floating list-popover shell styling used by Coordinates, Orbitals, and Trajectory chrome.
- `assets/app/css/palette.css`: shared palette/theme utility rules.
- `assets/app/css/edit-ui.css`: edit-mode adaptive menu, cue-row, popover, and operator-panel styling.
- `assets/app/css/display-ui.css`: non-edit adaptive launcher, floating auxiliary inspector, and Appearance inspector styling.
- `src/prefs.js`: persistent UI preference helpers (theme/font pair globals).
- `src/components/VmListPopover.js`: shared schema-driven list-popover controller used by Coordinates and Orbitals.
- `src/components/VmTooltip.js`: shared root tooltip portal and delegation helpers.
- `assets/app/js/app.js`: main app orchestration, scene lifecycle, style logic, preset API, file loading.
- `assets/app/js/scene-graph.js`: authoritative scene/layer model and explicit rename, move, order, focus, and visibility commands.
- `assets/app/js/scene-sources.js`: incremental source registration and metadata-only registration of every Molden orbital; redraws never reconstruct the graph.
- `assets/app/js/scene-export.js`: explicit batch targets and restoration of graph state after success or failure.
- `assets/app/js/figure-composer.js`, `figure-renderer.js`, `figure-panel.js`, and `assets/app/css/figure.css`: dockable publication-figure grids with one locked camera, union fitting, shared iso/Look, print PNG/SVG, and finally-based renderer/state restoration. Loaded after scene-export. Output settings are transient, not preset/session state. See `docs/figure-composer.md` and `tests/e2e/figure.py`; oversized panels report a device/8192px cap (tiling deferred).
- `assets/app/js/scene-outliner.js` and `assets/app/css/scene-outliner.css`: outliner rows, rename sessions, drag feedback, menus, and arithmetic forms.
- `assets/app/js/grid-store.js`: bounded immutable-grid cache keyed by source, orbital, geometry, and grid settings.
- `assets/app/js/arithmetic-grid.js`: allocation-free grid validation/planning and chunked scalar arithmetic.
- `assets/app/js/arithmetic-runner.js` and `assets/app/js/arithmetic-worker.js`: cancellable worker evaluation with a cooperative browser fallback.
- `assets/app/js/arithmetic-layers.js`: arithmetic dependency traversal and staged updates of affected layers.
- `assets/app/js/trajectory-clock.js`: pure trajectory timing, frame mapping, and endpoint policy.
- `assets/app/js/vibration.js`: private authoritative playback/filter/layout state and spectrum/table renderer with13 explicit dependencies. Continuous phase advancement retains the0.2s delta cap. Host parsing, attachment, wiring, shared video export and session transactions stay in app.js; its inert controller precedes startup callbacks.
- `assets/app/js/trajectory-playback.js`: eight-input playback/scene-clock controller; authoritative clocks stay on records/the scene master, with no copied playing/timestamp shadows. Panel/renderer/shared-export orchestration remains in app.
- `assets/app/js/trajectory-ui.js` and `assets/app/css/trajectory-ui.css`: trajectory scene rows and synchronized playback controls.
- `docs/scene-architecture.md`: scene ownership, loading contracts, arithmetic limits, and module boundaries.
- `assets/app/js/trajectory-video.js`: shared cropped-canvas WebM export controller for trajectory and vibration panels.
- `assets/app/js/fragments.js`: fragment/molecule catalog loading, manifest support, and fragment builders.
- `assets/app/js/parsers.js`: parsers (`parseCube`, `parseTwoComponentCube`, `parseXYZ`) including streaming tokenization.
- `assets/app/js/rendering.js`: volume/stat helpers used by `app.js`.
- `assets/app/js/periodic-table.js`: lazy Element Colors preview renderer, selected element and popup event wiring, created with explicit app-owned metadata/color/DOM dependencies. It owns no appearance persistence or Build element chooser state.
- `assets/app/js/pubchem.js`: PubChem autocomplete, 3D lookup/import, SDF-to-XYZ conversion and metadata rendering. Its controller has 13 explicit app dependencies, captures the existing `els` table immediately after its creation, and binds controls at the original late wiring point. App-owned record writes remain explicit callbacks.
- `assets/app/js/measurements.js` and `assets/app/js/measurements-panel.js`: persistent per-structure measurement values, units/precision, CSV, undo, and the shared Measurements panel. Loaded after view-utils; see `docs/measurements.md` and `tests/e2e/measurements.py`.
- `assets/app/js/interaction.js`: keyboard shortcut routing and input-focus guards.
- `assets/app/js/ui.js`: UI formatting helpers for coordinates and XYZ export text.
- `assets/app/js/axis-gizmo.js` and `assets/app/css/axis-gizmo.css`: six-direction camera orientation gizmo, shared projected hit targets and canvas-export rendering; loads after view-utils.js.
- `assets/app/js/view-utils.js`: viewport/camera helpers, cached visible-geometry depth fitting, and clipping-aware picking shared by `app.js`.
- `assets/app/js/edit-utils.js`: edit-mode math helpers (mass properties, inertia, eigen solve).
- `assets/app/js/calculations-model.js`, `minao-renderer.js`, `calculations-panel.js`, `calculations-picker.js`, and `assets/app/css/calculations.css`: Workbench Calculations mode, transient atom focus, shared-shell popup, exclusive whole-shell/component assignments, plane fitting, contracted AO previews, and forte2 input. Scripts load after edit-utils; rendering is created after the volume helpers. `assets/data/basis/cc-pvtz-minao.json` and `cc-pvtz.json` contain attributed forte2 reference-basis data. See `docs/calculations.md` and `tests/e2e/calculations.py`.
- `assets/app/js/edit-commands.js`: history command object creation for atom snapshots.
- `assets/app/js/edit-state.js`: editable-record bootstrap plus undo/redo history orchestration.
- `assets/app/js/io-utils.js`: input-kind detection helpers shared by drag/drop and import flows.
- `assets/app/js/structure.js`: minimal incremental structure schema helpers (atoms, styled bonds, builder/coordination/metal-bonding annotations, structure export/import support).
- `assets/app/js/volume-geometry.js`: pure atom/voxel/world coordinate and marching-cubes isosurface helpers.
- `assets/app/js/volume-2c.js`: 2C phase and Bloch-colored isosurface builders.
- `assets/app/js/hydrogen-bonds.js`: explicit-H contact detection using spatial bins and a separate instanced dashed annotation mesh; see `docs/hydrogen-bonds.md`.
- `assets/app/js/bond-inference.js`: nonmetal covalent candidate generation, metal-aware coordination-style inference, bond-order inference, and aromatic six-ring detection helpers.
- `docs/bond-fitting.md`: cap seating equations, per-bond radius limits, sphere mesh clearance, and hydrogen topology constraints.
- `assets/app/js/bond-geometry.js`: continuous closed bond cylinders, sharp element-color boundaries without internal caps, and shared sphere seating / per-bond radius-limit math.
- `assets/app/js/coordination.js`: coordination-geometry catalog and element-aware coordination choice menus.
- `assets/app/js/geometry-inference.js`: bond-order-driven main-group geometry inference plus transition-metal coordination defaults.
- `assets/app/js/uff.js`: standalone UFF force-field implementation plus local energy/gradient helpers.
- `assets/app/js/uff-adapter.js`: thin adapter from VibeMol editable volumes into full/local UFF system contexts.
- `assets/app/js/auto-hydrogen.js`: auto-hydrogen planning heuristics and edit-mode hydrogenation controller.
- `assets/app/js/autoiso.js`: auto-iso estimation, cache, and worker orchestration controller.
- `assets/app/js/cloud-rendering.js`: standard and two-component cloud geometry builders.
- `assets/app/js/preset.js`: preset registry, import/export controller, and builder-extension preset state helpers.
- `assets/app/js/structure-transport.js`: reproducible structure envelope export/import controller and `window.VibeMolStructure` API.
- `assets/app/js/session-format.js`: versioned portable session schema, bounded buffer codec, checksums, and dependency/shape validation.
- `assets/app/js/session.js`: durable workspace capture, staged graph/source hydration, and `window.VibeMolSession` controller.
- `assets/app/js/session-recovery.js`: debounced IndexedDB autosave, atomic two-snapshot retention, explicit recovery, and cross-tab revision checks.
- `assets/app/css/session-ui.css` and `docs/sessions.md`: session/recovery controls and persistence/API documentation.
- `assets/app/js/file-loader.js`: file ingestion, onboarding sample loads, drag/drop, embed file-loading controller, and XYZ text detection/normalization helpers.
- `assets/app/js/bond-editing.js`: bond tool popup/create/delete controller.
- `assets/app/js/edit-ui.js`: adaptive edit menu, floating popover, and operator-panel UI helpers.
- `assets/app/js/display-windows.js`: non-edit adaptive launcher/window catalog, exclusivity rules, positioning, and floating-inspector anchoring controller.
- `assets/app/js/floating-panels.js` and `assets/app/css/floating-panels.css`: shared pointer/touch/keyboard dragging for every custom floating interface, viewport bounds, transient manual placement, and dynamic header registration. See `docs/floating-interfaces.md` for the complete inventory.
- `assets/app/js/workbench-model.js`, `assets/app/js/workbench.js`, and `assets/app/css/workbench.css`: default v0.9.0 interface with tabbed docks, snap previews, minimized windows, Focus, named layouts, and responsive bottom panels. The scripts load after `app.js` and share `VibeMolWorkbenchHost.enabled`; `?workspaceLab=0` opts into the older interface. See `docs/experiments/workbench/README.md` for rationale, sources, and scope.
- `assets/app/js/appearance-ui.js`: Appearance inspector chip/action-toggle binding plus conditional-section sync controller.
- `assets/app/js/appearance-model.js`: independent geometry, material, coloring, lighting, and effect descriptors; validation, legacy migration, and shared material factory.
- `assets/app/js/appearance-looks.js`: complete resolved look recipes, approved Basic/Toon/Kit presets, experimental candidates, and portable look validation.
- `assets/app/js/appearance-editor.js`: component controls built from existing inspector rows, switches, sliders, and disclosures.
- `assets/app/js/looks-ui.js` and `assets/app/css/looks-ui.css`: native preset strip, named look/material libraries, appearance undo, defaults, and minimal layout rules.
- `assets/app/js/properties-inspector.js`: Workbench Properties window, Object/Look tabs, mixed-selection Structure/Surfaces sections, and per-row surface inheritance resets.
- `assets/app/js/style-studio.js`: draggable, nonmodal Style Studio window hosting preset previews, Geometry, Colors, Material, Lighting & contours, Surfaces, Undo/Revert, and look/material saving; opened from Appearance. Reuses existing inspector and motion-panel/list-popover styles. Its open state and position are transient; previews apply live to the main renderer. `tests/e2e/style_studio.py` covers popup interactions and responsive themes; `tools/render_look_previews.py` refreshes previews using the actual renderer.
- `docs/appearance-looks.md`: look scope, preservation, and validation contracts.
- `assets/app/js/edit-placement.js`: add-atom / fragment / molecule / fuse-ring placement workflows.
- `assets/app/js/edit-tools.js`: edit-tool state, selection coordination, and transient edit cleanup.
- `assets/app/js/edit-tool-ui.js`: Build/Transform tool radio strip (first Edit entry uses Build for empty scenes and Transform for loaded structures, then remembers each scene’s tool), neutral pointer crosshair, entity badge, viewport tint, and state-derived hint text. See `docs/edit-tools.md`; armed tool state stays independent of Build panel visibility.
- `assets/app/js/edit-gizmos.js`: move/rotate gizmo creation, hover state, visibility, and picking helpers.
- `assets/app/js/edit-transform.js`: shared move/rotate transform-session state, operator-panel application, and pointer-routing controller.
- `assets/app/js/edit-gestures.js`: gesture-first edit interaction controller and pointer-routing helpers for gesture mode.
- `assets/app/js/edit-halo.js`: chemistry-aware context halo controller for gesture mode (hover/selection activation, coordination labels, build-target gating, and ghost directions).
- `assets/app/js/symmetry.js`: point-group analysis, symmetrization preview/apply, and symmetry-element description helpers for edit mode.
- `assets/app/js/symmetry-panel.js`: Symmetry presentation/cache/selection/timer state with11 explicit dependencies. Its inert holder precedes callback exposure; its existing analysis child initializes at the original point. THREE guides and apply/auto geometry/Undo remain app-owned.
- `assets/fragments/library.json`: external fragment/molecule catalog manifest.
- `assets/fragments/*.xyz`: fragment geometry sources using linker-at-origin / +Z bond-vector convention.
- `assets/fragments/WORKFLOW.md`: fragment authoring workflow and conventions.
- `tools/reorient_fragment_xyz.py`: reorient one fragment XYZ so atom 1 is the linker at `(0,0,0)` and atom 2 lies on `+Z`.
- `tools/sync_fragment_library.py`: sync fragment XYZ assets into `assets/fragments/library.json`.
- `assets/vendor/js/*.js`: vendored runtime dependencies loaded as globals.
- `assets/data/sample.cube`: bundled sample file used by onboarding quick action.
- `docs/experiments/`: visual/style experiments and notes.
- `api/vibemol_client.py`: Playwright-based Python client for automated renders.
- `api/README.md`: CLI usage, presets, and `.vibemolrc` behavior.
- `api/requirements.txt`: Python dependencies.
- `tests/unit/*.test.mjs`: browserless Node unit tests for structure, parser, edit-state, and edit-tool logic.
- `tests/unit/trajectory-video.test.mjs`: browserless unit coverage for the shared crop/layout video-export helpers.
- `tests/unit/load-global-module.mjs`: VM-based loader for global/IIFE modules under Node.
- `tests/e2e/smoke.py`: Playwright smoke/E2E test that starts a temporary local static server.
- `tests/e2e/premerge.py`: focused browser regressions for molecule styles and preset fallback, append/replace imports, native clipboard round-trips and shortcut conflicts, layer persistence, batch export, Molden orbital browsing/arithmetic dependencies, and synchronized trajectories.
- `tests/e2e/sessions.py`: fresh-page session round-trips, retained sources, typed arrays, derived dependencies, downloads, quota/corruption recovery, and cross-tab protection.
- `tests/e2e/mode_consistency.py`: shared coordinate permissions and orbital-context behavior through the original interface, independent of Workbench.
- `tests/e2e/helpers.py`: shared server/artifact helpers for browser smoke tests.
- `tests/e2e/accessibility.py`: pinned, test-only axe-core `color-contrast` audit in both themes and all four Workbench modes. Compares failing/incomplete targets against `tests/baselines/color-contrast.json`; `--update-baseline` explicitly records reviewed changes. Incomplete checks are not passes. See `docs/accessibility-qa.md`; do not substitute custom CSS color parsing.
- `.github/workflows/ci.yml`: CI workflow for checks, unit tests, and browser smoke tests.
- `notebooks/vibemol_notebook_demo.ipynb`: notebook demo (PNG render + iframe auto-load via postMessage).

## Runtime Model
No build step is required for the web app. It runs directly from static files.

**Hard constraint1 — runtime loading:** Keep classic scripts, fixed dependency order and `window.VibeMol*` globals. `index.html` loads the scripts directly without a bundler (86 local script files after5c, plus one external analytics script and four inline blocks); converting to ES modules would break that contract. A self-contained HTML exporter remains unbuilt: its September specification is a0.11+ candidate, not a0.10.0 release item.

`assets/app/js/asset-urls.js` loads first in the head and owns the single `APP_VERSION` constant. The app reads `VibeMolAssets.version`; runtime bundled loads use `VibeMolAssets.url`. Run `python3 tools/sync_asset_versions.py --version <version>` to bump a release and stamp committed HTML/CSS URLs together, or `make version-assets` after editing the constant. `make check` rejects stale URLs. Keep workers and their imports versioned too. See `docs/asset-versioning.md` and the real HTTP-cache regression `tests/e2e/asset_cache.py`.

`assets/app/js/element-utils.js` loads immediately after `asset-urls.js`, before every consumer. It exports pure `VibeMolElementUtils` helpers; callers pass atomic metadata explicitly. Display-placeholder compatibility aliases remain; chemistry validates identity before inference. The numerical aliases retain their pre-repair contract until the separate #5 clamp change. The standalone Style Lab loads it before volume geometry too.

Required stylesheet order in `index.html`:
1. `src/styles/tokens.css`
2. `src/styles/vm-tooltip.css`
3. `assets/app/css/palette.css`
4. `assets/app/css/edit-ui.css`
5. `assets/app/css/display-ui.css`
   - `assets/app/css/axis-gizmo.css` follows display-ui.css.
6. `src/styles/vm-list-popover.css`
7. `assets/app/css/session-ui.css`
8. `assets/app/css/scene-outliner.css` (after the inline shell styles)
9. `assets/app/css/trajectory-ui.css`
10. `assets/app/css/floating-panels.css`

Required script order in `index.html`:
1. `assets/vendor/js/three.min.js`
2. `assets/vendor/js/orbit-controls.global.js`
3. `assets/vendor/js/isosurface.bundle.js`
4. `assets/vendor/js/atomic-data.js`
5. `assets/app/js/parsers.js`
6. `assets/app/js/rendering.js`
7. `assets/app/js/interaction.js`
8. `assets/app/js/ui.js`
9. `assets/app/js/view-utils.js`
   - `assets/app/js/axis-gizmo.js` follows view-utils.js.
10. `assets/app/js/edit-utils.js`
11. `assets/app/js/edit-commands.js`
12. `assets/app/js/edit-state.js`
13. `assets/app/js/io-utils.js`
14. `assets/app/js/fragments.js`
15. `assets/app/js/structure.js`
16. `assets/app/js/volume-geometry.js`
17. `assets/app/js/volume-2c.js`
    - `bond-geometry.js` loads after `volume-2c.js` and before `bond-inference.js`.
18. `assets/app/js/bond-inference.js`
    - `hydrogen-bonds.js` loads immediately after bond inference.
19. `assets/app/js/auto-hydrogen.js`
20. `assets/app/js/autoiso.js`
21. `assets/app/js/cloud-rendering.js`
22. `assets/app/js/bond-editing.js`
23. `assets/app/js/edit-ui.js`
    - `edit-tool-ui.js` loads immediately after edit UI, before `app.js`.
    - `floating-panels.js` loads immediately before edit UI, registering the static floating shells before their controllers.
24. `assets/app/js/display-windows.js`
25. `assets/app/js/appearance-ui.js`
    - `appearance-model.js`, `appearance-looks.js`, `appearance-editor.js`, `looks-ui.js`, and `style-studio.js` load in that order after Appearance UI and before `app.js`.
26. `assets/app/js/edit-placement.js`
27. `assets/app/js/edit-tools.js`
28. `assets/app/js/edit-gizmos.js`
29. `assets/app/js/edit-transform.js`
30. `assets/app/js/edit-gestures.js`
31. `assets/app/js/coordination.js`
32. `assets/app/js/geometry-inference.js`
33. `assets/app/js/uff.js`
34. `assets/app/js/uff-adapter.js`
35. `assets/app/js/edit-halo.js`
36. `assets/app/js/preset.js`
37. `assets/app/js/structure-transport.js`
38. `assets/app/js/scene-graph.js`
39. `assets/app/js/scene-sources.js`
40. `assets/app/js/scene-export.js`
41. `assets/app/js/scene-outliner.js`
42. `assets/app/js/arithmetic-grid.js`
43. `assets/app/js/arithmetic-runner.js`
44. `assets/app/js/arithmetic-layers.js`
45. `assets/app/js/grid-store.js`
46. `assets/app/js/session-format.js`
47. `assets/app/js/session.js`
48. `assets/app/js/session-recovery.js`
49. `assets/app/js/file-loader.js`
50. `assets/app/js/symmetry.js`
51. `src/prefs.js`
52. `src/components/VmListPopover.js`
53. `src/components/VmTooltip.js`
54. `assets/app/js/trajectory-clock.js`
    - `trajectory-playback.js` follows the clock and precedes app.js; its inert controller is constructed before startup callback registrations, with live owner getters.
55. `assets/app/js/trajectory-ui.js`
56. `assets/app/js/trajectory-video.js`
57. `assets/app/js/app.js`
    - `periodic-table.js` loads immediately before `app.js`; its controller is constructed at the original periodic-state initialization point and binds controls at the original late UI-wiring point.
    - `pubchem.js` loads immediately before `periodic-table.js`; its inert controller is constructed immediately after `els`, before any startup restoration callback can read it. Listener wiring remains at its original late point.
58. `assets/app/js/workbench-model.js` and `assets/app/js/workbench.js`
59. `assets/app/js/command-registry.js` and `assets/app/js/commands.js`. The registry factory loads first. Command adapters resolve public target namespaces at execution time.
60. `assets/app/js/embed-bridge.js` loads directly after `commands.js`. It uses the [opt-in embed protocol](docs/api/embed.md) and installs no global.

`assets/app/js/app.js` requires global modules:
- `window.VibeMolElementUtils`
- `window.VibeMolParsers`
- `window.VibeMolPeriodicTable`
- `window.VibeMolPubChem`
- `window.VibeMolRendering`
- `window.VibeMolInteraction`
- `window.VibeMolUI`
- `window.VibeMolListPopover`
- `window.VibeMolViewUtils`
- `window.VibeMolAxisGizmo`
- `window.VibeMolEditUtils`
- `window.VibeMolEditCommands`
- `window.VibeMolEditState`
- `window.VibeMolIOUtils`
- `window.VibeMolFragments`
- `window.VibeMolStructureCore`
- `window.VibeMolVolumeGeometry`
- `window.VibeMolVolume2C`
- `window.VibeMolBondInference`
- `window.VibeMolHydrogenBonds`
- `window.VibeMolBondGeometry`
- `window.VibeMolCoordination`
- `window.VibeMolGeometryInference`
- `window.VibeMolUFFAdapter`
- `window.VibeMolAutoHydrogen`
- `window.VibeMolAutoIso`
- `window.VibeMolCloudRendering`
- `window.VibeMolBondEditing`
- `window.VibeMolEditUi`
- `window.VibeMolEditToolUi`
- `window.VibeMolDisplayWindows`
- `window.VibeMolFloatingPanels`
- `window.VibeMolAppearanceUi`
- `window.VibeMolAppearanceModel`
- `window.VibeMolAppearanceEditor`
- `window.VibeMolLooks`
- `window.VibeMolLooksUi`
- `window.VibeMolStyleStudio`
- `window.VibeMolPrefs`
- `window.VibeMolEditPlacement`
- `window.VibeMolEditTools`
- `window.VibeMolEditGizmos`
- `window.VibeMolEditTransform`
- `window.VibeMolEditGestures`
- `window.VibeMolEditHalo`
- `window.VibeMolPresetModule`
- `window.VibeMolStructureTransport`
- `window.VibeMolSessionFormat`
- `window.VibeMolSessionModule`
- `window.VibeMolSessionRecovery`
- `window.VibeMolFileLoader`
- `window.VibeMolSymmetry`
- `window.VibeMolSymmetryPanel`
- `window.VibeMolTrajectoryVideo`
- `window.VibeMolSceneGraph`
- `window.VibeMolSceneSources`
- `window.VibeMolSceneExport`
- `window.VibeMolSceneOutliner`
- `window.VibeMolArithmeticGrid`
- `window.VibeMolArithmeticRunner`
- `window.VibeMolArithmeticLayers`
- `window.VibeMolGridStore`
- `window.VibeMolVibration`
- `window.VibeMolTrajectoryClock`
- `window.VibeMolTrajectoryPlayback`
- `window.VibeMolTrajectoryUi`

Preset automation contract exposed globally:
- `window.VibeMolPreset.kind`
- `window.VibeMolPreset.version`
- `window.VibeMolPreset.listKeys()`
- `window.VibeMolPreset.export(options?)`
- `window.VibeMolPreset.import(preset, options?)`

The [command registry v0](docs/api/commands.md) exposes `window.VibeMolCommandRegistry` for creation and parameter validation and `window.VibeMolCommands` for command discovery and execution.

## Key Behavior Notes
- A pending session-recovery choice defers automatic restoration of saved Workbench windows. It never hides panels opened in the current workspace (including Subspace on entering Calculations); menu checkmarks and dock visibility use the same live panel state. Opening a panel does not accept/dismiss recovery or overwrite its snapshot. `tests/e2e/measurements.py` covers this with new work loaded while recovery remains pending.
- Calculations is Workbench's fourth mode. It temporarily hides ordinary surfaces/clouds, frames atoms, pauses playback, and offers Subspace / π planes / Clear. Shared inspectors remain available; other analysis panels suspend. Selections use stable atom IDs, live per structure, and persist in sessions/recovery. Shell and component states are mutually exclusive; p/d expose CCA components, f/higher whole shells only. Planes require whole p shells, at least three non-collinear atoms and RMS ≤0.100 Å; shared normals are averaged. Cached/instanced contracted cc-pvtz-minao previews use Look phase colors and include camera-depth bounds. GHF CAS counts spinors directly, without doubling; other methods retain their spatial-pair convention. No SCF or AVAS runs in the browser. Legacy launch keeps three modes.
- Calculations' Total active count defaults to the selected spin-free subspace dimension after π-plane constraints. Editing it pins a manual value; Use selection count resumes automatic updates. Sessions retain this choice, and older explicit totals remain manual. `VibeMolCalculations.configure({total: n})` pins the count; `{totalFollowsSelection: true}` resets it. Occupied/virtual split remains explicit. **CAS is the default selection method**; explicit saved methods are preserved.
- AVAS shell menus expose occupied/core shells, complete outer s/p and next s/p shells; occupied 3d adds 4d. C offers 1s/2s/2p/3s/3p; S adds 3s/3p/4s/4p to the Ne core; Fe offers 1s/2s/2p/3s/3p/4s/3d/4p/5s/4d/5p in filling order. This supersedes the earlier d-only transition-metal restriction. Menus use full cc-pVTZ and group intersections. Existing cc-pvtz-minao choices remain until an unavailable shell is selected, which switches that record to cc-pvtz; preview coefficients, cache keys, counts, basis field, input and session state stay consistent. Explicit incompatible basis changes block input instead of dropping assignments. Raw catalogs retain legacy assignments outside the new menu limits. Bundled coverage remains H–Ar and Ca–Kr.
- Calculations supports RHF, ROHF, and GHF. Spin projection `ms` is enabled only for ROHF, retained per structure/session, and validated for half-integer steps, electron parity, and `|ms| ≤ nel/2`. ROHF input targets the matching high-spin CI state (`S = |ms|`, multiplicity `2|ms|+1`). AVAS counts remain spatial and are additional to the automatically included singly occupied orbitals; the panel labels/explains this. Current forte2 PR283 accepts separate counts for either sign of ms, using the absolute singly occupied count. CAS totals include that sector; GHF CAS counts are spinors without doubling. See docs/forte2-interchange.md. See `docs/calculations.md`.
- Calculations atom focus is separate from AVAS assignments: clicks never assign or remove shells. `calculations-picker.js` provides the movable Atomic orbitals popup for one atom or a same-period group, using the intersection of supported MINAO shells. Group edits show mixed states and enforce whole-shell/component exclusivity. Its compact shell toolbar anchors near the focused atoms, follows camera changes unless manually moved, and resets anchoring for a new selection. Selecting p/d opens a component dropdown beneath that shell; the caret opens it without assigning orbitals. There is no lower information card or deselect button; empty-space clicks clear focus. The toolbar exposes π-plane fitting for at least three eligible atoms. Mixed-period focus suppresses the popup and explains the restriction in Subspace. Assigned AO rows/planes persist in sessions; focused atom IDs and popup layout are transient. Subspace Edit focuses one assigned atom; Remove explicitly removes its orbitals. `VibeMolCalculations.state().selectedAtomIds` reports transient focus; `selections` reports persistent assignments.
- VS Code molecular editors load supported files directly in the opened file's folder as one batch. `Open Folder in VibeMol` also accepts an Explorer folder or a folder picker. `src/vscode_ext/vibemol/src/folderFiles.js` uses `workspace.fs` and current text documents (including unsaved edits), skips subfolders/symlinks/unrelated JSON/presets/sessions, and reports file failures within 250 MiB per-file / 512 MiB per-folder bounds. `vmWebview.js` shares panel setup and waits for DOM/app readiness before initial loading. Folder loads are snapshots, not filesystem watches. See `tests/unit/vscode-extension.test.mjs`.
- Independent shadow, camera-depth, picking, performance, and mode fixes have been backported to `main` without the Workbench shell. The experimental branch includes that main baseline; see `docs/core-fixes-backport.md` for source commits, exclusions, and validation commands.
- Workbench is the default v0.9.0 interface and manages persistent display inspectors through `VibeMolWorkbenchHost`; edit menus and transient dialogs retain their existing behavior. Its existing `vibemol.workbench.lab.v1` layout storage is preserved separately from scientific presets/sessions. Normal launches and old `?workspaceLab=1` links enable appearance defaults/autosave and session recovery. Only explicit `?appearanceStudy=1` or `?workspaceDemo=1` pages skip persistence; the latter loads the bundled methane demonstration into an empty scene. `tests/e2e/workbench_release.py` covers default launch, legacy links, persistence/recovery, startup defaults, and Python renderer styles. The CLI uses the public Look API for style selection, with a DOM fallback for older deployments.
- Workbench merges Appearance and Style Studio into one Properties inspector (`inspector`) with Object/Look tabs. `properties-inspector.js` builds controls once and updates them in place. Command/Ctrl-click can select the structure and orbitals together; Structure and Surfaces controls apply only to the relevant selected type. Molecule-layer `moleculeDisplay` flags are session state and preserve legacy global defaults when absent. Shared materials, geometry, colors, lighting, and background live in Look; Object color/opacity overrides expose reset-to-look. Workbench layout normalization and window APIs accept `displayInspector` / `styleStudio` aliases; explicit legacy launches keep the original two inspectors. Axes/focus live in Camera; box visibility is per surface; the global 2C control is labelled explicitly. Typeface is available from App settings, separate from Layout. Geist is the default; supported font-pair alternatives intentionally use the same shared tokens. See `docs/experiments/workbench/inspector-consolidation.md` and `tests/e2e/properties_inspector.py`.
- The Workbench bar separates a View/Measure/Edit radiogroup, contextual commands (including Clear measurements), and one Panels menu. Mode buttons use `aria-checked` with roving Tab focus and wrapping arrows/Home/End; the original launch path retains its existing mode semantics. Build and Symmetry expose expansion; no bar control uses `aria-pressed`. Panels rows show open checkmarks and effective dock locations, including inactive dock tabs. Minimized inspectors are unchecked and restore from their menu row. The menu dismisses on activation, Escape, Tab, or outside click. Menu and dock states derive from the same window/layout projection; no extra persistence is added. `tests/e2e/workbench_bar.py` covers keyboard, ARIA, conditional entries, and bar hit testing/overflow at 320–1920 px.
- Workbench puts the original View/Measure/Edit selector and stable Build/Symmetry/Optimize actions in its top bar. Coordinates, Camera, and Properties stay available across modes; Quick actions (COM/orientation) are three direct top-bar commands before Panels, disabled without atoms; analysis inspectors suspend during Edit and restore their tabs afterward. Measure has a Clear measurements action. Build and Symmetry use the panel system; desktop bars stay 56 px across modes, with icon-only contextual actions and a keyboard-accessible overflow menu; compact layouts reserve a fixed 96 px. Mode changes preserve Focus, restore the appropriate hint, and retain molecular/session state. Build/Symmetry are Edit-only panels with dock/float/minimize support and saved-layout state; their open choices, Build search, and Symmetry tolerance are restored on return to Edit; transient previews are canceled. In Workbench, search filters without selecting on blur; Enter or a result click commits a Build payload. Workbench `M` enters Measure from View/Edit, `V` enters View from any mode, `C` opens Coordinates and `Q` exits Focus and focuses the first Quick action. Camera opens from the Panels menu. Saved layouts drop the retired `viewInspector` panel; legacy launches retain its popup. Explicit legacy launches retain the original mode selector/launcher, with Coordinates available in Edit.
- Measurements are durable per-record annotations with stable atom IDs, display units/precision, CSV, and independent Undo/Redo; Esc clears the picking sequence only. Measurements is available in View/Measure, suspended in Edit, and excluded from appearance presets. Sessions retain annotations but not their undo history.
- Workbench keeps the left sidebar dedicated to scene management. Properties launches from Panels. Object contains selected-layer scientific controls; Look contains the single preset selector and named-style editor. Measure temporarily suppresses surfaces/clouds and frames atoms when entering from surface context, with Show surfaces and Frame atoms in Measurements. View restores layer visibility choices; Edit always suppresses surfaces. Mode changes preserve visibility flags, materials, isovalues, and Properties tab choice.
- The floating question-mark Help button is removed. Help remains available from the sidebar and `?`. The corner axes reserve 16 px above the hint bar within the active canvas, tracking docks and wrapped hints; Focus releases that space when the hint is hidden.
- All 25 custom floating interfaces use title bars or compact grips for movement, including display/edit windows, operator panels, scene/arithmetic menus, modal dialogs, confirmations, and video recording controls. Manual positions survive close/reopen and scene updates until reload; Alt+arrows move a focused handle and Alt+Home restores anchoring. Native browser dialogs/pickers remain browser-controlled. Floating layout is excluded from presets/sessions/recovery. `floating-panels.js` loads before UI controllers and registers static shells; the outliner registers its dynamic shells.
- Properties → Object → Structure includes Hydrogen bonds, enabled by default per molecule layer and independent of Show bonds. Explicit N/O/F/S–H donors and suitable N/O/F/S acceptors produce dashed H···A contacts at 1.2–2.5 Å, D···A ≤ 3.5 Å, and D–H···A ≥ 120°. Contacts are annotations only: no chemical topology, valence, UFF, export, or bond-editing changes. The toggle is session state, excluded from Looks; old sessions default on. Geometry changes update contacts, with spatial bins and no idle-frame inference. See `docs/hydrogen-bonds.md` and `tests/e2e/hydrogen_contacts.py`.
- 2C surface mode is global across loaded 2C files.
- Molecule styles are: `basic`, `toon`, `kit` (shown as Basic, Toon, and Kit).
- Rendering presets are selected through the Appearance menu. Number keys do not change rendering in any mode; edit-mode bond-order/style shortcuts remain active.
- In edit mode, `4` is used for quadruple-bond editing and preview in Add mode.
- Unsupported molecule styles in saved presets fall back to Basic; the Python CLI rejects unsupported style arguments.
- `fancy` is treated as a deprecated alias for `toon` in preset/CLI compatibility paths.
- Python CLI additionally accepts deprecated alias `studio` and maps it to `kit`.
- Toon molecule style shades surfaces with Toon by default; an explicitly chosen orbital finish overrides it for the targeted layers.
- Camera rotation uses quaternion orbiting in all interaction modes to avoid pole locking.
- Camera clipping follows visible atom/bond/surface/cloud bounds with at least 3 Å of padding on each side, growing to 5% of the depth span for large structures. Orthographic depth may extend behind the nominal camera position without changing framing; picking and depth-of-field share that signed range. Perspective clipping stays positive and updates while dollying. Rotation, playback, edits, and session restoration refit depth without computing hidden orbitals.
- The Edit XY grid is an unbounded projected plane with antialiased 1 Å lines, stronger 5 Å lines, red X/green Y axes, and a smooth perspective distance fade. Its fragment depth preserves atom occlusion while clamping outside the molecular clipping range; it never expands camera bounds. Orthographic views keep the grid continuous when panned or zoomed. `tests/e2e/camera_depth.py` covers grid extent, clipping, and occlusion.
- Molecular picking compares actual atom and bond intersections by camera depth. Instanced metal-bond dashes use per-bond bounds to restrict triangle tests to candidate instances, including their caps and real gaps. Screen-distance assistance applies only when no physical atom/bond is hit; selected-atom tolerance and sticky bond hints cannot override a physical foreground target. Hover/selection overlays never intercept picking. Pointer handlers and the idle Edit halo share a hit/miss cache keyed by pointer, mode, volume, atom/bond groups, bond revision, viewport, and camera/group matrices; coordinate updates invalidate it, including atom-only edits. Straight-bond fallback converts only two endpoints; multiple-bond plane data is cached per bond-group revision. `tests/e2e/edit_picking.py` covers occlusion, dash gaps, projections, scene shifts, the 2,000-atom NaCl work count, invalidation, and curved/multiple bonds; `tools/profile_nacl_edit.py` records CPU benchmarks.
- Mode-only surface suppression retains and hides orbital/cloud graphics without rebuilding unchanged molecules; a real rebuild in Edit defers those graphics until return to View/Measure. Closed Coordinates tables populate on opening. `tests/e2e/edit_picking.py` covers mode-only mesh reuse and graphics restoration.
- Startup opens to an empty scene with onboarding card (sample is no longer auto-loaded).
- The Scenes `+` menu is initialized at empty startup and offers `Create empty scene` and `From file...`. Empty scenes reuse the editor's new-molecule path, open in Edit mode, retain earlier scenes, and survive session save/open. The file picker accepts XYZ, Cube/Cub/2ccube, and Molden; `newScenes: true` bypasses matching existing scenes while retaining geometry grouping within the selected batch. The Orbitals group retains its targeted `Add cube file...` action. `tests/e2e/premerge.py` covers creation, editing, repeated imports, deferred MOs, cancellation/failure, and empty-scene session restoration.
- Drag/drop file loading works on both the scene and onboarding card/drop zone.
- `.xyz` file imports and pasted XYZ text accept either standard XYZ (`natoms`, comment, coordinates) or coordinates-only rows; the first token on each row may be an element symbol or an atomic number.
- XYZ picker/drop/embed/paste imports share a staged unit check. Structures with at least two atoms and no covalent/metal bond candidates at angstrom distances prompt before scene registration: OK converts all coordinates (including every trajectory frame) from bohr to angstroms; Cancel keeps the coordinates unchanged. The first frame drives the check, single atoms are skipped, and bond visibility/settings do not affect detection. The Python render client dismisses conversion prompts and reports a warning instead of silently rescaling geometry.
- `Cmd/Ctrl+C` uses the native copy event to copy headerless element/XYZ rows in angstroms: selected atoms in Edit mode, or the active structure otherwise. Text controls and selected page text retain native copy behavior. The Coordinates Copy button copies the full active structure using the same row format; XYZ downloads keep their header.
- `Cmd/Ctrl+V` imports coordinate text as a new structure, including in a fresh window. A private clipboard token preserves atom/bond duplication for selections copied in the same Edit window; other clipboard content never falls back to a stale selection. Clipboard shortcuts and their modified browser variants do not trigger the plain Coordinates (C) or View mode (V) shortcuts.
- Preset JSON files can be drag-dropped directly into the app and are imported through the normal preset path.
- Reproducible structure JSON files (`kind: "vibemol.structure"`) can be drag-dropped directly into the app and preserve explicit bonds plus builder annotations.
- Save session downloads a `.vibemol-session` JSON bundle. Open session, ordinary picker/drop, and embedded loads validate one bundle before replacing the workspace. Sessions preserve source identity/data, edited structures, graph/layer state, arithmetic recipes/results, camera, and playback controls; playback reopens paused in View mode. Undo history, unfinished interactions, and floating-window layout are excluded.
- Session autosave uses IndexedDB and the same serializer, retains two completed snapshots, and offers explicit recovery on startup. Empty startup and failed writes do not erase prior snapshots. Concurrent tabs cannot overwrite a newer recovery revision silently. Portable numeric data is capped at 256 MiB; autosave at 64 MiB per snapshot. See `docs/sessions.md` for the asynchronous `VibeMolSession`/`VibeMolRecovery` APIs and browser-local persistence limits.
- Edit Add mode has three submodes: `Atom`, `Fragment`, and `Molecule`.
- Standalone molecule placement is interactive: click to place, drag to rotate around COM, click again to confirm, `Esc` to cancel, `X/Y/Z` to align preview axes.
- Fragment/molecule catalog data loads from `assets/fragments/library.json` when available and falls back to built-in starter definitions.
- In direct `file://` usage, fragment catalog fetch is skipped and built-in fragment defaults are used quietly.
- Embedded integrations can auto-load files via:
  - `window.VibeMolEmbed.loadFiles(files, options?)`
  - `window.postMessage({ type: 'vibemol:load-files', files, options, requestId? }, targetOrigin)`
  - Response event: `vibemol:load-files:result` with `ok`, `loadedCount`, `loadedNames`, and optional `error`.
- Vibrational sidecar JSON files can be attached to a loaded molecule (matched by atom count, and atom symbol sequence when provided).
- ORCA `.hess` files are parsed for `$vibrational_frequencies` + `$normal_modes` and attached using the same matching logic.
- Dropping an ORCA `.hess` without a same-stem `.xyz` in the same upload batch triggers an explicit warning popup before import continues.
- Psi4 output logs (`.dat/.out/.output`) accept geometry in angstroms or bohr and convert explicitly declared bohr coordinates to angstroms. The last harmonic analysis uses its reference geometry: the first geometry in a finite-difference computation block, otherwise the last geometry before the analysis. Later displaced geometries and subsequent jobs cannot replace that reference. Format detection is shared in `io-utils.js`, and the geometry reader lives in `parsers.js`.
- Loading an active Molden file opens the Orbitals floating inspector in display/measure mode. Closing it is respected through redraws; a later Molden import opens it again.
- Every MO is listed under the scene's Orbitals group immediately on import, initially hidden and without a computed grid. Selecting an MO from the outliner or inspector computes its grid on demand; rendering reuses the bounded grid cache. Passive appearance/menu updates do not compute grids.
- Clicking an outliner Orbitals header opens Appearance for every cube/arithmetic child in that group, including hidden and deferred MOs. Colors, iso, Auto-iso, opacity, material, phase, and surface/cloud settings apply to all children without eagerly computing grids; differing values show mixed indicators. Group appearance scope is separate from destructive-command selection. Show surfaces toggles group visibility while preserving child visibility flags. Session save/open retains the per-child settings and focused group.
- Enabling Auto-iso marks unassigned values as pending. Outliner rows omit their `iso ...` label until a successful calculation or manual iso edit assigns a value; disabling Auto-iso alone does not assign one. Pending state survives layer copies and session save/open, without computing hidden MOs.
- Clicking an Orbitals row shows that MO alone among the active scene's surface layers. Other orbital layers remain in the outliner with their settings and arithmetic dependencies intact; rapid clicks honor the last selection. Grid step/padding edits preserve manually enabled overlays.
- The non-edit adaptive launcher lives on-canvas above Appearance, shows only context-relevant windows (`Orbitals`, `Quick actions`, `View`, `Coordinates`, `Trajectory`, `Frequencies`), and enforces mutual exclusivity within that launcher set.
- Vibrational mode controls (mode index, play/pause, amplitude, speed, frequency, hide-small-frequencies toggle) are shown in the Frequencies panel when available.
- The `Hide small frequencies` checkbox uses a `5.0 cm^-1` absolute-frequency threshold.
- Trajectory playback and vibrational playback are mutually exclusive for one active file.
- Trajectory and Frequencies panels both expose `Save video`, which opens a crop overlay over the 3D canvas and exports one cropped WebM pass of the current animation.
- Outside edit mode, trajectory bond rendering is dynamic per frame and does not mutate stored `vol.bonds`.
- Bond radius is a requested maximum: each connector is capped to fit its smaller atom, with mesh facets, contours, and joints included. For plain cylinders, double-bond radius is at most `R/2.05`, triple/quadruple at most `R/3.1`, where `R` is the smaller sphere mesh's safe interior radius. Component spacing scales with thickness. Straight end caps use `sqrt(R²-(offset+rimRadius)²)` and live edits recompute the seating. Saved looks retain the requested radius; see `docs/bond-fitting.md`.
- Hydrogen has one neighbor and order one across covalent/metal styles. The structure core normalizes legacy H orders and surplus neighbors (explicit then closest), and rejects a new neighbor on occupied H. Bond editing disables/rejects higher H orders; saturated-H growth stops before atom insertion. Covalent and metal inference share H capacity; H2 is supported. Explicit H deletion retains its no-adjustment/no-optimization behavior.
- In edit mode, the `Build` popover is toggled explicitly by the toolbar button or `/`; pressing `/` focuses the Build search field when the palette is already open. The `Symmetry` panel is toggled explicitly by the toolbar button or `S`, which restores an inactive or minimized panel; explicit legacy launches retain its popup.
- The `Symmetry` tool supports point-group analysis, RMS-based approximate fits, preview/apply/auto-apply symmetrization, and 3D symmetry-element visualization.
- Appearance is an accordion inspector with a native Preset dropdown for built-in/saved looks, a Style Studio launcher directly below, and the existing Rendering, Atoms, Bonds, Camera, Scene, Surfaces, and Preferences sections. The dropdown and Studio share selection state and Appearance Undo. Geometry/Colors/Material/Lighting & contours/Surfaces controls, Undo/Revert, and preset/material saving live in the Studio popup. Surface and 2C/cloud controls appear only when relevant.
- Background color is one global canvas setting saved with each look. Style Studio → Lighting & contours → Background and Appearance → Scene → Background share `global.backgroundColor`, including grouped Appearance Undo, Modified/Revert, named looks, exports, autosave, and sessions. Follow UI theme sits beside the Studio background control and darkens only the rendered color in dark mode. Background edits reuse meshes and never compute deferred orbitals. `docs/appearance-audit.md` records the resolved Studio/sidebar, camera, surface-default, and Undo contracts.
- Studio Colors and Lighting & contours mirror the sidebar palette, element-color toggle/editor, bond color mode/tint, shadows, fog, and fog depth. Native controls and Studio controls use the same Appearance Undo transaction path, including element-color resets and radius multipliers. Depth-of-field edits also support Appearance Undo, but camera/focus/blur settings are excluded from named looks and do not mark them Modified; full presets, appearance autosave, and sessions still preserve them.
- Look version 4 stores global surface defaults. Studio Surfaces edits default colors/opacity; sidebar Surfaces creates selected-orbital/group overrides. Per-layer `styleOverrides: {colors, opacity}` flags persist through clones, source state, sessions, and recovery. Styles preserve explicit overrides, even when they match the current defaults. Sidebar Use style colors/opacity resets each group separately; Studio Apply defaults to all orbitals clears both globally, with Undo. Saved looks and Modified compare shared defaults, independent of layer selection/overrides. New layers inherit those defaults. Legacy sessions infer overrides from differing local values. Old named look imports drop camera settings; generic full presets keep their broader scope. `tests/e2e/appearance_scopes.py` exercises these rules.

- Material has three families with alphabetized Recipe menus: Physical (Basic/Luminous, Emissive, Gel, Matte, Metal, Opal, Porcelain), Smooth (Phong: Classic, Kit), and Toon (Ink, Toon). `VibeMolLooks.materialFamilies`, `materialPresets` (with family metadata), and `materialRecipe(id)` derive recipes from their Looks. Family changes apply Basic/Classic/Toon as one Appearance Undo step; the Recipe reset restores the entire saved descriptor. Personal recipes appear only in their family. Main controls expose each family's distinctions; secondary channels appear only when active, and Phong has no Reflections control. `materialEqual` and Look Modified ignore dormant shader parameters, with numeric tolerance, while respecting legacy surface/vertex overrides. Full descriptors remain lossless in saves/imports and no schema version changes. Basic uses the approved Luminous recipe (roughness 0.72, metalness 0.04, clearcoat 1, coat roughness 0.1, color fill 0.36). All material edits preserve geometry, colors, contours, and lighting. Retired finishes remain readable in saved descriptors, looks, and sessions. `material_families` in `tests/e2e/looks.py` covers both Properties and Studio.
- Appearance controls include a `Shadows` toggle for atoms, bonds, and isosurfaces casting and receiving shadows together, enabled by default in every built-in preset and at startup. Explicit saved look/session choices are preserved. It preserves the `molecule.feature.shadows` preset key and reuses existing surface geometry. Surface shadows fade with opacity using filtered texel coverage. The 2048-square shadow map is capped at the device texture limit; its camera fits cached mesh bounds in light space, follows the light rig, snaps its center to texels, and scales bias with texel size. WBOIT shares one complete shadow map across color passes, and alpha/beta split view builds a separate map per pane. Clouds retain their existing behavior. `tests/e2e/surface_shadows.py` runs through `looks.py` and verifies camera coverage, rendered cross-shadows, transparency/fallback, split isolation, visibility, and sessions.
- Bonds exposes Uniform / By element coloring and its color/tint swatch; Atoms exposes the palette. Uniform coloring also applies to metal connectors and aromatic guides. Straight bonds use one mesh, with no internal midpoint caps even for two element colors. Kit live geometry updates retain vertex colors. Geometry exposes separate atom/metal scales, per-element display radii/reset, mesh detail, and legacy size multipliers. Material exposes exact Toon brightness levels, fill scale/mix, and pearlescence thickness. Contour sizing is explicitly fixed or relative. See `docs/appearance-audit.md` for the preset/control inventory and regression coverage.
- Color-derived emission follows vertex/instance colors consistently on bonds and phase-colored surfaces; fixed-color fill stays fixed. New shared Gel/Emissive recipes omit legacy vertex-emission suppression. WBOIT and ghost clones use `appearanceModel.cloneMaterial` to retain shader hooks. `material_color_fill` in `tests/e2e/looks.py` compares GPU pixels across uniform, vertex, instance, and cloned shaders for every menu material.
- Material is closed by default and uses the existing disclosure style. All material controls appear directly inside it; Save material remains a nested disclosure. The legacy Ink outlines and Blackbody coloring toggles/renderers are removed; old preset/session flags are ignored during import. The curated Ink preset still uses the standard material/contour system.
- Style and Color scheme selectors apply independent components and display stored `{kind,id}` references. Style/sidebar selections preserve atom/bond/orbital/background colors and background theme-following; schemes preserve geometry, material, lighting and contours. Gallery tiles and My looks selection apply complete looks, including colors; a tile stays pressed when both references identify it, including after edits. Both mixing menus reuse built-in/saved appearance recipes. Each row's dot/reset compares only its half against its referenced recipe. Revert composes those baselines without changing references; Undo captures settings and both references. Mixed pairs have explicit labels such as `Opal style · Classic colors`. Object orbital overrides remain independent. Colors contains atom/bond controls, global orbital defaults (also in Properties), and Background/Follow UI theme. `VibeMolAppearanceLooks.apply(id)` preserves colors; `applyColors(id)` changes only colors; `{includeColors:true}` restores a full original combination. `VibeMolLooks.colors/withColors/colorsEqual/styleEqual/baseline` define the shared scope without repartitioning fields. `independent_colors` in `tests/e2e/looks.py` and `tests/e2e/look_tiles.py` cover scope, tiles, Undo and Object isolation.
- `VibeMolLooks.createReferenceController` owns Style/Color references; live renderer settings remain authoritative. General presets, appearance autosave, sessions and recovery save `appearance.references` plus original referenced user recipe definitions for fresh-browser restoration. Legacy `appearance.look` is import-only for general presets; standalone Export look envelopes still carry the complete recipe under that key. Matching is confined to one-time legacy migration: recorded Style id or unique style match, then color ties favor Style, declared built-in order, and user name order. Ordinary synchronization never infers identities from equal values. Deleted user references become null without changing rendering; renamed references follow their ids; unlisted recipes display disabled real-name options. Save new points both refs at its recipe; Update saved requires the same modified user recipe on both axes. A startup default applies its captured full recipe to both axes. `snapshot()` returns `{styleRef,colorsRef,styleModified,colorsModified,label,settings,saved}`, without `activeLook`. `tests/e2e/look_references.py` and `tests/unit/appearance-references.test.mjs` cover identity, per-axis resets, aliases, deletion, nulls, migration and persistence.
- Surface opacity is edited in `Surfaces`, scoped to the selected orbital or focused Orbitals group, including hidden/deferred MOs. Mixed values are shown; slider drags form one Appearance Undo step and reuse surface geometry, materials, and WBOIT pass materials. WBOIT alpha uniforms exist before shader compilation and are shared across shader variants to prevent a fully opaque first-frame flash. Material has no opacity control. Real atoms/bonds (including aromatic and metal connectors) stay opaque; old `molecule.opacity.atom` and `molecule.opacity.bond` keys are ignored in strict/relaxed preset and session imports and omitted from exports. Transient edit previews and decorative highlights retain their own opacity.
- Style Studio offers alphabetically sorted Basic / Classic / Ink / Kit / Opal / Porcelain / Toon previews and a preset menu, My looks, and independent Geometry, Colors, Material, Lighting & contours, and Surfaces controls. Material selections and edits apply to atoms, bonds, and all surfaces; there are no material target, linking, or separate Finish/Shading controls. Basic uses one Luminous material for atoms, bonds, and surfaces. Older saved pairs retain their explicit descriptors; only those show Use surface finish everywhere. It reuses existing inspector components. Look and material libraries support named saves, update/delete, portable import/export, and exact settings; full looks also support a startup default and Revert. Appearance Undo groups slider drags and is separate from molecular edit undo. Material/light edits reuse geometry; shape edits rebuild molecule display meshes only. Looks preserve coordinates, topology, camera, visibility, isovalues/Auto-iso, phase, and render mode, and never compute deferred MOs. Material edits apply globally, including to hidden/deferred orbitals and future sources; orbital colors and scientific properties retain group/selected scope. Rendering version 3 stores the shared material and an optional surfaceMaterial descriptor for older saved appearances; missing/null surfaceMaterial uses the shared finish, and v2 slots migrate to the atom base material. Saved light rigs include key/rim directions and tone mapping. Exact settings survive presets, autosave, and complete sessions. See `docs/appearance-looks.md` and `tests/e2e/looks.py`.
- The experimental `Enamel` surface material gives opaque orbital figures compact highlights, a small colored fill, and no environment reflections. Native blue/orange Emissive, Enamel, and Satin presets and actual renderer previews live in `docs/experiments/style-lab/`; the original six-look lab keeps its separate study format. `compare.html` uses real app frames to compare full looks or materials only; Basic/Toon/Kit/Classic/Porcelain/Ink/Opal are approved; Nocturne and Atelier remain experimental. Studio presets retain the original Lab lighting, environment reflections, display radii, and ACES tone mapping (Classic uses no tone mapping). Study frames skip normal autosave/default/recovery behavior.
- Loaded `.2ccube` files expose the 2C quantity selector in Appearance with math-aware labels (`Re(ψ^α)`, `Im(ψ^β)`, and so on).
- In `alphaBetaPhase` split view, the canvas overlays centered `α` / `β` labels and exposes a `Spinor info` popover whose copy follows the active 2C quantity; the phase wheel sits at the lower-right above the hint bar.
- Quick actions include `COM → Origin`, camera targeting to COM, and principal-axis alignment. The bottom-left axis gizmo provides +X/−X, +Y/−Y, and +Z/−Z camera views in every mode, including empty scenes. Positive axes use the original shaded arrows and labeled filled endpoints; negative axes use translucent segments and unlabeled flat outlined endpoints. Negative shafts end at the projected circumference of their white-filled rings, including the cylinder cap extent, so they touch rather than enter the circles. Markers establish depth before translucent shafts render for correct occlusion against other axes. Projections overlap naturally without displacement, and the frontmost endpoint receives pointer input; covered endpoints remain keyboard-accessible. Native buttons support touch, one Tab stop, arrows/Home/End, Enter/Space, and Escape. Snaps preserve target, distance, projection and zoom, stop auto-rotation, and change no atoms or selection. +X places positive Y to the right and positive Z up. Camera’s Axes toggle hides both the drawn widget and hit targets; PNG/video retain its lines and labels. `tests/e2e/axis_gizmo.py` checks input, state isolation and responsive placement. Shortcut `R` shifts active molecule center of mass to origin.
- `View` and `Coordinates` are separate floating windows launched from the adaptive non-edit menu; the coordinates window can toggle between angstrom and bohr display and supports inline atom editing in Edit mode only.
- Malformed file imports (`.xyz`, `.cube`, `.2ccube`) are surfaced via popup errors.
- Multi-frame `.xyz` files are parsed as trajectories and can be animated from the Trajectory panel controls.
- Autoiso caches per file/component/orbital and falls back to synchronous estimation when the worker path is unavailable.
- Surface hover metrics are shown only for normalized orbital-like grids (`∫q² dV ≈ 1`) and are cached per surface.
- Standard and 2C isosurface normals are derived from scalar-field gradients rather than triangle-averaged face normals, which keeps shading stable across browsers and material styles.
- Transparent isosurfaces blend in true front-to-back order (depth peeling, eight layers, `depth-peeling.js`) when supported; unsupported renderers fall back to the simpler transparent path without changing the UI contract.
- Cloud rendering supports both `Cubes` and `Points`; cloud transparency, and any surface in the same view, uses weighted averaging (WBOIT) when supported and falls back transparently when it is not.
- Preset import supports `strict` and `relaxed` modes and preserves unknown keys for round-trip safety.
- Preset `extensions.builder.fragmentOpsByFile` stores fragment-builder operation logs and restores them on load; replay is not implemented yet.
- Scene teardown performs deep, deduplicated GPU resource disposal.

## Python API Notes
- Primary script: `api/vibemol_client.py`.
- Notebook helper: `vibemol(...)` returns/displays an iframe embed and auto-loads provided files via postMessage.
- Supports single-file mode (`input_file output_png`) and batch mode (`--inputs ... --output-dir ...`).
- Supports wildcard expansion in both `--inputs` and `--extra-file`.
- `--extra-file` uploads additional sidecar files in the same request (for example `.vib.json` with `.xyz`).
- Runtime preset API (`window.VibeMolPreset`) is preferred; DOM fallback is used only when runtime API is unavailable.
- DOM fallback import/export includes newer settings:
  - `surface.enabled`
  - `surface.autoIsoEnabled`
  - `surface.colorScheme`
  - `global.showAtomLabels`
  - `global.showMultiBonds`
  - `vibration.hideSmallFrequencies`
- Client listens for page alert dialogs after upload and surfaces import failures as CLI errors.
- Style compatibility in CLI:
  - `fancy` -> `toon`
  - `studio` -> `kit`

## Edit / Builder UX Status
Implemented:
- Edit mode opens in gesture-first editing by default; the legacy adaptive tool window remains visible as the advanced/fallback surface.
- Edit tools currently include `Selection`, `Move`, `Rotate`, `Add`, `Bond`, and `Transform`; atom deletion is handled directly by `Delete` / `Backspace`.
- The old gesture HUD has been removed; current edit state is conveyed through the floating cue row, popovers, and transient previews instead.
- The `Build` palette is the source of truth for the currently loaded atom/fragment/molecule payload; it is opened by the toolbar button or `/`, and `/` focuses the Build search field when the palette is already visible.
- The Build palette exposes atoms, fragments, and molecules plus element-specific coordination and `Adjust hydrogens` behavior for single-atom placement.
- In Workbench, Build is an Edit-only panel (`buildPanel`) with right/bottom docking, floating, minimization, named-layout persistence, and a fixed header over a scrollable body. The Build button and `/` reveal inactive/minimized tabs. Payload selection keeps the panel open and focuses the canvas. Mode changes hide it without losing its open/closed/minimized choice or search; transient placement previews still cancel. Search/payload are not part of saved layouts. Legacy `?workspaceLab=0` keeps the close-on-selection popup. `tests/e2e/build_panel.py` covers both paths.
- Layer 2 context halo is active in gesture mode:
  - selecting one atom shows a chemistry-aware halo immediately
  - hovering one atom while idle for ~300 ms shows the same halo
  - main-group halo geometry is derived from explicit bond orders via `bond order -> lone pairs -> steric number -> VSEPR parent geometry`
  - open-site grow ghosts and replaceable terminal-H targets are gated by the selection `+` build cue rather than shown continuously
  - transition metals show first-pass coordination ghosts when build targets are enabled
  - floating coordination labels set a forward-looking preferred parent geometry for incomplete atoms
  - clicking a ghost or replaceable-H target places the currently loaded Build payload at that exact site
- The selection cue row supports translate/rotate, coordination, metal-bond mode, bond order/style, build (`+`), and delete actions.
- The `+` selection cue arms build targets for the currently loaded atom or fragment and is the normal way to expose open sites on a selected atom.
- Edit-mode ghost atoms and placement previews reuse the active molecule style shading, but render as semi-transparent previews (about `0.6` opacity) instead of using a separate ghost-only shading model.
- Gesture-first editing currently supports:
  - click void to place the loaded element when nothing is selected, or clear selection when atoms are selected
  - click atom to select it
  - drag from an unselected atom into void to grow chemistry
  - drag from an unselected atom to another atom to create/update/delete a bond
  - Transform left-click selects a bond center or either attached side; Build with an atom loaded cycles bond order
  - drag from a selected atom to move the resolved move scope
  - `Alt+drag` to force atom-only movement
  - `Shift+drag` from a bond to move the downstream side
  - wheel or `1/2/3` during grow/bond drags to change the pending bond order
  - In both Build and Transform, right-click never selects or edits; right-drag (including Shift-right-drag) rotates the scene from atoms, bonds, or void, preserving selection and pending placement previews
  - Switching to Transform retains the loaded Build payload; returning to Build or arming the selection's open-site cue restores that atom or fragment without reselecting it in the palette
- Selection supports click-to-replace, `Shift+click` toggle, empty-click clear, and `Cmd/Ctrl+A` select-all.
- Selection mode supports screen-space marquee box selection of atom centers.
- `Esc` clears the current edit selection when something is selected.
- Pressing `Space` in edit mode previews missing hydrogen placement for the current atom selection, or for the full active editable structure when nothing is selected; pressing `Space` again commits the previewed hydrogens.
- Translate selection supports single-atom and multi-atom movement, a right-side XYZ displacement operator panel, and red X / green Y / blue Z arrows anchored at the selection center. Arrow hover and dragging work for a single atom; only that selection moves, with normal undo/redo. Rotate gizmos still require multiple atoms; bond-side transforms retain their own controls.
- Translate selection also exposes absolute editable X/Y/Z fields below the floating selection actions. Single atoms show their position; groups show the mass-weighted center of mass. Fields always use angstroms, independently of camera shifts or native file units. Enter or blur commits one undoable axis translation; Escape cancels the draft. Unchanged/invalid input and stale selection drafts never move atoms. The popup stays anchored while typing; Rotate/Build and bond-specific controls hide these fields. `tests/e2e/edit_picking.py` covers the fields in both interfaces, unit conversion and rigid group movement.
- Rotate mode supports multi-atom selection rotation, a right-side XYZ rotation operator panel, and a 3-axis broken-ring rotation gizmo anchored at the geometric selection center.
- Add tool includes cursor-relative placement with automatic angle snapping (`180°`, `120°`, `109.5°`, `90°`, `60°`).
- Hold `Shift` during add-grow placement to bypass angle snap.
- Add mode includes `Atom`, `Fragment`, and `Molecule` submodes.
- Add atom uses a right-side last-operation operator panel with live XYZ editing plus `Enter` confirm / `Esc` cancel.
- When `Adjust hydrogens` is enabled, committed single-atom adds perform local hydrogen adjustment automatically and respect the active coordination choice for the newly added atom.
- Fragment insertion uses the shared fragment catalog and supports starter-group attach flows (for example methyl and hydroxyl geometry overrides).
- Standalone molecules can be placed by click/drag/click with quaternion rotation around the preview COM.
- Standalone molecule placement includes a right-side operator panel with live XYZ/rotation editing and axis-align actions.
- Transform mode is the advanced bond-aware rotation tool: it supports bond hover, bond-side selection, additive selection, explicit rotate-fragment and rotate-bond actions, and post-transform cleanup.
- Replacing an atom with a lower-valence element prunes excess bonds, preferring terminal hydrogens/terminal one-valence neighbors first, then runs local hydrogen repair on the surviving center.
- Deleting atoms cascades to dangling one-valence neighbors and then repairs hydrogens on surviving frontier atoms in the same undo unit. Explicit hydrogen-only deletion removes just the targeted hydrogens, preserves all remaining coordinates, and skips automatic hydrogen repair/relaxation regardless of `Adjust hydrogens`; the setting itself stays unchanged.
- In Edit/Build with an atom loaded, hovering anywhere on a bond highlights every complete carrier and left-clicking cycles its order `1 -> 2 -> 3 -> 4 -> 3 -> 2 -> 1`; Transform left-click selects bond centers/ends without changing order. Bond selection for cue-driven edits belongs to Transform left-click. `tests/e2e/build_bonds.py` covers full-bond highlighting, Build-only cycling, undo/redo, and hydrogen limits; `tests/e2e/transform_selection.py` covers Transform left selection and right-drag orbit in both camera projections.
- Edit undo/redo history is active (`Cmd/Ctrl+Z`, `Cmd/Ctrl+Shift+Z`).
- Direct delete via current selection or hovered atom (`Backspace`/`Delete`) is active.
- Bond tool creates bonds by clicking two atoms, edits order through an in-scene popup (`1–4,0`) for ordinary bonds, edits metal bonds through a style popup (`1 = covalent`, `2 = coordination`, `3 = dative`, `0 = none`), includes a reviewed `Clean Up Bonds` preview/apply workflow for perceived bonds, and offers `Optimize Structure` for one whole-structure UFF coordinate cleanup pass.
- Structures now persist explicit/perceived/suppressed `vol.bonds` with `{ id, a, b, order, kind, origin, style }`, where `style` is one of `covalent`, `metal-strong`, `metal-dative`, or `metal-metal`, and `kind: 'blocked'` records user-suppressed pairs that must not be auto-perceived back into existence.
- `vol.annotations.coordination.byAtomId[atomId].geometryId` is a preferred coordination target for incomplete atoms, not authoritative stored hybridization.
- `vol.annotations.metalBonding.byAtomId[atomId].mode` stores per-metal override mode (`auto`, `force_covalent`, `force_dative`, `no_bonds`) for coordination-bond inference.
- The `Symmetry` tool is available in edit mode, supports point-group analysis, RMS-based candidate filtering, preview/apply/auto-apply symmetrization, and 3D symmetry-element rendering.
- `Save Structure` exports the active editable record as a reproducible `vibemol.structure` JSON document.
- `tests/e2e/smoke.py` is the required automated regression check for edit-mode flow changes (adaptive menu, Build-search hotkeys, selection, move/rotate gizmos, add-atom/add-molecule operators, structure round-trip, bond popup editing, cleanup preview/apply, UFF structure optimization, trajectory playback, trajectory/vibration video export behavior, and WBOIT surface-transparency activation/fallback behavior).
- Atom labels and atom numbers can be toggled independently.
- New untitled editable files can be created from the toolbar and duplicated/removed from the active-file control area.
- Coordinates-window rows mirror atom hover, and the table supports inline editing of atom order, element symbol/atomic number, and Cartesian coordinates with validation in Edit mode only. Every row offers Copy (headerless element/XYZ in angstroms, regardless of display units); Edit also offers Delete through the standard undoable atom-deletion path, including hydrogen-only removal semantics. View/Measure show read-only cells and retain copy, units, and export. Row actions resolve stable atom IDs after any pending inline edit. `tests/e2e/mode_consistency.py` covers both ordinary and Workbench windows, clipboard round-trips, row targeting, and Undo/Redo.

Remaining work and priorities are tracked in [the product roadmap](docs/roadmap.md).

- Complete session save/open and browser autosave/recovery are shipped on main. Appearance autosave, preset builder logs, and single-record structure export remain complementary tools. Bounded local heavy-atom relaxation is an unscheduled candidate, not the next authorized task.
- Catalog fragment/molecule kinds, atom/fragment/molecule placement, append/replace-H attachment, supported ring fusion, builder group metadata, and group-aware transforms are implemented. Remaining builder work is chemistry validation, clearer scope/pivot/placement feedback, and broader fusion cases.
- Local heavy-atom relaxation after attachment/substitution remains open. Reviewed bond cleanup, hydrogen repair/local hydrogen-only UFF relaxation, and whole-structure UFF optimization are implemented.
- Complete workspace restoration and replay of builder operations are separate tasks; restoring stored operation logs does not replay them.
- Recent-session access, broader analysis/export workflows, and integration/performance hardening follow the roadmap order.

## Bond Order Inference Algorithm
Bond perception lives in `assets/app/js/bond-inference.js`.

Persistent imported topology is now **connectivity-first with metal-aware coordination styles**:

1. Nonmetal raw candidate generation (`collectRawBondCandidates`):
- Only a supported organic/main-group allowlist is auto-bonded:
  - `H, B, C, N, O, F, Si, P, S, Cl, Br, I`
- Metal-containing pairs are handled in a separate pass.
- Candidate pairs must satisfy:
  - `0.4 Å <= d(i,j) <= 1.15 * (r_cov(i) + r_cov(j))`

2. Distance-ranked greedy acceptance (`acceptBondCandidatesByDistanceRank`):
- Sort candidates by increasing `d(i,j) / (r_cov(i) + r_cov(j))`.
- Accept shortest candidates first.
- Each accepted edge increments per-atom coordination counts.
- Each element has a hard maximum coordination cap:
  - `H 1`, `B 4`, `C 4`, `N 4`, `O 2`, `F 1`, `Si 4`, `P 5`, `S 6`, `Cl/Br/I 1`

3. Metal-aware passes:
- Metal-ligand pairs use an empirical metal-bond radius table plus ligand covalent radius.
- Accepted metal-ligand edges are classified as:
  - `metal-strong` when `dist <= 1.10 * (rM + rL)`
  - `metal-dative` when `dist <= 1.30 * (rM + rL)`
- Metal-ligand candidates are capped per metal by a metal-specific coordination-number limit.
- Metal-metal edges are detected in a separate tighter pass and stored as `style: 'metal-metal'`.

4. Persistent graph semantics:
- Geometry-based inferred bonds are stored as:
  - `order: 1` for metal styles and single-bond connectivity
  - `kind: 'normal'`
  - `origin: 'perceived'`
  - `style: 'covalent' | 'metal-strong' | 'metal-dative' | 'metal-metal'`
- User-authored or imported explicit bonds use:
  - `origin: 'explicit'`
- User-suppressed pairs are stored as:
  - `kind: 'blocked'`
  - `origin: 'explicit'`
- `kind: 'blocked'` records are not rendered and prevent later geometry-based re-perception of that pair.
- Bond-tool edits always create/upgrade bonds to `origin: 'explicit'`

5. Imported bond-order promotion:
- Imported molecules can promote nonmetal covalent single-bond connectivity to higher bond order where `inferBondOrders(...)` supports it (for example carbonyl-style double bonds). Supported conjugated five/six-member ring components use perfect matching of one-electron sites before remaining greedy promotions; this writes stored Kekulé orders and includes supported heteroatoms. It is separate from the carbon-only render overlay below.
- Builder-created/edit-session bonds are not globally reinterpreted this way; they remain under explicit edit control.

6. Metal override behavior:
- `vol.annotations.metalBonding.byAtomId[atomId].mode` can force metal inference for one atom to:
  - `auto`
  - `force_covalent`
  - `force_dative`
  - `no_bonds`
- Metal-ligand bonds count toward the metal-side coordination budget. Auto-hydrogen planning counts an explicit `ligandType: 'X'` bond toward ligand valence; ordinary L-type metal coordination does not consume that valence. Do not erase the X/L distinction when changing geometry inference or halo logic.

7. Cleanup workflow (`classifyBondCleanupDiff`):
- Computes a reviewed diff between the current graph and the current geometry.
- Produces:
  - `additions`: newly perceived bonds not in the graph
  - `removable`: stale `origin: 'perceived'` bonds
  - `warnings`: `origin: 'explicit'` bonds that current geometry would not auto-perceive
- Cleanup apply never auto-removes explicit bonds.

8. Render-time aromatic display (`inferAromaticSixRings`):
- Benzene-like six-member carbon rings are normalized to alternating single/double order for rendering only.
- This does not overwrite stored `vol.bonds`.

9. Trajectory rendering:
- Outside edit mode, trajectory playback uses a transient per-frame perceived bond graph for rendering.
- Stored topology is unchanged and remains the graph exported by `Save Structure`.

## Commands
Run web app locally:
- `python3 -m http.server`
- Open `http://localhost:8000/`

Local test entrypoints:
- `make check`
- `make test-unit`
- `make test-e2e`
- `make test`

Fast JS syntax checks:
- `node --check assets/app/js/fragments.js`
- `node --check assets/app/js/parsers.js`
- `node --check assets/app/js/rendering.js`
- `node --check assets/app/js/interaction.js`
- `node --check assets/app/js/ui.js`
- `node --check assets/app/js/structure.js`
- `node --check assets/app/js/volume-geometry.js`
- `node --check assets/app/js/volume-2c.js`
- `node --check assets/app/js/bond-inference.js`
- `node --check assets/app/js/auto-hydrogen.js`
- `node --check assets/app/js/autoiso.js`
- `node --check assets/app/js/cloud-rendering.js`
- `node --check assets/app/js/preset.js`
- `node --check assets/app/js/structure-transport.js`
- `node --check assets/app/js/file-loader.js`
- `node --check assets/app/js/bond-editing.js`
- `node --check assets/app/js/edit-ui.js`
- `node --check assets/app/js/display-windows.js`
- `node --check assets/app/js/appearance-ui.js`
- `node --check assets/app/js/edit-state.js`
- `node --check assets/app/js/edit-placement.js`
- `node --check assets/app/js/edit-tools.js`
- `node --check assets/app/js/edit-gizmos.js`
- `node --check assets/app/js/edit-transform.js`
- `node --check assets/app/js/edit-gestures.js`
- `node --check assets/app/js/symmetry.js`
- `node --check assets/app/js/trajectory-video.js`
- `node --check src/prefs.js`
- `node --check assets/app/js/app.js`

Python API setup:
- `python3 -m venv .venv`
- `source .venv/bin/activate`
- `pip install -r api/requirements.txt`
- `python -m playwright install chromium`

CI:
- GitHub Actions workflow: `.github/workflows/ci.yml`
- `checks-and-unit` runs `make check` and `make test-unit`
- `e2e` runs the two-run characterization gate and all 37 browser suites; the CI browser gate requires37 passing /0 failing /37 and an intentionally empty accepted set. It uploads all `out/test-artifacts/` evidence.

Python API smoke run:
- `python api/vibemol_client.py assets/data/sample.cube out/sample_toon_cli.png --style toon`
- `python api/vibemol_client.py assets/data/sample.cube out/sample_kit_cli.png --style studio`
- `python api/vibemol_client.py assets/data/sample.xyz out/sample_vib_cli.png --extra-file assets/data/sample.vib.json`

Fragment tooling:
- `python tools/reorient_fragment_xyz.py input.xyz output.xyz`
- `python tools/sync_fragment_library.py`

Repo checks:
- `git status --short`
- `git diff --stat`

## Editing Rules For Agents
- Keep controls stationary on hover: use color, background, border color, or shadow feedback without changing their position, size, or rotation. Hover-revealed menus fade in place. Preserve transforms needed for positioning or explicit state changes, such as accordion chevrons and toggle thumbs.
- Prefer editing `assets/app/js/` modules over large inline script blocks in `index.html`.
- Preserve script load order and global contracts in `index.html`.
- Prefer extending `assets/fragments/library.json` + `assets/fragments/*.xyz` for catalog growth instead of hard-coding new fragment geometry in `app.js`.
- Keep preset key stability across web and CLI integrations when possible.
- If adding a new user-facing setting, register it in preset import/export (`presetSettingRegistry`) unless intentionally excluded.
- If changing fragment-builder data, verify both runtime catalog loading (`fragments.js`) and preset builder extensions still round-trip.
- Do not modify vendored libraries unless explicitly requested:
  - `assets/vendor/js/three.min.js`
  - `assets/vendor/js/orbit-controls.global.js`
  - `assets/vendor/js/isosurface.bundle.js`
- Keep heavy computation out of the frame loop.
- Ensure geometries/materials/textures are disposed on teardown/rebuild paths.

## app.js Refactor Characterization

- **Hard constraint 1 — runtime format:** Preserve no bundler, classic scripts and the `window.VibeMol*` contracts. `index.html` loads a fixed ordered list directly, with no build step; ES modules would break that loading contract. The Stage4 tree has83 local script tags; after the three Stage5 modules the list has86 (87 including external analytics). A self-contained HTML exporter remains an **unbuilt feature**, described in a September specification and eligible for0.11+; it is not part of0.10.0 and supplies no release gate. The earlier premise that an exporter concatenates these scripts was incorrect. The VS Code copier copies `assets/` wholesale; a native webview load is optional insurance only.

- **Standing assertion diagnostics rule (2026-10-17):** An assertion that can fail without logging its comparands is a defect in the test. When a suite fails in a way the log cannot explain, instrument it **before re-running**. Log actual and expected values for every independent condition, together with the relevant resolved state, before either assertion can abort; split compound assertions where necessary. Emit the evidence on both success and failure. Preserve the original expected values, readiness conditions, waits and failed run; do not substitute polling, extra sleeps, retries or a relaxed assertion for the measurement. Use the same instrumented harness on tagged base, integration control and proposed source when applying rule 1. Diagnostic results remain separately identified from ordinary merge-gate evidence.
- **Stage 4 PubChem is complete through PR #24**, with the directly authorized ordering correction: inert construction immediately after `els`, original queries/listeners and **13 used dependencies**, tracked app lets **265 → 262**. Corrected head `d2f1958302632666d66d91a6ea3e23440fc49501` passed its own first automatic ordinary CI **39071994182 attempt 1**: **34/3/37**, all37 once, **102 unchanged goldens twice/exact repeat**, fixed **52-slot composition in eight contexts/all minima**, checks **433 JS/29 Python** and WebKit. #11 fired at **trajectory after the second download**; vibration-export reach **False**. Looks completed **both Studio/Properties material paths** in **1892.07s/31.53min**; no material-preset timeout in this completed run, risk remains open. Whole sharded CI **32.2667min**, **75.73% less/4.120×** versus132.93min. Exact-head merge `a418a284070603b258a8e64f74cfe9746cdbc0a0` matched the tested tree and was pushed before documentation bookkeeping. Original `25fd30a`/CI39057387687 remains a rejected32/5/37 candidate; diagnostic39062919011 and tagged fault injection never supplied a gate. Separate restoration issue **#25** stays carried/unfixed. Evidence: `tests/baselines/evidence/stage4/pubchem/ci-39071994182/`. Stage5 implementation is directly released in the audited 5a → 5b → 5c order; its own gates remain required.
- Fixed Stage 4 local verification: **1,229** independent source checks; **72 fixed native cases** matching the preserved immutable tagged72 with the exact same harness; instrumented `look_references.py` passed both original migration cases; checks **433 JS/29 Python** passed; **102 unchanged goldens twice**, exact serialized repeat/zero diagnostic pixel changes, fixed **52 slots/eight contexts/all minima** in **1,077.39s**. App **32,669 lines/1,163 direct declarations**, tracked lets **262**; PubChem **13** genuine used inputs, periodic factory **11**. Local evidence: `tests/baselines/evidence/stage4/pubchem/ordering-correction/`. Original 25fd30a evidence remains historical and superseded for acceptance.
- **Standing inverse construction-order audit:** outgoing free-reference checks are insufficient. For every extraction, inventory every new or changed-kind app binding and new module/helper local binding; enumerate remaining-code reading references, recursively trace the earliest possible calling/escaping context, and compare it with completion of construction. Treat a callback handed to another module as potentially synchronous unless the callee's eager body is independently proved inert. An unresolved pre-construction activation blocks the extraction until proved or re-cut. Run `tools/audit-construction-order.cjs`; its self-test covers direct early calls, cross-module callback escape, corrected order and lexical shadowing. Stages 1–3 and corrected Stage 4 pass; original Stage 4 fails as the negative control. Evidence/configuration: `tests/baselines/evidence/stage4/pubchem/construction-order/`.
- **Carried issue #25, authorized two-PR repair:** the primary defect is silent partial appearance restore: setters can substitute/omit requested values and reference reconciliation can lose requested identities without throwing. The historical tagged one-shot callback failure separately proves the caught-error path; preserve its original evidence unchanged. PR1 adds discriminated startup results, storage-read classification, a session-long write latch, a per-message sticky short hint plus a failure-only durable Looks notice (normal DOM unchanged), and an import-only Defaults fallback (including compound failure). A different hint replaces the sticky message and retains ordinary auto-hide; the durable Looks notice remains. Read/parse failures do not import Defaults because no mutation occurred. Storage denial says autosave is unavailable in this browser session, recommends Save Session, and makes no saved-data or reload claim. Other failures explain the pause, Save Session and reload requirement. The native matrix checks the short hint/full notice at390px and a normal transient hint after failure. PR2 remains required: one dedicated validate-then-commit candidate, complete requested/applied accounting including references, explicit legacy normalization then STRICT; no rollback framework. The pre-code STRICT census accepted64/64 variants (18 corpus variants at6,431 locations;20 generated by each0.9.0/0.9.5 build;6 supplementary exports), with no STRICT warnings. Named-palette fallback-color normalization in three older CLI exports is explicitly recorded. Do not present characterization as #25 evidence: it skips restoration. The live injection harness is `tests/e2e/appearance_autosave.py`; the historical `tests/baselines/evidence/stage4/pubchem/restore-fault/` is immutable. The119-file Python inventory is `tests/baselines/evidence-python-inventory.json`:19 harness-to-keep,100 artifact-to-prune, each individually classified; no cleanup deletion is authorized by this repair.
- **Issue25 PR1 is merged as72bb8e4**, tested headc76cf12/run39186923236: exact34/3/37,102 unchanged captures twice/all52-slot minima,20 native report cases, checks433 JS/60 Python/WebKit/construction. Looks1955.68s, both material-family paths completed; the intermittent remains open. PR2 now prepares one validated appearance candidate before mutation, commits with STRICT, and reads back every canonical requested value/reference exactly; ok=true with a shortfall fails. Axes defaults initialize before restore, and later wiring reads the committed value. Its local41-case injection matrix passed (including16 pre-import validation rejections, four silent ok=true shortfalls, compound failure,390px notices, payload retention and replacement-hint expiry). PR2's64-payload actual-startup replay at7aaf393 passes64/64 with zero requested-value/reference shortfalls; that historical broad census also included19 full-session/CLI exports, separately classified by the later scope guard. Explicit colors without an old CLI palette id normalize to custom; named palettes retain their documented authoritative fallback-color normalization. The preparer has12 app inputs plus2 payload/library inputs (14 total); construction passes all58 new/changed app bindings. PR2 #35 is accepted and merged asb06a3d4, exact tested tree2a080870, own CI39191793272:34/3/37,102x2,52slots/eight contexts/all minima,433 JS/60 Python/WebKit and58 construction bindings. #11 stayed at trajectory after the second download. Looks1451.02s with BOTH material-family paths completed; total1935s/32.25min,8cache hits. The matrix and64-payload replay supply restoration evidence; characterization alone does not prove#25. Small summaries: `tests/baselines/autosave-restore-validation.json` and `autosave-restore-compatibility.json`. Historical evidence remains untouched.
- **Appearance registry guard:** `look_references.py` runs `appearance_registry.py` against the actual scoped registry: exact STRICT import/export readbacks for every exported key, plus an explicitly asserted one-way `appearance.look` → references migration. Current-schema autosaves may exclude only named retired legacy settings; unrecognized or registered out-of-scope keys fail before mutation. Future schemas remain unsupported. The original six conceptual inputs expanded to12 closure reads plus2 data parameters (14 total) in PR36; the DOM-independent follow-up now has11 closure reads plus2 data parameters (13 total), itemized in `tests/baselines/appearance-registry.json`. Record CI timing by run ID, never a PR label alone. The64-payload STRICT census remains unchanged with an identical SHA256 set; the40×50 readback run is a separate measurement of40 actual old-build autosaves, not attrition from64. The independently duplicated nine-entry RETIRED list is an intentional composition tripwire; do not deduplicate/import it. The private app2C catalog populates the select and supplies the existing setting registry choices metadata; preparation reads that schema metadata without DOM. The initial public Looks catalog head e9be70b/run39264968979 failed the unchanged27-member API inventory and is not accepted; the registry recut adds no enumerable global API member.
- **Material-preset coverage for run 39057387687 is not covered this run.** Looks stopped at `reference_migration` before either Studio/Properties `material_families` path. Do not describe that as “did not recur” or “no timeout observed”; the coverage was not exercised and the risk remains open. Earlier completed Looks runs retain their own observations.
- **Stage 5 implementation is directly released after Stage 4 acceptance:** corrected **5a** removes only the two true trajectory shadows with last-record cleanup preserved, then **5b** vibration, then **5c** symmetry. The 17-let inventory holds; vibration’s playing/timestamp pair are authoritative. Preserve continuous vibration phase advancement and its 0.2-second cap alongside the distinct discrete trajectory policy. Broad cuts of **22 inputs each** hit the 20-input design stop; different boundaries project trajectory core **8**, vibration runtime/panel **13**, symmetry panel **11** (optional separate vibration-format **6**). Full dependency lists and retained host responsibilities are in `docs/stage5-seam-design.md`.
- **Historical completed Stage 5 gates:** One PR each for trajectory playback/scene-clock core (8 genuine inputs), vibration runtime/panel (13), and symmetry presentation (11). Construction-order acceptance is a CI gate, including newly introduced parameters/locals in existing wrappers/callbacks as well as app/module bindings. The then-current restored34/3/37 exact three-workflow gate, unchanged102-golden twice and fixed52-slot/eight-context/minima conjunction remains required;35/2 is a stop. The direct human #11 rule is stricter for5a/5b: any changed site/shape, disappearance or new failure is a STOP; never adjust the accepted set or retry it away. Accepted5a/5b controls retained `issue-11-stop-after-second-download` at **trajectory**, latest39093054459, vibration export not reached. `tools/check-refactor-run.py` retains explicit strict-signature tests for5a/5b. Its5c policy uses the ordinary trajectory-OR-vibration second-download alternative because5c does not touch exporter sources; other shapes, disappearance and over-performance still stop. Report Looks duration and BOTH Studio/Properties material-family completions on every run; do not equate unexercised coverage with no recurrence.
- **Historical Stage5a local-freeze checkpoint (now merged as recorded above):** The trajectory core now has8 used inputs,27 original implementations and a constructor completed before startup callback exposure. `trajectoryPlaying` and the write-only `trajectoryLastStepMs` are removed: tracked app lets262→260. A private reference retains the authoritative record/master clock only for last-record cleanup; it copies no playing/timestamp values and is cleared on the empty tick and stop/session paths. Renderer/panel/selection/scene/video orchestration remains in app. Local source, differential, paired-native and construction proof is under `tests/baselines/evidence/stage5/trajectory/`; its own first-pass CI was still pending at that point and subsequently satisfied the human-corrected conjunction before merge. Local verification passed1,220 source checks,109 differential scenarios/2,559 checkpoints, eight matching tagged/proposed native contexts,102 unchanged goldens twice/exact repeat/all52-slot minima in1,047.13s, and a281.07s feature soak in four launch/theme contexts. Checks433 JS/34 Python passed.
- **Release ordering, corrected by the human:** After all three Stage5 groups pass and merge, run the full four-mode/two-theme/1512–1280–1024 matrix, every fixture and native session save/reload, version0.10.0 and state plainly in What's new that this release contains no user-facing changes. Drop the phantom standalone-export task entirely. The version fields have no behavioral consumer: session/preset compatibility uses their separate schema versions. The human authorizes a release-commit-only expected projection of exactly204 leaves at `session.appVersion` and `session.preset.appVersion`, only0.9.5→0.10.0; require204, residual diff zero and every other comparator unchanged. After shipping, explicitly re-record CI goldens at0.10.0 as a separate step and remove the mapping before0.11 work. Carried product priority is #25 silent partial restore, then #17; #21 is closed as a test-synchronization issue. The residual question is observed sub-frame in all nine foreground CI cases: every actual narrow compositor frame is compact, so no separate product issue is filed. No production defect fix is bundled into the refactor release. **Completed:** 0.10.0 is published; the explicit four-repeat tag recording was promoted and both temporary mapping scopes/helper/tests are removed.
- **Refuted #11 hypothesis:** duplicated playing/timestamp mirrors do not explain the shared exporter’s false-idle symptom. Trajectory export reads the record/master owner rather than the shadows; vibration has no mirrored pair; shared exporter idle/recording comes from its own `state.mode`, and its `getPlaybackState` option is never called. Record this mechanism as refuted, not a pending hypothesis to revive from matching variable names. The observed #11 product defect remains open; no clock-side-effect fix is claimed.

- **0.9.x #17 is fixed and closed through PR39**, exact head9dedc4a5/merge7dd3426 and own run39330982948. The28-case Metal regression and zero-background-context condition passed together with34/3/37,102 unchanged captures twice and the52-slot/eight-context/minima conjunction. Its tagged historical one-click/390px failures remain preserved; the separately measured narrow legacy unopened-card/sidebar overlap is not claimed fixed. #3 is the next directly authorized product repair. Keep #11, axis Escape/Coordinates Delete, and follow-ups#5/#14/#15 distinct; local exact-pose harness issue#40 is not an accepted CI failure.
- **Stage 3 is complete.** All 41 mutable cache conversions (40 accessors plus one canonical alias) are integrated; tracked let count **306 → 302 → 291 → 288 → 275 → 265 → 265**, target **265** met. Symmetry #22 and Colors #23 each passed their own complete first-pass ordinary conjunction before exact-head merges. Colors’ measured factory hand-off is **19 → 18 → 11**: ten used non-DOM inputs plus els. Legacy access and the fixed 52-slot composition remain. One whole-stage boundary soak passed in **630.988 s** across four sustained layout/theme contexts. The mailbox is retired and the monitor remains paused at the direct human request. Stage 4 is separately released as described above; Stage 5 is now released in the audited 5a → 5b → 5c order. Completion evidence: `tests/baselines/evidence/stage3/completion/report.md`.
- The decomposition starts at `v0.9.5-pre-refactor` (`1c609b338344aaa49ffd11b9ee2ad834a6e0d85d`). Stage 0 moves no production functions; its optional `qa-characterize.js` loads after Workbench only with `?qa=1`.
- Run `tests/e2e/characterize.py` for the two-run structured determinism gate. Committed captures and validation evidence live under `tests/baselines/`; generated browser output belongs in ignored `out/test-artifacts/`.
- Characterization compares float leaves with `math.isclose(rel_tol=1e-9, abs_tol=1e-12)` after an exact type check; integers, booleans, strings, keys, lengths and structure remain exact. Same-machine repeats still require exact equality. The initial goldens were recorded on GitHub CI against the tagged original app. The explicitly authorized post-publication refresh records the published v0.10.0 tag; further re-recording requires separate authorization. Metadata records OS, architecture, browser name/version and the CI run. The baseline is expected to hold across machines. `characterization-baseline.yml` requires two independent CI jobs, each capturing twice, to agree exactly before promotion.
- `browser_suite.py` executes all39 suites once. The shipped join requires **CI39/0/39**, with an **intentionally empty accepted set**. Axis52, Coordinates53 and Smoke11 are must-pass; all original regression assertions remain. Any failure, different total, missing/repeated suite or changed workflow stops. Historical34/3/37,35/2/37 and36/1/37 observations remain historical; matcher/join machinery stays.
- CI runs two independent `characterize.py --matrix-run-index` workers. Each tests all 102 unchanged goldens and four composed identity contexts; only `join_characterize.py` certifies the exact repeat and all eight contexts. Both joins require the same checkout tree, app/QA/golden hashes, CI run and attempt. Missing workers, incomplete inventories and mixed artifacts fail. Checks/unit, browser shards, characterization and WebKit start independently; matrix fail-fast is disabled. Playwright binaries are cached by installed version, OS, architecture and browser; Linux dependencies are still installed. See `docs/ci.md` for timings and artifact layout. This workflow change does not authorize production or golden edits.
- Selection’s historical complete result was **CI 34/3/37** on #18, run **38989104040 attempt 1**, tested head `518762f`, merged/pushed as `e35da9c`. All 37 suites ran once; both unchanged 102-capture passes and all **52 composed slots in eight contexts** met every firing minimum. #11 fired at **vibration after the second download**; vibration was reached. Checks/unit and WebKit passed. Looks completed both material-families paths in **17.03 minutes**, without timeout. Whole sharded CI was **31.97 minutes** against the **132.93-minute** baseline (75.95% less, 4.16×; one cold-cache measurement). The earlier dark-Calculations `#hint` incomplete is classified as a **flake** under the user's pre-decided 34/3 outcome; no gate, baseline or assertion changed. Earlier Atoms and 43-slot runs remain historical evidence. Let progression: **306 → 302 → 291 → 288 → 275**. Evidence: `tests/baselines/evidence/stage3/selection/ci-38989104040/`.
- Issue #4 CI follow-up (merged PR #10): full picking passes an unbounded synchronous wait for the applied/presented viewport, preserving both assertions. The shared helper rejects false readiness instead of accepting an async predicate Promise. The unbounded smoke probe rejects a terminal new crop selection; native UI reproduction covers both recording exporters, filed as https://github.com/evangelistalab/vibemol/issues/11. Full normal CI reaches the original vibration failure. Both CI probes use software SwiftShader. Evidence: `tests/baselines/evidence/browser-ci-followup/` and `tests/baselines/evidence/browser-ci-gate/`.
- The Stage 3 safety net consists of the **34 CI-passing suites** out of 37, including all five Appearance suites and `periodic_table.py`. Smoke remains an executed failing suite for #11; its earlier covered paths still provide evidence. Historical local 35/2/37 is retained with its provenance, never used as a CI gate. The three accepted failures retain their original assertions; closed#21 retains its original overflow comparison with corrected state readiness. The live identity inventory is **52 slots** since Atoms added the nine Element Colors references: Workbench 47 live + 5 issue-backed known-absent; legacy 48 live + 4 known-absent. Scientific/session/geometry/DOM goldens remain CI-recorded, 102 captures twice, with approved float tolerance and exact repeat equality.
- Stage 1's duplicate audit, metrics and validation are recorded in `tests/baselines/element-utils-validation.json` and `tests/baselines/evidence/stage1/`. Keep the explicitly distinct symbol/clamp policies until a separate behavior-change PR; the extraction preserves all 14 original bodies' observable behavior.
- The symbol fallback, reversed-range clamp and NaN-coercion divergences are filed together as the separate **0.9.x issue #5**: https://github.com/evangelistalab/vibemol/issues/5. Its worked examples and executable input-path investigation live in `tests/baselines/evidence/stage1-followup/`. CUBE parsers retain fractional Z in intermediates, but supported live-app paths normalize or reject it before the symbol callers; direct low-level API callers can bypass that normalization. The four-argument layout clamp in `workbench-model.js` is known and outside the extraction's four-copy clamp scope, including the cache stage and later extractions.
- Stage 2's closure audit, metrics and validation live in `tests/baselines/periodic-table-validation.json` and `tests/baselines/evidence/stage2/`. `tests/e2e/periodic_table.py` directly exercises all moved functions and live color-editor workflows and can compare with a tagged archive using `--base-root`. It is included in `make test-e2e` and the **historical local35/2/37 and historicalCI34/3/37** comparison (current gate is defined above); characterization remains a separate 102-capture gate. Its new namespace has one exact export in `characterize-api-additions.json`; Stage 2 preserved the original structured goldens; the separate portability PR subsequently moved their capture home to CI.
- The original 13 failing baseline workflows and the additional `appearance_controls.py` Properties alias are retained in `tests/baselines/characterize-failures.json` as historical evidence. The issue #4 report records the 12 newly green entry points and the two surviving app defects. Those passing interactions strengthen Stage 3's safety net; generic captures still do not replace the panel manual-verification matrix or close the Looks intermittent. Do not report the two defect suites as passing.
- Every refactor-stage PR touching a mapped function or its dependencies must include a **Manual verification** section naming the affected suites, the listed workflows, the result on the tagged base and on the proposed change, and the verification evidence. A passing generic characterization capture does not replace this verification. Record any remaining pre-existing defect explicitly.
- The orthographic preset camera/target projection-refresh defect is a separate **0.9.x bug**, tracked at https://github.com/evangelistalab/vibemol/issues/3. The authorized production repair observes pose/target changes once in the normal render loop, after controls update and before depth, projected helpers and drawing; do not add refresh calls to every writer. Normal-frame calls return before figure delegation or perspective handling, and a viewState-owned input stamp filters only machine-precision pose drift. Figure locked extents and explicit viewport/split/export policies remain separate. The owner retains eight closure inputs and adds no module let. The live `assert_camera_frustum_matches_pose` in `camera_depth.py` checks distance-derived extents and matrix entries after ordinary API/UI mutations, without a repairing mode flip or resize. The 102 characterization captures DO record projection matrices, but their forced perspective-to-orthographic pin masked this defect class; passing pinned captures never proved the ordinary API fixed. Keep that coverage limitation explicit before adding any future determinism pin. T04 is a second independent ordering bug found and covered: Reset refreshes before restoring its target; the common observer repairs that intermediate state before projected helpers/draw. Independent pre-change fitting goldens cover36 cases at1512x1000 and390x850 in both projections (144 fitted states, immediate and presented readbacks), including actual extents, matrices and projected/world bounds; compare them with `tools/diagnostics/compare_camera_fit.py`, never with the new owner formula alone. Any real framing change needs a human decision. See `tests/baselines/camera-projection.json` and `camera-fit-before-issue3.json.gz`.
- Stage 3’s primary metric is mutable module-let reduction **306 → 265**, not app lines. Expected one-time growth: #8 app.js **+148/−39 (+109 net)** and QA harness **+53/−1**; #13 app.js **+85/−85**, line-neutral. After both: 33,037 app lines, 1,181 top-level functions, 291 lets. Record subsequent reference-only changes without treating infrastructure growth as a regression. The appearanceMaterialPreset intermittent **did not recur** in #13: looks.py passed in **24.38 minutes**, full CI in **132.93 minutes**; the risk remains open against later groups.
- The established roadmap is **issue #4 browser repair → Stage 3 element-cache consolidation (original Stage 4) → Stage 4 PubChem (original Stage 3) → Stage 5 trajectory/symmetry/vibration**, one feature per PR. Stage 3 is complete; Stage 4 PubChem is complete with its corrected candidate; Stage 5 is directly released in the audited 5a → 5b → 5c order, followed by the 0.10.0 release. The established `els` table is available to future authorized extractions.
- **Stage 3 element-cache consolidation needs the heaviest manual verification.** DOM-cache changes cross the failed panel and Looks/Appearance workflows, including the five independently wired Appearance suites. Stage 5 still has substantial feature coupling, but the cache stage has the weakest existing interaction coverage. The detailed plan and suite mapping live in `tests/baselines/refactor-stage-risk.json`.
- Split Stage 3 by **prefix/panel group in coverage order**, with a binding inventory and full 37-suite result in every sub-PR. Merge remaining PRs into the pushed `codex/app-js-decomposition` integration branch; soak once at the stage boundary. The accepted pre-code audit (`tests/baselines/evidence/stage3/lookup-site-audit.md`) finds **41 DOM caches: 40 accessors plus one alias**, with corrected let target **306 → 265**. The earlier 313 → 270 figure used the pre-Stage-2 baseline and an unsegmented count. `canvasAdaptiveMenuEl` resolves to the same `els.displayWindowAdaptiveMenuEl` entry as its original source, without a second accessor/query. Keep `calculationsPanel` and `measurementsPanel` as module lets holding controllers, and keep `helpRestoreFocusEl` as focus-restoration state outside els. Use lazy memoized accessors at the original wiring points, preserving priming and listeners. In the first sub-PR, add 43 node-identity assertions (41 real caches plus both controller `.panel` nodes), evaluated after each mode switch, every panel open/close and session restore; a detached node with unchanged ID/ARIA must fail. The completed periodic-table recount is 19 → 18 after excluding the legacy-only launcher input, then 18 → 11 after grouping eight const DOM fields; all ten non-DOM inputs are used. Keep direct event-path verification, both themes, applicable modes, legacy/Workbench launches, responsive docks/floats, focus/keyboard and base/change evidence for affected defect workflows.
- The historical Stage 3 prerequisite was **CI 34 passing / 3 failing / 37** by the exact accepted workflows. Build, adaptive, Atoms, Selection, Symmetry/shared launcher and the separate Colors factory hand-off are integrated, tracked let **265**. Every group requires its own full 37-suite artifact, the issue-backed **52-slot composition** in eight contexts, every reason minimum and 102 unchanged goldens twice. No new controller interface is introduced by a cache conversion; report binding/helper inventory sums separately from extraction inputs. The 41 mutable-cache conversions remain line-neutral and reference-only. The separately human-requested Colors factory regrouping and legacy-only launcher-input exclusion/wiring relocation are recorded separately: app **+1** net line, periodic module **−9**, no new helper/controller or other logic change. All stop decisions defer to the standing conversion rule immediately below. Soak once at the complete stage boundary and report the per-group results once at the end.
- **Standing conversion rule (2026-10-15):** A failure that reproduces identically on tagged `v0.9.5-pre-refactor` is a carried finding and does not itself block a conversion PR. File it, add it to the carried-defect list, preserve its failing assertion and continue unless one of these three blocking conditions applies: **(1)** a failure present on the proposed source and absent on `v0.9.5-pre-refactor`; **(2)** a gate miss in CI count, failing-set workflow identity, goldens or the identity sweep; **(3)** a conversion that is not behavior-neutral, including a non-line-neutral conversion diff or production edits beyond `let` → `els` and call-site rewrites. Exactly these three conditions block a conversion PR; nothing else stops the sequence. An identical tagged finding does not override a gate miss. The current post-release gate is39/0/39 with an intentionally empty accepted set and all common requirements retained. No carried finding authorizes acceptance changes. Separately human-authorized production defect PRs are not cache-only conversions.
- Evidence may be combined across CI runs only when those runs share the **same artifact under test**. Two runs on different trees do not establish a property of a third tree. Harness-only #12 used its own re-evaluated completed run; #8 was rebased onto it and ran CI once. Every cache group needs one CI run on its merge candidate carrying both the complete 37-suite workflow result and the current composed identity inventory with per-reason firing minima (43 original slots for Build/adaptive, 52 slots from Atoms onward). Older identity evidence is historical, never substituted for the candidate's conjunction.
- Projection #3, axis-gizmo Escape routing, mode-consistency selection-card collision, and video crop #11 belong to the separate 0.9.x production-defect batch, after 0.10.0 or in parallel on 0.9.x. Do not merge those fixes into the refactor. Issue #11 gets one figure-export probe; that probe does not authorize a fix.
- The cache bridge is mandatory on every non-inject characterization run, including an alternate source root. Only `--inject-harness` may return the historical-source sentinel. Each of the two characterization runs executes the four launch/theme identity sweeps and checks minimum counts for presented checkpoints, mode switches, panel transitions, DOM mutations and session restore. Explicit mode checks must not mask a dormant observer; record actual reason counts in each panel PR. The first Build sub-PR (#8) requires browser CI evidence before merging; a local 35/2/37 result alone does not satisfy that gate.
- Carry the unresolved Stage 2 Looks timeout at `#appearanceMaterialPreset` as an **open intermittent against Stage 3 element-cache consolidation**, especially Properties/Look bindings. Paired passing replays do not close it. If it recurs there, probe control creation/replacement, cached-node identity, listener/closure references and presented-frame readiness against the tagged source. Apply the standing conversion rule above to classification and stop decisions. Evidence: `tests/baselines/evidence/stage2/looks-investigation.json` and the open risk in `refactor-stage-risk.json`.
- The axis-gizmo Escape defect involves the capture-phase interception introduced by the **0.9.2/0.9.3 Escape ladder**. Any fix must preserve menu/field cancellation precedence, provisional-placement cancellation, Build disarming while retaining selection, Transform selection clearing, and subsequent Focus/panel dismissal. Keep capture-phase arbitration; restore the intended gizmo-to-canvas focus handoff without dropping the ladder.

## Symmetry diagnostic disposition (2026-10-17)

The direct human assignment retired the local review mailbox; leave `ops/review/` as a record, stop reading replies/updating state, and report directly in chat. The monitor is paused at the human request. Original PR #20 head `537e95f` is preserved, and its run 38994402382 attempt 1 remains failed at 33/4/37. Separately authorized diagnostic CI 39034319620 observed the unchanged `edit_tool` 320px assertion on integration `e35da9c` and Symmetry `537e95f`: both had scrollWidth 442 and clientWidth 12, a hidden overflow trigger, and a hidden menu with zero rows; timestamps since the last fitTools entry were 244.2 ms and 230.8 ms. That measurement was initially carried as issue#21; its product classification is now superseded below. A historical human correction then added its320px workflow as a fourth failure. That classification is now superseded by diagnostic39129507791 and the direct human closure of#21 as a test-synchronization issue; the active gate is restored34/3/37. The diagnostic never supplies merge evidence. Production-identical replacement #22 head `dea1a9b` passed its own first ordinary run 39034824420 attempt 1 with the full independently recomputed conjunction, then merged as `04e01ad`; integration was fetched, fast-forwarded, verified tree-identical and pushed at tracked let 265. GitHub also marked ancestor-head #20 merged at that time; its failed CI remains failed and was not used as a gate. Do not rerun completed Symmetry local verification. Diagnostic and ordinary CI evidence remain separately under `tests/baselines/evidence/stage3/symmetry/`.

Symmetry's accepted run executed all 37 suites once, 34 passing and only the exact three accepted workflows failing. #11 fired at vibration after the second download, and vibration was reached. Both 102 unchanged-golden captures repeated exactly; all 52 slots in eight contexts retained Workbench 47 live + 5 known-absent / legacy 48 live + 4 known-absent composition and every current reason minimum. Actual mode checks were 408/9 (404/6 observer checks beyond explicit calls), presented 39/32, panel transitions 766–1199, DOM checks 2987–5465, restore 1 each. Checks 433 JS/29 Python and WebKit passed. edit_tool passed in 85.45 s without a numeric-width readback. Looks completed both Studio and Properties material paths in 1,299.27 s/21.65 min without the material-preset timeout; the intermittent remains open. Full sharded CI was 1,919 s/31.9833 min vs 132.93 min, 75.94% less/4.156×, eight cold-cache misses, critical balanced-1. Runtime was Linux x86_64, Chromium 156.0.8078.4/Playwright 1.64.0 and ANGLE Vulkan SwiftShader(Subzero). Evidence: `tests/baselines/evidence/stage3/symmetry/ci-39034824420/`.

## Manual Validation Checklist
After non-trivial changes:
1. Launch local server and load app.
2. Verify startup shows the empty onboarding card; test both `Choose files` and `Open sample file`.
3. Load at least one `.cube`, one `.2ccube`, and one `.xyz`.
4. Confirm 2C mode selection persists across file switches.
5. Toggle surface/cloud modes and verify rendering updates.
6. Check molecule styles (`basic`, `toon`, `kit/Kit`) through the Appearance menu and verify number keys do not change rendering in Display, Measure, or Edit mode.
7. Enter edit mode and measurement mode; verify quaternion background rotation still works.
8. In edit mode, verify the adaptive edit menu appears and the onboarding splash hides.
9. In Edit/Transform, test left-click atoms and bond centers/ends, `Shift+click` atom toggles, empty-click clear, `Esc` clear, `Cmd/Ctrl+A`, inert right-click, and right-drag orbit from atoms/bonds/void. In Build, verify the same orbit-only right gestures with atom, fragment, and molecule payloads, including pending previews (`tests/e2e/build_orbit.py`).
10. In edit mode, test the `Build` tool via button and `/`; confirm `/` opens or focuses the Build search field and that the `+` selection cue gates open-site build targets for selected atoms.
11. In edit mode, test `Add > Atom`, `Add > Fragment`, and `Add > Molecule`, including the add-atom and add-molecule operator panels, Build-palette open/close behavior across mode switches, ghost-preview readability under the active molecule style, plus undo/redo and `Esc` cancel for molecule placement.
12. In edit mode, press `Space` once on a simple unsaturated structure and verify ghost hydrogens appear without mutating the structure; press `Space` again and verify the hydrogens are added with one undoable history entry.
13. In edit mode, test `Move` and `Rotate`: gizmo hover, operator-panel input commit, drag interaction, right-drag and `Shift+right-drag` scene rotation, and undo behavior on a selected atom set.
14. In edit mode, test bond interactions: atom-to-atom create, Build left-click whole-bond order cycling `1 -> 2 -> 3 -> 4 -> 3 -> 2 -> 1`, Transform left-click scope selection, clicked-bond popup `1–4,0`, metal bond style popup `1/2/3/0`, `Clean Up Bonds`, and `Optimize Structure`.
15. Load a `.2ccube` and verify the Appearance `2C mode` selector, centered `α` / `β` overlay labels, `Spinor info` popover, and phase wheel placement all react correctly when switching quantities and returning to `.cube`.
16. In edit mode, test the `Symmetry` tool: open with button or `S`, preview one candidate, inspect a symmetry element in 3D, cancel/apply, and confirm Workbench keeps the panel across file changes, suspends it outside Edit, and clears unfinished candidates; the legacy popup closes on file/mode changes.
17. Use `Save Structure`, then drag-drop the exported `vibemol.structure` file back into the app and verify explicit bond orders and metal bond styles survive round-trip.
18. Open `View`, `Coordinates`, `Trajectory`, and `Frequencies`; verify orthographic toggle, COM/orientation actions, angstrom/bohr switching, inline coordinate edits, trajectory play/reset/frame/FPS/loop, and vibration mode/amplitude/speed/hide-small-frequencies behavior.
19. Save/load a preset in web UI and verify settings round-trip, including `extensions.builder` when fragment operations exist.
20. Load standard XYZ, coordinates-only XYZ, and pasted XYZ text; verify import succeeds for all supported XYZ forms.
21. Run CLI with `--preset` and with `.vibemolrc` auto-discovery.
22. Save PNG, export XYZ, and export cropped WebM from both Trajectory and Frequencies; check browser console for errors.

## Deployment Notes
- Main deployment target is static hosting from repository root (`index.html`).
- `.nojekyll` must remain present for GitHub Pages compatibility.


## Issue-backed cache inventory amendment

Historical completed Colors result: PR #23, CI 39039061120 attempt 1, **34/3/37** once, unchanged **102 × 2** captures/exact serialized repeat, zero diagnostic pixel changes, **52 slots × eight contexts** with every minimum, checks **433 JS/29 Python** and WebKit passed. #11 fired at **trajectory after the second download**; vibration export was not reached in Smoke. Looks completed both material paths in **1,951.74 s / 32.53 min**, no material-preset timeout; the risk remains open. Whole CI **2,018 s / 33.6333 min**, **74.70% less / 3.952×** against 132.93 min, eight cold-cache misses, critical Looks. App metrics **33,070 lines / 1,181 top-level function declarations / 265 tracked let declaration lines**; periodic factory **11 inputs**, all ten non-DOM inputs used. One subsequent whole-stage soak passed; source/test/golden bytes stay equal to the tested candidate during documentation-only final bookkeeping.

Before its ordinary CI, Colors local verification completed: checks 433 JS/29 Python, four native layout/theme editor entry cases, 36 tagged/proposed direct periodic captures per source exactly equal, and 102 unchanged captures twice with exact serialized repeat and zero diagnostic pixel changes (1,033.61 s). All 52 slots in eight contexts met the fixed composition and current minima; actual presented 39/32, mode 408/9 (404/6 observer checks), panel 669–1064, DOM 2967–5430, restore 1 each. Its subsequent complete first-pass CI conjunction passed before the exact-head merge; the current completed result above is authoritative. Evidence: tests/baselines/evidence/stage3/colors/validation.json.

The historical Element Colors proposal on codex/element-cache-colors (462050b) remains unused. Its fresh successor #23 was cut from pushed Symmetry integration 04e01ad and merged only after its own complete ordinary conjunction. The existing periodic factory is now **11 inputs**: ten used non-DOM inputs plus els; launcher exclusion gives the ungrouped count 18. #14 records the retired Workbench elementColorBtn. Native Panels → Properties → Look → Colors → Edit… opens the editor in both themes, and the original connected/wired button remains supported in both legacy themes. All fixed 52 identity slots remain; only Workbench excludes that retired launcher from its live set. Count arithmetic is explicit: 18 → 11, because ten non-DOM inputs plus els equals 11. No genuine input was removed/hidden and no extra controller/helper was introduced to claim ten.

The historical b8baed5 census observed 2,215 module bindings and found 25 detached IDs (26 references) in Workbench. Many are deliberately retained legacy backing controls, not globally dead data. The remaining Atoms/Selection/Symmetry groups have no additional detached live nodes. Four old menu/fragment slots are null in both layouts, issue #15. Historical evidence: tests/baselines/evidence/stage3/cruft-sweep/. The fresh integration census inspected 2,188 lexical bindings, 296 direct literal-ID caches and 41 canonical els fields, again finding 25 retired IDs / 26 app references. An all-module startup query trace added 8 cached module/slider/listener IDs and 6 transient/wiring-only IDs: 39 removed-markup IDs total, with every use-site disposition recorded. All 33 cache IDs and 4 transient IDs were observed connected in legacy; two Workbench-only transient lookups were not queried there and retain an explicit source-inference limitation. See tests/baselines/evidence/stage3/colors/preflight/overlay-sweep.md.

The current inventory splits live nodes and issue-backed known absences: **Workbench 47 live + 5 known-absent; legacy 48 live + 4 known-absent**, 52 slots in either layout. Every live node must exist and equal the private cache. Every absent slot must declare its issue and retained disposition, remain absent from live DOM, and retain its expected null or disconnected legacy node. Unexpected absence/presence, inventory drift and unexplained detachments are fatal and sticky. Characterization still requires all eight contexts and every firing minimum. The earlier 51 + 1 description would incorrectly count four already-absent nodes as live.

This amendment originally resumed Selection after Atoms, then Symmetry/shared launcher, one PR each into pushed codex/app-js-decomposition. The released Stage 3 assignment is now complete; the historical sequence below preserves its acceptance requirements. No intermediate review is required; each new candidate merges only after its own unchanged candidate proves CI34/3/37 (the historical completed candidates below used the then-current34/3 policy), 102 goldens twice, the composed 52-slot identity sweep in eight contexts, all minima, reference-only changes and no newly introduced controller interface (the under-15 input limit applies to extractions). All stop decisions defer to the standing conversion rule in app.js Refactor Characterization above. The old held Colors proposal stays unused. Its fresh successor passed its own exact-candidate conjunction after the native/disposition/sweep prerequisites, and the one stage-boundary soak passed. No Stage4/PubChem or Stage5 implementation is authorized by this assignment.


## Historical Atoms integration and Selection candidate

Atoms PR #16 passed its own complete CI run 38266303089 (attempt 1), then merged as b517116b6d808a325d6e7348ef8eb7a266f51e9a. The local integration was fast-forwarded, verified byte-identical to the tested tree and pushed before Selection was cut. At that recorded point integrated lets were 288; Selection proposed 275 with 13 cache bindings plus the existing helper (14 inventory items, not controller dependencies) and line-neutral +178/−178 references. Selection subsequently passed its own rebased conjunction and merged; the current progress record above is authoritative.

Atoms CI ran all 37 suites once: 34 passed, only the specified Escape, Coordinates Delete and #11 trajectory-after-second-download workflows failed; vibration was not reached. Both 102-capture runs matched unchanged goldens and repeated exactly. All 52 slots passed in eight contexts with the fixed issue-backed composition and every minimum; checks/unit and WebKit passed. The material-preset intermittent did not recur: both material_families paths completed, Looks took 32.08 minutes, full CI 170.48 minutes. The risk remained open for subsequent Selection/Symmetry checks and remains open after Colors. Evidence: tests/baselines/evidence/stage3/atoms/ci-38266303089/.

Selection keeps editSelectionPositionUi as a controller let and preserves all original query/listener points and null guards. Use a heavier direct UI matrix for cue drag/position, coordination and metal menus, fragment/cancel, mode/focus/keyboard, both layouts/themes and responsive panels. Do not fix mode-consistency's covered Delete collision. At this historical checkpoint Element Colors was held, integrated inputs were 19, and the held proposal measured 11. The completed fresh hand-off above is the current result.

Selection's new direct menu probe stopped on tagged 1c609b3, Workbench/light: the open Metal bond mode popover covered the Coordination cue click target. The proposed app was not reached by that probe. The user confirmed one-click switching is intended: this is pre-existing production UX defect #17. A measured desktop comparison found identical tagged/proposed rectangles and separate Metal-popover versus selection-card positioning functions. The authorized click-away workaround does not redefine correct product behavior. Raw evidence and the exact script are in tests/baselines/evidence/stage3/selection/manual-stop/. This was a historical pause; the 2026-10-15 standing rule resumes Selection then Symmetry without intermediate review. Local checks, two unchanged 102-capture runs and all eight 52-slot identity contexts passed. Four unchanged UI suites passed on the tagged base before this stop.

## Selection verification resumed, then responsive stop

The user authorized an explicit click-away before opening Coordination on both tagged/proposed source, with issue #17 cited inline. The original direct-switch probe is preserved. Direct one-click switching remains the intended behavior and remains broken; no production change is authorized. The original popover pointerdown propagation guards are correct and unchanged. Metal and the existing Coordinates Delete collision use different positioning functions, so #17 is separate and cross-linked from #4. Full rectangles for every sibling cue and the Coordinates Delete comparison are in tests/baselines/evidence/stage3/selection/overlay-geometry/. Tagged and proposed desktop measurements are exactly equal.

The resumed tagged-base Workbench/light menu probe passed Coordination and all four Metal commits, then failed its unchanged 390px responsive bounds assertion: Metal x=12,width=386,right=398, an 8px overflow. It stopped before the proposed manual matrix. Record this second symptom in #17, preserve the failure and do not relax the assertion. This historical stop is superseded by the standing conversion rule above; preserve the failed assertion and its paired evidence. Evidence: tests/baselines/evidence/stage3/selection/manual-resumed-stop/.

Count correction: Selection introduces no controller or dependency interface. The previously reported 14 sums 13 cache bindings and the already-existing helper; it is neither call-site count nor a count of modules, and it is not an extraction dependency count. Do not apply the under-15 extraction-input limit to a cache conversion group. At this historical checkpoint the held periodic-table factory was an actual dependency interface measured 19 → 11, with 19 integrated; the completed fresh hand-off now has 11 integrated inputs.

The canonical carried-defect inventory is tests/baselines/carried-defects.json. #25 and#17 are now recorded under closed product issues; the human selected#3 next. Closed test-synchronization issue#21 is removed from product priority; no closure or new harness finding enlarges CI’s exact three accepted failing workflows. The complete census/overlay evidence remains recorded. The direct-human Stage 3 assignment is complete: fresh Colors hand-off, native/disposition/sweep proof, exact ordinary CI and one whole-stage soak have landed. Earlier held-proposal measurements remain historical, not an active assignment.

## Closed #21 synchronization correction (2026-10-18)

[Diagnostic39129507791](https://github.com/evangelistalab/vibemol/actions/runs/39129507791) measured tagged304/304 three times; integration442/12,442/12,304/304; held5c304/304,304/304,442/12. The failures read pre-compact desktop state at320px and subsequently recover. The human reclassified#21 as a closed harness synchronization defect. Restore34/3/37, keep the exact overflow comparison and comparand logging, and wait for observable compact readiness plus presentation. The separate presented-frame question is now closed as observed sub-frame: CI39133906847 recorded23 actual320×1000 frames across9cases, all compact, with no collapsed narrow frame. Harness-only PR29 passed its own first full CI39132743102 and merged/pushed as892922a. Unchanged5c then passed its own complete first new run39135895060 and merged/pushed as726079f; its original failed attempt remains failed. Do not re-cut5c or push the declined evidence branch. Historical33/4 results and old failed gates remain unchanged records.

## Issue17 accepted Metal popover repair

The directly authorized post-release repair constrains the Metal popover outer box to viewport margins, places it above/below the complete selection card, preserves the mode-bar area and scrolls within available height. The popover pointerdown propagation guards and all four mode semantics remain unchanged. No new controller or mutable module binding is introduced. `tests/e2e/metal_popover.py` is a focused live native regression derived from the historical Selection probe, within edit_tool.py: one-click Metal→Coordination without click-away, native coordination and all four Metal commits, both layouts/themes,320/390/1024/1280/1440/1512px and a390×450 stress case. At narrow legacy widths its fixture uses the existing sidebar-collapse and keyboard selection-card movement controls to avoid the independently measured, unopened-card overlap with the fixed sidebar/utilities. No utility hot-zone behavior changes, forced click, CSS injection or click-away step is used. This is not a claim to fix that separate overlap. Its predecessor measurements and all failed collector attempts remain in ignored out/test-artifacts/issue17/. Do not modify the historical Selection evidence. The original102×2/52-slot/eight-context/minima/34-3-37 gate remains required for its own candidate; a proposed local fix is not merge acceptance.


PR37 is merged as8a11c93, with the private2C mode catalog and11 closure reads. Its contract records source f6239f9/run39268791586; annotation head27dae0c independently passed run39322438405, exact34/3/37,102x2,52slots/eight contexts/all minima,433JS/60Python/WebKit/construction. Looks1958.47s completed BOTH material-family paths; whole2314s/38.57min,8cache hits. The64-case census is unchanged;40x50 readbacks remain a separately labelled measurement, and RETIRED duplication is an intentional tripwire.

Issue17's first stacked PR38/headb9affa2/run39279175556 is closed and rejected:33/4 plus missing characterization1 after a system-package HTTP403. The extra native click timeout was reproduced in the complete Edit prelude on Chromium156:31.85s to the next task after Coordination pointerdown, versus the unchanged30s click limit. The completed parent Edit page was still rendering alongside the new preview contexts. Retiring it restores the original suite lifetime boundary: the full28-case matrix passes, and three fresh-browser first-case trials pass at2.71/2.51/2.68s with0 background contexts. Original assertions/actions/readiness/waits/timeouts remain; the caller now logs/asserts0 contexts, and observational event/task/frame timing plus native-page failure capture remains. A fresh replacement must start directly from merged main8a11c93 and prove its own complete ordinary conjunction. Never retry the original failed run or change its outcome.

PR39 subsequently met that requirement: head9dedc4a5ead5e23fbc12b0cb24040771f21e5d32 passed its own automatic run39330982948, exact34/3/37,102x2/exact repeat,52slots/eight contexts/all minima,433JS/60Python/WebKit/construction and all28 native Metal cases. Looks1898.82s/31.647min completed BOTH material-family paths; total40.60min,8cache hits. Exact-tree merge7dd342608de63f4b1570993863a5e2d42fa5eb54 was pushed and issue17 closed. The superseded39329417867 and rejected39279175556 remain separately labelled historical runs.

## Resize-readiness observation and architecture evidence

Issue70 remains open/unclassified/not carried/not accepted after guard PR69 run40245313826 returned36/1/37. The accepted set remains intentionally empty. Its direct resize wait was outside the six consolidated sites; the diagnostic-only shared owner now covers it as a seventh site with six numeric comparands, presentation state and prelude/wait long-task attribution. PR72 merged asdf47c805 from own complete37/0/37 run40254546952. It observed a24680.9ms poll gap but only18500ms longtask overlap, all six720×794 readbacks correct. The later direct human43 release retains the original predicate and30000ms responsive budget, discounts the union of observed longtasks and50ms monotonic-heartbeat overdue gaps once, and enforces an independent180000ms hard wall. See tests/baselines/responsive-assertion-budgets.json. Original70 remains unclassified; no failure joins the intentionally empty accepted set.

The ten52 edit.perform errors were causally repaired in the merged handler, with identical old/new input and unchanged original suites; the shared cleanup helper's inaccurate changed flag remains separately filed as71. Matrix growth300→1248 plus62 native cases is maintenance evidence for0.11 platform evaluation, not a ladder-change task. The Floating UI trial is closed without execution; altBoundary is not an obstacle list.55's strict guard already supplies the geometry/hit-order checking model; evaluate the missing runtime placement half with0.11 controls, justified but not scheduled.

## Shared responsive assertion budgets and71 consumers

Direct human43 authorization covers all six consolidated sites, seventh70 resize-readiness, and original43 Figure preview. Existing responsive values remain600/5000/100/30000ms; heartbeat interval50ms; independent hard wall180000ms (about7.29× the24.7s observation). Wrong completed native receipts cannot be repaired later; async receipt timers only expire and cannot invent DOM arrival. Exact predicates, numeric tolerances,102goldens/52slots and37/0/37 remain unchanged. Reports retain raw longtasks and heartbeat gaps, union discount, responsive/wall elapsed, nominal-deadline timestamps/lateness and missing/dropped observations. Dropped records/invalid windows charge all wall time; unavailable longtask observations grant only retained interval/heartbeat evidence.PR73 passed its own first ordinary run40373902428:37/0/37,518 independent checks,102x2/52slots/eight contexts/all minima,474JS/115Python,WebKit/construction and both exporters. Merged as8021cce;31 independent raw wall records retain27passes and4intentional control failures.42 stays open/unclassified/non-carried/non-accepted. Details: docs/maintenance/responsive-assertion-budgets.md.

71 consumer census: the sole production branch using the inaccurate changed flag is edit-gestures void-clear, gating only the “Selection cleared.” hint. Actual cleanup, pointer release, hover update and event consumption are independent. Escape now checks preconditions/postconditions directly; other cleanup callers discard the flag. No current state repair or downstream validation trusts it. The direct unit assertion has a callback mock without the cross-selection side effect and misses the defect; external API users are unknown. No71 repair is included. Record: docs/maintenance/selection-clear-return-consumers.md.

## Independent wall-time records for43

Direct human review requires raw wall duration on every shared wait invocation, passing or failing. `tests/e2e/wall_times.py` emits/appends browser-window and monotonic-host durations separately, retains host duration when browser readback is unavailable, and produces per-site raw distributions in every CI shard. No new performance acceptance threshold is authorized. The780.4ms/0.2ms control was80ms+700ms synthetic busy loops with no VibeMol loaded and no induced descheduling; it demonstrates that page work is discounted too. Neither longtasks nor heartbeat gaps establish environmental cause. Do not describe that result as proof of environment attribution.


## Confirmed timing limitation and infrastructure occurrences

#43's responsive budget credits the page's own awaited CPU work as well as
descheduling. It is not a performance-regression detector: a correct slow value
can pass until the independent180s wall ceiling. Uncredited time can still expire
the nominal budget. Raw wall observations, never discounted values, support
manual drift review against tests/baselines/wait-wall-reference.json (the exact
31-record run40382345816 sample); no drift threshold or golden is introduced.
Group new environmental timeout occurrences under the shared runner/timeout
record, rather than filing individual timeout issues. Retain cause uncertainty,
comparands and raw evidence. A distinct product mechanism is separate. The full
37/0/37 first-pass conjunction and intentionally empty accepted set stay intact;
this policy supplies no retry, acceptance exception or automatic classification.


## Authorized maintenance14/15 inventory retirement

The legacy Element Colors button remains supported. Its onclick and the Studio openElementColors callback both call the same periodicTableController.setOpen(true); there is one state owner/renderer and11 used factory inputs. Workbench skips its dead query/listener and declares this legacy-only slot null; legacy still requires its connected cached node. No entry point is removed. Four explicitly named issue15 slots (editAtomsMenuEl, editAtomsMenuBodyEl, editAtomsMenuCurrentEl, editSelectionFragmentCuePopoverEl) and their dormant guarded paths/timer are removed. The current exact composition is48slots: Workbench47live+1known-absent14(null), legacy48live+0absent. All eight contexts, presented minima39/32 and every other firing minimum remain. Historical52-slot results retain their actual counts. No new controller/dependency is introduced; the obsolete timer reduces tracked module lets251→250. Native Build pane ownership/home restoration and both editor routes are required in build_panel, with parent contexts retired before four serial native cases.


## Maintenance5 identity contract

The bundled catalog is exactly101entries,0..100, including X/Dummy. File parsers, structure normalization and session validation require this domain before inference or live mutation; no fractional truncation, unknown identity or missing metadata may acquire generic chemistry. Pure periodic/classification arithmetic accepts physical atomic numbers0..118; topology/profile operations additionally require actual metadata. Display placeholder compatibility helpers remain public; chemistry uses strict canonical symbols. Validate a whole structure/clipboard input before migrating annotations, allocating IDs or appending any atom. Preserve the existence-only bond query’s lazy early exit; full inference validates the entire input. The Molden zero/unspecified symbol fallback and integer-valued decimal/exponent/FortranD forms remain supported. The catalog census is an intentional tripwire across the small independent format/structure guards, never an excuse to relax validation. No namespace key/controller/module let is added; app tracked let lines remain250, periodic factory11inputs. tests/baselines/atomic-identity.json records tagged/integration reproductions, the actual session-domain mismatch,24 rejected input/readback cases and the Dummy session round-trip. Clamp findings under5 stay open for their separate numerical-contract PR.


PR75 merged as036bc3bdc7802ef4f56adcc82666547a4923c540 after its own first run40418833122 independently passed697checks:37/0/37,102x2/exact repeat,48slots/eight contexts/exact composition/all minima,474JS/144Python, WebKit/construction and both exporters. CI39.4167min; Looks965.41s completed BOTH material-family paths without the preset timeout in that covered run; risk remains open. The supported legacy Colors button remains.14/15 are closed;5 remains open for its separately held clamp findings. The local Symmetry menu actionability timeout belongs to shared43 observations, remains unclassified and unaccepted, and does not authorize a re-run or threshold change.


## 0.10.1 beta retirement

Direct human instruction includes maintenance #77 in 0.10.1. Remove the retired
channel global, toolbar badge/styles, version suffix and beta mirror workflow.
Production remains GitHub Pages from main; publishing main and creating the
0.10.1 tag still require Francesco's local check and sign-off. The updated
candidate requires its own complete first-pass 37/0/37 conjunction. After run
40505038734 measured exactly one removed toolbarChannelBadge ID in each of102
captures, the human explicitly authorized a fresh CI-recorded 0.10.1 baseline
with exactly those102 dom.ids removals and every other value/type unchanged.
No mapping or comparison exception is allowed; the failed run remains failed. The earlier accepted candidate/run
51b90e5/40447991258 remains historical evidence for its own tree only.


## Scientific-buffer ownership and standing enforcement

The alias inventory is `docs/maintenance/scientific-buffer-alias-audit.md` and
`tests/baselines/scientific-buffer-aliases.json`; its original no-writer result
remains pinned to d281e8f. Figure now runs `tests/e2e/scientific_buffers.py` after
retiring its original browser and native runner. Three serial fresh contexts,
write controls, worker routes, exact source bytes, no source transfers and zero
residual contexts are required within the existing 37 suites. The accepted set
remains intentionally empty. This standing phase supplies acceptance only as
part of its own complete ordinary gate; historical diagnostics do not.

The app-private scientific owner has zero domain closure dependencies plus one
optional violation reporter. Bulk wrappers have two reads (owner/original reader).
Copy ingress and egress, seal via transfer/detach, reject SharedArrayBuffer, and
never expose backing views to callbacks. Numeric-bearing Molden container replacements
are adoption boundaries too. The standing browser phase must inspect actual live
app records and run blocked-write/copy-isolation controls; byte stability and
isolated owner unit tests alone do not prove integration. Vibration frameBuffer is derived mutable
output, not source. Session capture must own buffers AND metadata before return;
`retained-session-capture-independent` must not rely on encode-before-await timing.
See `docs/maintenance/private-scientific-buffers.md` and its contract inventory.
App state remains250 declaration lines/261 variable-let bindings; no new module let.
Scientific ownership does not implement Undo or make structural metadata immutable.

The separate selection/Build reconnaissance is
`docs/maintenance/selection-build-api-reachability.md`: 40 members/33 functions
across seven measured product facades, zero incremental active Edit/Build
mutation methods, and28 enumerated Edit-related testing functions of42.
Calculations focus and MINAO assignment are separate from Edit selection. Pure
catalog factories are not active app controllers. No AI interface, interchange
feature, command bus or Undo implementation is released by that reconnaissance.


## Risk-first Testing bridge batch

The human releases only the first risk batch after the additive Edit API: strict whole-request `setEditSelectionIndices`, rejection of terminal-H `options.selectionAfter`, and the occupied-direction Smoke caller/projection fallback correction. Three Testing members change, two validated adapters, no retirements; the other39 members including performSelectionMoveDrag remain byte-identical. The product API stays12 methods. Empty selection clearing remains explicit native cross-mode cleanup, with readback. Nonempty requests validate completely before native pending-operator cleanup, preserve atom identities and use the product resolution token. Native hydrogen replacement keeps its pending operator; it is not rewritten as a completed API commit. All input comparands are logged before any failure. The new serial native matrix requires84 completion records in matrix, worker and join; every original suite remains native and unchanged except the specifically authorized projection caller/logging. Smoke requires three projection calls/zero substitutions and reports counts on both outcomes. The remaining wrapper batches are held; fragment-cue remains isolated. Undo stays design-only. The subsequently approved forte2 export-only implementation is recorded below; no import is authorized.

## forte2 export-only interchange and CAS

The directly authorized first interchange cut is export-only. No import, execution, command bus, undo or further Testing wrapper conversion is authorized by this increment. `VibeMolForte2.export` freezes the current exact geometry plus validated ASET atom sets and MINAO-owned AVAS assignments. Optional plane overrides change only an owned copy. No lost setting, assignment or plane may be silently accepted. See docs/forte2-interchange.md and tests/baselines/forte2-export.json. The shared controller has12 inputs; the MINAO snapshot bridge has3. PR283 CAS counts use total electrons/orbitals (ROHF includes all singly occupied orbitals); GHF counts spinors directly. Actual SCF virtual capacity is deferred explicitly. The new native phase declares68 checkpoints across4 serial contexts; suite/worker/join assert the count. The ordinary37/0/37 conjunction and intentionally empty accepted set are unchanged.
