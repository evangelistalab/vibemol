import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { loadavg } from 'node:os';
import test from 'node:test';
import { compileFunction } from 'node:vm';
import { REPO_ROOT, loadGlobalModules } from './load-global-module.mjs';
import '../../assets/app/js/molden-grid.js';

const grid = globalThis.VibeMolMoldenGrid;
const globals = { structuredClone, Float32Array, ATOM_SYMBOL_TO_Z: { H: 1, O: 8, NE: 10 } };
const { VibeMolParsers, VibeMolResultsFormat } = loadGlobalModules(
  ['assets/app/js/parsers.js', 'assets/app/js/results-format.js'], { globals });
const release = '50a5e0d2ffb7da86d4ee05313765fe16db18f1c4';
const original = execFileSync('git', ['show', release + ':assets/app/js/app.js'],
  { cwd: REPO_ROOT, encoding: 'utf8', maxBuffer: 8 * 1024 * 1024 });
function appFunction(name) {
  const start = original.indexOf('  function ' + name + '(');
  const end = original.indexOf('\n  }\n', start);
  assert.ok(start >= 0 && end > start, name);
  return original.slice(start, end + 4);
}

// Run the shipped arithmetic and indexing in this realm, including its
// Float32Array check, with a cache that always computes the requested grid.
const legacy = compileFunction([
  'const ANG_TO_BOHR = 1 / 0.529177210903, DEFAULT_ISO_VALUE = 0.02;',
  'const MOLDEN_GRID_MIN_AXIS = 36, MOLDEN_GRID_MAX_AXIS = 84, MOLDEN_GRID_MAX_TOTAL_POINTS = 360000;',
  'const MOLDEN_GRID_TARGET_STEP_ANG = 0.35, MOLDEN_GRID_PADDING_ANG = 3;',
  'const orbitalGridStore = { get: (record, key, build) => build() };',
  'const getMoldenGridSettings = () => ({ stepAng: 0.35, paddingAng: 3 });',
  'const buildMoldenAtomSignature = () => "";',
  ...['asFiniteNumber', 'normalizeMoldenGridStepAng', 'normalizeMoldenGridPaddingAng', 'buildMoldenGridSpec',
    'buildMoldenAxisTables', 'countMoldenShellFunctionCount', 'accumulateMoldenShellContribution',
    'evaluateMoldenGrid'].map(appFunction),
  'return { buildMoldenGridSpec, evaluateMoldenGrid };',
].join('\n'), ['atomUnitsToAng'])(atomUnitsToAng);

function atomUnitsToAng(vol, atom) {
  const scale = vol.units === 'angstrom' ? 1 : 0.529177210903;
  return {
    x: atom.x * scale, y: atom.y * scale, z: atom.z * scale,
    multiplyScalar(k) { return { x: this.x * k, y: this.y * k, z: this.z * k }; },
  };
}

function randomSequence(seed) {
  return () => {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 2 ** 32;
  };
}

// Inspect the actual private preparation and envelope without adding a test API.
const kernel = readFileSync(new URL('../../assets/app/js/molden-grid.js', import.meta.url), 'utf8');
const inspect = {};
compileFunction(kernel.replace('  global.VibeMolMoldenGrid =', '  inspect.prepareShell = prepareShell; inspect.shellEnvelope = shellEnvelope;\n$&'),
  ['window', 'inspect'])({}, inspect);

const components = { s: 1, p: 3, sp: 4, d5: 5, d6: 6, f7: 7, f10: 10, g9: 9, g15: 15 };
function sampleShell(type, random, count) {
  const label = type.replace(/\d+$/, '');
  const angularFlags = { [label]: ['d5', 'f7', 'g9'].includes(type) ? 'spherical' : 'cartesian' };
  const primitives = Array.from({ length: count }, () => ({
    exponent: 10 ** (random() * 3 - 1.5),
    coefficients: Array.from({ length: label === 'sp' ? 2 : 1 }, () => random() * 2 - 1),
  }));
  const coefficients = Float32Array.from({ length: components[type] }, () => random() * 2 - 1);
  return { shell: { label, primitives }, coefficients, angularFlags };
}

