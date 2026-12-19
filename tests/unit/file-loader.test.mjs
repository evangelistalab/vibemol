import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { loadGlobalModule, loadGlobalModules } from './load-global-module.mjs';

function createController(options = {}) {
  const context = loadGlobalModules(
    ['assets/app/js/parsers.js', 'assets/app/js/results-format.js', 'assets/app/js/file-loader.js'], {
    globals: {
      atob: (value) => Buffer.from(String(value), 'base64').toString('binary'),
      File, structuredClone,
    },
  });
  let volumes = options.volumes || [];
  let currentIndex = options.currentIndex ?? -1;
  const events = [];
  const ensureVolumeSchemaCalls = [];
  const controller = context.VibeMolFileLoader.createFileLoader({
    detectInputFileKind: options.detectInputFileKind || ((name) => name.endsWith('.xyz') ? 'xyz' : 'cube'),
    detectAndNormalizeXyzText: options.detectAndNormalizeXyzText || (() => null),
    parseXYZ: options.parseXYZ || ((text) => ({ kind: 'xyz', text })),
    BOHR_TO_ANG: 0.529177210903,
    hasXyzBondCandidates: options.hasXyzBondCandidates || (() => true),
    confirmUser: options.confirmUser || (() => { throw new Error('Unexpected unit confirmation'); }),
    parseMolden: (text) => ({ kind: 'molden', text }),
    parseTwoComponentCube: (text) => ({ kind: 'two_component_cube', text }),
    parseCube: options.parseCube || ((text) => ({ kind: 'cube', text })),
    ensureVolumeSchema: (vol, schemaOptions = {}) => {
      ensureVolumeSchemaCalls.push(JSON.parse(JSON.stringify(schemaOptions || {})));
      return vol;
    },
    setVolume2CComponent: () => {},
    getGlobal2CComponentMode: () => 'alphaPhase',
    getBuilderFragmentOpsByFileFromExtensions: () => ({}),
    cloneJsonLike: (value) => (value == null ? value : JSON.parse(JSON.stringify(value))),
    pruneBuilderOperationsForVolume: () => {},
    getVolumes: () => volumes,
    setVolumes: (next) => { volumes = next; },
    setCurrentIndex: (next) => { currentIndex = next; },
    getIsoInputValue: () => '',
    setIsoInputValue: () => {},
    arrayMinMax: () => ({ min: -1, max: 1 }),
    activateVolumeIndex: (...args) => { currentIndex = args[0]; events.push(['activateVolumeIndex', ...args]); },
    syncActiveVolumeControls: () => events.push(['syncActiveVolumeControls']),
    updateEmptyStateVisibility: () => events.push(['updateEmptyStateVisibility']),
    looksLikePsi4OutputText: () => false,
    parsePsi4OutputVibrationBundle: () => { throw new Error('unexpected'); },
    parseOrcaHessianVibrationBundle: () => { throw new Error('unexpected'); },
    parseVibrationPayload: options.parseVibrationPayload || (() => { throw new Error('unexpected'); }),
    VIBRATION_KIND: 'vibemol.vibration',
    PRESET_KIND: 'vibemol.preset',
    STRUCTURE_KIND: 'vibemol.structure',
    importPresetFromText: () => ({ name: 'Preset' }),
    parseStructureEnvelopeText: () => ({ name: 'Imported', vol: { atoms: [] }, extras: {} }),
    clearPlaceholderVolumesForUserLoad: () => events.push(['clearPlaceholderVolumesForUserLoad']),
    getUniqueVolumeName: (name) => `unique:${name}`,
    hasVolumetricGrid: options.hasVolumetricGrid || (() => false),
    handleSceneDropRecords: options.handleSceneDropRecords,
    getActiveTrajectoryInfo: () => ({ enabled: false }),
    setTrajectoryPanelOpen: () => events.push(['setTrajectoryPanelOpen']),
    attachVibrationPayloadToBestVolume: options.attachVibrationPayloadToBestVolume || (() => ({ ok: true })),
    updateSidePanel: () => events.push(['updateSidePanel']),
    getActiveVibrationInfo: () => ({ enabled: false }),
    setVibrationPanelOpen: () => events.push(['setVibrationPanelOpen']),
    setNavigationHint: (...args) => events.push(['setNavigationHint', ...args]),
    setHintMessage: (...args) => events.push(['setHintMessage', ...args]),
    alertUser: (...args) => events.push(['alertUser', ...args]),
    clearEditHistory: () => events.push(['clearEditHistory']),
    clearSceneMeshes: () => events.push(['clearSceneMeshes']),
    HINT_START: 'Start',
    formatIsoInputValue: (v) => String(v),
    DEFAULT_ISO_VALUE: 0.02,
    fetchImpl: options.fetchImpl,
  });
  return { controller, events, getVolumes: () => volumes, getCurrentIndex: () => currentIndex, ensureVolumeSchemaCalls };
}

