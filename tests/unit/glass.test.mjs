import test from 'node:test';
import assert from 'node:assert/strict';
import { loadGlobalModules } from './load-global-module.mjs';

const { VibeMolAppearanceModel: model, VibeMolLooks: looks, VibeMolSceneGraph: sceneGraph } = loadGlobalModules([
  'assets/app/js/appearance-model.js', 'assets/app/js/appearance-looks.js', 'assets/app/js/scene-graph.js',
]).window;
const plain = value => JSON.parse(JSON.stringify(value));
const defaults = { softness: 0.26, strength: 0.52, gloss: 0.4, ring: -0.5, depthFade: 0 };
const look = id => looks.builtins.find(item => item.id === id).settings;

test('Glass is an optional, validated part of a physical material', () => {
  assert.deepEqual(plain(model.validateMaterial(model.material({ glass: {} })).glass), defaults);
  assert.deepEqual(plain(model.validateMaterial(model.material({ glass: { gloss: 1, unknown: 3 } })).glass), { ...defaults, gloss: 1 });
  // Other materials keep their exact saved form.
  for (const patch of [{}, { model: 'toon' }, { glass: null }]) assert.ok(!('glass' in model.validateMaterial(model.material(patch))));
  for (const glass of [[], 'yes', { softness: 0 }, { gloss: 2.1 }, { ring: '0' }, { depthFade: NaN }, { strength: -1 }]) {
    assert.throws(() => model.validateMaterial(model.material({ glass })), /Invalid Glass/);
  }
  // A reader that does not know Glass drops it and has a complete physical material.
  const { glass, ...older } = plain(look('glass')['appearance.rendering'].material);
  assert.ok(glass);
  assert.deepEqual(plain(model.validateMaterial(older)), older);
});

test('a Glass edit keeps its other settings, and another model replaces Glass', () => {
  const start = look('glass-shiny')['appearance.rendering'].material;
  const edited = model.patchMaterial(start, { glass: { gloss: 0.5 } });
  assert.deepEqual(plain(edited.glass), { ...plain(start.glass), gloss: 0.5 });
  assert.deepEqual(plain(model.patchMaterial(start, { tint: '#ff0000' }).glass), plain(start.glass));
  assert.ok(!('glass' in model.patchMaterial(start, { model: 'phong' })));
  assert.ok(!model.materialEqual(start, edited) && model.materialEqual(start, plain(start)));
  assert.ok(!model.materialEqual(start, { ...plain(start), glass: null }));
  // What the older reader would draw does not count while Glass does.
  assert.ok(model.materialEqual(start, { ...plain(start), roughness: 0.9 }));
  assert.deepEqual(plain(model.materialParameters(start).active), ['tint', 'glass']);
});

test('lobes have the full gloss and the molecule half of it, under one shared scene', () => {
  class Vector4 { constructor(...xyzw) { this.values = xyzw; } }
  class Color {
    constructor(value) { Object.assign(this, { value, r: 1, g: 1, b: 1 }); }
    clone() { return new Color(this.value); }
    multiply() { return this; }
    set(value) { this.value = value; return this; }
  }
  class MeshPhongMaterial { constructor(parameters) { Object.assign(this, parameters, { userData: {} }); } }
  const THREE = { Vector4, Color, MeshPhongMaterial };
  const glassScene = { vmGlassCentre: { value: 'centre' }, vmGlassFar: { value: 'far' } };
  const uniforms = options => {
    const material = model.createMaterial(THREE, look('glass')['appearance.rendering'].material, new Color('#334b80'), null, options);
    assert.equal(material.userData.vmGlass, true);
    const shader = { uniforms: {}, fragmentShader: 'void main() {\n#include <opaque_fragment>\n}' };
    material.onBeforeCompile(shader);
    assert.match(shader.fragmentShader, /#define VM_GLASS_COVER/);
    assert.equal(shader.fragmentShader.split('#include <opaque_fragment>').length, 2);
    assert.equal(shader.uniforms.vmGlassCentre, glassScene.vmGlassCentre);
    return shader.uniforms.vmGlass.value.values;
  };
  assert.deepEqual(uniforms({ lobe: true, glassScene }), [0.26, 0.52, 0.4, -0.5]);
  assert.deepEqual(uniforms({ glassScene }), [0.26, 0.52, 0.2, -0.5]);
});

test('both Glass looks set one finish, a slim molecule and a pair of colours per orbital', () => {
  for (const [id, scheme] of [['glass', 'orbital'], ['glass-shiny', 'orbital-bright']]) {
    const settings = look(id), palette = looks.surfaceColorSchemes[scheme];
    assert.equal(settings['surface.colorScheme'], scheme);
    assert.deepEqual([settings['surface.posColor'], settings['surface.negColor']], plain(palette.pairs[0]));
    assert.deepEqual([palette.pos, palette.neg], plain(palette.pairs[0]));
    assert.equal(new Set(palette.pairs.flat()).size, 2 * palette.pairs.length);
    assert.equal(settings['surface.opacity'], 0.6);
    assert.deepEqual(plain(looks.settings(settings)), plain(settings));
  }
});

test('the pair of an orbital is not an override of its palette', () => {
  const style = (scheme, index) => {
    const [pos, neg] = looks.surfaceColorSchemes[scheme].pairs[index];
    return { 'surface.opacity': 0.6, 'surface.colorScheme': scheme, 'surface.posColor': pos, 'surface.negColor': neg };
  };
  const base = style('orbital', 0);
  assert.equal(looks.surfaceOverrides(style('orbital', 3), base).colors, false);
  assert.equal(looks.surfaceOverrides(style('orbital-bright', 0), base).colors, true);
  assert.equal(looks.surfaceOverrides({ ...style('orbital', 3), 'surface.colorScheme': 'custom' }, base).colors, true);
  assert.equal(looks.surfaceOverrides(style('orbital', 3), base, { colors: true }).colors, true);
});

test('each new surface takes the least used pair and keeps it', () => {
  const graph = sceneGraph.createSceneGraphController();
  const { pairs } = looks.surfaceColorSchemes.orbital;
  const index = colors => pairs.findIndex(([pos, neg]) => pos === colors.posColor && neg === colors.negColor);
  const addTo = scene => {
    const style = { colorScheme: 'orbital' };
    return graph.addCubeLayer(scene, { ...style, ...graph.pickSurfaceColors(style) });
  };
  const [first, second] = ['A', 'B'].map(name => graph.addScene(graph.createScene({ name })));
  const layers = [first, first, second, first].map(addTo);
  // Every cube file is a scene of its own. The orbitals of several files still differ.
  assert.deepEqual(layers.map(index), [0, 1, 2, 3]);
  assert.equal(index(graph.pickSurfaceColors(layers[2])), 2, 'a surface keeps its pair');
  assert.equal(index(graph.pickSurfaceColors({ ...layers[2] })), 4, 'a surface that is not loaded has none');
  // A pair that its surface gave up is free again.
  layers[1].colorScheme = 'emory';
  assert.equal(graph.pickSurfaceColors(layers[1]), null, 'an ordinary palette has no pairs');
  assert.equal(index(graph.pickSurfaceColors(layers[1], 'orbital')), 1);
  assert.equal(index(addTo(second)), 1);
  // More orbitals than pairs: every pair is used before one repeats.
  const later = Array.from({ length: 2 * pairs.length - 4 }, () => index(addTo(first)));
  assert.deepEqual(later, [...pairs.keys(), ...pairs.keys()].slice(4));
});