function checkBound({ shell, coefficients, angularFlags }, point, label) {
  const axes = point.map(v => ({ coord: [v], sq: [v * v] }));
  const { primitiveMeta, coeffs, degree } = inspect.prepareShell(shell, coefficients, angularFlags, axes, 0);
  const bound = inspect.shellEnvelope(primitiveMeta, coeffs, degree).valueAt(Math.hypot(...point));
  const data = new Float64Array(1);
  grid.accumulateShell(data, [1, 1, 1], ...axes, shell, coefficients, angularFlags);
  assert.ok(Math.abs(data[0]) <= bound,
    JSON.stringify({ label, point, shell, coefficients, actual: data[0], bound }));
}

test('the analytic radial envelope bounds each shell contribution', () => {
  const random = randomSequence(20261218);
  for (const [type, count] of Object.entries(components)) {
    for (let i = 0; i < 1024; i++) {
      const input = sampleShell(type, random, 1 + i % 4);
      const { shell, coefficients, angularFlags } = input;
      assert.equal(grid.countShellFunctions(shell.label, angularFlags), count);
      if (i % 3 === 0) coefficients.fill(0)[i % count] = 1;
      const alpha = Math.min(...shell.primitives.map(p => p.exponent));
      const point = Array.from({ length: 3 }, () => (random() - 0.5) * 8 / Math.sqrt(alpha));
      checkBound(input, point, { type, i });
    }
  }
});

test('the analytic radial envelope covers one-primitive equality on s, axial p and spherical d0', () => {
  const primitive = { exponent: 2.6286074222182494, coefficients: [-0.8808771725744009] };
  const check = (type, weights, point) => {
    const input = { shell: { label: type, primitives: [primitive] },
      coefficients: Float32Array.from(weights), angularFlags: { d: 'spherical' } };
    checkBound(input, point, { type, weights });
  };
  check('s', [0.3964565396308899], [0.7305019928605528, 0.717161139805152, -1.0359248419334868]);
  for (const distance of [-2.5, -1, 1, 1.125]) {
    check('s', [1], [distance, 0, 0]);
    for (let i = 0; i < 3; i++) {
      const direction = [0, 0, 0];
      direction[i] = 1;
      check('p', direction, direction.map(x => x * distance));
    }
    check('d', [1, 0, 0, 0, 0], [0, 0, distance]);
  }
});

// Pin the tested Part A kernel independently from the optimized row loop.
const partASource = execFileSync('git', ['show', '6fda748a4ff8488ed850d66392ffc57769880d87:assets/app/js/molden-grid.js'],
  { cwd: REPO_ROOT, encoding: 'utf8' });
const partAWindow = {};
compileFunction(partASource, ['window'])(partAWindow);
const partA = partAWindow.VibeMolMoldenGrid;

function differences(before, after, report) {
  assert.equal(before.length, after.length);
  for (let i = 0; i < before.length; i++) {
    if (!Object.is(before[i], after[i])) {
      if (before[i] === 0 && after[i] === 0) report.signedZeros++;
      report.differing++;
      report.maxError = Math.max(report.maxError, Math.abs(before[i] - after[i]));
    }
  }
  report.points += before.length;
}

test('all row polynomials agree with the Part A kernel for screened and unscreened shells', () => {
  const random = randomSequence(12345);
  for (const type of Object.keys(components)) {
    for (const tau of [0, 1e-8]) {
      const report = { type, tau, load: loadavg()[0], points: 0, differing: 0, signedZeros: 0, maxError: 0 };
      for (let n = 0; n < 16; n++) {
        const { shell, coefficients, angularFlags } = sampleShell(type, random, 1 + n % 4);
        const request = { tau, coefficients, angularFlags,
          atomBlocks: [{ atomIndex: 0, shells: [shell] }],
          centers: [Array.from({ length: 3 }, () => random() * 4 - 2)],
          nxyz: [17, 19, 23], origin: [-6, -6.5, -7], stepBohr: 0.7 };
        assert.equal(grid.estimateWork(request), partA.estimateWork(request));
        differences(partA.evaluate(request), grid.evaluate(request), report);
      }
      console.log('[grid rows]', JSON.stringify(report));
      assert.ok(report.maxError <= 1e-7, JSON.stringify(report));
    }
  }
});