test('file loader routes volume parsing by detected kind', () => {
  const { controller } = createController({
    detectInputFileKind: (name) => {
      if (name.endsWith('.xyz')) return 'xyz';
      if (name.endsWith('.molden')) return 'molden';
      if (name.endsWith('.2ccube')) return 'two_component_cube';
      return 'cube';
    },
  });
  assert.equal(controller.parseVolumeByName('sample.xyz', 'x').kind, 'xyz');
  assert.equal(controller.parseVolumeByName('sample.molden', 'x').kind, 'molden');
  assert.equal(controller.parseVolumeByName('sample.2ccube', 'x').kind, 'two_component_cube');
  assert.equal(controller.parseVolumeByName('sample.cube', 'x').kind, 'cube');
});

const cfourText = [
  'Water', '', 'Coordinates (in bohr)', '',
  'O 8.0 0 0 0', 'H 1 0 1.43D+0 1.11', 'H 1 0 -1.43 1.11', '',
  'Normal Coordinates', '',
  'B2', '1.25d+2i', 'VIBRATION',
  'O 0 0.07 0', 'H 0 -0.56 0.42', 'H 0 -0.56 -0.42',
].join('\r\n');

function createCfourController(options) {
  const { VibeMolIOUtils, VibeMolParsers } = loadGlobalModules(
    ['assets/app/js/io-utils.js', 'assets/app/js/parsers.js'], { globals: { ATOM_SYMBOL_TO_Z: { H: 1, O: 8 } } },
  );
  return createController({
    detectInputFileKind: VibeMolIOUtils.detectInputFileKind,
    parseXYZ: VibeMolParsers.parseXYZ,
    ...options,
  });
}

test('CFOUR accepts a single-mode block, Fortran exponents, and imaginary frequencies', async () => {
  const attached = [];
  const { controller, getVolumes } = createCfourController({
    attachVibrationPayloadToBestVolume: (name, payload, target) => {
      attached.push({ name, payload, target });
      return { ok: true };
    },
  });
  const name = 'water.FREQ';
  const text = cfourText.replace('O 0 0.07 0', 'O 0 7d-2+0');
  const result = await controller.handleFiles([new File([text], name)]);
  assert.equal(result.ok, true, result.error);
  assert.deepEqual(Array.from(result.loadedNames), [name]);
  assert.equal(getVolumes().length, 1);
  const { vol } = getVolumes()[0];
  const bohrToAngstrom = 0.529177210903;
  assert.equal(vol.title, 'Water');
  assert.equal(vol.units, 'angstrom');
  assert.equal(vol.atoms[1].y, 1.43 * bohrToAngstrom);
  assert.equal(vol.atoms[0].formalCharge, 0);
  assert.equal(attached.length, 1);
  const [{ payload, target }] = attached;
  assert.equal(target.preferredIndex, 0);
  assert.equal(target.sourceStem, undefined);
  assert.equal(payload.atomCount, 3);
  assert.equal(payload.units, 'angstrom');
  assert.equal(payload.modes.length, 1);
  const [mode] = payload.modes;
  assert.equal(mode.label, 'B2');
  assert.equal(mode.frequencyCm1, -125);
  assert.deepEqual(Array.from(mode.displacements),
    [0, 0.07, 0, 0, -0.56, 0.42, 0, -0.56, -0.42].map(value => Math.fround(value * bohrToAngstrom)));
});

test('malformed CFOUR input preserves the working scene', async () => {
  const existing = { name: 'open.xyz', vol: { atoms: [] } };
  const { controller, getVolumes } = createCfourController({ volumes: [existing] });
  const cases = [
    [cfourText.replace('Coordinates (in bohr)', 'Coordinates (in angstrom)'), /expected "Coordinates \(in bohr\)"/],
    [cfourText.replace('O 8.0', 'O 7.0'), /nuclear charge 7 does not match O/],
    [cfourText.replace('1.25d+2i', '1.25d+i'), /expected 1 frequencies in cm/],
    [cfourText.replace('VIBRATION', 'ROTATION'), /expected 1 VIBRATION entries/],
    [cfourText.replace('O 0 0.07 0', 'H 0 0.07 0'), /expected O for atom 1, found H/],
    [cfourText.replace('O 0 0.07 0', 'O 0 NaN 0'), /expected 3 numeric displacement components/],
    [cfourText.replace('O 0 0.07 0', 'O 0 0.07+0+1'), /expected 3 numeric displacement components/],
    [cfourText.replace('O 0 0.07 0', 'O 0 0.07.0'), /expected 3 numeric displacement components/],
    [cfourText.slice(0, cfourText.lastIndexOf('\r\n')), /missing displacements for atom 3/],
  ];
  for (const [input, expectedError] of cases) {
    const result = await controller.handleFiles([new File([input], 'bad.freq')], { clearFirst: true });
    assert.equal(result.ok, false);
    assert.match(result.error, expectedError);
    assert.strictEqual(getVolumes()[0], existing);
  }
});

