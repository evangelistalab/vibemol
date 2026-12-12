import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import test from 'node:test';

import { loadGlobalModules } from './load-global-module.mjs';
import { caseDocument, read } from './results-v2-fixtures.mjs';

const documents = new URL('../fixtures/results/v2/documents/', import.meta.url);
const load = name => JSON.parse(readFileSync(new URL(name + '.vibemol.json', documents)));
const modules = [
  'parsers', 'results-v2-report', 'results-v2-numerics',
  'results-v2-basis', 'results-v2-shape', 'results-v2-relations', 'results-v2-containment',
  'results-v2-invariants', 'results-v2-core', 'results-format', 'results-model',
].map(name => `assets/app/js/${name}.js`);
const { VibeMolResultsFormat: format, VibeMolResultsModel: model,
  VibeMolResultsNumerics: numerics, VibeMolResultsBasis: basis } = loadGlobalModules(modules, {
  globals: { atob, structuredClone },
});
const vectors = { sets: [], atomicNumbers: [] };

function describe(document) {
  const { volume } = format.toRecords(document);
  return model.describe(volume.resultsDisplay ?? volume.results, vectors);
}

function oscillatorCheck(description) {
  return description.report.checks.find(item => item.check === 'oscillator-strength');
}

test('reversing a v2 cyclopropene transition preserves excitation, wavelength and verified strength', () => {
  const document = load('forte2-cyclopropene-sa2');
  const forward = describe(document);
  const transition = document.transitions[0];
  [transition.from, transition.to] = [transition.to, transition.from];
  [transition.gap.from, transition.gap.to] = [transition.gap.to, transition.gap.from];
  const reverse = describe(document);
  const original = forward.transitions[0];
  const reversed = reverse.transitions[0];
  assert.ok(original.excitationEnergyEv > 0);
  assert.ok(original.wavelengthNm > 0);
  assert.equal(reversed.from, original.to);
  assert.equal(reversed.to, original.from);
  assert.equal(reversed.excitationEnergyEv, original.excitationEnergyEv);
  assert.equal(reversed.wavelengthNm, original.wavelengthNm);
  assert.equal(reversed.oscillatorStrength, original.oscillatorStrength);
  assert.equal(oscillatorCheck(forward).status, 'verified');
  assert.equal(oscillatorCheck(reverse).status, 'verified');
  assert.equal(Object.hasOwn(reversed, 'excitationEh'), false);
});

test('v2 uses an explicit or implicit strength gap and preserves a broken gap as null', () => {
  const document = load('forte2-cyclopropene-sa2');
  const transition = document.transitions[0];
  const named = describe(document);
  const excitation = named.transitions[0].excitationEnergyEv;
  const states = new Map(document.states.map(state => [state.index, state]));
  const from = states.get(transition.from);
  const to = states.get(transition.to);
  const gap = Math.abs(to.energies.find(record => record.id === transition.gap.to).value
    - from.energies.find(record => record.id === transition.gap.from).value);
  transition.gap = { value: gap, stage: transition.stage };
  assert.equal(describe(document).transitions[0].excitationEnergyEv, excitation);
  transition.gap = { from: 'not-in-the-file', to: 'reference' };
  const broken = describe(document);
  assert.equal(broken.transitions[0].gap, null);
  assert.equal(broken.transitions[0].excitationEnergyEv, null);
  assert.equal(broken.transitions[0].wavelengthNm, null);
  assert.equal(oscillatorCheck(broken).status, 'unverified');
  assert.equal(oscillatorCheck(broken).reason, 'missing-input');

  const simple = load('core');
  const [simpleTransition] = simple.transitions;
  const implicit = describe(simple);
  [simpleTransition.from, simpleTransition.to] = [simpleTransition.to, simpleTransition.from];
  const reverseImplicit = describe(simple);
  assert.ok(implicit.transitions[0].excitationEnergyEv > 0);
  assert.equal(reverseImplicit.transitions[0].excitationEnergyEv, implicit.transitions[0].excitationEnergyEv);
  assert.equal(reverseImplicit.transitions[0].wavelengthNm, implicit.transitions[0].wavelengthNm);
});

