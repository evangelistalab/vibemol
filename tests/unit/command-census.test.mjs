import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { census, markdown } from '../../tools/census/command_census.cjs';
import { checkInventory, serializeInventory, stableInventory } from '../../tools/census/inventory.cjs';

const appFile = 'assets/app/js/app.js';
const commandsFile = 'assets/app/js/commands.js';
const app = `function setMode() {}
function present() {}
window.VibeMolFixture = Object.freeze({ show: setMode, present });
function install() {
  document.querySelector('#modeDisplayBtn').addEventListener('click', setMode);
}
function bind() {}
const MODES = { DISPLAY: 'view' };
bind('down', MODES.DISPLAY, 'm', setMode);`;
const registry = `const object = (properties = {}, required = []) => ({ type: 'object', properties, required, additionalProperties: false });
const array = (items, bounds = {}) => ({ type: 'array', items, ...bounds });
const choice = (...values) => ({ type: 'string', enum: values });
const command = (id, title, params, mutates, undo, target) => ({ id, title, params, mutates, undo, target, run: (api) => api.call(target) });
const definitions = [command('view.setMode', 'Set mode', object(), true, 'none', 'VibeMolFixture.show')];`;

function fixture(t) {
  const root = mkdtempSync(join(tmpdir(), 'census-fixture-'));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  mkdirSync(join(root, 'assets/app/js'), { recursive: true });
  return (appSource = app, definitions = registry, full = false) => {
    writeFileSync(join(root, appFile), appSource);
    writeFileSync(join(root, commandsFile), definitions);
    return census(root, { full, html: { scripts: [appFile, commandsFile], controls: [] } });
  };
}

test('source line shifts preserve matched paths, keys, committed bytes and generated Markdown', t => {
  const run = fixture(t);
  const before = run();
  const after = run('\n\n' + app, '\n\n\n' + registry);
  const stable = stableInventory(before);
  assert.equal(stable.commands[0].status, 'same path');
  assert.deepEqual(stable.commands[0].targets, [{ name: 'VibeMolFixture.show', file: appFile, kind: 'method' }]);
  assert.deepEqual(stable.commands[0].counterparts.map(JSON.parse), [
    [appFile, '<module>', 'keydown', 'keyboard MODES.DISPLAY m'],
    [appFile, 'install', 'click', '#modeDisplayBtn'],
  ]);
  const shifted = stableInventory(after);
  assert.notEqual(before.actions[0].registration.line, after.actions[0].registration.line);
  assert.equal(serializeInventory(stable), serializeInventory(shifted));
  assert.deepEqual(JSON.parse(serializeInventory(stable)), stable);
  assert.equal(markdown(before, stable), markdown(after, shifted));
  assert.doesNotMatch(markdown(before, stable), /#L\d+/);
  assert.doesNotThrow(() => checkInventory(serializeInventory(stable), shifted, 'census.json'));
});

test('only registrations with identical keys receive tie-breaking ordinals', t => {
  const data = fixture(t)(app.replace('function install() {', `function install() {
  document.querySelector('#modeDisplayBtn').addEventListener('click', present);
  document.querySelector('#other').addEventListener('click', setMode);`));
  const registrations = stableInventory(data).registrations;
  const keys = registrations.map(row => JSON.parse(row.key));
  assert.deepEqual(keys.filter(key => key[2] === 'click'), [
    [appFile, 'install', 'click', '#modeDisplayBtn', 1],
    [appFile, 'install', 'click', '#modeDisplayBtn', 2],
    [appFile, 'install', 'click', '#other'],
  ]);
  assert.deepEqual(registrations.find(row => JSON.parse(row.key)[3] === '#other').matchedCommands, []);
});

test('drift errors name an added command, renamed adapter target and added listener', t => {
  const run = fixture(t);
  const committed = serializeInventory(stableInventory(run()));
  const changes = [
    [app, registry.replace('definitions = [', "definitions = [command('fixture.extra', 'Extra', object(), false, 'none', 'VibeMolFixture.present'), "), /Added command fixture\.extra/],
    [app, registry.replace('VibeMolFixture.show', 'VibeMolFixture.present'), /Changed command view\.setMode.*VibeMolFixture\.show.*VibeMolFixture\.present/],
    [app.replace('function install() {', "function install() {\n  document.querySelector('#new').addEventListener('click', setMode);"), registry, /Added registration .*install.*click.*#new/],
  ];
  for (const [source, definitions, message] of changes) {
    const current = stableInventory(run(source, definitions));
    assert.notEqual(committed, serializeInventory(current));
    assert.throws(() => checkInventory(committed, current, 'census.json'), message);
  }
  const renamed = stableInventory(run(app, changes[1][1]));
  assert.equal(renamed.commands[0].status, 'divergent');
  assert.equal(renamed.divergentPairs.length, 2);
});

test('the detailed inventory retains diagnostics outside the committed format', t => {
  const full = fixture(t)(app.replace('function setMode() {}', 'function setMode() { unknown(); }'), registry, true);
  assert.equal(Object.values(full.unresolvedCalls).filter(site => site.expression === 'unknown').length, 1);
  assert(full.functionSets.length > 0);
  assert(full.actions.every(row => row.registration.line > 0));
  const compact = serializeInventory(stableInventory(full));
  assert.doesNotMatch(compact, /"(?:line|column|reachable|unresolved|unresolvedCalls|frameWaits)"\s*:/);
});

test('a signed numeric bound is literal and cannot evaluate an expression', t => {
  const run = fixture(t);
  const withBound = value => registry.replace("object(), true", "object({angle:{type:'number', minimum:" + value + "}}), true");
  assert.equal(run(app, withBound('-360')).commands[0].params.properties.angle.minimum, -360);
  assert.throws(() => run(app, withBound('-getBound()')), /Unsupported command parameter expression/);
});

test('committed command coverage census matches the current app', () => {
  execFileSync(process.execPath, ['tools/census/command_census.cjs', '--check'], {
    cwd: new URL('../../', import.meta.url),
    stdio: 'inherit',
  });
});