test('unsupported uploads report the format and keep the working scene', async () => {
  const existing = { name: 'open.xyz', vol: { atoms: [] } };
  const { controller, events, getVolumes } = createController({
    volumes: [existing], detectInputFileKind: () => 'unknown',
    parseCube: () => assert.fail('Unsupported files must not reach the cube parser'),
  });
  const result = await controller.handleFiles(['sample.pdb', 'sample.mol', 'notes.txt', 'README']
    .map(name => new File(['Unknown format'], name)), { clearFirst: true });
  assert.equal(result.ok, false);
  assert.equal(result.failures.length, 4);
  for (const failure of result.failures) assert.match(failure, /Unsupported file format.*Use XYZ, Cube.*\.vib\.json.*\.hess.*Psi4/);
  assert.strictEqual(getVolumes()[0], existing);
  assert.equal(events.filter(([type]) => type === 'alertUser').length, 0);
  assert.deepEqual(events.find(([type]) => type === 'setHintMessage'), ['setHintMessage', result.failures[0]]);
});

test('file loader wraps coordinates-only xyz files before parsing', () => {
  const { controller } = createController({
    detectInputFileKind: (name) => name.endsWith('.xyz') ? 'xyz' : 'cube',
    detectAndNormalizeXyzText: (text, options = {}) => ({
      atomCount: 2,
      wrapped: true,
      xyzText: `2\n${String(options.comment || 'Imported XYZ')}\nC 0 0 0\nH 0 0 1\n`,
    }),
  });
  const parsed = controller.parseVolumeByName('coords-only.xyz', 'C 0 0 0\nH 0 0 1\n');
  assert.equal(parsed.kind, 'xyz');
  assert.equal(parsed.text, '2\ncoords-only.xyz\nC 0 0 0\nH 0 0 1\n');
});

test('file loader preserves multi-frame xyz trajectory text during normalization', () => {
  const trajectoryText = [
    '2',
    'frame 1',
    'C 0 0 0',
    'H 0 0 1',
    '2',
    'frame 2',
    'C 0.1 0 0',
    'H 0.1 0 1',
    '',
  ].join('\n');
  const { controller } = createController({
    detectInputFileKind: (name) => name.endsWith('.xyz') ? 'xyz' : 'cube',
    detectAndNormalizeXyzText: () => ({
      atomCount: 2,
      wrapped: false,
      xyzText: trajectoryText,
    }),
  });
  const parsed = controller.parseVolumeByName('traj.xyz', trajectoryText);
  assert.equal(parsed.kind, 'xyz');
  assert.equal(parsed.text, trajectoryText);
});

test('file loader builds embedded files from text and base64 payloads', async () => {
  const { controller } = createController();
  const textFile = controller.buildEmbeddedFile({ name: 'a.txt', text: 'hello', mimeType: 'text/plain' }, 0);
  assert.equal(textFile.name, 'a.txt');
  assert.equal(await textFile.text(), 'hello');
  const b64 = Buffer.from('abc', 'utf8').toString('base64');
  const binFile = controller.buildEmbeddedFile({ name: 'b.bin', base64: b64, mimeType: 'application/octet-stream' }, 1);
  assert.equal(binFile.name, 'b.bin');
  assert.equal(Buffer.from(await binFile.arrayBuffer()).toString('utf8'), 'abc');
});

test('file loader clearAllLoadedFiles resets state and emits startup hint', () => {
  const { controller, events, getVolumes } = createController({ volumes: [{ name: 'sample.cube', vol: {} }] });
  controller.clearAllLoadedFiles();
  assert.deepEqual(Array.from(getVolumes()), []);
  assert.deepEqual(JSON.parse(JSON.stringify(events.slice(0, 3))), [
    ['clearEditHistory'],
    ['activateVolumeIndex', -1, { rebuild: false, clearSceneWhenEmpty: true }],
    ['setNavigationHint', 'Start'],
  ]);
});

test('parsed file imports request inferred bond orders during schema normalization', () => {
  const { controller, ensureVolumeSchemaCalls } = createController();
  controller.appendParsedVolumeRecord('sample.xyz', { kind: 'xyz', atoms: [] }, { inferBondOrders: true });
  assert.deepEqual(ensureVolumeSchemaCalls, [{ inferBondOrders: true }]);
});

test('file loader accepts every primary file in one user load', async () => {
  const { controller, events, getVolumes } = createController({
    detectInputFileKind: (name) => name.endsWith('.xyz') ? 'xyz' : 'cube',
    volumes: [],
  });
  await controller.handleFiles([
    new File(['cube text'], 'first.cube', { type: 'text/plain' }),
    new File(['2\nsecond\nH 0 0 0\nH 0 0 1\n'], 'second.xyz', { type: 'text/plain' }),
  ]);
  assert.deepEqual(getVolumes().map(record => record.name), ['first.cube', 'second.xyz']);
  assert.equal(events.some(entry => entry[0] === 'alertUser'), false);
});

test('file loader replaces existing scenes only when explicitly requested', async () => {
  const { controller, getVolumes, getCurrentIndex } = createController({
    detectInputFileKind: (name) => name.endsWith('.xyz') ? 'xyz' : 'cube',
    volumes: [{ name: 'old.cube', vol: { kind: 'cube', text: 'old' } }],
    currentIndex: 0,
  });
  await controller.handleFiles([
    new File(['2\nnew\nH 0 0 0\nH 0 0 1\n'], 'new.xyz', { type: 'text/plain' }),
  ], { clearFirst: true });
  assert.equal(getVolumes().length, 1);
  assert.equal(getVolumes()[0].name, 'new.xyz');
  assert.equal(getCurrentIndex(), 0);
});

