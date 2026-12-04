import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { loadGlobalModule } from './load-global-module.mjs';

const { describe, resolve, matches, label } = loadGlobalModule('assets/app/js/results-model.js').VibeMolResultsModel;
const fixture = name => JSON.parse(readFileSync(new URL(`../fixtures/results/${name}.vibemol.json`, import.meta.url)));
const cyclopropene = fixture('cyclopropene_sa2cas43');
const water = fixture('water_rhf_ccpvdz');
const { atomicNumbers } = cyclopropene.structure;
const vectors = { atomicNumbers, sets: [] };
const relative = (quantity, actual, expected) => {
  assert.ok(Math.abs(actual - expected) <= Math.abs(expected) * 1e-12,
    JSON.stringify({ quantity, actual, expected }));
};

test('Results observables use the published CODATA conversions and whole-file vector scales', () => {
  const result = describe(cyclopropene, vectors);
  const transition = result.transitions.find(item => item.from === 0 && item.to === 1);
  const delta = cyclopropene.states[1].energy - cyclopropene.states[0].energy;
  relative('excitation energy in eV', transition.excitationEnergyEv, delta * 27.211386245988);
  // The spec's rounded hc is unsuitable for a 1e-12 relative comparison.
  relative('wavelength in nm', transition.wavelengthNm, 1239.8419843320026 / (delta * 27.211386245988));
  assert.equal(transition.oscillatorStrength.toFixed(6), '0.278215');
  assert.deepEqual(structuredClone(result.transitions.map(({ from, to }) => [from, to])), [[0, 1]]);
  const degenerate = { ...cyclopropene,
    states: cyclopropene.states.map(state => ({ ...state, energy: cyclopropene.states[0].energy })) };
  assert.equal(describe(degenerate, vectors).transitions[0].wavelengthNm, null);
  const magnitude = vector => Math.hypot(...vector);
  relative('forces', result.scales.forces,
    1 / Math.max(...cyclopropene.states.flatMap(state => state.gradient.map(magnitude))));
  relative('dipoles', result.scales.dipole, 1.5 / Math.max(...cyclopropene.states.map(state => magnitude(state.dipole))));
  relative('transition dipoles', result.scales.transitionDipole,
    2.4 / Math.max(...cyclopropene.transitions.filter(row => row.from !== row.to).map(row => magnitude(row.dipole))));
});

test('Results names, signs and directions are stable and their readbacks follow vector visibility', () => {
  const forces = resolve(cyclopropene, { quantity: 'forces', state: 1 });
  const transition = resolve(cyclopropene, { quantity: 'transitionDipole', from: 0, to: 1 });
  assert.equal(forces.name, 'S1 forces');
  assert.equal(forces.color, '#B22D73');
  assert.deepEqual(forces.atomicNumbers, atomicNumbers);
  assert.deepEqual(forces.values, cyclopropene.states[1].gradient.map(row => row.map(component => -component || 0)));
  assert.equal(transition.name, 'S0→S1 transition dipole');
  assert.equal(transition.anchor, 'centerOfMass');
  assert.equal(transition.heads, 'both');
  assert.equal(label({ index: 3, label: 'Named root' }), 'Named root');
  const matching = { ...forces, kind: 'atoms', visible: true };
  const readback = rows => structuredClone(describe(cyclopropene, { atomicNumbers, sets: rows }).states[1].vectors.forces);
  assert.deepEqual(readback([matching]), { name: 'S1 forces', exists: true, visible: true });
  assert.deepEqual(readback([{ ...matching, visible: false }]), { name: 'S1 forces', exists: true, visible: false });
  assert.deepEqual(readback([{ ...matching, values: forces.values.toReversed() }]),
    { name: 'S1 forces', exists: false, visible: false });
  assert.equal(matches(forces, matching, atomicNumbers.toReversed()), false);
  assert.equal(matches(forces, { ...transition, kind: 'arrow' }, atomicNumbers), false);
});

test('Results rejects invalid selections and charged state dipoles without changing source data', () => {
  const charged = { ...cyclopropene, structure: { ...cyclopropene.structure, charge: 1 } };
  const before = JSON.stringify(charged);
  const ground = water.states[0];
  const withoutGradient = { ...water, states: [{ index: ground.index, label: ground.label, energy: ground.energy }] };
  const cases = [
    [charged, { quantity: 'banana' }, 'quantity', 'invalid-params'],
    [charged, { quantity: ['forces'], state: 1 }, 'quantity', 'invalid-params'],
    [charged, { quantity: 'forces', state: 42 }, 'state', 'invalid-params'],
    [charged, { quantity: 'forces', state: 1, from: 0 }, 'from', 'invalid-params'],
    [charged, { quantity: 'transitionDipole', from: 1, to: 0 }, 'to', 'invalid-params'],
    [charged, { quantity: 'transitionDipole', from: 1, to: 1 }, 'to', 'invalid-params'],
    [charged, { quantity: 'dipole', state: 0 }, 'quantity', 'not-available'],
    [withoutGradient, { quantity: 'forces', state: ground.index }, 'quantity', 'invalid-params'],
  ];
  for (const [source, request, field, code] of cases) {
    assert.throws(() => resolve(source, request), { field, code }, JSON.stringify(request));
  }
  assert.equal(resolve(charged, { quantity: 'transitionDipole', from: 0, to: 1 }).heads, 'both');
  assert.equal(JSON.stringify(charged), before);
});
