import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { loadGlobalModules, evaluateInContext } from './load-global-module.mjs';

function setup(extraModules = []) {
  const ctx = loadGlobalModules(['assets/app/js/appearance-model.js', 'assets/app/js/appearance-looks.js',
    'assets/app/js/scene-graph.js', 'assets/app/js/scene-sources.js',
    'assets/app/js/structure.js', 'assets/app/js/parsers.js', ...extraModules, 'assets/app/js/results-format.js', 'assets/app/js/session-format.js', 'assets/app/js/measurements.js', 'assets/app/js/forte2-format.js','assets/app/js/calculations-model.js', 'assets/app/js/session.js'], { globals: { btoa, atob, structuredClone } });
  const fixture = evaluateInContext(ctx, `(() => {
    const graph = VibeMolSceneGraph.createSceneGraphController();
    const sources = VibeMolSceneSources.createSceneSources({ graph, hasGrid: v => !!v.data.length,
      getDefaults: () => ({}), getSceneKey: r => r._sceneGraphSceneKey,
      getSceneName: records => records[0].name, getSourceKind: r => r.vol.kind });
    const volume = (kind = 'cube') => ({ kind, title: 'Source', comment: '', units: 'angstrom', natoms: 2,
      atoms: [{id:'atom-1',Z:6,x:0,y:0,z:0},{id:'atom-2',Z:8,x:1.2,y:0,z:0}],
      bonds: [{id:'bond-1',a:'atom-1',b:'atom-2',order:2,kind:'normal',origin:'explicit',style:'covalent'}],
      annotations: {builder:{byAtomId:{'atom-1':{groupId:'group-3'}}}}, fragmentOps: [{opId:'op-1',addedAtomIds:['atom-1']}],
      nxyz:[2,1,1], origin:[0,0,0], axes:[[1,0,0],[0,1,0],[0,0,1]], data: new Float32Array([0.125,-0.25]), idx: () => 0 });
    const first = {name:'duplicate.cube',_sceneGraphSceneKey:'key-1',vol:volume()};
    const second = {name:'duplicate.cube',_sceneGraphSceneKey:'key-2',vol:volume()};
    sources.reconcile([first,second], {activeRecord:first,preferActiveRecord:true});
    const [one,two] = graph.getScenes();
    const layer = one.layers.find(graph.isCubeLikeLayer);
    layer.name = 'Edited name'; layer.iso = 0.014; layer.opacity = 0.35;
    layer.styleOverrides = { colors:false, opacity:true };
    Object.assign(two.layers.find(graph.isCubeLikeLayer), { autoIso:true, autoIsoEnabled:true, isoPending:true });
    layer.geometry = {renderer:true, circular:graph.getState()};
    const derived = graph.addArithmeticLayer(one, { name:'Difference', inputs:[{layerId:layer.id,coefficient:2}],
      cubeData:volume(), operation:'linear_combination' });
    graph.addArithmeticLayer(one, {name:'Absolute', inputs:[{layerId:derived.id,coefficient:1}],
      cubeData:volume(), operation:'abs'});
    const view = {projection:'orthographic',position:[1,2,3],up:[0,0,1],quaternion:[0,0,0,1],target:[0,0,0],
      contentPosition:[1,0,0],zoom:2,fov:45};
    return { graph, sources, records:[first,second], activeRecord:first, appVersion:'test', view,
      preset:{kind:'vibemol.preset',presetVersion:1,settings:{'molecule.style':'kit'}} };
  })()`);
  const capture = () => ctx.VibeMolSessionModule.capture(fixture);
  const format = ctx.VibeMolSessionFormat;
  return { ctx, fixture, capture, format };
}