test('file input uses scene-aware dispatch for primary files', async () => {
  const dispatched = [];
  const { controller, getVolumes } = createController({
    detectInputFileKind: (name) => name.endsWith('.xyz') ? 'xyz' : 'cube',
    handleSceneDropRecords: (items, options) => {
      dispatched.push({
        names: items.map((item) => item.name),
        kinds: items.map((item) => item.fileKind),
        volKinds: items.map((item) => item.vol.kind),
        options,
      });
      return true;
    },
  });
  let changeHandler = null;
  controller.installFileInput({
    addEventListener: (type, handler) => {
      if (type === 'change') changeHandler = handler;
    },
  });
  await changeHandler({
    target: {
      files: [
        new File(['cube a'], 'a.cube', { type: 'text/plain' }),
        new File(['2\nnew\nH 0 0 0\nH 0 0 1\n'], 'new.xyz', { type: 'text/plain' }),
      ],
    },
  });

  assert.equal(getVolumes().length, 0);
  assert.equal(dispatched.length, 1);
  assert.deepEqual(JSON.parse(JSON.stringify(dispatched[0].names)), ['a.cube', 'new.xyz']);
  assert.deepEqual(JSON.parse(JSON.stringify(dispatched[0].kinds)), ['cube', 'xyz']);
  assert.deepEqual(JSON.parse(JSON.stringify(dispatched[0].volKinds)), ['cube', 'xyz']);
  assert.equal(dispatched[0].options.resetIsoToDefault, false);
});

test('scene-aware file loading forwards a target scene key for outliner add actions', async () => {
  const dispatched = [];
  const { controller, getVolumes } = createController({
    handleSceneDropRecords: (items, options) => {
      dispatched.push({ names: items.map((item) => item.name), options });
      return true;
    },
  });
  await controller.handleFiles([
    new File(['cube a'], 'a.cube', { type: 'text/plain' }),
  ], { sceneDispatch: true, targetSceneKey: 'scene-target' });

  assert.equal(getVolumes().length, 0);
  assert.equal(dispatched.length, 1);
  assert.deepEqual(JSON.parse(JSON.stringify(dispatched[0].names)), ['a.cube']);
  assert.equal(dispatched[0].options.targetSceneKey, 'scene-target');
});

test('bundled sample loaders use scene-aware dispatch without clearing existing scenes', async () => {
  const dispatched = [];
  const fetched = {
    './assets/data/sample.cube': 'sample cube',
    '/assets/data/methane/canonical_1.cube': 'methane 1',
    '/assets/data/methane/canonical_2.cube': 'methane 2',
  };
  const { controller, getVolumes } = createController({
    volumes: [{ name: 'old.cube', vol: { kind: 'cube', text: 'old' } }],
    hasVolumetricGrid: (vol) => vol && vol.kind === 'cube',
    handleSceneDropRecords: (items, options) => {
      dispatched.push({
        names: items.map((item) => item.name),
        extras: items.map((item) => item.extras || {}),
        options,
      });
      return true;
    },
    fetchImpl: async (path) => ({
      ok: Object.prototype.hasOwnProperty.call(fetched, path),
      status: Object.prototype.hasOwnProperty.call(fetched, path) ? 200 : 404,
      text: async () => fetched[path],
    }),
  });

  assert.equal(await controller.loadSampleCube(), true);
  assert.equal(await controller.loadBundledVolumeSet([
    '/assets/data/methane/canonical_1.cube',
    '/assets/data/methane/canonical_2.cube',
  ], 'methane'), true);

  assert.deepEqual(Array.from(getVolumes(), (record) => record.name), ['old.cube']);
  assert.equal(dispatched.length, 2);
  assert.deepEqual(JSON.parse(JSON.stringify(dispatched[0].names)), ['sample.cube']);
  assert.deepEqual(JSON.parse(JSON.stringify(dispatched[0].extras)), [{ inferBondOrders: true, isSample: true }]);
  assert.deepEqual(JSON.parse(JSON.stringify(dispatched[1].names)), ['canonical_1.cube', 'canonical_2.cube']);
  assert.deepEqual(JSON.parse(JSON.stringify(dispatched[1].extras)), [{ inferBondOrders: true, isSample: true }, { inferBondOrders: true, isSample: true }]);
  assert.equal(dispatched[1].options.resetIsoToDefault, true);
});

test('drag-drop appends cube files to the existing scene', async () => {
  const { controller, events, getVolumes } = createController({
    detectInputFileKind: (name) => name.endsWith('.xyz') ? 'xyz' : 'cube',
    hasVolumetricGrid: (vol) => vol && vol.kind === 'cube',
    volumes: [{ name: 'old.cube', vol: { kind: 'cube', text: 'old' }, _sceneGraphLayerState: { visible: true } }],
    currentIndex: 0,
  });
  await controller.handleFiles([
    new File(['cube a'], 'a.cube', { type: 'text/plain' }),
    new File(['cube b'], 'b.cube', { type: 'text/plain' }),
  ], { appendDroppedCubes: true });

  assert.equal(getVolumes().length, 3);
  assert.equal(getVolumes()[0]._sceneGraphLayerState.visible, true);
  assert.equal(getVolumes()[1].name, 'a.cube');
  assert.equal(getVolumes()[2].name, 'b.cube');
  const activateEvent = events.find((entry) => entry[0] === 'activateVolumeIndex');
  assert.equal(activateEvent[1], 1);
  assert.deepEqual(JSON.parse(JSON.stringify(activateEvent[2])), { skipAutoIso: true });
});

