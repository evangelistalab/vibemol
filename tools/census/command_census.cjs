#!/usr/bin/env node
'use strict';

const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const { performance } = require('node:perf_hooks');
const { findActions } = require('./actions.cjs');
const { readCommands } = require('./commands.cjs');
const { at, buildGraph } = require('./graph.cjs');
const { category, gap, matchingIntent } = require('./interface-contract.cjs');
const { checkInventory, registrationKeys, serializeInventory, stableInventory } = require('./inventory.cjs');
const { makeTracer } = require('./trace.cjs');

const root = path.resolve(__dirname, '../..');
const reportDir = path.join(root, 'docs/maintenance');
const introduction = '<!-- command-census: generated start -->';
const conclusion = '<!-- command-census: generated end -->';
const lexicalSort = (a, b) => a < b ? -1 : a > b ? 1 : 0;
const byId = (a, b) => lexicalSort(a.id, b.id);

function readHtml(projectRoot) {
  const result = JSON.parse(execFileSync('python3', [path.join(__dirname, 'html_inventory.py'), 'index.html'],
    { cwd: projectRoot, encoding: 'utf8' }));
  const authorScript = /^assets\/app\/|^src\/|\/orbit-controls\.global\.js$/;
  return { ...result, scripts: result.scripts.filter(file => authorScript.test(file)) };
}

function actionClass(action, intent, trace, commands) {
  const categoryName = category(action, intent);
  if (!intent) return { ...action, category: categoryName, classification: 'gap', ...gap({ ...action, category: categoryName }) };
  const counterparts = intent.commands.map(id => {
    const { definition, roots } = commands.get(id);
    const functions = new Set(trace.reachable);
    const sharedFunctions = roots.map(ref => at(ref.p)).filter(site => functions.has(site));
    const reads = new Set([...(action.readBindings || []), ...trace.readBindings]);
    const sharedBindings = definition.targets.filter(link => link.kind === 'property-read' && reads.has(link.target))
      .map(link => link.target);
    const classification = sharedFunctions.length || sharedBindings.length ? 'same path' : 'divergent';
    return {
      command: id, classification, sharedFunctions: [...new Set(sharedFunctions)].sort(), sharedBindings,
      interfaceImplementation: intent.native,
      commandImplementations: [...new Set(roots.map(ref => at(ref.p)))].sort(),
    };
  });
  return { ...action, category: categoryName, counterparts,
    classification: counterparts.some(row => row.classification === 'same path') ? 'same path' : 'divergent' };
}

function tableIndex() {
  const entries = [];
  const indices = new Map();
  function add(value) {
    const key = JSON.stringify(value);
    if (!indices.has(key)) {
      indices.set(key, entries.length);
      entries.push(value);
    }
    return indices.get(key);
  }
  return { add, entries };
}