test('v1 keeps its signed transition display', () => {
  const document = JSON.parse(readFileSync(new URL('../fixtures/results/valid/complete.json', import.meta.url)));
  const transition = document.transitions[0];
  const forward = describe(document).transitions[0];
  assert.notEqual(forward.excitationEnergyEv, 0);
  [transition.from, transition.to] = [transition.to, transition.from];
  const reverse = describe(document).transitions[0];
  assert.equal(reverse.excitationEnergyEv, -forward.excitationEnergyEv);
  assert.equal(reverse.wavelengthNm, forward.wavelengthNm);
  assert.equal(Object.hasOwn(reverse, 'gap'), false);
});

for (const file of readdirSync(documents).filter(file => file.endsWith('.json')).sort()) {
  test(`build v2 records for ${file}`, () => {
    const document = JSON.parse(readFileSync(new URL(file, documents)));
    if (document.requires?.includes('ghost-centers') || document.structure?.ghost?.some(Boolean)) {
      assert.throws(() => format.toRecords(document), { code: 'unsupported-feature' });
      return;
    }
    const { volume, warnings } = format.toRecords(document);
    assert.deepEqual(volume.results, document);
    assert.notEqual(volume.results, document);
    const strict = structuredClone(format.check(document, { mode: 'interactive' }));
    assert.deepEqual(volume.resultsDisplay.report, strict);
    assert.deepEqual(structuredClone(warnings), strict.diagnostics);
    for (const orbital of volume.molden?.mos ?? []) {
      assert.equal(orbital.coefficients.length, orbital.surface.available ? volume.molden.basisCount : 0);
    }
  });
}

test('Results v2 reads state and ensemble spectra with full-precision occupations', () => {
  for (const name of ['forte2-h2-analysis', 'analysis']) {
    const document = load(name);
    const { volume } = format.toRecords(document);
    const expected = document.orbitals.spectra.map(row => ({ ...row, marks: {} }));
    assert.deepEqual(volume.resultsDisplay.spectra, expected, name);
    assert.deepEqual(structuredClone(describe(document).spectra), expected, name);
    const checks = volume.resultsDisplay.report.checks.filter(row => row.check === 'spectrum');
    assert.deepEqual(checks.map(({ status }) => status), expected.map(() => 'verified'), name);
  }
});

test('a rejected spectrum is omitted from Results and retains its diagnostic', () => {
  const document = caseDocument(read('cases/invalid-spectrum.json'));
  const description = describe(document);
  assert.deepEqual(structuredClone(description.spectra), []);
  const path = '$.orbitals.spectra[0]';
  assert.ok(description.report.rejected.some(row => row.path === path && row.code === 'invalid-spectrum'));
  assert.ok(description.report.diagnostics.some(row => row.path === path + '.occupations' && row.code === 'invalid-spectrum'));
});

test('an unverified spectrum keeps its occupations and marks the unavailable total', () => {
  const document = caseDocument(read('cases/analysis-reasons-rejected-sector.json'));
  const [record] = document.orbitals.spectra;
  assert.deepEqual(structuredClone(describe(document).spectra), [{
    ...record, marks: { occupations: { status: 'unverified', reason: 'missing-input' } },
  }]);
});

function coefficientRows(coefficients) {
  if (Array.isArray(coefficients)) return coefficients;
  const flat = numerics.readFloat64(numerics.decodeBase64(coefficients.data));
  const [rows, width] = coefficients.shape;
  return Array.from({ length: rows }, (_, row) => flat.slice(row * width, (row + 1) * width));
}

function compareRendererRecords(v2, name) {
  if (v2?.version !== 2 || !Array.isArray(v2.orbitals?.sets)) return 0;
  let volume;
  try {
    ({ volume } = format.toRecords(v2));
  } catch (error) {
    const first = format.check(v2).diagnostics.find(item => item.severity === 'error');
    // Section 14.2 makes a malformed envelope or required feature fatal.
    assert.equal(error.name, 'ResultsError', name);
    assert.ok(first && (['unsupported-version', 'unsupported-feature'].includes(first.code)
      || /^\$(?:$|\.(?:requires|structure|source|title|schema|units)\b)/.test(first.path)), { name, first });
    assert.deepEqual({ code: error.code, path: error.path }, { code: first.code, path: first.path }, name);
    return 0;
  }
  if (!volume.molden?.mos.some(orbital => orbital.surface.available)) return 0;
  const shells = v2.basis.shells;
  const conversion = new basis.AOConvention(shells, v2.basis.conventions);
  let compared = 0;
  for (const set of v2.orbitals.sets) {
    const available = volume.molden.mos.filter(item => item.set === set?.id && item.surface.available);
    if (!available.length) continue;
    const canonical = conversion.coefficients(coefficientRows(set.coefficients));
    const v1 = {
      schema: v2.schema, version: 1, title: v2.title, source: v2.source, units: v2.units,
      structure: v2.structure,
      basis: { shells, conventions: { sphericalOrder: 'cca', cartesianOrder: 'cca', primitives: 'normalized' } },
      orbitals: { sets: [{ spin: 'restricted', coefficients: canonical,
        energies: canonical.map(() => 0), occupations: canonical.map(() => 0) }] },
    };
    const old = format.toRecords(v1).volume.molden;
    assert.deepEqual(structuredClone(volume.molden.basis), structuredClone(old.basis), name);
    assert.deepEqual(structuredClone(volume.molden.angularFlags), structuredClone(old.angularFlags), name);
    assert.deepEqual(available.map(item => Array.from(item.coefficients)),
      old.mos.map(item => Array.from(item.coefficients)), name);
    compared++;
  }
  return compared;
}