test('legacy session layers and cached cube/Molden appearance restore and re-export the Tableau palette', async () => {
  const {ctx, fixture, capture, format} = setup();
  const old = {colorScheme:'classic',posColor:'#1f77b4',negColor:'#d62728',signFlip:false};
  const encoded = await format.encode(capture()), decoded = await format.decode(encoded);
  Object.assign(decoded.graph.scenes[0].layers.find(layer=>layer.kind==='cube'), old);
  Object.assign(decoded.graph.scenes[0].layers.find(layer=>layer.kind==='arithmetic'), old);
  decoded.sources[0].recordState._sceneGraphLayerState = {...old};
  decoded.sources[0].recordState._moldenSceneGraphLayerStateByMo = {0:{...old}};
  const restored = ctx.VibeMolSessionModule.hydrate(decoded);
  const states = [restored.graph.scenes[0].layers.find(layer=>layer.kind==='cube'),
    restored.graph.scenes[0].layers.find(layer=>layer.kind==='arithmetic'),
    restored.records[0]._sceneGraphLayerState, restored.records[0]._moldenSceneGraphLayerStateByMo[0]];
  for (const state of states) {
    assert.equal(state.colorScheme,'tableau');assert.equal(state.posColor,old.posColor);
    assert.equal(state.negColor,old.negColor);assert.equal(state.signFlip,false);
  }
  fixture.graph.restoreState(restored.graph);fixture.sources.restore(restored.sources);
  fixture.records = restored.records;fixture.activeRecord = restored.activeRecord;
  const saved = await format.decode(await format.encode(capture()));
  assert.equal(saved.sources[0].recordState._sceneGraphLayerState.colorScheme,'tableau');
  assert.equal(saved.sources[0].recordState._moldenSceneGraphLayerStateByMo[0].colorScheme,'tableau');
  assert.equal(saved.graph.scenes[0].layers.find(layer=>layer.kind==='cube').colorScheme,'tableau');
  assert.equal(decoded.sources[0].recordState._sceneGraphLayerState.colorScheme,'classic','source metadata is not mutated');
});

test('session round-trip preserves source identity, topology, graph recipes, appearance, and binary values', async () => {
  const {ctx, fixture, capture, format} = setup();
  const snapshot = capture();
  const text = await format.encode(snapshot);
  assert.equal(text.includes('renderer'), false);
  const decoded = await format.decode(text);
  assert.equal(decoded.sources.length, 2);
  assert.equal(decoded.sources[0].name, decoded.sources[1].name);
  assert.notEqual(decoded.sources[0].id, decoded.sources[1].id);
  assert.deepEqual(Array.from(decoded.sources[0].volume.data), [0.125,-0.25]);
  assert.equal(decoded.sources[0].volume.bonds[0].order, 2);
  assert.equal(decoded.sources[0].volume.annotations.builder.byAtomId['atom-1'].groupId, 'group-3');
  const restored = ctx.VibeMolSessionModule.hydrate(decoded);
  fixture.graph.restoreState(restored.graph);
  fixture.sources.restore(restored.sources);
  fixture.sources.reconcile(restored.records);
  const cubes = fixture.graph.getScenes()[0].layers.filter(fixture.graph.isCubeLikeLayer);
  assert.equal(cubes[0].name, 'Edited name');
  assert.equal(cubes[0].iso, 0.014);
  assert.equal(cubes[0].opacity, 0.35);
  assert.deepEqual(JSON.parse(JSON.stringify(cubes[0].styleOverrides)), { colors:false, opacity:true });
  assert.equal(cubes[0].isoPending, false);
  assert.equal(fixture.graph.getScenes()[1].layers.find(fixture.graph.isCubeLikeLayer).isoPending, true);
  assert.equal(cubes[2].inputs[0].layerId, cubes[1].id);
  assert.equal(cubes[0].record, restored.records[0]);
  assert.equal(cubes[0].cubeData, restored.records[0].vol);
  assert.equal(restored.records[0].vol.idx(1,0,0), 1);
  const ids = new Set(fixture.graph.getScenes().flatMap(scene => [scene.id,...scene.layers.map(layer => layer.id)]));
  const next = fixture.graph.addCubeLayer(fixture.graph.getScenes()[0], {cubeData:restored.records[0].vol});
  assert.equal(ids.has(next.id), false);

  // Older sessions have assigned values but no pending-state metadata.
  for (const scene of decoded.graph.scenes) for (const layer of scene.layers) delete layer.isoPending;
  const legacy = ctx.VibeMolSessionModule.hydrate(decoded);
  const legacyCube = legacy.graph.scenes[1].layers.find(fixture.graph.isCubeLikeLayer);
  assert.equal(!!legacyCube.isoPending, false);
  assert.equal(legacyCube.iso, decoded.graph.scenes[1].layers.find(fixture.graph.isCubeLikeLayer).iso);
});

