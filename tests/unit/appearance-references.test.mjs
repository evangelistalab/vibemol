import test from 'node:test';
import assert from 'node:assert/strict';
import { loadGlobalModules } from './load-global-module.mjs';

const copy = value => JSON.parse(JSON.stringify(value));
function setup() {
  const { VibeMolLooks: L } = loadGlobalModules(['assets/app/js/appearance-model.js', 'assets/app/js/appearance-looks.js']);
  return { L, refs: L.createReferenceController(), look: id => L.builtins.find(look => look.id === id) };
}

test('every mixed baseline is pristine against its two references without changing either recipe', () => {
  const { L, refs } = setup(), originals = copy(L.builtins);
  for (const style of L.builtins) for (const colors of L.builtins) {
    refs.select(style, 'style');refs.select(colors, 'colors');
    const live = L.baseline(style.settings, colors.settings), state = refs.project(live);
    assert.equal(state.styleModified, false);assert.equal(state.colorsModified, false);
    assert.equal(state.label, style.id === colors.id ? style.name : `${style.name} style · ${colors.name} colors`);
    assert.ok(L.equal(state.baseline, live));assert.ok(L.styleEqual(live, style.settings));assert.ok(L.colorsEqual(live, colors.settings));
  }
  assert.deepEqual(copy(L.builtins), originals);
});

test('edits keep identity and flag the right axis including nested coloring and followTheme', () => {
  const { L, refs, look } = setup();refs.select(look('classic'));
  const original = copy(look('classic').settings);
  for (const edit of [live => { live['global.backgroundColor'] = '#123456'; },
    live => { live['appearance.rendering'].coloring.bondColor = '#123456'; },
    live => { live['appearance.rendering'].lighting.followTheme = true; }]) {
    const live = copy(original);edit(live);const state = refs.project(live);
    assert.equal(state.styleModified, false);assert.equal(state.colorsModified, true);
    assert.equal(state.colorsRef.id, 'classic');assert.equal(state.label, 'Classic');
  }
  const live = copy(original);live['molecule.feature.shadows'] = false;
  assert.equal(refs.project(live).styleModified, true);assert.equal(refs.project(live).colorsModified, false);
  assert.deepEqual(copy(refs.project(live).baseline), original);
});

test('user aliases stay selected by id; rename, deletion and null baselines preserve live settings', () => {
  const { L, refs, look } = setup();
  const saved = { ...copy(look('basic')), id: 'user-copy', name: 'QA Basic copy' };
  refs.setLibrary([saved]);refs.select(look('opal'), 'style');refs.select(saved, 'colors');
  const live = L.baseline(look('opal').settings, saved.settings), original = copy(live);
  assert.equal(refs.project(live).colorsRef.id, saved.id);
  assert.equal(refs.project(live).label, 'Opal style · QA Basic copy colors');
  refs.setLibrary([{ ...saved, name: 'Renamed' }]);assert.equal(refs.project(live).label, 'Opal style · Renamed colors');
  refs.remove(saved.id);assert.equal(refs.project(live).label, 'Opal style · Custom colors');
  live['global.backgroundColor'] = '#123456';assert.equal(refs.project(live).colorsModified, false);
  refs.restore({ styleRef: null, colorsRef: null });
  const state = refs.project(live);assert.equal(state.label, 'Custom');assert.equal(state.styleModified, false);
  assert.deepEqual(copy(state.baseline), copy(live));assert.equal(original['global.backgroundColor'], saved.settings['global.backgroundColor']);
});

test('portable references retain two user baselines and exact nulls without re-inference', () => {
  const { L, refs, look } = setup();
  const style = { ...copy(look('opal')), id: 'user-style', name: 'Personal style' };
  const colors = { ...copy(look('basic')), id: 'user-colors', name: 'Identical to Basic colors' };
  refs.setLibrary([style, colors]);refs.select(style, 'style');refs.select(colors, 'colors');
  const stored = refs.exportState(), restored = L.createReferenceController();restored.restore(copy(stored));
  assert.deepEqual(copy(restored.get()), copy(refs.get()));assert.equal(stored.looks.length, 2);
  const live = L.baseline(style.settings, colors.settings);
  assert.equal(restored.project(live).label, 'Personal style style · Identical to Basic colors colors');
  assert.equal(restored.project(live).colorsModified, false);
  restored.restore({ styleRef: null, colorsRef: null });assert.equal(restored.project(look('basic').settings).label, 'Custom');
  restored.restore({ styleRef: {kind:'user',id:'missing'}, colorsRef: {kind:'builtin',id:'nocturne'} });
  assert.equal(restored.get().styleRef, null);assert.equal(restored.project(live).label, 'Custom style · Nocturne colors');
});