test('renderable real sets from the corpus use the exact shipped v1 layout and Float32 coefficients', () => {
  let compared = 0;
  const corpus = new URL('../fixtures/results/v2/', import.meta.url);
  for (const directory of ['documents', 'cases']) {
    for (const file of readdirSync(new URL(directory + '/', corpus)).filter(file => file.endsWith('.json')).sort()) {
      const input = read(`${directory}/${file}`);
      compared += compareRendererRecords(directory === 'cases' ? caseDocument(input) : input, file);
    }
  }
  assert.ok(compared > 0);
  console.log(`[renderer equivalence] ${compared} real sets compared`);
});

test('declared-order axial d shells match v1 alongside a pure d shell', () => {
  const document = load('water-cartesian-axial');
  assert.ok(compareRendererRecords(document, 'original axial d shell') > 0);
  const cartesian = document.basis.shells.find(shell => shell.l === 2 && !shell.pure);
  assert.ok(cartesian);
  document.basis.shells.push({ ...cartesian, pure: true });
  for (const set of document.orbitals.sets) {
    set.coefficients = coefficientRows(set.coefficients).map(row => [...row, 0, 0, 0, 0, 0]);
  }
  delete document.checks;
  assert.ok(compareRendererRecords(document, 'pure and Cartesian d shells together') > 0);
  const angular = format.toRecords(document).volume.molden.basis.atomBlocks.flatMap(block => block.shells);
  assert.ok(angular.some(shell => shell.label === 'd' && shell.angularRepresentation === 'spherical'));
});

test('Results lists configuration orbital indices across sets in stored row order', () => {
  const h2 = load('forte2-h2-analysis');
  const unrestricted = caseDocument(read('cases/configurations-unrestricted.json'));
  const spinor = caseDocument(read('cases/configurations-spinor.json'));
  for (const [document, indices] of [
    [h2, [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]], [unrestricted, [6, 5]],
    [spinor, [3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14]],
  ]) {
    const expected = { ...document.states[0].configurations, orbitalIndices: indices, marks: {} };
    const result = describe(document);
    assert.deepEqual(structuredClone(result.states[0].configurations), expected, document.title);
    assert.equal(result.report.checks.find(check => check.check === 'configurations').status, 'verified');
  }
});

test('invalid configuration blocks leave their states in Results', () => {
  for (const name of ['invalid-configurations', 'configurations-weight-sum-mismatch']) {
    const document = caseDocument(read(`cases/${name}.json`));
    const description = describe(document);
    assert.equal(description.states[0].index, document.states[0].index);
    assert.equal(Object.hasOwn(description.states[0], 'configurations'), false);
    assert.ok(description.report.rejected.some(row => row.path === '$.states[0].configurations'
      && row.code === 'invalid-configurations'), name);
  }
});

test('Results keeps unverified configurations and attaches the missing-input mark', () => {
  const document = caseDocument(read('cases/analysis-reasons-rejected-sector.json'));
  assert.deepEqual(structuredClone(describe(document).states[0].configurations), {
    ...document.states[0].configurations, orbitalIndices: [1],
    marks: { configurations: { status: 'unverified', reason: 'missing-input' } },
  });
});