test('the enclosed percentage is saved only when it is set', async () => {
  const { ctx, fixture, capture, format } = setup();
  const [cube, derived] = fixture.graph.getScenes()[0].layers.filter(fixture.graph.isCubeLikeLayer);
  Object.assign(cube, { autoIso: true, enclosedPercent: 97.5 });
  cube.record._sceneGraphLayerState = { iso: 0.014, enclosedPercent: undefined };
  derived.enclosedPercent = undefined;
  const text = await format.encode(capture());
  const saved = await format.decode(text), layers = saved.graph.scenes[0].layers.filter(fixture.graph.isCubeLikeLayer);
  assert.equal(layers[0].enclosedPercent, 97.5);
  assert.equal(text.match(/enclosedPercent/g).length, 1);
  const restored = ctx.VibeMolSessionModule.hydrate(saved);
  assert.deepEqual(structuredClone(restored.graph.scenes[0].layers.filter(fixture.graph.isCubeLikeLayer).map(layer => layer.enclosedPercent)),
    [97.5, undefined, undefined]);
  assert.equal(restored.appVersion, 'test');
  // Record states are not validated on opening, so the layer ignores a bad value.
  assert.equal(Object.hasOwn(ctx.VibeMolSceneGraph.createCubeAppearance({ enclosedPercent: 120 }), 'enclosedPercent'), false);
});

test('capture retains moved sources after original scene removal and never recreates deleted layers', async () => {
  const {ctx, fixture, capture, format} = setup();
  const [one,two] = fixture.graph.getScenes();
  const moved = one.layers.find(fixture.graph.isCubeLikeLayer);
  fixture.graph.moveCubeLayers([moved], two, 0);
  fixture.sources.reconcile([fixture.records[1]]);
  fixture.records = [fixture.records[1]];
  const deleted = two.layers.find(layer => layer.kind === 'cube' && layer.id !== moved.id);
  fixture.graph.removeLayer(deleted.id);
  const restored = ctx.VibeMolSessionModule.hydrate(await format.decode(await format.encode(capture())));
  assert.equal(restored.sources.length, 2);
  fixture.graph.restoreState(restored.graph);
  fixture.sources.restore(restored.sources);
  fixture.sources.reconcile(restored.records);
  assert.equal(fixture.graph.getScenes().length, 1);
  assert.equal(fixture.graph.getLayerById(moved.id).record.name, 'duplicate.cube');
  assert.equal(fixture.graph.getLayerById(deleted.id), null);
});

test('buffers are deduplicated and copied before asynchronous encoding yields', async () => {
  const {fixture, capture, format} = setup();
  const vol = fixture.records[0].vol;
  vol.isTwoComponent = true;
  vol.alphaRe = vol.data;
  vol.alphaIm = new Float32Array([0,1]); vol.betaRe = vol.alphaIm; vol.betaIm = vol.alphaIm;
  fixture.records[1].vol.data=vol.data;
  const writing = format.encode(capture());
  vol.data[0] = 9;
  const text = await writing;
  const restored = await format.decode(text);
  const saved = restored.sources[0].volume;
  assert.equal(saved.data[0], 0.125);
  assert.equal(saved.data, saved.alphaRe);
  assert.equal(saved.alphaIm, saved.betaRe);
  assert.equal(saved.data,restored.sources[1].volume.data);
});

