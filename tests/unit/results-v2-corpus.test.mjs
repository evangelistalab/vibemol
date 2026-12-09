import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { performance } from 'node:perf_hooks';
import test from 'node:test';

import { loadGlobalModules } from './load-global-module.mjs';

const { VibeMolResultsFormat } = loadGlobalModules([
  'assets/app/js/results-format.js',
  'assets/app/js/results-v2-report.js',
  'assets/app/js/results-v2-numerics.js',
  'assets/app/js/results-v2-basis.js',
  'assets/app/js/results-v2-shape.js',
  'assets/app/js/results-v2-relations.js',
  'assets/app/js/results-v2-containment.js',
  'assets/app/js/results-v2-invariants.js',
  'assets/app/js/results-v2-core.js',
], { globals: { atob } });
const { check, validate } = VibeMolResultsFormat;
const corpus = new URL('../fixtures/results/v2/', import.meta.url);
const read = file => JSON.parse(readFileSync(new URL(file, corpus), 'utf8'));
const profiles = read('profiles.json');
const reference = read('reports/browser-core.json');
const identity = row => JSON.stringify([row.path, row.code]);

function arrayIndex(token, length, append = false) {
  if (token === '-' && append) return length;
  assert.match(token, /^(0|[1-9][0-9]*)$/);
  const index = Number(token);
  assert.ok(index < length || (append && index === length), { index, length });
  return index;
}

function caseDocument(input) {
  assert.notEqual(Object.hasOwn(input, 'document'), Object.hasOwn(input, 'base'));
  let document = Object.hasOwn(input, 'document') ? input.document : read(input.base);
  for (const { op, path, value } of input.patch) {
    assert.ok(['add', 'replace', 'remove'].includes(op));
    if (path === '' && op !== 'remove') {
      document = value;
      continue;
    }
    assert.ok(path.startsWith('/'));
    const fields = path.slice(1).split('/').map(token => token.replace(/~1/g, '/').replace(/~0/g, '~'));
    const last = fields.pop();
    const parent = fields.reduce((owner, field) => Array.isArray(owner)
      ? owner[arrayIndex(field, owner.length)] : owner[field], document);
    if (Array.isArray(parent)) {
      const index = arrayIndex(last, parent.length, op === 'add');
      if (op === 'add') parent.splice(index, 0, value);
      else if (op === 'remove') parent.splice(index, 1);
      else parent[index] = value;
    } else if (op === 'remove') {
      assert.ok(Object.hasOwn(parent, last));
      delete parent[last];
    } else {
      if (op === 'replace') assert.ok(Object.hasOwn(parent, last));
      Object.defineProperty(parent, last, { value, configurable: true, writable: true, enumerable: true });
    }
  }
  return document;
}

function reportView(report) {
  const view = structuredClone(report);
  view.diagnostics = view.diagnostics.map(({ severity, code, path }) => ({ severity, code, path }));
  return view;
}

function checkPairs(rows) {
  assert.equal(new Set(rows.map(row => row.path)).size, rows.length, JSON.stringify(rows));
  return rows.map(identity).sort();
}

function checkMultiset(rows) {
  return rows.map(({ check, path, status, reason, code }) => JSON.stringify([check, path, status, reason, code])).sort();
}

function compareFull(actual, expected) {
  for (const field of ['conforms', 'mode', 'capabilities', 'diagnostics']) {
    assert.deepEqual(actual[field], expected[field], field);
  }
  for (const field of ['rejected', 'skipped']) {
    assert.deepEqual(checkPairs(actual[field]), checkPairs(expected[field]), field);
  }
  assert.deepEqual(checkMultiset(actual.checks), checkMultiset(expected.checks), 'checks');
}

function compareExpectation(actual, expected) {
  assert.equal(actual.conforms, expected.conforms);
  assert.deepEqual(actual.diagnostics, expected.diagnostics);
  assert.deepEqual(checkPairs(actual.rejected), checkPairs(expected.rejected));
  assert.deepEqual(checkPairs(actual.skipped), checkPairs(expected.skipped));
  for (const row of expected.checks) {
    const { check, path, status, reason } = row;
    assert.ok(actual.checks.some(item => item.check === check && item.path === path
      && item.status === status && item.reason === reason), JSON.stringify({ row, actual: actual.checks }));
  }
}

const captures = [];
const timings = { cases: 0, documents: 0 };
for (const folder of ['cases', 'documents']) {
  const files = readdirSync(new URL(folder, corpus)).filter(file => file.endsWith('.json')).sort();
  for (const file of files) {
    const name = folder + '/' + file.slice(0, -5);
    captures.push(name);
    test(name, { timeout: 5_000 }, () => {
      const input = read(`${folder}/${file}`);
      const document = folder === 'cases' ? caseDocument(input) : input;
      const started = performance.now();
      const strict = check(document);
      const elapsed = performance.now() - started;
      const interactive = check(document, { mode: 'interactive' });
      const pairTime = performance.now() - started;
      timings[folder] += pairTime;
      assert.ok(pairTime < 5_000, name);
      if (folder === 'documents') console.log(`[browser-core timing] ${name} ${elapsed.toFixed(3)} ms`);
      assert.deepEqual(structuredClone(interactive), { ...structuredClone(strict), mode: 'interactive' });
      const actual = reportView(strict);
      if (folder === 'cases') {
        const expected = input.expected['browser-core'];
        compareExpectation(actual, expected.sameAs === 'kit' ? input.expected.kit : expected);
      }
      compareFull(actual, reference[name]);
    });
  }
}

test('all corpus cases and documents are recorded under the fixed browser-core capability profile', () => {
  assert.deepEqual(captures.sort(), Object.keys(reference).sort());
  assert.deepEqual(Array.from(VibeMolResultsFormat.BROWSER_CORE_CAPABILITIES), profiles['browser-core']);
});

test('v2 validate publishes the first error and only the report warnings', () => {
  const document = read('documents/high-l.vibemol.json');
  const report = check(document);
  assert.equal(report.conforms, true);
  assert.ok(report.diagnostics.some(({ code }) => code === 'unsupported-angular-momentum'));
  assert.deepEqual(structuredClone(validate(document).warnings),
    structuredClone(report.diagnostics.map(({ code, path, message }) => ({ code, path, message }))));

  const rejected = read('documents/ghost.vibemol.json');
  const { code, path, message } = check(rejected).diagnostics.find(({ severity }) => severity === 'error');
  assert.throws(() => validate(rejected), { name: 'ResultsError', code, path, message });
  assert.throws(() => check(document, { capabilities: ['ao-overlap'] }), { name: 'RangeError' });
  assert.ok(Object.isFrozen(VibeMolResultsFormat.BROWSER_CORE_CAPABILITIES));
});

test.after(() => {
  console.log(`[browser-core timing] all case pairs ${timings.cases.toFixed(3)} ms, all document pairs ${timings.documents.toFixed(3)} ms`);
});