const fixtures = [
  'molden-g/ne_cart_qz.molden', 'molden-g/ne_sph_qz_forte2.molden',
  'results/ne_cart_qz.vibemol.json', 'results/ne_sph_qz_forte2.vibemol.json',
  'results/ne_cart_qz_psi4.vibemol.json', 'results/ne_sph_qz_psi4.vibemol.json',
  'results/water_lattice_5x4x3.molden',
];

function loadFixture(file) {
  const text = readFileSync(new URL('../fixtures/' + file, import.meta.url), 'utf8');
  return file.endsWith('.molden') ? VibeMolParsers.parseMolden(text) :
    VibeMolResultsFormat.toRecords(JSON.parse(text)).volume;
}

function gridInputs(vol) {
  const { origin, stepBohr, nxyz } = legacy.buildMoldenGridSpec(vol);
  const centers = vol.atoms.map(atom => {
    const { x, y, z } = atomUnitsToAng(vol, atom).multiplyScalar(1 / 0.529177210903);
    return [x, y, z];
  });
  return { origin, stepBohr, nxyz, centers, atomBlocks: vol.molden.basis.atomBlocks, angularFlags: vol.molden.angularFlags };
}

test('screening limits absolute error and unscreened bytes match 0.10.32 except for the sign of zero', () => {
  const thresholds = [-0.02, -0.0001, 0.0001, 0.02];
  for (const file of fixtures) {
    const vol = loadFixture(file);
    const inputs = gridInputs(vol);
    const evidence = { file, load: loadavg()[0], nxyz: inputs.nxyz, orbitals: vol.molden.mos.length,
      maxError: 0, crossings: [0, 0, 0, 0], thresholds, crossingPoints: [], minWork: Infinity };
    const fullDiff = { points: 0, differing: 0, signedZeros: 0, maxError: 0 };
    const screenedDiff = { points: 0, differing: 0, signedZeros: 0, maxError: 0 };
    if (file.includes('lattice')) {
      assert.equal(vol.atoms.length, 180);
      assert.equal(vol.molden.basisCount, 1440);
      assert.equal(vol.molden.mos.length, 4);
    }
    for (const [moIndex, mo] of vol.molden.mos.entries()) {
      const request = { ...inputs, moIndex, coefficients: mo.coefficients };
      const baseline = legacy.evaluateMoldenGrid({ vol }, moIndex);
      assert.deepEqual([...baseline.nxyz], inputs.nxyz);
      const full = grid.evaluate({ ...request, tau: 0 });
      const referenceFull = partA.evaluate({ ...request, tau: 0 });
      // Compare the running evaluator directly with the release as 32-bit
      // words. The only allowed change is the sign bit of two zero values.
      const releasedWords = new Uint32Array(baseline.data.buffer);
      const actualWords = new Uint32Array(full.buffer);
      assert.equal(actualWords.length, releasedWords.length);
      for (let i = 0; i < actualWords.length; i++) {
        if (releasedWords[i] !== actualWords[i]) {
          assert.ok(baseline.data[i] === 0 && full[i] === 0,
            JSON.stringify({ file, mo: moIndex + 1, i, expected: releasedWords[i], actual: actualWords[i] }));
        }
      }
      differences(referenceFull, full, fullDiff);
      // The release-to-Part A check is byte-exact. The row loop hoists
      // primitive factors, which can change the sign of underflowed zeros.
      assert.ok(Buffer.from(referenceFull.buffer).equals(Buffer.from(baseline.data.buffer)), file + ' MO ' + (moIndex + 1));
      const screened = grid.evaluate({ ...request, tau: 1e-8 });
      differences(partA.evaluate(request), screened, screenedDiff);
      const pairs = grid.estimateWork(request);
      assert.equal(pairs, partA.estimateWork(request));
      if (file.includes('lattice')) (evidence.shellPointPairs ??= []).push(pairs);
      evidence.minWork = Math.min(evidence.minWork, pairs);
      assert.ok(pairs > 0 && pairs <= grid.estimateWork({ ...request, tau: 0 }));
      for (let i = 0; i < full.length; i++) {
        const a = full[i], b = screened[i];
        if (a === b) continue;
        evidence.maxError = Math.max(evidence.maxError, Math.abs(a - b));
        for (let k = 0; k < thresholds.length; k++) {
          const threshold = thresholds[k];
          if ((a >= threshold) !== (b >= threshold)) {
            evidence.crossings[k]++;
            evidence.crossingPoints.push({ mo: moIndex + 1, index: i, threshold, full: a, screened: b,
              distance: Math.abs(a - threshold), screenedDistance: Math.abs(b - threshold) });
          }
        }
      }
    }
    console.log('[grid accuracy]', JSON.stringify({ ...evidence, fullDiff, screenedDiff }));
    assert.equal(fullDiff.differing, fullDiff.signedZeros, JSON.stringify(fullDiff));
    assert.ok(fullDiff.maxError <= 1e-7, JSON.stringify(fullDiff));
    assert.ok(screenedDiff.maxError <= 1e-7, JSON.stringify(screenedDiff));
    assert.ok(evidence.maxError <= 1e-7, JSON.stringify(evidence));
    if (file.includes('lattice')) assert.ok(evidence.minWork >= 2000000);
  }
});