test('legacy migration uses recorded style identity and deterministic color precedence only once', () => {
  const { L, refs, look } = setup();
  const live = L.baseline(look('opal').settings, look('classic').settings);
  refs.migrate(live, {...copy(look('opal')), settings: live});
  assert.deepEqual(copy(refs.get()), { styleRef:{kind:'builtin',id:'opal'}, colorsRef:{kind:'builtin',id:'classic'} });
  assert.equal(refs.project(live).styleModified, false);assert.equal(refs.project(live).colorsModified, false);
  refs.migrate(look('classic').settings, look('opal'));
  assert.equal(refs.get().styleRef.id, 'opal');assert.equal(refs.project(look('classic').settings).styleModified, true);
  const alias = {...copy(look('basic')), id:'user-basic', name:'Copy'};
  refs.setLibrary([alias]);refs.migrate(alias.settings, alias);
  assert.equal(refs.get().colorsRef.id, alias.id, 'recorded style wins a color tie');
  refs.migrate(alias.settings);
  assert.equal(refs.get().styleRef, null, 'duplicate styles are not guessed');
  assert.equal(refs.get().colorsRef.id, 'basic', 'built-ins precede identical user schemes');
  const custom = copy(alias.settings);custom['global.backgroundColor']='#123456';
  const alpha = {...alias,id:'user-alpha',name:'Alpha',settings:custom}, zeta = {...alpha,id:'user-zeta',name:'Zeta'};
  refs.setLibrary([zeta,alpha]);refs.migrate(custom);
  assert.equal(refs.get().colorsRef.id,'user-alpha');
  refs.project(look('opal').settings);assert.equal(refs.get().colorsRef.id,'user-alpha','projection never infers identity');
});

test('malformed reference metadata is rejected before restoration', () => {
  const { L, refs } = setup(), before = copy(refs.get());
  for (const value of [null, {}, {styleRef:{kind:'other',id:'basic'},colorsRef:null},
    {styleRef:null,colorsRef:{kind:'user',id:'../bad'}}, {styleRef:null,colorsRef:null,looks:[{id:'user-invalid'}]}]) {
    assert.throws(() => refs.restore(value));assert.deepEqual(copy(refs.get()),before);
  }
  assert.throws(() => L.normalizeReferenceState({styleRef:null,colorsRef:null,looks:[copy(L.builtins[0])]}));
});

test('a Structure inherits workspace settings and resolves schemes before explicit swatches', () => {
  const { refs, look } = setup();
  const workspace = copy(look('classic').settings);
  const overrides = 'global.elementColorOverrides', enabled = 'global.elementColors', rendering = 'appearance.rendering';
  workspace[overrides][6] = '#112233';
  workspace[enabled] = false;
  const original = copy(workspace);
  assert.equal(refs.resolveScene(workspace), workspace);
  const edit = (previous, color) => refs.patchSceneLook(previous, { elementColors: [{ Z: 6, color }] });
  const pin = edit(undefined, '#112233');
  assert.deepEqual(copy(pin), { settings: { [overrides]: { 6: '#112233' } } });
  assert.equal(refs.resolveScene(workspace, pin)[enabled], false);
  const scheme = refs.patchSceneLook(undefined, { colors: 'kit' });
  const local = refs.resolveScene(workspace, scheme);
  assert.deepEqual(copy(local[overrides]), copy(look('kit').settings[overrides]));
  assert.equal(local[enabled], true);
  assert.equal(local[rendering].coloring.palette, 'kit');
  assert.deepEqual(copy(local[rendering].geometry), workspace[rendering].geometry);
  assert.deepEqual(copy(local[rendering].lighting), workspace[rendering].lighting);
  assert.equal(local['global.backgroundColor'], workspace['global.backgroundColor']);
  const both = edit(scheme, '#00ff00');
  assert.equal(refs.resolveScene(workspace, both)[overrides][6], '#00ff00');
  assert.deepEqual(copy(edit(both, null)), copy(scheme));
  assert.equal(refs.patchSceneLook(scheme, { colors: null }), undefined);
  assert.equal(edit(pin, null), undefined);
  const masked = { settings: { [enabled]: false, [overrides]: { 6: '#00aa00' } } };
  const off = refs.resolveScene(look('toon').settings, masked);
  assert.equal(off[enabled], false);
  assert.equal(off[overrides][6], '#00aa00');
  assert.deepEqual(workspace, original);
  for (const settings of [{ 'global.backgroundColor': '#000000' }, { 'molecule.feature.fog': true },
    { 'lighting.fill': 2 }, { 'molecule.style': 'kit' },
    { [rendering]: { lighting: workspace[rendering].lighting } }, { [rendering]: { coloring: { ...local[rendering].coloring, exposure: 1 } } }]) {
    assert.throws(() => refs.resolveScene(workspace, { settings }), /Invalid scene/);
  }
});

