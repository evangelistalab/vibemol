import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

import { loadGlobalModule } from './load-global-module.mjs';

const { VibeMolResultsNumerics } = loadGlobalModule('assets/app/js/results-v2-numerics.js', { globals: { atob } });
const { fsum, erf, rigidMotionBasis, decodeBase64, fnv1a, readFloat64 } = VibeMolResultsNumerics;
const references = JSON.parse(readFileSync(new URL('../fixtures/results/v2/references/numerical_kernels.json', import.meta.url)));

test('Results v2 fsum rounds exactly against the Python references', () => {
  for (const { inputs, output } of references.fsum) {
    assert.equal(fsum(inputs), output, JSON.stringify(inputs));
  }
  assert.equal(fsum([1, Infinity, 2]), Infinity);
  assert.ok(Number.isNaN(fsum([NaN, 1])));
  assert.throws(() => fsum([Infinity, -Infinity]), { name: 'RangeError' });
  assert.throws(() => fsum([Number.MAX_VALUE, Number.MAX_VALUE]), { name: 'RangeError' });
});

test('Results v2 erf agrees with Python within 1e-15 relative', () => {
  for (const { input, output } of references.erf) {
    const actual = erf(input);
    const relativeError = output === 0 ? Math.abs(actual) : Math.abs(actual - output) / Math.abs(output);
    assert.ok(relativeError <= 1e-15, JSON.stringify({ input, output, actual, relativeError }));
  }
  assert.equal(erf(-0), -0);
  assert.equal(erf(Infinity), 1);
  assert.equal(erf(-Infinity), -1);
  assert.ok(Number.isNaN(erf(NaN)));
});

test('Results v2 rigid motion agrees with the independent SVD rank and projector', () => {
  for (const [name, { positions, masses, rank, projector }] of Object.entries(references.rigidMotion)) {
    const directions = rigidMotionBasis(positions, masses);
    assert.equal(directions.length, rank, name);
    for (let row = 0; row < projector.length; row++) {
      for (let col = 0; col < projector.length; col++) {
        const actual = directions.reduce((sum, direction) => sum + direction[row] * direction[col], 0);
        const expected = projector[row][col];
        assert.ok(Math.abs(actual - expected) <= 1e-9, JSON.stringify({ name, row, col, actual, expected }));
      }
    }
  }
});

test('Results v2 decodes little-endian f64 and hashes the raw bytes with FNV-1a', () => {
  const coefficients = decodeBase64('AAAAAAAA8D8=');
  assert.deepEqual(Array.from(readFloat64(coefficients)), [1]);
  assert.equal(fnv1a(coefficients), '8c6a9878');
  assert.equal(fnv1a(decodeBase64('')), '811c9dc5');
  assert.notEqual(fnv1a(decodeBase64('AAAAAAAAAEA=')), '8c6a9878');
  for (const data of ['AAAAAAAA8D8', 'AAAAAAAA8D8==', 'AA A', 'a-b_', 'A===']) {
    assert.throws(() => decodeBase64(data), { name: 'RangeError' }, data);
  }
});
