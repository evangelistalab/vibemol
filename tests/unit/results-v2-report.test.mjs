import assert from 'node:assert/strict';
import test from 'node:test';

import { loadGlobalModule } from './load-global-module.mjs';

const { VibeMolResultsReport } = loadGlobalModule('assets/app/js/results-v2-report.js');
const { Report, BROWSER_CORE_CAPABILITIES } = VibeMolResultsReport;

test('Results v2 resolves unavailable checks in §14.2 order', () => {
  for (const applies of [false, true]) {
    for (const hasInput of [false, true]) {
      for (const capable of [false, true]) {
        const expected = !applies ? 'precondition' : !hasInput ? 'missing-input' : !capable ? 'capability' : null;
        const report = new Report({});
        const unavailable = report.unverifiedIf('probes', ['checks'], { applies, hasInput, capable });
        const [receipt] = report.result().checks;
        assert.equal(unavailable, expected !== null, { applies, hasInput, capable });
        assert.equal(receipt?.reason ?? null, expected);
      }
    }
  }
});

test('Results v2 limits capabilities to the browser-core profile and accepts subsets', () => {
  assert.equal(Object.isFrozen(VibeMolResultsReport), true);
  assert.equal(Object.isFrozen(BROWSER_CORE_CAPABILITIES), true);
  assert.deepEqual(Array.from(BROWSER_CORE_CAPABILITIES), ['ao-evaluation:4']);
  assert.deepEqual(Array.from(new Report({}, { capabilities: [] }).result().capabilities), []);
  assert.throws(() => new Report({}, { capabilities: ['ao-overlap'] }), { name: 'RangeError' });
});

test('Results v2 orders diagnostics by document position, rule, check and path', () => {
  const report = new Report({ basis: { a: 1 }, title: 'document' });
  const a = ['basis', 'a'];
  const missing = ['basis', 'missing'];
  report.emit('bad-title', ['title'], 'Title.');
  report.emit('late-check', a, 'Later invariant.', { check: 'orthonormality' });
  const earlier = report.emit('probe-failed', a, 'Earlier invariant.', { check: 'probes' });
  const shape = report.emit('bad-value', a, 'Shape.');
  report.emit('missing-field', missing, 'Absent path sorts at basis.');
  report.emit('other-missing', ['basis', 'empty'], 'Tie sorts by path.');
  assert.equal(report.reject(a, earlier), true);
  assert.equal(report.reject(a.slice(), shape), true);
  assert.equal(report.reject(a.slice(), earlier), false);
  assert.equal(report.usable(['basis', 'a', 0]), false);
  assert.equal(report.usable(missing), true);
  report.skip(['items', 'analysis'], 'unsupported-block');
  report.drop(['other']);
  assert.equal(report.usable(['items', 'analysis', 0]), false);
  assert.equal(report.usable(['other', 'child']), false);
  assert.equal(report.unverifiedIf('ao-overlap', ['checks', 'aoOverlap'], { hasInput: false, capable: false }), true);
  const result = structuredClone(report.result());
  assert.deepEqual(result.diagnostics.map(item => item.code),
    ['other-missing', 'missing-field', 'bad-value', 'probe-failed', 'late-check', 'bad-title']);
  assert.deepEqual(result.rejected, [{ path: '$.basis.a', code: 'bad-value' }]);
  assert.deepEqual(result.skipped, [{ path: '$.items.analysis', code: 'unsupported-block' }]);
  assert.deepEqual(result.checks, [
    { check: 'ao-overlap', path: '$.checks.aoOverlap', status: 'unverified', reason: 'missing-input' },
  ]);
});
