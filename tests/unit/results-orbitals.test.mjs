import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import vm from 'node:vm';
import { loadGlobalModule } from './load-global-module.mjs';

const fixtures = new URL('../fixtures/', import.meta.url);
const app = readFileSync(new URL('../../assets/app/js/app.js', import.meta.url), 'utf8');
const { parseMolden } = loadGlobalModule('assets/app/js/parsers.js', {
  globals: { ATOM_SYMBOL_TO_Z: { H: 1, C: 6, NE: 10 } },
}).VibeMolParsers;
const { toRecords } = loadGlobalModule('assets/app/js/results-format.js', { globals: { structuredClone } }).VibeMolResultsFormat;

const { formatOrbitalSpinGlyph } = loadGlobalModule('src/components/VmListPopover.js').VibeMolListPopover;

function appFunction(name, dependencies = {}) {
  const start = app.indexOf(`  function ${name}(`);
  const end = app.indexOf('\n  }\n', start);
  assert.ok(start >= 0 && end > start, name);
  return vm.runInNewContext(`(${app.slice(start, end + 4)})`, dependencies);
}
const gridAxis = appFunction('buildMoldenAxisTables');
const count = appFunction('countMoldenShellFunctionCount');
const accumulate = appFunction('accumulateMoldenShellContribution');
const orbitalRows = appFunction('buildMoldenOrbitalItems', { formatOrbitalSpinGlyph });
const neonReference = JSON.parse(readFileSync(new URL('molden-g/molden_g_reference.json', fixtures), 'utf8'));

function source(name) {
  return readFileSync(new URL(`results/${name}.vibemol.json`, fixtures));
}

function results(doc) {
  const { volume } = toRecords(doc);
  assert.equal(volume.units, 'bohr');
  return volume;
}

function evaluate(volume, point, index) {
  const data = new Float32Array(1);
  const { molden } = volume;
  const coefficients = molden.mos[index].coefficients;
  let offset = 0;
  for (const block of molden.basis.atomBlocks) {
    const atom = volume.atoms[block.atomIndex];
    const axes = point.map((value, axis) => gridAxis(1, value, 0, atom['xyz'[axis]]));
    for (const shell of block.shells) {
      const flags = shell.angularRepresentation
        ? { ...molden.angularFlags, [shell.label]: shell.angularRepresentation }
        : molden.angularFlags;
      const end = offset + count(shell.label, flags);
      accumulate(data, [1, 1, 1], ...axes, shell, coefficients.subarray(offset, end), flags);
      offset = end;
    }
  }
  assert.equal(offset, coefficients.length);
  return data[0];
}

function fixedPoints() {
  let seed = 20261203;
  function coordinate() {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 2**32 * 8 - 4;
  }
  return Array.from({ length: 200 }, () => [coordinate(), coordinate(), coordinate()]);
}

function comparison(points, actual, expected, { moIndex, tolerance, sign }) {
  const errors = actual.map((value, i) => Math.abs(sign * value - expected[i]));
  const worst = errors.indexOf(Math.max(...errors));
  return {
    moIndex, sign, tolerance, maxError: errors[worst],
    point: points[worst], actual: actual[worst], expected: expected[worst],
  };
}

test('Cyclopropene results and Molden agree at 200 points for every orbital', () => {
  const doc = JSON.parse(source('cyclopropene_sa2cas43'));
  const actual = results(doc);
  const expected = parseMolden(readFileSync(new URL('../../python/tests/data/cyclopropene_sa2cas43.molden', import.meta.url), 'utf8'));
  assert.equal(actual.molden.basisCount, expected.molden.basisCount);
  assert.equal(actual.molden.moCount, expected.molden.moCount);
  const points = fixedPoints();
  const tolerance = 1e-7;
  const metadataTolerance = 1e-9;
  // Molden stores occupations rather than explicit orbital spaces. The
  // Orbitals table supplies the Core/Active/Virtual classification for this fixture.
  const expectedSpaces = Array.from(orbitalRows({ vol: expected }), row => row.orbitalClass);
  assert.deepEqual(doc.orbitals.sets.flatMap(set => set.spaces), expectedSpaces);
  const maxima = { energy: 0, occupation: 0, amplitude: 0 };
  const failures = [];
  for (let moIndex = 0; moIndex < actual.molden.moCount; moIndex++) {
    const samples = points.map(point => evaluate(actual, point, moIndex));
    const reference = points.map(point => evaluate(expected, point, moIndex));
    const sign = samples.reduce((sum, value, i) => sum + value * reference[i], 0) < 0 ? -1 : 1;
    const receipt = comparison(points, samples, reference, { moIndex, tolerance, sign });
    const actualMo = actual.molden.mos[moIndex];
    const expectedMo = expected.molden.mos[moIndex];
    maxima.amplitude = Math.max(maxima.amplitude, receipt.maxError);
    for (const key of ['energy', 'occupation']) {
      const difference = Math.abs(actualMo[key] - expectedMo[key]);
      maxima[key] = Math.max(maxima[key], difference);
      if (!(difference <= metadataTolerance)) {
        (receipt.metadataDifferences ||= {})[key] = { actual: actualMo[key], expected: expectedMo[key], difference };
      }
    }
    if (actualMo.symmetry !== expectedMo.symmetry) {
      (receipt.metadataDifferences ||= {}).symmetry = { actual: actualMo.symmetry, expected: expectedMo.symmetry };
    }
    console.log('[results-cyclopropene-mo] ' + JSON.stringify(receipt));
    if (receipt.maxError > tolerance || receipt.metadataDifferences) failures.push(receipt);
  }
  console.log('[results-cyclopropene-maxima] ' + JSON.stringify(maxima));
  assert.deepEqual(failures, []);
});

function compareNeon(volume, points, indices, values, representation) {
  assert.equal(points.length, 64);
  assert.equal(indices.length, values.length);
  const failures = [];
  let worst;
  for (const [row, moIndex] of indices.entries()) {
    const expected = values[row];
    assert.equal(expected.length, points.length);
    const actual = points.map(point => evaluate(volume, point, moIndex));
    const tolerance = 2e-6 * Math.max(...expected.map(Math.abs));
    const receipt = comparison(points, actual, expected, { moIndex, tolerance, sign: 1 });
    if (!worst || receipt.maxError > worst.maxError) worst = receipt;
    console.log('[results-neon-mo] ' + JSON.stringify({ representation, ...receipt }));
    if (!(receipt.maxError <= tolerance)) failures.push(receipt);
  }
  console.log('[results-neon-worst] ' + JSON.stringify({ representation, orbitals: indices.length, ...worst }));
  assert.deepEqual(failures, []);
}

test('Spherical neon results match the Forte2 evaluator at 64 points for every orbital', () => {
  const known = JSON.parse(readFileSync(new URL('results/ne_sph_qz_forte2.amplitudes.json', fixtures), 'utf8'));
  const input = source('ne_sph_qz_forte2');
  assert.equal(createHash('sha256').update(input).digest('hex'), known.resultsSha256);
  assert.deepEqual(known.pointsBohr, neonReference.points_bohr);
  const volume = results(JSON.parse(input));
  const indices = Array.from({ length: volume.molden.moCount }, (_, index) => index);
  compareNeon(volume, known.pointsBohr, indices, known.valuesByOrbital, 'spherical');
});

test('Cartesian neon results match the 64-point g reference', () => {
  const { mos, values } = neonReference.cartesian;
  const volume = results(JSON.parse(source('ne_cart_qz')));
  compareNeon(volume, neonReference.points_bohr, mos, values, 'cartesian');
});
