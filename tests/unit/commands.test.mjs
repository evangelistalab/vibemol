import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { evaluateInContext, loadGlobalModules } from './load-global-module.mjs';

const scripts = ['assets/app/js/vectors-model.js', 'assets/app/js/command-registry.js', 'assets/app/js/commands.js'];
const inventory = JSON.parse(readFileSync(new URL('./fixtures/command-inventory.json', import.meta.url), 'utf8'));
const plain = value => structuredClone(value);
const success = value => ({ ok: true, value });

function fixture(targets = {}) {
  const host = loadGlobalModules(scripts, { globals: { structuredClone } });
  const calls = [];
  for (const [target, callback] of Object.entries(targets)) {
    const [namespace, method] = target.split('.');
    host[namespace] ??= {};
    host[namespace][method] = (...args) => {
      calls.push([target, args]);
      return callback(...args);
    };
  }
  return { commands: host.VibeMolCommands, host, calls };
}

test('the public namespaces and complete command inventory match their contracts', () => {
  const { commands, host } = fixture();
  assert.deepEqual(Object.keys(host.VibeMolCommandRegistry).sort(), ['createCommandRegistry', 'validateParams']);
  assert.deepEqual(Object.keys(commands).sort(), ['describe', 'kind', 'list', 'run', 'version']);
  assert.equal(inventory.length, 51);
  assert.deepEqual(inventory.map(row => row.id), inventory.map(row => row.id).sort());
  assert.deepEqual(plain(commands.list()), inventory);
  for (const descriptor of inventory) assert.deepEqual(plain(commands.describe(descriptor.id)), descriptor);
  assert.equal(commands.describe('app.unknown'), null);
});

test('every command declares an Undo class and only mutations can affect history', () => {
  const { commands } = fixture();
  for (const { id, undo, mutates } of commands.list()) {
    assert(['step', 'none', 'reset', 'navigate'].includes(undo), id);
    if (!mutates) assert.equal(undo, 'none', id);
    if (undo === 'navigate') assert(['history.undo', 'history.redo'].includes(id));
  }
});

test('History commands forward empty and populated states without turning an empty stack into an error', async () => {
  const state = { undo: 0, redo: 1, nextUndo: null, nextRedo: 'Preset' };
  const { commands } = fixture({
    'VibeMolHistory.undo': () => ({ label: null }),
    'VibeMolHistory.redo': () => ({ label: 'Preset' }),
    'VibeMolHistory.state': () => state,
  });
  assert.deepEqual(plain(await commands.run('history.undo')), success({ label: null }));
  assert.deepEqual(plain(await commands.run('history.redo')), success({ label: 'Preset' }));
  assert.deepEqual(plain(await commands.run('history.state')), success(state));
});

test('app.info reads both versions lazily', async () => {
  const { commands, host } = fixture();
  assert.equal(commands.kind, 'vibemol.commands');
  assert.equal(commands.version, 1);
  assert.equal((await commands.run('app.info')).error.code, 'not-available');
  host.VibeMolAssets = { version: '9.8.7' };
  assert.deepEqual(plain(await commands.run('app.info')), success({ appVersion: '9.8.7', commandVersion: 1 }));
});

const files = [{ name: 'water.xyz', base64: 'd2F0ZXI=' }];
const loadOptions = { clearFirst: false, newScenes: true };
const fileReceipt = { ok: true, loadedCount: 1, loadedNames: ['water.xyz'] };
const preset = { kind: 'vibemol.preset', settings: { 'global.showAxes': true } };
const importOptions = { mode: 'strict', applyBuilder: false };
const presetReceipt = { ok: true, applied: ['global.showAxes'], warnings: [] };
const entry = { mode: 'edit', tool: 'build' };
const context = { atoms: [{ id: 'oxygen', label: 'O1' }] };
const selection = { atomIds: ['oxygen'], indices: [0], count: 1 };
const emptySelection = { atomIds: [], indices: [], count: 0 };
const basis = { 8: [{ label: '2p' }] };
const state = { selections: [], options: { method: 'cas' } };
const forte2 = { avas: { arguments: { subspace: ['O(2p)'] } } };
const sessionReceipt = { ok: true, sourceCount: 1, sceneCount: 1 };

