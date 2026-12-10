import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readdirSync, readFileSync } from 'node:fs';
import { performance } from 'node:perf_hooks';
import test from 'node:test';

import { loadGlobalModules } from './load-global-module.mjs';
import { caseDocument, read } from './results-v2-fixtures.mjs';

const { VibeMolResultsFormat, VibeMolResultsCore, VibeMolResultsReport } = loadGlobalModules([
  'assets/app/js/results-v2-report.js',
  'assets/app/js/results-v2-numerics.js',
  'assets/app/js/results-v2-basis.js',
  'assets/app/js/results-v2-shape.js',
  'assets/app/js/results-v2-relations.js',
  'assets/app/js/results-v2-containment.js',
  'assets/app/js/results-v2-invariants.js',
  'assets/app/js/results-v2-core.js',
  'assets/app/js/results-format.js',
], { globals: { atob } });
const { check, validate } = VibeMolResultsFormat;
const corpus = new URL('../fixtures/results/v2/', import.meta.url);
const profiles = read('profiles.json');
const browserProfiles = ['browser-core', 'browser'];
const references = Object.fromEntries(browserProfiles.map(profile => [profile, read(`reports/${profile}.json`)]));
const identity = row => JSON.stringify([row.path, row.code]);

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

function expectationFor(expectations, profile) {
  const visited = new Set();
  while (true) {
    assert.ok(!visited.has(profile), `Cyclic expectation alias: ${profile}`);
    visited.add(profile);
    const expectation = expectations[profile];
    assert.ok(expectation, `Missing expectation: ${profile}`);
    if (!Object.hasOwn(expectation, 'sameAs')) return expectation;
    profile = expectation.sameAs;
  }
}

function entries(folder) {
  return readdirSync(new URL(folder + '/', corpus)).filter(file => file.endsWith('.json')).sort();
}

const captures = [];
const compatibility = new Map();
const coverage = { diagnostics: new Set(), checks: new Set() };
const timings = Object.fromEntries(browserProfiles.map(profile => [profile, { cases: 0, documents: 0 }]));
for (const folder of ['cases', 'documents']) {
  for (const file of entries(folder)) {
    const name = folder + '/' + file.slice(0, -5);
    const input = read(`${folder}/${file}`);
    const document = folder === 'cases' ? caseDocument(input) : input;
    captures.push(name);
    if (document?.version !== 2) compatibility.set(name, document);
    for (const profile of browserProfiles) {
      test(`${profile} ${name}`, { timeout: 5_000 }, () => {
        const capabilities = profiles[profile];
        const started = performance.now();
        const strict = check(document, { capabilities });
        const elapsed = performance.now() - started;
        const interactive = check(document, { mode: 'interactive', capabilities });
        const pairTime = performance.now() - started;
        timings[profile][folder] += pairTime;
        assert.ok(pairTime < 5_000, { profile, name, elapsed, pairTime });
        if (folder === 'documents') console.log(`[${profile} timing] ${name} ${elapsed.toFixed(3)} ms`);
        assert.deepEqual(structuredClone(interactive), { ...structuredClone(strict), mode: 'interactive' });
        const actual = reportView(strict);
        if (folder === 'cases') compareExpectation(actual, expectationFor(input.expected, profile));
        compareFull(actual, references[profile][name]);
        if (profile === 'browser') {
          for (const row of actual.diagnostics) coverage.diagnostics.add(row.code);
          for (const row of actual.checks) coverage.checks.add(row.check);
          if (document?.version === 2) {
            assert.equal(JSON.stringify(check(document)), JSON.stringify(strict), name);
            assert.equal(JSON.stringify(VibeMolResultsCore.read(document).report), JSON.stringify(interactive), name);
          }
        }
      });
    }
  }
}

test('both browser profiles cover every case and document and agree with the exported profiles', () => {
  for (const profile of browserProfiles) {
    assert.deepEqual(captures.toSorted(), Object.keys(references[profile]).sort());
  }
  for (const namespace of [VibeMolResultsReport, VibeMolResultsCore, VibeMolResultsFormat]) {
    assert.deepEqual(Array.from(namespace.BROWSER_CORE_CAPABILITIES), profiles['browser-core']);
    assert.deepEqual(Array.from(namespace.BROWSER_CAPABILITIES), profiles.browser);
    assert.ok(Object.isFrozen(namespace.BROWSER_CAPABILITIES));
  }
});

const fixtures = new URL('../', corpus);
for (const subfolder of ['', 'valid/', 'invalid/']) {
  for (const file of readdirSync(new URL(subfolder, fixtures)).filter(name => name.endsWith('.json')).sort()) {
    const document = JSON.parse(readFileSync(new URL(subfolder + file, fixtures), 'utf8'));
    if (document?.schema === 'vibemol.results' || subfolder !== '') {
      compatibility.set('v1-fixtures/' + subfolder + file, document);
    }
  }
}
const legacyStructure = compatibility.get('v1-fixtures/valid/structure.json');
const { version, ...missingVersion } = legacyStructure;
assert.equal(version, 1);
compatibility.set('missing-version', missingVersion);
compatibility.set('unsupported-version', { ...legacyStructure, version: 3 });
const baseline = JSON.parse(readFileSync(new URL('browser-default-0.10.25-sha256.json', fixtures), 'utf8'));
const fingerprint = report => createHash('sha256').update(JSON.stringify(report)).digest('hex');

test('non-v2 defaults preserve every pinned VibeMol 0.10.25 report byte-for-byte', () => {
  assert.deepEqual([...compatibility.keys()].sort(), Object.keys(baseline.reports).sort());
  for (const [name, document] of compatibility) {
    const strict = check(document);
    const interactive = VibeMolResultsCore.read(document).report;
    assert.deepEqual(Array.from(strict.capabilities), profiles['browser-core'], name);
    assert.deepEqual(Array.from(interactive.capabilities), profiles['browser-core'], name);
    assert.equal(fingerprint(strict), baseline.reports[name].check, name);
    assert.equal(fingerprint(interactive), baseline.reports[name].read, name);
  }
  console.log(`[browser compatibility] ${compatibility.size} non-v2 documents, both report modes, against ${baseline.commit}`);
});

test('explicit lists override a document version default and reject unsupported capabilities', () => {
  for (const document of [legacyStructure, missingVersion, read('documents/analysis.vibemol.json')]) {
    for (const capabilities of [[], profiles.browser, profiles['browser-core'], ['block:orbitals.spectra@1']]) {
      assert.deepEqual(Array.from(check(document, { capabilities }).capabilities), capabilities);
    }
    for (const capability of ['block:orbitals.embeddings@1', 'ao-overlap']) {
      assert.throws(() => check(document, { capabilities: [capability] }), { name: 'RangeError' });
    }
  }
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
  for (const profile of browserProfiles) {
    const { cases, documents } = timings[profile];
    console.log(`[${profile} timing] all case pairs ${cases.toFixed(3)} ms, all document pairs ${documents.toFixed(3)} ms`);
  }
  for (const [name, values] of Object.entries(coverage)) {
    console.log(`[browser coverage] ${name} (${values.size}): ${[...values].sort().join(', ')}`);
  }
});