test('drag-drop keeps all cube files when starting from empty state', async () => {
  const { controller, getVolumes } = createController({
    hasVolumetricGrid: (vol) => vol && vol.kind === 'cube',
    volumes: [],
  });
  await controller.handleFiles([
    new File(['cube a'], 'a.cube', { type: 'text/plain' }),
    new File(['cube b'], 'b.cube', { type: 'text/plain' }),
    new File(['cube c'], 'c.cube', { type: 'text/plain' }),
  ], { appendDroppedCubes: true });

  assert.deepEqual(Array.from(getVolumes(), (record) => record.name), ['a.cube', 'b.cube', 'c.cube']);
});

test('drag-drop mixed primary files append consistently', async () => {
  const { controller, getVolumes, getCurrentIndex } = createController({
    detectInputFileKind: (name) => name.endsWith('.xyz') ? 'xyz' : 'cube',
    hasVolumetricGrid: (vol) => vol && vol.kind === 'cube',
    volumes: [{ name: 'old.cube', vol: { kind: 'cube', text: 'old' }, _sceneGraphLayerState: { visible: true } }],
    currentIndex: 0,
  });
  await controller.handleFiles([
    new File(['cube a'], 'a.cube', { type: 'text/plain' }),
    new File(['2\nnew\nH 0 0 0\nH 0 0 1\n'], 'new.xyz', { type: 'text/plain' }),
  ], { appendDroppedCubes: true });

  assert.deepEqual(getVolumes().map(record => record.name), ['old.cube', 'a.cube', 'new.xyz']);
  assert.equal(getCurrentIndex(), 1);
});

test('drag-drop delegates mixed primary files to scene-aware dispatch hook', async () => {
  const dispatched = [];
  const { controller, getVolumes } = createController({
    detectInputFileKind: (name) => name.endsWith('.xyz') ? 'xyz' : 'cube',
    handleSceneDropRecords: (items, options) => {
      dispatched.push({
        names: items.map((item) => item.name),
        kinds: items.map((item) => item.fileKind),
        volKinds: items.map((item) => item.vol.kind),
        options,
      });
      return true;
    },
  });
  await controller.handleFiles([
    new File(['cube a'], 'a.cube', { type: 'text/plain' }),
    new File(['2\nnew\nH 0 0 0\nH 0 0 1\n'], 'new.xyz', { type: 'text/plain' }),
  ], { appendDroppedCubes: true });

  assert.equal(getVolumes().length, 0);
  assert.equal(dispatched.length, 1);
  assert.deepEqual(JSON.parse(JSON.stringify(dispatched[0].names)), ['a.cube', 'new.xyz']);
  assert.deepEqual(JSON.parse(JSON.stringify(dispatched[0].kinds)), ['cube', 'xyz']);
  assert.deepEqual(JSON.parse(JSON.stringify(dispatched[0].volKinds)), ['cube', 'xyz']);
});

test('embedded append counts only new successful inputs and keeps existing files', async () => {
  const { controller, getVolumes } = createController();
  await controller.loadEmbeddedFiles([{ name: 'a.cube', text: 'a' }]);
  const result = await controller.loadEmbeddedFiles([{ name: 'b.cube', text: 'b' }], { clearFirst: false });
  assert.equal(result.ok, true);
  assert.equal(result.loadedCount, 1);
  assert.deepEqual(Array.from(result.loadedNames), ['b.cube']);
  assert.deepEqual(Array.from(getVolumes(), record => record.name), ['a.cube', 'b.cube']);
});

test('invalid replacements preserve the current scene and report the error in the hint', async () => {
  const { controller, events, getVolumes } = createController({
    volumes: [{ name: 'old.cube', vol: {} }],
    parseCube: () => { throw new Error('Malformed grid'); },
  });
  const result = await controller.loadEmbeddedFiles([{ name: 'bad.cube', text: 'bad' }]);
  assert.equal(result.ok, false);
  assert.equal(result.loadedCount, 0);
  assert.deepEqual(Array.from(result.loadedNames), []);
  assert.equal(getVolumes()[0].name, 'old.cube');
  assert.equal(events.filter(event => event[0] === 'alertUser').length, 0);
  assert.deepEqual(events.find(([type]) => type === 'setHintMessage'), ['setHintMessage', result.error]);
  assert.match(result.error, /bad.cube: Malformed grid/);
});

