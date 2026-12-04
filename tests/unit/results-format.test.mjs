import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import test from 'node:test';
import { loadGlobalModules } from './load-global-module.mjs';

const { validate, toRecords } = loadGlobalModules(
  ['assets/app/js/parsers.js', 'assets/app/js/results-format.js'], { globals: { structuredClone } },
).VibeMolResultsFormat;
const fixtures = new URL('../fixtures/results/', import.meta.url);
const warnings = [
  { code: 'unknown-key', path: '$.futureSection' },
  { code: 'unknown-key', path: '$.source.reference' },
  { code: 'unknown-key', path: '$.structure.atomLabels' },
];

for (const kind of ['valid', 'invalid']) {
  const directory = new URL(`${kind}/`, fixtures);
  for (const name of readdirSync(directory).filter(file => file.endsWith('.json')).sort()) {
    const fixture = JSON.parse(readFileSync(new URL(name, directory), 'utf8'));
    test(`results ${kind}/${name}`, () => {
      if (kind === 'invalid') {
        assert.throws(() => validate(fixture.document), fixture.expected);
      } else {
        const before = JSON.stringify(fixture);
        const actual = validate(fixture);
        assert.equal(JSON.stringify(actual), JSON.stringify({
          warnings: name === 'unknown-keys.json' ? warnings : [],
        }));
        assert.equal(JSON.stringify(fixture), before);
      }
    });
  }
}

test('Widget 0.5.0 diagonal transitions warn and are omitted from scene metadata', () => {
  const fixture = JSON.parse(readFileSync(new URL('cyclopropene_sa2cas43.vibemol.json', fixtures), 'utf8'));
  const before = structuredClone(fixture);
  const warnings = [{ code: 'ignored-self-transition', path: '$.transitions[0]' },
    { code: 'ignored-self-transition', path: '$.transitions[2]' }];
  assert.deepEqual(structuredClone(validate(fixture).warnings), warnings);
  const result = toRecords(fixture);
  assert.deepEqual(structuredClone(result.warnings), warnings);
  assert.deepEqual(result.volume.results.transitions, [before.transitions[1]]);
  assert.deepEqual(result.volume.results.states.map(row => row.dipole), before.states.map(row => row.dipole));
  assert.deepEqual(fixture, before);
});

test('results normalize contracted shells and preserve near-unit coefficients exactly', () => {
  const document = JSON.parse(readFileSync(new URL('valid/complete.json', fixtures)));
  const storedCoefficient = () => toRecords(document).volume.molden.basis.atomBlocks[0].shells[0]
    .primitives[0].coefficients[0];
  const coefficients = document.basis.shells[0].coefficients;
  coefficients[0] = -0.25;
  assert.equal(storedCoefficient(), -1);
  assert.equal(coefficients[0], -0.25);
  coefficients[0] = 1 + 5e-11;
  assert.equal(storedCoefficient(), coefficients[0]);
});