test('a scene copies the whole style and inherits each size independently', () => {
  const { L, refs, look } = setup();
  const workspace = copy(look('basic').settings);
  const rendering = 'appearance.rendering', atom = 'molecule.atomRadiusScale', bond = 'molecule.bondRadiusScale';
  assert.equal(refs.resolveScene(workspace, { settings: { [atom]: 1 } })[atom], 1);
  assert.throws(() => refs.validateSceneLook({ settings: { [atom]: 1 } }, { stored: true }), /Invalid scene/);
  const saved = { ...copy(look('kit')), id: 'user-demo', name: 'Workshop' };
  saved.settings[bond] = 1.3;
  refs.setLibrary([saved]);
  for (const source of [...L.builtins, saved]) {
    const layer = refs.patchSceneLook(undefined, { style: source.id, atomScale: 0.6, elementColors: [{ Z: 6, color: '#00ff00' }] });
    const result = refs.resolveScene(workspace, layer);
    assert.equal(result[atom], 0.6);
    assert.equal(result[bond], source.settings[bond]);
    assert.equal(result['global.elementColorOverrides'][6], '#00ff00');
    assert.deepEqual(Object.keys(layer.settings[rendering]).sort(), ['effects', 'geometry', 'material', 'surfaceMaterial']);
    assert.equal(layer.settings['surface.opacity'], source.settings['surface.opacity']);
    for (const key of ['geometry', 'material', 'effects', 'surfaceMaterial']) {
      assert.deepEqual(copy(result[rendering][key]), copy(source.settings[rendering][key]));
      if (source.settings[rendering][key]) assert.notEqual(layer.settings[rendering][key], source.settings[rendering][key]);
    }
    for (const key of ['coloring', 'lighting']) {
      assert.deepEqual(result[rendering][key], workspace[rendering][key]);
    }
    const inherited = refs.patchSceneLook(layer, { style: null, bondScale: null });
    assert.deepEqual(copy(inherited.settings), { [atom]: 0.6, 'global.elementColorOverrides': { 6: '#00ff00' } });
    assert.equal(refs.resolveScene(workspace, inherited)[bond], workspace[bond]);
    const palette = refs.patchSceneLook(layer, { colors: 'toon' });
    assert.deepEqual(palette.settings[rendering], layer.settings[rendering]);
    assert.deepEqual(refs.resolveScene(workspace, palette)[rendering].coloring, look('toon').settings[rendering].coloring);
  }
  assert.throws(() => refs.patchSceneLook(undefined, { style: 'bad' }), /Unknown scene style/);
});

test('the surfaces of a scene follow its style and its colour scheme, each on its own', () => {
  const { L, refs, look } = setup();
  const pick = (source, keys) => Object.fromEntries(keys.map(key => [key, source[key]]));
  const glass = look('glass').settings, colors = L.surfaceGroups.colors, surfaces = ({ settings }) => copy(pick(settings, [...colors, 'surface.opacity'].filter(key => key in settings)));
  const style = refs.patchSceneLook(undefined, { style: 'glass' });
  assert.deepEqual(surfaces(style), { 'surface.opacity': 0.6 });
  const both = refs.patchSceneLook(style, { colors: 'glass' });
  assert.deepEqual(surfaces(both), copy(pick(glass, [...colors, 'surface.opacity'])));
  assert.deepEqual(surfaces(refs.patchSceneLook(both, { style: null })), copy(pick(glass, colors)));
  assert.deepEqual(surfaces(refs.patchSceneLook(both, { colors: null })), { 'surface.opacity': 0.6 });
  assert.deepEqual(surfaces(refs.patchSceneLook(both, { style: null, colors: null })), {});
  assert.deepEqual(surfaces(refs.patchSceneLook(undefined, { atomScale: 0.8, elementColors: [{ Z: 6, color: '#00ff00' }] })), {});

  // A style copied before 0.16 has no surface part, and stays valid.
  const old = copy(both);
  for (const key of [...colors, 'surface.opacity']) delete old.settings[key];
  delete old.settings['appearance.rendering'].surfaceMaterial;
  assert.deepEqual(surfaces(refs.validateSceneLook(old)), {});

  for (const change of [
    s => { delete s.settings['surface.posColor']; },
    s => { delete s.colorsRef; },
    s => { s.settings['surface.posColor'] = 'red'; },
    s => { s.settings['surface.opacity'] = 0; },
    s => { s.settings['appearance.rendering'].surfaceMaterial = { model: 'unknown' }; },
  ]) {
    const bad = copy(both);
    change(bad);
    assert.throws(() => refs.validateSceneLook(bad));
  }
  assert.throws(() => refs.validateSceneLook({ settings: { 'surface.opacity': 0.5 } }), /Invalid scene surface style/);
});