test('mixed scene-dispatch batches retain valid files and report each rejected input', async () => {
  const dispatched = [];
  const { controller, events } = createController({
    parseCube: text => { if (text === 'bad') throw new Error('Malformed grid'); return { kind: 'cube' }; },
    handleSceneDropRecords: items => { dispatched.push(...items.map(item => item.name)); return true; },
  });
  const result = await controller.handleFiles([new File(['bad'], 'bad.cube'), new File(['ok'], 'good.cube')], { sceneDispatch: true });
  assert.equal(result.ok, false);
  assert.deepEqual(dispatched, ['good.cube']);
  assert.equal(result.loadedCount, 1);
  assert.deepEqual(Array.from(result.loadedNames), ['good.cube']);
  assert.match(events.find(event => event[0] === 'setHintMessage')[1], /bad.cube/);
});

test('sidecars in a primary batch are attached after every primary is committed', async () => {
  let primaryCount = 0, attachedAfter = 0;
  const { controller } = createController({
    detectInputFileKind: name => name.endsWith('.vib.json') ? 'vibration_payload' : 'xyz',
    parseVibrationPayload: () => ({ atomCount: 2, modes: [] }),
    handleSceneDropRecords: items => { primaryCount = items.length; return true; },
    attachVibrationPayloadToBestVolume: () => { attachedAfter = primaryCount; return { ok: true }; },
  });
  const result = await controller.handleFiles([new File(['{}'], 'a.vib.json'), new File(['a'], 'a.xyz'), new File(['b'], 'b.xyz')]);
  assert.equal(attachedAfter, 2);
  assert.equal(result.loadedCount, 3);
  assert.equal(result.ok, true);
});

test('the session file size guard does not restrict ordinary molecular imports', async () => {
  const { controller } = createController();
  let sessionRead = false;
  const plan = await controller.parseFiles([
    { name: 'large.cube', size: 600 * 1024 * 1024, text: async () => 'cube data' },
    { name: 'large.vibemol-session', size: 600 * 1024 * 1024,
      text: async () => { sessionRead = true; return '{}'; } },
  ]);
  assert.equal(plan.primaries.length, 1);
  assert.equal(plan.primaries[0].name, 'large.cube');
  assert.equal(plan.failures.length, 1);
  assert.match(plan.failures[0], /Session file exceeds/);
  assert.equal(sessionRead, false);
});

const parseXyz = loadGlobalModule('assets/app/js/parsers.js', {
  globals: { ATOM_SYMBOL_TO_Z: { C: 6, H: 1 } },
}).VibeMolParsers.parseXYZ;
const bohrTrajectory = '2\nFirst frame\nC 2 -3 4\nH 4 -3 4\n2\nSecond frame\nC 3 -2 5\nH 5 -2 5\n';

test('XYZ conversion waits for confirmation before replacing a scene and scales every trajectory frame', async () => {
  let resolveConfirmation;
  let confirmationShown;
  const shown = new Promise(resolve => { confirmationShown = resolve; });
  const oldRecord = { name: 'existing.xyz', vol: parseXyz('1\nExisting atom\nC 0 0 0\n') };
  const { controller, getVolumes, events } = createController({
    volumes: [oldRecord],
    parseXYZ: parseXyz,
    hasXyzBondCandidates: () => false,
    confirmUser: message => {
      assert.match(message, /trajectory.xyz/);
      assert.match(message, /bohr/);
      assert.match(message, /every trajectory frame/);
      confirmationShown();
      return new Promise(resolve => { resolveConfirmation = resolve; });
    },
  });
  const plan = await controller.parseFiles([new File([bohrTrajectory], 'trajectory.xyz')]);
  assert.equal(plan.primaries[0].vol.atoms[0].x, 2, 'Parsing does not convert or prompt');
  const loading = controller.commitFilePlan(plan, { clearFirst: true });
  await shown;
  assert.equal(getVolumes()[0], oldRecord);
  assert.equal(events.some(event => event[0] === 'clearEditHistory'), false);
  resolveConfirmation(true);
  assert.equal((await loading).ok, true);
  const converted = getVolumes()[0].vol;
  const original = parseXyz(bohrTrajectory);
  assert.equal(getVolumes().length, 1);
  assert.equal(converted.units, 'angstrom');
  for (let i = 0; i < original.atoms.length; i++) {
    for (const axis of ['x', 'y', 'z']) {
      assert.equal(converted.atoms[i][axis], original.atoms[i][axis] * 0.529177210903);
    }
  }
  for (let f = 0; f < original.trajectory.frames.length; f++) {
    const actualFrame = converted.trajectory.frames[f];
    assert.equal(actualFrame.constructor.name, 'Float32Array');
    assert.equal(actualFrame.length, 6);
    for (let i = 0; i < actualFrame.length; i++) {
      assert.ok(Math.abs(actualFrame[i] - original.trajectory.frames[f][i] * 0.529177210903) < 1e-6);
    }
  }
  assert.deepEqual(Array.from(converted.trajectory.comments), ['First frame', 'Second frame']);
});