test('retained session capture owns graph, record, preset and view metadata before encoding starts',async()=>{
  const {fixture,capture,format}=setup();
  fixture.records[0].pubchemMeta={cid:123};
  const snapshot=capture(),first=snapshot.graph.scenes[0],source=snapshot.sources[0];
  const before={name:first.name,target:snapshot.view.target[0],style:snapshot.preset.settings['molecule.style']};
  await Promise.resolve();
  fixture.graph.getScenes()[0].name='Changed live';fixture.view.target[0]=9;
  fixture.preset.settings['molecule.style']='other';fixture.records[0].pubchemMeta.cid=456;
  assert.deepEqual({name:first.name,target:snapshot.view.target[0],style:snapshot.preset.settings['molecule.style']},before);
  assert.equal(source.recordState.pubchemMeta.cid,123);
  source.volume.atoms[0].x=7;assert.equal(fixture.records[0].vol.atoms[0].x,0);
  const restored=await format.decode(await format.encode(snapshot));
  assert.equal(restored.sources[0].volume.atoms[0].x,7);assert.equal(restored.sources[0].recordState.pubchemMeta.cid,123);
});

test('AVAS session state survives hydration and rejects oversized or malformed selections', async () => {
  const {ctx, fixture, capture, format} = setup();
  fixture.records[0].calculations = ctx.VibeMolCalculationsModel.normalize({
    selections:[{id:'atom-1',shells:{'2p':['px']}}], options:{reference:'ROHF',ms:1.5,method:'separate',docc:3,uocc:3},
  });
  const decoded = await format.decode(await format.encode(capture()));
  const restored = ctx.VibeMolSessionModule.hydrate(decoded);
  assert.deepEqual(JSON.parse(JSON.stringify(restored.records[0].calculations)), JSON.parse(JSON.stringify(fixture.records[0].calculations)));
  for (const damage of [
    state => { state.selections[0].shells['2p']=['invalid']; },
    state => { state.selections=Array(2001).fill(state.selections[0]); },
    state => { state.planes=[['atom-1']]; },
    state => { state.options.sigma=Infinity; },
    state => { state.options.minao='x'.repeat(201); },
  ]) {
    const old=decoded.sources[0].recordState.calculations;
    decoded.sources[0].recordState.calculations=JSON.parse(JSON.stringify(old));
    damage(decoded.sources[0].recordState.calculations);
    assert.throws(()=>format.validate(decoded),/calculation/);
    decoded.sources[0].recordState.calculations=old;
  }
});

test('session import rejects damaged buffers and bad graph references before applying anything', async () => {
  const {ctx, fixture, capture, format} = setup();
  const text = await format.encode(capture());
  let applications = 0;
  const api = ctx.VibeMolSessionModule.createSessionController({getState:()=>fixture,applyState:()=>{applications++;}});
  for (const damage of [
    doc => { doc.sessionVersion = 999; },
    doc => { doc.buffers[0].checksum = 'bad'; },
    doc => { doc.buffers.pop(); },
    doc => { doc.sources[1].id = doc.sources[0].id; },
    doc => { doc.graph.scenes[0].layers.find(x=>x.kind==='cube').sourceId = 'missing'; },
    doc => { doc.graph.scenes[0].layers.find(x=>x.kind==='cube').isoPending = 'pending'; },
    ...[0, 99.5, '90', null].map(value => doc => { doc.graph.scenes[0].layers.find(x=>x.kind==='cube').enclosedPercent = value; }),
    doc => { doc.graph.scenes[0].layers.find(x=>x.kind==='cube').styleOverrides = {colors:'yes',opacity:false}; },
    doc => { const l = doc.graph.scenes[0].layers.find(x=>x.kind==='arithmetic'); l.inputs[0].layerId = l.id; },
    doc => { doc.sources[0].volume.nxyz = [999,1,1]; },
    doc => { doc.sources[0].volume.bonds[0].a = 'missing-atom'; },
  ]) {
    const bad = JSON.parse(text); damage(bad);
    await assert.rejects(api.importText(JSON.stringify(bad)), /session/i);
  }
  assert.equal(applications, 0);
  assert.equal(api.isOpening(), false);
  await assert.rejects(format.encode(capture(), {maxBytes:1}), /exceeds/);
  await assert.rejects(format.decode(text, {maxBytes:1}), /exceeds/);
});

