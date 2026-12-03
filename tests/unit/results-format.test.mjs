import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import test from 'node:test';
import { loadGlobalModule } from './load-global-module.mjs';

const { validate } = loadGlobalModule('assets/app/js/results-format.js').VibeMolResultsFormat;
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