test('Results properties retain their values, owner conventions, origins and canonical row indices', () => {
  const water = load('forte2-water-analysis');
  const { properties } = structuredClone(describe(water));
  assert.deepEqual(properties.map(({ property, owner, shape, unit, values, origin }) =>
    ({ property, owner, shape, unit, values, origin })), [
    ...water.properties.entries.slice(0, 2).map(({ property, values }) =>
      ({ property, values, owner: 'atom', shape: ['N'], unit: 'e', origin: undefined })),
    { property: 'quadrupole.traceless', owner: 'state', shape: [3, 3], unit: 'e·bohr²',
      values: water.properties.entries[2].values, origin: [0, 0, 0] },
  ]);
  assert.ok(properties.every(row => row.convention && row.custom === false));
  water.properties.dipoleOrigin = [1, 2, 3];
  assert.deepEqual(structuredClone(describe(water).properties[2].origin), [1, 2, 3]);
  water.properties.entries[2].origin = [3, 2, 1];
  assert.deepEqual(structuredClone(describe(water).properties[2].origin), [3, 2, 1]);

  const h2 = load('forte2-h2-analysis');
  const entries = structuredClone(describe(h2).properties);
  assert.deepEqual(entries.map(({ owner }) => owner), ['state', 'orbital', 'orbital-pair', 'state', 'orbital', 'orbital-pair']);
  for (const [i, entry] of entries.entries()) {
    const original = h2.properties.entries[i];
    assert.deepEqual(entry.values, original.values);
    assert.deepEqual(entry.rows, original.rows);
    assert.deepEqual(entry.marks, {});
    assert.deepEqual(entry.orbitalIndices, original.rows.map(row => row + (i < 3 ? 1 : 11)));
  }
  const custom = caseDocument(read('cases/property-custom-orbital.json'));
  const last = structuredClone(describe(custom).properties.at(-1));
  assert.deepEqual(last, {
    ...custom.properties.entries.at(-1), ...custom.properties.definitions['x-orbital-weights'],
    orbitalIndices: [14, 12], marks: {}, custom: true,
  });
  const selection = caseDocument(read('cases/property-selection-score.json'));
  assert.deepEqual(structuredClone(describe(selection).properties.at(-1).orbitalIndices), [2, 1]);
});

test('Results decodes property typed buffers through the existing numeric reader', () => {
  const water = load('forte2-water-analysis');
  const tensor = water.properties.entries[2];
  const values = tensor.values;
  const bytes = Buffer.alloc(72);
  values.flat().forEach((number, index) => bytes.writeDoubleLE(number, 8 * index));
  tensor.values = { type: 'Float64Array', shape: [3, 3], data: bytes.toString('base64'), checksum: numerics.fnv1a(bytes) };
  const output = describe(water);
  assert.deepEqual(structuredClone(output.properties[2].values), values);
  assert.equal(output.report.checks.find(row => row.check === 'quadrupole').status, 'verified');
});

test('Results omits rejected or unknown properties and marks retained invariant failures', () => {
  for (const name of ['unknown-correlation-property', 'unknown-correlation-values']) {
    const mutated = describe(caseDocument(read(`cases/${name}.json`)));
    const base = describe(load('forte2-h2-analysis'));
    assert.deepEqual(structuredClone(mutated.properties), structuredClone(base.properties));
    assert.deepEqual(structuredClone(mutated.report.checks), structuredClone(base.report.checks));
    assert.deepEqual(mutated.report.diagnostics.map(row => row.code), ['unknown-property']);
  }
  for (const [name, index] of [['property-duplicate-rows', 2], ['property-duplicate-entry-reordered-rows', 6]]) {
    const document = caseDocument(read(`cases/${name}.json`));
    const entries = document.properties.entries.filter((_, i) => i !== index);
    const result = describe(document);
    assert.deepEqual(structuredClone(result.properties.map(row => row.values)), entries.map(row => row.values));
    assert.ok(result.report.rejected.some(row => row.path === `$.properties.entries[${index}]`));
  }
  const retained = describe(caseDocument(read('cases/correlation-bound-mismatch.json')));
  assert.equal(retained.properties.length, 6);
  assert.deepEqual(structuredClone(retained.properties.slice(0, 3).map(row => row.marks.values)),
    Array.from({ length: 3 }, () => ({ status: 'inconsistent', code: 'invalid-property' })));
  const charges = describe(caseDocument(read('cases/charge-sum-mismatch.json')));
  assert.deepEqual(structuredClone(charges.properties[0].marks.values), { status: 'inconsistent', code: 'charge-sum-mismatch' });
});