test('Molden sessions omit cached grids and preserve deleted orbital entries through restoration', async () => {
  const {ctx, fixture, capture, format} = setup();
  const record = fixture.records[0];
  record.vol.kind = 'molden';
  record.vol.molden = {basis:{atomBlocks:[],aoCount:2},basisCount:2,moCount:2,
    mos:[{coefficients:new Float32Array([1,0])},{coefficients:new Float32Array([0,1])}]};
  record.moldenMoIndex = 1;
  fixture.graph.clearScenes(); fixture.sources.reset(); fixture.sources.reconcile(fixture.records);
  const scene = fixture.graph.getScenes()[0];
  const cubes = scene.layers.filter(fixture.graph.isCubeLikeLayer);
  fixture.graph.removeLayer(cubes[0].id);
  const saved = capture();
  assert.equal(saved.sources[0].volume.data.length, 0);
  const restored = ctx.VibeMolSessionModule.hydrate(await format.decode(await format.encode(saved)));
  fixture.graph.restoreState(restored.graph); fixture.sources.restore(restored.sources);
  fixture.sources.reconcile(restored.records);
  assert.equal(fixture.graph.getScenes()[0].layers.filter(fixture.graph.isCubeLikeLayer).length, 1);
  assert.equal(restored.records[0].vol.molden.mos[1].coefficients[1], 1);
  assert.equal(restored.records[0].vol.data.length, 0);
});

test('rehydrating an already typed structure retains MO coefficients and vibrational displacements', () => {
  const ctx = loadGlobalModules(['assets/app/js/structure.js']);
  const result = evaluateInContext(ctx, `(() => {
    const original = { nxyz:[0,0,0], data:new Float32Array(0),
      vibration:{modes:[{displacements:new Float32Array([0.1,0.2,0.3])}]},
      molden:{mos:[{coefficients:new Float32Array([1,-1])}]} };
    const first = VibeMolStructureCore.rehydrateClonedVolume(original);
    const second = VibeMolStructureCore.rehydrateClonedVolume(VibeMolStructureCore.cloneStructuredData(first));
    return {modes: second.vibration.modes[0].displacements, coefficients:second.molden.mos[0].coefficients};
  })()`);
  assert.equal(result.modes.constructor.name, 'Float32Array');
  assert.equal(result.modes.length, 3);
  assert.deepEqual(Array.from(result.coefficients), [1,-1]);
});

test('recovery reconciles a stale hidden selection with the visible focused molecule', async () => {
  const {ctx,fixture,capture,format}=setup();
  const [hidden,visible]=fixture.graph.getScenes(); hidden.visible=false;
  fixture.graph.setFocusedScene(visible.id);
  fixture.activeRecord=fixture.records[0]; // Legacy currentIndex can lag behind focus.
  const snapshot=capture();
  assert.match(snapshot.name,/2 scenes/);
  assert.equal(snapshot.activeSourceId,snapshot.graph.scenes[1].moleculeSourceId);
  fixture.records[1].measurements=ctx.VibeMolMeasurements.normalize({entries:[{type:'distance',atomIds:['atom-1','atom-2']}],units:'bohr',decimals:2});
  const decoded=await format.decode(await format.encode(capture()));
  decoded.graph.activeSceneId=hidden.id; decoded.graph.focusedSceneId=hidden.id;
  decoded.graph.activeLayerId=hidden.activeLayerId; decoded.graph.selectedLayerIds=[hidden.activeLayerId];
  decoded.activeSourceId=decoded.sources[0].id;
  decoded.name=hidden.name; // Older autosaves also stored this stale prompt title.
  assert.equal(ctx.VibeMolSessionModule.snapshotName(JSON.stringify(decoded)),`2 scenes · ${visible.name}`);
  assert.equal(ctx.VibeMolSessionModule.snapshotName('broken'),null);
  assert.equal(ctx.VibeMolSessionModule.snapshotName('{"graph":{}}'),null);
  const restored=ctx.VibeMolSessionModule.hydrate(decoded);
  assert.equal(restored.graph.focusedSceneId,visible.id);
  assert.equal(restored.graph.activeSceneId,visible.id);
  assert.equal(restored.activeRecord,restored.graph.scenes[1].moleculeRecord);
  assert.equal(restored.graph.scenes[0].visible,false);
  assert.equal(restored.activeRecord.measurements.entries.length,1);
  assert.equal(restored.activeRecord.measurements.units,'bohr');
  decoded.sources[1].recordState.measurements.decimals=99;
  assert.throws(()=>format.validate(decoded),/measurement/);
});