const forwarding = [
  ['view.setMode', { mode: 'measure' }, 'VibeMolOrbitals.setMode', [{ mode: 'measure' }],
    success({ mode: 'measure', surfacesSuppressed: true }), { mode: 'measure', surfacesSuppressed: true }],
  ['files.load', { files, options: loadOptions }, 'VibeMolEmbed.loadFiles', [files, loadOptions], fileReceipt, fileReceipt],
  ['session.export', { maxBytes: 1024 }, 'VibeMolSession.exportText', [{ maxBytes: 1024 }], 'session', 'session'],
  ['session.import', { text: 'session' }, 'VibeMolSession.importText', ['session'], sessionReceipt, sessionReceipt],
  ['structure.export', {}, 'VibeMolStructure.exportActiveText', [], 'structure', 'structure'],
  ['preset.export', { name: 'Look' }, 'VibeMolPreset.export', [{ name: 'Look' }], preset, preset],
  ['preset.import', { preset, options: importOptions }, 'VibeMolPreset.import', [preset, importOptions], presetReceipt, presetReceipt],
  ['edit.enter', { tool: 'build' }, 'VibeMolEdit.enter', [{ tool: 'build' }], success(entry), entry],
  ['edit.context', {}, 'VibeMolEdit.context', [], success(context), context],
  ['edit.getSelection', {}, 'VibeMolEdit.getSelection', [], success(selection), selection],
  ['edit.clearSelection', {}, 'VibeMolEdit.clearSelection', [], success(emptySelection), emptySelection],
  ['calculations.ready', {}, 'VibeMolCalculations.ready', [], basis, basis],
  ['calculations.state', {}, 'VibeMolCalculations.state', [], state, state],
  ['forte2.export', { avas: {} }, 'VibeMolForte2.export', [{ avas: {} }], success(forte2), forte2],
];

for (const [id, params, target, args, returned, expected] of forwarding) {
  test(`${id} forwards its arguments and maps the product result`, async () => {
    const { commands, calls } = fixture({ [target]: () => returned });
    assert.deepEqual(plain(await commands.run(id, params)), success(expected));
    assert.deepEqual(plain(calls), [[target, args]]);
  });
}

test('edit.setSelection passes the original resolver value and reports both refusal paths', async () => {
  const selector = { kind: 'labels', labels: ['O1'] };
  const options = { mode: 'add' };
  const resolved = Object.freeze({ atomIds: ['oxygen'] });
  const reason = { code: 'ELEMENT_ABSENT', message: 'Element is absent' };
  const refusal = { ok: false, error: reason };
  let resolveResult = success(resolved);
  let applyResult = success(selection);
  const { commands, calls } = fixture({
    'VibeMolEdit.resolveSelection': () => resolveResult,
    'VibeMolEdit.setSelection': value => {
      assert.equal(value, resolved);
      return applyResult;
    },
  });
  const run = async () => plain(await commands.run('edit.setSelection', { selector, options }));
  assert.deepEqual(await run(), success(selection));
  assert.deepEqual(plain(calls), [
    ['VibeMolEdit.resolveSelection', [selector]], ['VibeMolEdit.setSelection', [resolved, options]],
  ]);
  applyResult = refusal;
  assert.deepEqual(await run(), { ok: false, error: { code: 'rejected', message: reason.message, details: reason } });
  calls.length = 0;
  resolveResult = refusal;
  assert.equal((await run()).error.code, 'rejected');
  assert.deepEqual(plain(calls), [['VibeMolEdit.resolveSelection', [selector]]]);
});

test('calculations.selectShell forwards the toggle between two state reads', async () => {
  const params = { index: 0, shell: '2p' };
  let assigned = false;
  let accept = true;
  const { commands, calls } = fixture({
    'VibeMolCalculations.state': () => ({ selections: assigned ? [{ id: 'oxygen', shells: { '2p': 'all' } }] : [] }),
    'VibeMolCalculations.selectShell': () => { if (accept) assigned = !assigned; },
  });
  for (const expected of [true, false]) {
    calls.length = 0;
    assert.deepEqual(plain(await commands.run('calculations.selectShell', params)),
      success({ requested: params, applied: true, assigned: expected }));
    assert.deepEqual(plain(calls), [
      ['VibeMolCalculations.state', []], ['VibeMolCalculations.selectShell', [0, '2p']], ['VibeMolCalculations.state', []],
    ]);
  }
  accept = false;
  assert.equal((await commands.run('calculations.selectShell', params)).error.code, 'rejected');
});

test('calculations.configure forwards the patch and compares the applied options', async () => {
  let applied = { method: 'cas' };
  const params = { cas: [2, null], method: 'cas' };
  const { commands, calls } = fixture({
    'VibeMolCalculations.state': () => ({ options: applied }),
    'VibeMolCalculations.configure': patch => {
      if (patch.method === 'cas') applied = { ...applied, ...patch };
    },
  });
  assert.deepEqual(plain(await commands.run('calculations.configure', params)),
    success({ requested: params, applied: params }));
  assert.deepEqual(plain(calls), [
    ['VibeMolCalculations.state', []], ['VibeMolCalculations.configure', [params]], ['VibeMolCalculations.state', []],
  ]);
  const refused = await commands.run('calculations.configure', { method: 'cumulative' });
  assert.equal(refused.error.code, 'rejected');
  assert.deepEqual(plain(refused.error.details.differences), ['method']);
});