test('XYZ unit decisions apply per input and precede scene registration and sidecars', async () => {
  const prompts = [];
  const registered = [];
  const { controller } = createController({
    parseXYZ: parseXyz,
    detectInputFileKind: name => name.endsWith('.vib.json') ? 'vibration_payload' : 'xyz',
    parseVibrationPayload: () => ({ atomCount: 2, modes: [] }),
    hasXyzBondCandidates: () => false,
    confirmUser: message => { prompts.push(message); return message.includes('convert.xyz'); },
    handleSceneDropRecords: items => { registered.push(...items); return true; },
    attachVibrationPayloadToBestVolume: () => {
      assert.equal(registered.length, 2);
      assert.equal(registered[0].vol.atoms[0].x, 2 * 0.529177210903);
      return { ok: true };
    },
  });
  const result = await controller.loadEmbeddedFiles([
    { name: 'convert.vib.json', text: '{}' },
    { name: 'convert.xyz', text: bohrTrajectory },
    { name: 'keep.xyz', text: bohrTrajectory },
  ]);
  assert.equal(result.ok, true);
  assert.equal(result.loadedCount, 3);
  assert.equal(prompts.length, 2);
  const kept = registered[1].vol;
  const original = parseXyz(bohrTrajectory);
  assert.deepEqual(kept.atoms, original.atoms);
  assert.deepEqual(kept.trajectory.frames, original.trajectory.frames);
});

test('bonded XYZ, single atoms, empty XYZ, and other formats do not ask about units', async () => {
  let checks = 0;
  const { controller } = createController({
    parseXYZ: parseXyz,
    parseCube: () => ({ kind: 'cube', units: 'bohr', atoms: parseXyz(bohrTrajectory).atoms }),
    hasXyzBondCandidates: vol => { checks++; assert.equal(vol.atoms.length, 2); return true; },
  });
  const result = await controller.handleFiles([
    new File(['2\nBonded\nC 0 0 0\nH 1 0 0\n'], 'bonded.xyz'),
    new File(['1\nSingle\nC 8 0 0\n'], 'single.xyz'),
    new File(['0\nEmpty\n'], 'empty.xyz'),
    new File(['cube data'], 'known-bohr.cube'),
  ]);
  assert.equal(result.loadedCount, 4);
  assert.equal(checks, 1);
});

test('rejected mixed session imports do not prompt about XYZ units or clear the scene', async () => {
  const { controller, getVolumes } = createController({
    volumes: [{ name: 'existing.cube', vol: {} }],
    parseXYZ: parseXyz,
    hasXyzBondCandidates: () => { throw new Error('Rejected XYZ must not be inspected'); },
    detectInputFileKind: name => name.endsWith('.vibemol-session') ? 'session' : 'xyz',
  });
  const result = await controller.loadEmbeddedFiles([
    { name: 'workspace.vibemol-session', text: '{}' },
    { name: 'bohr.xyz', text: bohrTrajectory },
  ]);
  assert.equal(result.ok, false);
  assert.match(result.error, /Open one session file at a time/);
  assert.equal(getVolumes()[0].name, 'existing.cube');
});


const resultsFixture = new URL('../fixtures/results/valid/complete.json', import.meta.url);

test('results load by content with warnings and precise displacements', async () => {
  const { VibeMolIOUtils } = loadGlobalModules(['assets/app/js/io-utils.js']);
  const attached = [];
  const { controller, getVolumes } = createController({
    detectInputFileKind: VibeMolIOUtils.detectInputFileKind,
    parseVibrationPayload: (text, name, ArrayType) => {
      assert.equal(ArrayType.name, 'Float64Array');
      return JSON.parse(text);
    },
    attachVibrationPayloadToBestVolume: (name, payload, target) => {
      attached.push({ name, payload, target });
      return { ok: true };
    },
  });
  const doc = JSON.parse(readFileSync(resultsFixture, 'utf8'));
  doc.unrecognized = 'ignored';
  const name = 'hydrogen.xyz';
  const reply = await controller.handleFiles([new File([JSON.stringify(doc)], name)]);
  assert.equal(reply.ok, true, reply.error);
  assert.deepEqual(JSON.parse(JSON.stringify(reply.warnings)),
    [{ code: 'unknown-key', path: '$.unrecognized', filename: name }]);
  const { vol } = getVolumes()[0];
  assert.equal(vol.kind, 'molden');
  assert.equal(vol.units, 'bohr');
  assert.deepEqual(JSON.parse(JSON.stringify(vol.results.states)), doc.states);
  assert.deepEqual(JSON.parse(JSON.stringify(vol.results.transitions)), doc.transitions);
  assert.equal(vol.results.unrecognized, undefined);
  assert.deepEqual(attached.map(({ name, payload, target }) => ({ name, payload, target: { ...target } })), [{
    name, payload: { kind: 'vibemol.vibrations', version: 1, units: 'bohr', atomCount: 2,
      frequencies: doc.vibrations.frequencies, modes: doc.vibrations.modes,
      irIntensities: doc.vibrations.irIntensities },
    target: { preferredIndex: 0, sourceStem: undefined },
  }]);
});