// A CAS pair is the sole array-valued calculation option; arbitrary arrays stay invalid.
test('CAS session pair round-trips while malformed pairs and unrelated arrays fail', async()=>{
 const {ctx,fixture,capture,format}=setup();
 fixture.records[0].calculations=ctx.VibeMolCalculationsModel.normalize({options:{method:'cas',cas:[8,6]}});
 const decoded=await format.decode(await format.encode(capture()));
 assert.deepEqual(JSON.parse(JSON.stringify(decoded.sources[0].recordState.calculations.options.cas)),[8,6]);
 const options=decoded.sources[0].recordState.calculations.options;
 for(const value of [[8], [8,6,2], ['8',6], [Infinity,6], null]){options.cas=value;assert.throws(()=>format.validate(decoded),/calculation parameter/);}
 options.cas=[8,6];options.other=[8,6];assert.throws(()=>format.validate(decoded),/calculation parameter/);
});


test('results metadata survives capture and restore in a version 2 session', async () => {
  const { ctx, fixture, capture, format } = setup();
  assert.equal(capture().sessionVersion, 1);
  const document = JSON.parse(readFileSync(new URL('../fixtures/results/valid/complete.json', import.meta.url), 'utf8'));
  const { volume } = ctx.VibeMolResultsFormat.toRecords(document);
  fixture.records[0].vol.results = volume.results;
  const snapshot = capture();
  assert.equal(snapshot.sessionVersion, 2);
  const encoded = await format.encode(snapshot);
  const decoded = await format.decode(encoded);
  const restored = ctx.VibeMolSessionModule.hydrate(decoded);
  assert.deepEqual(JSON.parse(JSON.stringify(restored.records[0].vol.results)), JSON.parse(JSON.stringify(volume.results)));
  const downgraded = await format.encode({ ...snapshot, sessionVersion: 1 });
  await assert.rejects(format.decode(downgraded), /results require session version 2/);
});

test('session version 3 stores the original document and rebuilds the report and orbital record', async () => {
  const modules = ['report', 'numerics', 'basis', 'shape', 'relations', 'containment', 'invariants', 'core']
    .map(part => `assets/app/js/results-v2-${part}.js`);
  const { ctx, fixture, format } = setup(modules);
  const document = JSON.parse(readFileSync(new URL('../fixtures/results/v2/documents/core.vibemol.json', import.meta.url)));
  document.extension = JSON.parse('{"$array":"an opaque producer key","__proto__":{"example":true}}');
  const { volume } = ctx.VibeMolResultsFormat.toRecords(document);
  volume.atoms.forEach((atom, index) => { atom.id = `atom-${index + 1}`; });
  volume.bonds = [];
  const record = { name: 'core.vibemol.json', vol: volume, _sceneGraphSceneKey: 'results-key', moldenMoIndex: 0 };
  const graph = ctx.VibeMolSceneGraph.createSceneGraphController();
  const sources = ctx.VibeMolSceneSources.createSceneSources({ graph, hasGrid: vol => !!vol.data.length,
    getDefaults: () => ({}), getSceneKey: item => item._sceneGraphSceneKey,
    getSceneName: records => records[0].name, getSourceKind: item => item.vol.kind });
  sources.reconcile([record], { activeRecord: record, preferActiveRecord: true });
  const snapshot = ctx.VibeMolSessionModule.capture({ ...fixture, graph, sources, records: [record], activeRecord: record });
  const text = await format.encode(snapshot);
  const encoded = JSON.parse(text);
  const payload = encoded.sources[0].volume;
  assert.equal(encoded.sessionVersion, 3);
  assert.deepEqual(payload.results, document);
  assert.equal(Object.hasOwn(payload, 'molden'), false);
  assert.equal(Object.hasOwn(payload, 'resultsDisplay'), false);
  const restored = ctx.VibeMolSessionModule.hydrate(await format.decode(text)).activeRecord.vol;
  assert.deepEqual(structuredClone(restored.results), document);
  assert.deepEqual(structuredClone(restored.molden), structuredClone(volume.molden));
  assert.deepEqual(structuredClone(restored.resultsDisplay), structuredClone(volume.resultsDisplay));
  await assert.rejects(format.decode(JSON.stringify({ ...encoded, sessionVersion: 2 })), /v2 results require session version 3/);
});