function census(projectRoot, { full = false, html = readHtml(projectRoot) } = {}) {
  const graph = buildGraph(html.scripts, projectRoot);
  const { actions, byTarget, controls } = findActions(graph, html);
  const definitions = readCommands(graph);
  const commands = new Map(definitions.map(row => [row.definition.id, row]));
  const tracer = makeTracer(graph, byTarget);
  // Index repeated portions of the traces (for example a scene rebuild) by
  // source file. A consumer can reconstruct a complete set for each action.
  const functionSets = tableIndex();
  const unresolvedSets = tableIndex();
  function indexSites(sites, index) {
    const chunks = new Map();
    for (const site of sites) {
      const file = site.split(':', 1)[0];
      if (!chunks.has(file)) chunks.set(file, []);
      chunks.get(file).push(site.slice(file.length + 1));
    }
    return [...chunks].map(([file, lines]) => index.add({ file, lines }));
  }
  const keys = registrationKeys(actions.map(row => row.action));
  const actionRows = actions.map(({ action, roots }, index) => {
    const intent = matchingIntent(action);
    const trace = full || intent ? tracer.collect(roots) : null;
    const row = { ...actionClass(action, intent, trace, commands), key: keys[index] };
    if (full) {
      row.reachable = indexSites(trace.reachable, functionSets);
      row.unresolved = indexSites(trace.unresolved, unresolvedSets);
    }
    return row;
  }).sort(byId);
  if (!full) return { actions: actionRows, commands: definitions.map(row => row.definition).sort(byId) };

  const commandRows = definitions.map(({ definition, roots, adapter }) => {
    const trace = definition.targetKind === 'property-read' ? null : tracer.collect([adapter, ...roots]);
    const interfaceActions = actionRows.flatMap(action => (action.counterparts || [])
      .filter(link => link.command === definition.id)
      .map(link => ({ action: action.id, classification: link.classification })));
    return {
      ...definition,
      apiOnly: !interfaceActions.length, interfaceActions,
      frameWaits: trace ? trace.frameWaits : null,
      ...(trace ? { unresolved: indexSites(trace.unresolved, unresolvedSets) } : {}),
    };
  }).sort(byId);
  return {
    format: 1, scripts: html.scripts, controls, commands: commandRows, actions: actionRows,
    functions: tracer.functions, unresolvedCalls: tracer.unresolved,
    functionSets: functionSets.entries, unresolvedSets: unresolvedSets.entries,
  };
}

function canonical(value) {
  if (Array.isArray(value)) return value.map(canonical);
  if (value === null || typeof value !== 'object') return value;
  return Object.fromEntries(Object.keys(value).sort(lexicalSort).map(key => [key, canonical(value[key])]));
}

function jsonInventory(data) {
  const tables = new Set(['functionSets', 'unresolvedSets']);
  const fields = Object.entries(canonical(data)).map(([key, value]) => {
    // Keep each file-local reachability set on a single line. Readers still
    // receive ordinary JSON arrays, and repeated edges do not dominate diffs.
    const content = tables.has(key) ? '[\n    ' + value.map(entry => JSON.stringify(entry)).join(',\n    ') + '\n  ]'
      : JSON.stringify(value, null, 2).replaceAll('\n', '\n  ');
    return '  ' + JSON.stringify(key) + ': ' + content;
  });
  return '{\n' + fields.join(',\n') + '\n}\n';
}

function fileLink(file) {
  return '[`' + file + '`](../../' + file + ')';
}

function cell(value) {
  return String(value ?? '').replaceAll('|', '\\|').replaceAll('\n', ' ');
}