test('file and preset refusals preserve their product receipts', async () => {
  const fileFailure = { ok: false, error: 'One file failed', loadedCount: 1, loadedNames: ['water.xyz'] };
  const presetFailure = { ok: false, error: 'Preset declined' };
  const { commands } = fixture({
    'VibeMolEmbed.loadFiles': async () => fileFailure,
    'VibeMolPreset.import': () => presetFailure,
  });
  const load = await commands.run('files.load', { files });
  const imported = await commands.run('preset.import', { preset });
  assert.equal(load.error.code, 'rejected');
  assert.equal(imported.error.code, 'rejected');
  assert.deepEqual(plain(load.error.details), fileFailure);
  assert.deepEqual(plain(imported.error.details), presetFailure);
});

test('Step 3b product refusals retain their codes and field readbacks', async () => {
  for (const [code, expected] of [
    ['invalid-params','invalid-params'], ['not-available','not-available'],
    ['failed','failed'], ['APPLY_FAILED','failed'], ['UNREVIEWED','rejected'],
  ]) {
    const reason = { code, path:'origin', message:'Origin is required for point anchors' };
    const { commands, calls } = fixture({ 'VibeMolVectors.setArrow': () => ({ ok:false, error:reason }) });
    const params = { name:'dipole', color:'#B48833', vector:[1,0,0], scale:1, anchor:'point' };
    assert.deepEqual(plain(await commands.run('vectors.setArrow', params)),
      { ok:false, error:{ code:expected, message:reason.message, details:reason } });
    assert.deepEqual(plain(calls), [['VibeMolVectors.setArrow',[params]]]);
  }
});

test('Step 3b domain refusals preserve sibling validation and the legacy rejection behavior', async () => {
  const reason = { code:'invalid-params', path:'origin', message:'Invalid origin' };
  const { commands, calls } = fixture({
    'VibeMolVectors.setArrow': () => ({ ok:false, error:reason }),
    'VibeMolEdit.enter': () => ({ ok:false, error:reason }),
  });
  const invalid = await commands.run('vectors.setArrow', { name:'dipole', color:'#B48833', vector:[1,2] });
  assert.equal(invalid.error.code, 'invalid-params');
  assert.equal(invalid.error.details[0].path, '$.vector');
  assert.deepEqual(calls, []);
  const legacy = await commands.run('edit.enter');
  assert.equal(legacy.error.code, 'rejected');
  assert.deepEqual(plain(legacy.error.details), reason);
});

test('Step 3b hidden orbital surfaces retain the exact command error envelope', async () => {
  const message = "Orbital surfaces are hidden in Edit mode; call view.setMode('view') first.";
  const details = { mode: 'edit', surfacesSuppressed: true };
  const error = { code: 'not-available', message, details };
  const refusal = { ok: false, error: { ...error, path: 'surfaces' } };
  const { commands } = fixture({
    'VibeMolOrbitals.show': () => refusal,
    'VibeMolOrbitals.configure': () => refusal,
  });
  assert.deepEqual(plain(await commands.run('orbitals.show', { indices: [1] })), { ok: false, error });
  assert.deepEqual(plain(await commands.run('orbitals.configure', { iso: 0.04 })), { ok: false, error });
});

test('vector visibility commands use private dispatch and validate the optional selection', async () => {
  const { commands, host } = fixture();
  const calls = [];
  host.visibilityCallback = (...args) => {
    calls.push(args);
    return success({ sets: [] });
  };
  evaluateInContext(host, 'vmVectorDisplay.connect(visibilityCallback)');
  assert.equal(Object.hasOwn(host, 'vmVectorDisplay'), false);
  for (const [id, params, expected] of [
    ['vectors.hide', { names: ['forces'] }, false],
    ['vectors.show', {}, true],
  ]) {
    assert.deepEqual(plain(await commands.run(id, params)), success({ sets: [] }));
    assert.deepEqual(plain(calls.at(-1)), [params, expected]);
  }
  for (const params of [{ names: [] }, { names: 'forces' }, { names: [false] }, { visible: false }]) {
    assert.equal((await commands.run('vectors.hide', params)).error.code, 'invalid-params');
  }
  assert.equal(calls.length, 2);
});