test('scene looks use canonical Structure-only overrides and survive session round trips', async () => {
  const { ctx, fixture, capture, format } = setup();
  const structure = scene => scene.layers.find(layer => layer.kind === 'molecule');
  const live = structure(fixture.graph.getScenes()[0]);
  const before = capture();
  assert.equal(Object.hasOwn(structure(before.graph.scenes[0]), 'sceneLook'), false);
  live.sceneLook = { settings: {} };
  assert.equal(Object.hasOwn(structure(capture().graph.scenes[0]), 'sceneLook'), false);
  const key = 'global.elementColorOverrides';
  live.sceneLook = { colorsRef: 'kit', settings: { [key]: { 1: '#aabbcc', 118: '#012345' } } };
  const snapshot = await format.decode(await format.encode(capture()));
  assert.equal(snapshot.sessionVersion, before.sessionVersion);
  const restored = ctx.VibeMolSessionModule.hydrate(snapshot);
  assert.deepEqual(JSON.parse(JSON.stringify(structure(restored.graph.scenes[0]).sceneLook)), live.sceneLook);
  assert.equal(Object.hasOwn(structure(restored.graph.scenes[1]), 'sceneLook'), false);
  const layer = structure(snapshot.graph.scenes[0]);
  for (const value of [null, {}, { colorsRef: 'unknown', settings: {} }, { styleRef: 'kit', settings: {} },
    { settings: { 'global.elementColors': 1 } }, { settings: { 'global.backgroundColor': '#000000' } },
    ...[{ 0: '#123456' }, { 119: '#123456' }, { '01': '#123456' }, { 6: '#ABCDEF' }, { 6: '#abc' }].map(map => ({ settings: { [key]: map } }))]) {
    layer.sceneLook = value;
    assert.throws(() => format.validate(snapshot), /invalid scene look/i);
  }
  delete layer.sceneLook;
  snapshot.graph.scenes[0].layers.find(l => l.kind === 'cube').sceneLook = live.sceneLook;
  assert.throws(() => format.validate(snapshot), /scene look requires a structure/i);
});