function markdown(data, inventory) {
  const totals = { 'same path': 0, divergent: 0, P1: 0, P2: 0, P3: 0 };
  for (const action of data.actions) totals[action.priority || action.classification]++;
  const actions = new Map(data.actions.map(action => [action.key, action]));
  const commands = new Map(data.commands.map(command => [command.id, command]));
  const lines = [
    introduction,
    '## Static inventory',
    '',
    'The registry contains **' + inventory.commands.length + ' commands**, of which **'
      + inventory.commands.filter(command => command.status === 'API-only').length + '** are API-only. The census found **'
      + inventory.registrations.length + '** interface action registrations, including static controls without a resolved registration.',
    '',
    '| Same path | Divergent | P1 gaps | P2 gaps | P3 gaps |',
    '| ---: | ---: | ---: | ---: | ---: |',
    '| ' + Object.values(totals).join(' | ') + ' |',
    '',
    'The [committed inventory](command-census.json) identifies registrations by file, enclosing function, event and selector, with an ordinal for otherwise identical keys. Repeated interface rows rendered from data share a registration. Run `make census-full` for source locations, potential reachability sets, frame waits and unresolved call sites in `out/test-artifacts/command-census/command-census-full.json`.',
    '',
    'Counterparts are matched by intent. A pair shares a path when the static graph finds a shared function or an identical read binding.',
    '',
    '| Command | Adapter targets | Interface counterparts | Mapping | Undo class |',
    '| --- | --- | ---: | --- | --- |',
  ];
  for (const command of inventory.commands) {
    const sites = command.targets.map(link => '`' + link.name + '` in ' + fileLink(link.file));
    lines.push('| `' + command.id + '` | ' + sites.join(', ') + ' | '
      + command.counterparts.length + ' | ' + command.status + ' | `' + command.undo + '` |');
  }
  lines.push('', '## Divergent interface and command pairs', '',
    '| Source | Enclosing function | Action | Interface implementation | Command | Command implementation |',
    '| --- | --- | --- | --- | --- | --- |');
  for (const { key, command } of inventory.divergentPairs) {
    const action = actions.get(key);
    const row = action.counterparts.find(link => link.command === command);
    const implementations = new Set(commands.get(command).targets.map(link => {
      const { file, name } = link.implementation || { file: link.binding.file, name: link.target };
      return '`' + name + '` in ' + fileLink(file);
    }));
    lines.push('| ' + fileLink(action.registration.file) + ' | `' + cell(action.enclosingFunction)
      + '` | ' + cell(action.event + ' ' + action.target) + ' | ' + cell(row.interfaceImplementation)
      + ' | `' + command + '` | ' + [...implementations].join(', ') + ' |');
  }
  lines.push('', '## Gaps by family', '',
    '| Family | P1 | P2 | P3 |', '| --- | ---: | ---: | ---: |');
  for (const [name, { P1, P2, P3 }] of Object.entries(inventory.gapCounts)) {
    lines.push('| ' + name + ' | ' + P1 + ' | ' + P2 + ' | ' + P3 + ' |');
  }
  lines.push('', conclusion);
  return lines.join('\n');
}

function updateMarkdown(file, generated) {
  if (!fs.existsSync(file)) return '# VibeMol command coverage census\n\n' + generated + '\n';
  const existing = fs.readFileSync(file, 'utf8');
  const start = existing.indexOf(introduction);
  const end = existing.indexOf(conclusion);
  if (start < 0 || end < start || existing.indexOf(introduction, start + 1) !== -1) {
    throw new Error('Expected one generated census section in ' + file);
  }
  return existing.slice(0, start) + generated + existing.slice(end + conclusion.length);
}

function main(mode) {
  const start = performance.now();
  const data = census(root, { full: mode === '--full' });
  if (mode === '--full') {
    const directory = path.join(root, 'out/test-artifacts/command-census');
    fs.mkdirSync(directory, { recursive: true });
    const file = path.join(directory, 'command-census-full.json');
    fs.writeFileSync(file, jsonInventory(data));
    console.log('Full command census written to ' + path.relative(root, file));
    return;
  }
  const inventory = stableInventory(data);
  const json = path.join(reportDir, 'command-census.json');
  const md = path.join(reportDir, 'command-census.md');
  const generated = updateMarkdown(md, markdown(data, inventory));
  if (mode === '--check') {
    checkInventory(fs.existsSync(json) ? fs.readFileSync(json, 'utf8') : '', inventory, path.relative(root, json));
    if (!fs.existsSync(md) || fs.readFileSync(md, 'utf8') !== generated) {
      throw new Error(path.relative(root, md) + ' generated section is stale. Run make census.');
    }
  } else {
    fs.writeFileSync(json, serializeInventory(inventory));
    fs.writeFileSync(md, generated);
  }
  const check = mode === '--check';
  console.log('Command census ' + (check ? 'verified' : 'generated') + ': ' + data.commands.length
    + ' commands and ' + data.actions.length + ' interface registrations.'
    + (check ? ' --check took ' + ((performance.now() - start) / 1000).toFixed(2) + ' s.' : ''));
}

if (require.main === module) {
  if (process.argv.length > 3 || ![undefined, '--check', '--full'].includes(process.argv[2])) {
    throw new Error('Usage: node tools/census/command_census.cjs [--check | --full]');
  }
  main(process.argv[2]);
}

module.exports = { census, markdown };
