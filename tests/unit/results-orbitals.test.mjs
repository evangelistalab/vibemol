import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import vm from 'node:vm';
import { loadGlobalModule, loadGlobalModules } from './load-global-module.mjs';

const fixtures = new URL('../fixtures/', import.meta.url);
const app = readFileSync(new URL('../../assets/app/js/app.js', import.meta.url), 'utf8');
const { VibeMolParsers: { parseMolden }, VibeMolResultsFormat: { toRecords } } = loadGlobalModules(
  ['assets/app/js/parsers.js', 'assets/app/js/results-format.js'],
  { globals: { structuredClone, ATOM_SYMBOL_TO_Z: { H: 1, C: 6, O: 8, NE: 10 } } },
);

const { formatOrbitalSpinGlyph } = loadGlobalModule('src/components/VmListPopover.js').VibeMolListPopover;

const gridWindow = loadGlobalModule('assets/app/js/molden-grid.js');
function appFunction(name, dependencies = {}) {
  const start = app.indexOf(`  function ${name}(`);
  const end = app.indexOf('\n  }\n', start);
  assert.ok(start >= 0 && end > start, name);
  return vm.runInNewContext(`(${app.slice(start, end + 4)})`, { window: gridWindow, ...dependencies });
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
  // Keep the readers' float32 MO coefficients. Accumulate the sample in float64
  // to isolate their storage error from the separate rounding of rendered grids.
  const data = new Float64Array(1);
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

function compareNative(points, samples, reference, moIndex) {
  const expected = reference.valuesByOrbital[moIndex];
  const absoluteTerms = reference.absoluteTermsByOrbital[moIndex];
  assert.equal(samples.length, expected.length);
  assert.equal(samples.length, absoluteTerms.length);
  let worst = { ratio: -1 }, maxError = 0;
  for (const [index, actual] of samples.entries()) {
    const sumAbs = absoluteTerms[index];
    assert.ok(Number.isFinite(sumAbs) && sumAbs >= 0, { moIndex, index, sumAbs });
    const bound = 2**-23 * sumAbs + 1e-12;
    const error = Math.abs(actual - expected[index]);
    const ratio = error / bound;
    assert.ok(Number.isFinite(ratio), { moIndex, index, actual, expected: expected[index], bound });
    if (ratio > worst.ratio) {
      worst = { moIndex, point: points[index], actual, expected: expected[index], sumAbs, error, bound, ratio };
    }
    maxError = Math.max(maxError, error);
  }
  return { ...worst, maxError };
}

function readReference(stem, document) {
  const reference = JSON.parse(readFileSync(new URL(`results/${stem}.amplitudes.json`, fixtures)));
  assert.equal(createHash('sha256').update(document).digest('hex'), reference.resultsSha256);
  return reference;
}

test('Cyclopropene results and Molden agree at 200 points for every orbital', () => {
  const stem = 'cyclopropene_sa2cas43';
  const input = source(stem);
  const doc = JSON.parse(input);
  const actual = results(doc);
  const expected = parseMolden(readFileSync(new URL('../../python/tests/data/cyclopropene_sa2cas43.molden', import.meta.url), 'utf8'));
  assert.equal(actual.molden.basisCount, expected.molden.basisCount);
  assert.equal(actual.molden.moCount, expected.molden.moCount);
  const points = fixedPoints();
  const native = readReference(stem, input);
  assert.deepEqual(native.pointsBohr, points);
  assert.equal(native.valuesByOrbital.length, actual.molden.moCount);
  const tolerance = 1e-7;
  const metadataTolerance = 1e-9;
  // Molden stores occupations rather than explicit orbital spaces. The
  // Orbitals table supplies the Core/Active/Virtual classification for this fixture.
  const expectedSpaces = Array.from(orbitalRows({ vol: expected }), row => row.orbitalClass);
  assert.deepEqual(doc.orbitals.sets.flatMap(set => set.spaces), expectedSpaces);
  const maxima = { energy: 0, occupation: 0, amplitude: 0, nativeRatio: 0, nativeError: 0 };
  const failures = [];
  for (let moIndex = 0; moIndex < actual.molden.moCount; moIndex++) {
    const samples = points.map(point => evaluate(actual, point, moIndex));
    const reference = points.map(point => evaluate(expected, point, moIndex));
    const sign = samples.reduce((sum, value, i) => sum + value * reference[i], 0) < 0 ? -1 : 1;
    const receipt = comparison(points, samples, reference, { moIndex, tolerance, sign });
    receipt.native = compareNative(points, samples, native, moIndex);
    const actualMo = actual.molden.mos[moIndex];
    const expectedMo = expected.molden.mos[moIndex];
    maxima.amplitude = Math.max(maxima.amplitude, receipt.maxError);
    maxima.nativeRatio = Math.max(maxima.nativeRatio, receipt.native.ratio);
    maxima.nativeError = Math.max(maxima.nativeError, receipt.native.maxError);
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
    if (receipt.maxError > tolerance || receipt.native.ratio > 1 || receipt.metadataDifferences) failures.push(receipt);
  }
  console.log('[results-cyclopropene-maxima] ' + JSON.stringify(maxima));
  assert.deepEqual(failures, []);
});

function compareNeon(volume, reference, label) {
  const points = reference.pointsBohr;
  assert.deepEqual(points, neonReference.points_bohr);
  assert.equal(volume.molden.moCount, reference.valuesByOrbital.length);
  assert.equal(reference.valuesByOrbital.length, reference.absoluteTermsByOrbital.length);
  const failures = [];
  let worst;
  let maxError = 0;
  for (let moIndex = 0; moIndex < volume.molden.moCount; moIndex++) {
    const actual = points.map(point => evaluate(volume, point, moIndex));
    const receipt = compareNative(points, actual, reference, moIndex);
    if (!worst || receipt.ratio > worst.ratio) worst = receipt;
    maxError = Math.max(maxError, receipt.maxError);
    console.log('[results-neon-mo] ' + JSON.stringify({ label, ...receipt }));
    if (receipt.ratio > 1) failures.push(receipt);
  }
  console.log('[results-neon-worst] ' + JSON.stringify({ label, orbitals: volume.molden.moCount, ...worst, maxError }));
  assert.deepEqual(failures, []);
}

for (const [stem, label] of [
  ['ne_sph_qz_forte2', 'Forte2 spherical'],
  ['ne_cart_qz', 'PySCF Cartesian'],
  ['ne_sph_qz_psi4', 'Psi4 spherical'],
  ['ne_cart_qz_psi4', 'Psi4 Cartesian'],
]) {
  test(`${label} neon results match its native evaluator at 64 points for every orbital`, () => {
    const document = source(stem);
    compareNeon(results(JSON.parse(document)), readReference(stem, document), label);
  });
}

test('Psi4 water Molden and results match the same wavefunction', () => {
  const stem = 'water_rhf_ccpvdz_psi4';
  const document = source(stem);
  const molden = readFileSync(new URL(`results/${stem}.molden`, fixtures));
  const reference = readReference(stem, document);
  assert.equal(createHash('sha256').update(molden).digest('hex'), reference.moldenSha256);
  const points = reference.pointsBohr;
  assert.deepEqual(points, fixedPoints());
  const jsonVolume = results(JSON.parse(document));
  const moldenVolume = parseMolden(molden.toString('utf8'));
  assert.equal(jsonVolume.molden.basisCount, moldenVolume.molden.basisCount);
  assert.equal(jsonVolume.molden.moCount, moldenVolume.molden.moCount);
  assert.equal(jsonVolume.molden.moCount, reference.valuesByOrbital.length);
  const maxima = { resultsRatio: 0, moldenRatio: 0, amplitude: 0, energy: 0, occupation: 0 };
  const failures = [];
  for (const [index, left] of jsonVolume.molden.mos.entries()) {
    const right = moldenVolume.molden.mos[index];
    const exactSamples = points.map(point => evaluate(jsonVolume, point, index));
    const legacySamples = points.map(point => evaluate(moldenVolume, point, index));
    const resultsReceipt = compareNative(points, exactSamples, reference, index);
    const moldenReceipt = compareNative(points, legacySamples, reference, index);
    const sign = exactSamples.reduce((sum, value, i) => sum + value * legacySamples[i], 0) < 0 ? -1 : 1;
    const agreement = comparison(points, exactSamples, legacySamples, { moIndex: index, sign, tolerance: 1e-7 });
    maxima.resultsRatio = Math.max(maxima.resultsRatio, resultsReceipt.ratio);
    maxima.moldenRatio = Math.max(maxima.moldenRatio, moldenReceipt.ratio);
    maxima.amplitude = Math.max(maxima.amplitude, agreement.maxError);
    const energy = Math.abs(left.energy - right.energy);
    const occupation = Math.abs(left.occupation - right.occupation);
    maxima.energy = Math.max(maxima.energy, energy);
    maxima.occupation = Math.max(maxima.occupation, occupation);
    const symmetry = [left.symmetry, right.symmetry];
    const receipt = { resultsReceipt, moldenReceipt, agreement, energy, occupation, symmetry };
    console.log('[results-psi4-water] ' + JSON.stringify(receipt));
    if (resultsReceipt.ratio > 1 || moldenReceipt.ratio > 1 || agreement.maxError > 1e-7 ||
        energy > 1e-9 || occupation > 1e-9 || symmetry[0] !== symmetry[1]) failures.push(receipt);
  }
  console.log('[results-psi4-water-maxima] ' + JSON.stringify(maxima));
  assert.deepEqual(failures, []);
});