// Drive the production scheduler with worker failures and a controlled clock.
// The browser gate above the scheduler uses real worker replies and real grids.
test('grid worker construction, post, error, messageerror and timeout use the same synchronous evaluator', () => {
  const app = readFileSync(new URL('../../assets/app/js/app.js', import.meta.url), 'utf8');
  const start = app.indexOf('  function startMoldenGridJob(');
  const scheduler = app.slice(start, app.indexOf('\n  }\n', start) + 4);
  const vol = loadFixture('results/water_lattice_5x4x3.molden');
  const inputs = { ...gridInputs(vol), moIndex: 0, coefficients: vol.molden.mos[0].coefficients };
  const expected = grid.evaluate(inputs);
  for (const failure of ['constructor', 'postMessage', 'error', 'messageerror', 'timeout', 'obsolete']) {
    let timeout, delay, posted, terminated = 0, renders = 0, result;
    class Worker {
      constructor() {
        if (failure === 'constructor') throw new Error(failure);
      }
      postMessage(message) {
        if (failure === 'postMessage') throw new Error(failure);
        posted = message;
      }
      terminate() { terminated++; }
    }
    const record = { vol, moldenMoIndex: -1 };
    const job = { record, vol, cacheKey: 'grid', inputs, assemble: data => data, selection: -1,
      render() { renders++; } };
    const jobs = { serial: 0, latest: job };
    const scope = {
      window: { Worker, VibeMolAssets: { url: x => x }, VibeMolMoldenGrid: grid,
        setTimeout(fn, ms) { timeout = fn; delay = ms; }, clearTimeout() { timeout = null; } },
      scientificBufferOwner: { copy: structuredClone }, moldenGridJobs: jobs, volumes: [record],
      currentIndex: 0, moldenPendingRowIndex: 0, getMoldenGridSettings: () => ({}),
      moldenGridCacheKey: () => record.key ?? 'grid', syncMoldenOrbitalsPanel: () => {},
      orbitalGridStore: { get(source, key, build) { result = build(); return result; } },
    };
    compileFunction(scheduler + '\nreturn startMoldenGridJob;', Object.keys(scope))(...Object.values(scope))(job);
    if (posted) {
      assert.equal(delay, 60000);
      assert.notEqual(posted.inputs.coefficients.buffer, inputs.coefficients.buffer);
      jobs.worker.onmessage({ data: { id: posted.id + 1, data: expected } });
      assert.equal(renders, 0, 'ignore mismatched reply id');
      if (failure === 'obsolete') {
        record.key = 'new settings';
        jobs.worker.onmessage({ data: { id: posted.id, data: expected } });
        assert.equal(renders, 0);
        assert.equal(result, undefined);
        assert.equal(jobs.latest, null);
        continue;
      }
      if (failure === 'timeout') timeout();
      else jobs.worker['on' + failure]({ preventDefault() {} });
    }
    assert.equal(timeout, null, failure);
    assert.equal(terminated, failure === 'constructor' ? 0 : 1, failure);
    assert.equal(renders, 1, failure);
    assert.deepEqual(Buffer.from(result.buffer), Buffer.from(expected.buffer), failure);
  }
});
