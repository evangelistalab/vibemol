import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

import { loadGlobalModules } from './load-global-module.mjs';

const { VibeMolResultsBasis } = loadGlobalModules([
  'assets/app/js/results-v2-numerics.js', 'assets/app/js/results-v2-basis.js',
]);
const { AOConvention, prepareShell, evaluateBasis } = VibeMolResultsBasis;
const fixtures = new URL('../fixtures/results/v2/', import.meta.url);
const reference = JSON.parse(readFileSync(new URL('references/solid_harmonics.json', fixtures)));

test('canonical pure AOs match the independent solid harmonic reference through l=4', () => {
  const point = reference.pointBohr;
  const exponent = 0.42;
  const radiusSquared = point.reduce((sum, value) => sum + value * value, 0);
  let oddFactorial = 1;
  for (let l = 0; l <= 4; l++) {
    if (l) oddFactorial *= 2 * l - 1;
    const shell = prepareShell({ atom: 0, l, pure: true, exponents: [exponent], coefficients: [1] }, [[0, 0, 0]]);
    const [result] = evaluateBasis([shell], [point]);
    const radial = ((2 * exponent) / Math.PI) ** 0.75 * (4 * exponent) ** (l / 2)
      * Math.exp(-exponent * radiusSquared) / Math.sqrt(oddFactorial);
    Object.entries(reference.values[l]).forEach(([label, harmonic], i) => {
      const expected = radial * harmonic;
      assert.ok(Math.abs(result[i] - expected) <= 1e-14, JSON.stringify({ l, label, actual: result[i], expected }));
    });
  }
});

test('signed Molden d order and axial scaling convert each spin block independently', () => {
  const converter = new AOConvention([{ l: 2, pure: false }], {
    cartesianNormalization: 'axial',
    cartesianOrder: { 2: ['xx', 'yy', 'zz', '-xy', 'xz', 'yz'] },
  });
  const declared = [1, 2, 3, 4, 5, 6];
  const rootThree = Math.sqrt(3);
  const expected = [1, -4 / rootThree, 5 / rootThree, 2, 6 / rootThree, 3];
  const [canonical] = converter.coefficients([declared.concat(declared.map(value => -value))]);
  expected.concat(expected.map(value => -value)).forEach((value, i) => {
    assert.ok(Math.abs(canonical[i] - value) <= 1e-15, JSON.stringify({ i, actual: canonical[i], expected: value }));
  });
});

test('contraction normalization keeps precisely the near-unit input and preserves sign', () => {
  const positions = [[0, 0, 0]];
  const source = { atom: 0, l: 4, pure: true, exponents: [0.42], coefficients: [1 + 5e-11] };
  assert.equal(prepareShell(source, positions).coefficients[0], source.coefficients[0]);
  assert.equal(prepareShell({ ...source, coefficients: [-2] }, positions).coefficients[0], -1);
  assert.throws(() => prepareShell({ ...source, coefficients: [0] }, positions), { name: 'RangeError' });
});

test('canonical AOs and coefficients reproduce every water axial probe', () => {
  const document = JSON.parse(readFileSync(new URL('documents/water-cartesian-axial.vibemol.json', fixtures)));
  const probes = document.checks.probes;
  const shells = document.basis.shells.map(shell => prepareShell(shell, document.structure.coordinates));
  const converter = new AOConvention(document.basis.shells, document.basis.conventions);
  const canonical = converter.coefficients(document.orbitals.sets[0].coefficients);
  const ao = evaluateBasis(shells, probes.points);
  for (let row = 0; row < probes.orbitals.length; row++) {
    const orbital = canonical[probes.orbitals[row].index];
    for (let point = 0; point < ao.length; point++) {
      const terms = orbital.map((coefficient, i) => coefficient * ao[point][i]);
      const amplitude = terms.reduce((sum, term) => sum + term, 0);
      const bound = 2 ** -23 * terms.reduce((sum, term) => sum + Math.abs(term), 0) + 1e-12;
      const expected = probes.values[row][point];
      assert.ok(Math.abs(amplitude - expected) <= bound, JSON.stringify({ row, point, amplitude, expected, bound }));
    }
  }
});
