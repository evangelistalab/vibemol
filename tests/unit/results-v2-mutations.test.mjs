import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { performance } from 'node:perf_hooks';
import test from 'node:test';

import { loadGlobalModules } from './load-global-module.mjs';
import { caseDocument, read } from './results-v2-fixtures.mjs';

const { VibeMolResultsFormat: { check } } = loadGlobalModules([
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

const profiles = read('profiles.json');
const recipes = read('mutations.json');
const expected = read('reports/mutations-browser.json');
const bases = new Map([...new Set(recipes.map(({ base }) => base))].map(base => [base, read(base)]));
const digest = value => createHash('sha256').update(JSON.stringify(value)).digest('hex');

function apply(document, { pointer, op, value }) {
  const copy = structuredClone(document);
  if (op === 'delete' || op === 'replace') {
    return caseDocument({ document: copy, patch: [{
      op: op === 'delete' ? 'remove' : op,
      path: pointer,
      value: structuredClone(value),
    }] });
  }
  const path = pointer ? pointer.slice(1).split('/').map(token => token.replaceAll('~1', '/').replaceAll('~0', '~')) : [];
  const array = path.reduce((owner, token) => owner[token], copy);
  assert.ok(Array.isArray(array), pointer);
  switch (op) {
    case 'empty':
      array.length = 0;
      break;
    case 'first-only':
      array.splice(1);
      break;
    case 'duplicate-first':
      if (array.length) array.unshift(structuredClone(array[0]));
      break;
    case 'reverse':
      array.reverse();
      break;
    default:
      assert.fail(`Unknown array operation ${op}`);
  }
  return copy;
}

function documentDigest(document) {
  function canonical(node) {
    if (typeof node === 'number') {
      const numeric = Buffer.alloc(8);
      numeric.writeDoubleBE(node);
      return ['number', numeric.toString('hex')];
    }
    if (Array.isArray(node)) return ['array', node.map(canonical)];
    if (node !== null && typeof node === 'object') {
      return ['object', Object.keys(node).sort().map(key => [key, canonical(node[key])])];
    }
    return node;
  }
  return digest(canonical(document));
}

function sortedRows(rows) {
  return rows.map(row => [JSON.stringify(row), row])
    .sort(([left], [right]) => left < right ? -1 : Number(left > right))
    .map(([, row]) => row);
}

function reportDigest(report) {
  const pairs = rows => sortedRows(rows.map(({ path, code }) => [path, code]));
  return digest({
    conforms: report.conforms,
    mode: report.mode,
    capabilities: report.capabilities,
    diagnostics: report.diagnostics.map(({ severity, code, path }) => [severity, code, path]),
    checks: sortedRows(report.checks.map(({ check, path, status, reason, code }) => [check, path, status, reason, code])),
    rejected: pairs(report.rejected),
    skipped: pairs(report.skipped),
  });
}

test('ten fixed mutated documents match the shared digests', () => {
  assert.equal(Object.keys(expected.documents).length, 10);
  const byId = new Map(recipes.map(recipe => [recipe.id, recipe]));
  for (const [id, expectedDigest] of Object.entries(expected.documents)) {
    const recipe = byId.get(id);
    assert.ok(recipe, id);
    assert.equal(documentDigest(apply(bases.get(recipe.base), recipe)), expectedDigest, id);
  }
});

test('hostile-input reports match the kit in both browser profiles and modes', () => {
  const started = performance.now();
  assert.deepEqual(new Set(recipes.map(({ id }) => id)), new Set(Object.keys(expected.reports)));
  assert.equal(new Set(recipes.map(({ id }) => id)).size, recipes.length);
  for (const recipe of recipes) {
    const document = apply(bases.get(recipe.base), recipe);
    for (const profile of ['browser-core', 'browser']) {
      const context = `${profile} ${recipe.id}`;
      const capabilities = profiles[profile];
      const strict = check(document, { capabilities });
      const interactive = check(document, { mode: 'interactive', capabilities });
      assert.equal(strict.conforms, strict.diagnostics.every(({ severity }) => severity !== 'error'), context);
      assert.equal(JSON.stringify(interactive), JSON.stringify({ ...strict, mode: 'interactive' }), context);
      assert.equal(reportDigest(strict), expected.reports[recipe.id][profile], context);
    }
  }
  console.log(`[Results v2 mutations] ${recipes.length} recipes, both browser profiles and modes, ${((performance.now() - started) / 1000).toFixed(3)} s`);
});