test('sceneStyle is a version-neutral sibling of stage-1 colours, joined only in memory', async () => {
  const { ctx, fixture, capture, format } = setup();
  const refs = ctx.VibeMolLooks.createReferenceController();
  const structure = scene => scene.layers.find(layer => layer.kind === 'molecule');
  const live = structure(fixture.graph.getScenes()[0]);
  const colors = { settings: { 'global.elementColorOverrides': { 6: '#00ff00' } } };
  live.sceneLook = colors;
  const before = capture();
  const style = { style: 'kit', atomScale: 0.8, bondScale: null };
  live.sceneLook = refs.patchSceneLook(colors, style);
  const saved = await format.decode(await format.encode(capture()));
  assert.equal(saved.sessionVersion, before.sessionVersion);
  const disk = structure(saved.graph.scenes[0]);
  assert.deepEqual(structuredClone(disk.sceneLook), colors);
  assert.deepEqual(Object.keys(disk.sceneStyle.settings).sort(), ['appearance.rendering', 'molecule.atomRadiusScale', 'molecule.style', 'surface.opacity']);
  disk.sceneStyle.future = 1;
  disk.sceneStyle.settings.future = { shape: 2 };
  const layer = structure(ctx.VibeMolSessionModule.hydrate(saved).graph.scenes[0]);
  assert.equal(Object.hasOwn(layer, 'sceneStyle'), false);
  assert.deepEqual(structuredClone(layer.sceneLook), structuredClone(live.sceneLook));
  for (const invalid of [0.59, 1.61, null, '1', true]) {
    disk.sceneStyle.settings['molecule.atomRadiusScale'] = invalid;
    assert.throws(() => format.validate(saved), /invalid scene look/i);
  }
  disk.sceneStyle.settings['molecule.atomRadiusScale'] = 0.8;
  saved.graph.scenes[0].layers.find(item => item.kind === 'cube').sceneStyle = disk.sceneStyle;
  assert.throws(() => format.validate(saved), /requires a structure/i);
  live.sceneLook = refs.patchSceneLook(undefined, style);
  assert.equal(Object.hasOwn(structure(capture().graph.scenes[0]), 'sceneLook'), false);

  // Surface colours stay out of the strict colour envelope, also without a style.
  live.sceneLook = refs.patchSceneLook(undefined, { colors: 'glass' });
  const colored = await format.decode(await format.encode(capture())), surfaceColors = structure(colored.graph.scenes[0]);
  assert.deepEqual(structuredClone(surfaceColors.sceneLook), { colorsRef: 'glass', settings: {} });
  assert.deepEqual(Object.keys(surfaceColors.sceneStyle.settings).sort(), ['surface.colorScheme', 'surface.negColor', 'surface.posColor']);
  assert.deepEqual(structuredClone(structure(ctx.VibeMolSessionModule.hydrate(colored).graph.scenes[0]).sceneLook), structuredClone(live.sceneLook));
});

test('a scene style from a built-in of a newer version keeps its copy and its reference', async () => {
  const { ctx, fixture, capture, format } = setup();
  const refs = ctx.VibeMolLooks.createReferenceController();
  const structure = scene => scene.layers.find(layer => layer.kind === 'molecule');
  const live = structure(fixture.graph.getScenes()[0]);
  live.sceneLook = refs.patchSceneLook(undefined, { style: 'kit' });
  const text = JSON.parse(await format.encode(capture()));
  const newer = { kind: 'builtin', id: 'later', name: 'Later' };
  structure(text.graph.scenes[0]).sceneStyle.styleRef = newer;
  const opened = structure(ctx.VibeMolSessionModule.hydrate(await format.decode(JSON.stringify(text))).graph.scenes[0]);
  assert.deepEqual(structuredClone(opened.sceneLook.styleRef), newer);
  assert.equal(refs.resolve(newer), null);
  const workspace = structuredClone(ctx.VibeMolLooks.builtins[0].settings);
  assert.equal(refs.resolveScene(workspace, opened.sceneLook)['molecule.style'], live.sceneLook.settings['molecule.style']);
  assert.equal(refs.patchSceneLook(opened.sceneLook, { atomScale: 0.8 }).styleRef.id, 'later');
  live.sceneLook = opened.sceneLook;
  assert.deepEqual(structuredClone(structure(capture().graph.scenes[0]).sceneStyle.styleRef), newer);
  assert.throws(() => refs.patchSceneLook(undefined, { style: 'later' }), /Unknown scene style/);
  for (const bad of [{ ...newer, id: 'user-1' }, { ...newer, kind: 'user' }, { ...newer, id: 'Not valid' }]) {
    structure(text.graph.scenes[0]).sceneStyle.styleRef = bad;
    await assert.rejects(format.decode(JSON.stringify(text)).then(format.validate), /invalid scene look/i);
  }
});