test('results and vibration commands preserve readbacks and distinguish refused requests', async () => {
  const readback = { enabled: true, modeIndex: 1, playing: false, showArrows: true };
  const set = { mode: 1, arrows: true };
  const summary = { orbitalCount: 0, modeCount: 3 };
  const forces = { quantity: 'forces', state: 1 };
  const transition = { quantity: 'transitionDipole', from: 0, to: 1 };
  const collision = { code: 'invalid-params', path: 'name', message: 'a different vector set already has this name' };
  const unavailable = { code: 'not-available', path: 'vibrations', message: 'No vibrational modes' };
  const { commands, calls } = fixture({
    'VibeMolResults.describe': () => success(summary),
    'VibeMolResults.show': () => success(summary),
    'VibeMolResults.hide': () => ({ ok: false, error: collision }),
    'VibeMolResults.listVibrations': () => ({ ok: false, error: unavailable }),
    'VibeMolResults.setVibration': () => success(readback),
  });
  assert.deepEqual(plain(await commands.run('results.describe')), success(summary));
  assert.deepEqual(plain(await commands.run('results.show', forces)), success(summary));
  assert.deepEqual(plain(await commands.run('results.hide', transition)), {
    ok: false, error: { code: 'invalid-params', message: collision.message, details: collision },
  });
  for (const input of [{}, { quantity: 'energy' }, { quantity: 'forces', state: -1 }]) {
    assert.equal((await commands.run('results.show', input)).error.code, 'invalid-params', JSON.stringify(input));
  }
  assert.deepEqual(plain(await commands.run('vibrations.list')), {
    ok: false, error: { code: 'not-available', message: 'No vibrational modes', details: unavailable },
  });
  assert.deepEqual(plain(await commands.run('vibrations.set', set)), success(readback));
  for (const input of [{ mode: -1 }, { amplitude: 9 }, { speed: 0 }, { playing: 1 }, { arrows: 'true' }, { unknown: 1 }]) {
    assert.equal((await commands.run('vibrations.set', input)).error.code, 'invalid-params', JSON.stringify(input));
  }
  assert.deepEqual(plain(calls), [
    ['VibeMolResults.describe', [{}]],
    ['VibeMolResults.show', [forces]],
    ['VibeMolResults.hide', [transition]],
    ['VibeMolResults.listVibrations', [{}]],
    ['VibeMolResults.setVibration', [set]],
  ]);
});

const gapCases = [
  ['scene.list', 'VibeMolScenes.list', {}, { key: 'missing' }],
  ['looks.list', 'VibeMolAppearanceLooks.describe', {}, { settings: true }],
  ['figure.targets', 'VibeMolFigure.targets', {}, { ids: [] }],
  ['view.pose', 'VibeMolOrbitals.setPose', { position: [5, 0, 0], orbit: { azimuth: -360, elevation: 360 } },
    { orbit: { azimuth: -361, elevation: 0 } }],
  ['scene.activate', 'VibeMolScenes.activate', { key: 'a', solo: true }, { solo: true }],
  ['looks.apply', 'VibeMolAppearanceLooks.applyLook', { style: 'basic', colors: 'ink' }, { colors: [] }],
  ['figure.export', 'VibeMolFigure.export', { targets: [{ id: 'a', label: 'π' }], format: 'svg' }, { cols: 13 }],
  ['files.importExample', 'VibeMolEmbed.importExample', { id: 'sample-cube' }, { id: 'missing' }],
  ['files.importPubChem', 'VibeMolEmbed.importPubChem', { cid: 241, clearFirst: false }, { cid: 0 }],
  ['session.clear', 'VibeMolSession.clear', {}, { confirm: true }],
  ['orbitals.configureGrid', 'VibeMolOrbitals.configureGrid', { spacing: 0.12, padding: 8 }, { padding: 8.1 }],
  ['vibrations.reset', 'VibeMolResults.resetVibration', {}, { playing: false }],
];

for (const [id, target, valid, invalid] of gapCases) {
  test(id + ' validates its schema and preserves product outcomes', async () => {
    let response = success({ applied: true });
    const { commands, calls } = fixture({ [target]: () => response });
    assert.equal(commands.describe(id).target, target);
    assert.equal((await commands.run(id, invalid)).error.code, 'invalid-params');
    assert.equal(calls.length, 0);
    assert.deepEqual(plain(await commands.run(id, valid)), response);
    assert.deepEqual(plain(calls), [[target, [valid]]]);
    for (const code of ['invalid-params', 'not-available', 'failed', 'rejected']) {
      response = { ok: false, error: { code, message: 'refused', details: { reason: 'test' } } };
      assert.deepEqual(plain(await commands.run(id, valid)), response);
    }
    assert.equal((await fixture().commands.run(id, valid)).error.code, 'not-available');
  });
}