test('invalid results are refused before replacing the working scene', async () => {
  const { VibeMolIOUtils } = loadGlobalModules(['assets/app/js/io-utils.js']);
  const initial = [{name:'existing.cube',vol:{ data: [1] }}];
  const { controller, getVolumes } = createController({ detectInputFileKind: VibeMolIOUtils.detectInputFileKind, volumes: initial });
  const doc = JSON.parse(readFileSync(resultsFixture, 'utf8'));
  doc.version = 3;
  const reply = await controller.handleFiles([new File([JSON.stringify(doc)], 'hydrogen.data')], { clearFirst: true });
  assert.equal(reply.ok, false);
  assert.match(reply.error, /Only results format version 1 is supported/);
  assert.equal(getVolumes(), initial);
});

const trajectoryFile = { name: 'trajectory.xyz', text: bohrTrajectory };
const vectorFile = { name: 'arrows.xyz', text: '1\nVibeMolVectors=[{"name":"test","color":"#112233","scale":1}]\nC 1 2 3 4 5 6\n' };

for (const units of ['bohr', 'angstrom']) {
  test('explicit ' + units + ' skips the prompt and applies only to XYZ atoms and frames', async () => {
    const ignore = { kind: 'cube', units: 'bohr', atoms: [{ x: 4 }] };
    const { controller, getVolumes } = createController({
      parseXYZ: parseXyz, parseCube: () => ignore,
      hasXyzBondCandidates: () => { throw new Error('No inference for explicit units'); },
    });
    const result = await controller.getPublicEmbedApi().loadFiles([
      trajectoryFile, { name: 'density.cube', text: 'density' }, { name: 'one.xyz', text: '1\nSingle\nC 2 -3 4\n' },
    ], { units });
    assert.equal(result.ok, true, JSON.stringify(result));
    const converted = units === 'bohr';
    assert.deepEqual(structuredClone(result.xyzUnits), ['trajectory.xyz', 'one.xyz'].map(name =>
      ({ name, units, converted, prompted: false })));
    const scale = converted ? 0.529177210903 : 1;
    const [first, cube, single] = getVolumes().map(record => record.vol);
    assert.equal(first.units, 'angstrom');
    assert.equal(single.atoms[0].x, 2 * scale);
    assert.equal(cube.atoms[0].x, 4);
    assert.equal(cube.units, 'bohr');
    const original = parseXyz(bohrTrajectory);
    for (const [i, atom] of first.atoms.entries()) {
      for (const axis of ['x', 'y', 'z']) assert.equal(atom[axis], original.atoms[i][axis] * scale);
    }
    assert.deepEqual(first.trajectory.frames, original.trajectory.frames.map(frame => frame.map(x => x * scale)));
  });
}

test('prompt receipts identify actual decisions, including a vector file that bypasses confirmation', async () => {
  const { controller } = createController({ parseXYZ: parseXyz, hasXyzBondCandidates: () => false,
    confirmUser: message => message.includes('trajectory.xyz') });
  const result = await controller.loadEmbeddedFiles([trajectoryFile, vectorFile, { ...trajectoryFile, name: 'keep.xyz' }],
    { units: 'prompt' });
  assert.equal(result.ok, true, JSON.stringify(result));
  assert.deepEqual(structuredClone(result.xyzUnits), [
    { name: 'trajectory.xyz', units: 'bohr', converted: true, prompted: true },
    { name: 'arrows.xyz', units: 'angstrom', converted: false, prompted: false },
    { name: 'keep.xyz', units: 'angstrom', converted: false, prompted: true },
  ]);
});

test('unit refusals preserve the workspace for replacement and append, even with valid files first', async () => {
  const existing = { name: 'original.xyz', vol: parseXyz(bohrTrajectory) };
  let parsed = 0;
  const { controller, getVolumes, events } = createController({
    volumes: [existing], parseXYZ: text => { parsed++; return parseXyz(text); },
  });
  const api = controller.getPublicEmbedApi();
  for (const units of ['au', null, false]) {
    const rejected = await api.loadFiles([trajectoryFile], { units });
    assert.equal(rejected.ok, false);
    assert.match(rejected.error, /units/);
    assert.equal(parsed, 0);
  }
  for (const clearFirst of [true, false]) {
    const result = await api.loadFiles([trajectoryFile, vectorFile], { clearFirst, units: 'bohr' });
    assert.equal(result.ok, false);
    assert.equal(result.loadedCount, 0);
    assert.match(result.error, /arrows\.xyz/);
    assert.deepEqual(getVolumes(), [existing]);
    assert.equal(getVolumes()[0], existing);
    assert.deepEqual(events, []);
  }
});

test('the legacy message keeps the prompt and the original receipt even if a units option is supplied', async () => {
  const prompts = [], messages = [];
  const { controller, getVolumes } = createController({
    parseXYZ: parseXyz, hasXyzBondCandidates: () => false, confirmUser: message => { prompts.push(message); return false; },
  });
  await controller.handleEmbeddedLoadMessage({
    data: { type: 'vibemol:load-files', options: { units: 'bohr' }, files: [trajectoryFile] },
    source: { postMessage: message => messages.push(structuredClone(message)) },
  });
  assert.equal(prompts.length, 1);
  assert.equal(getVolumes()[0].vol.atoms[0].x, 2);
  assert.deepEqual(messages, [{ type: 'vibemol:load-files:result', requestId: null,
    ok: true, loadedCount: 1, loadedNames: ['trajectory.xyz'] }]);
});
