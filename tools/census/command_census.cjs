#!/usr/bin/env node
'use strict';

const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const { findActions } = require('./actions.cjs');
const { readCommands } = require('./commands.cjs');
const { at, buildGraph } = require('./graph.cjs');
const { category, gap, matchingIntent } = require('./interface-contract.cjs');
const { makeTracer } = require('./trace.cjs');

const root = path.resolve(__dirname, '../..');
const reportDir = path.join(root, 'docs/maintenance');
const introduction = '<!-- command-census: generated start -->';
const conclusion = '<!-- command-census: generated end -->';
const lexicalSort = (a, b) => a < b ? -1 : a > b ? 1 : 0;
const byId = (a, b) => lexicalSort(a.id, b.id);

function readHtml() {
  const result = JSON.parse(execFileSync('python3', [path.join(__dirname, 'html_inventory.py'), 'index.html'],
    { cwd: root, encoding: 'utf8' }));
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

function census() {
  const html = readHtml();
  const graph = buildGraph(html.scripts, root);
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
  const actionRows = actions.map(({ action, roots }) => {
    const trace = tracer.collect(roots);
    return {
      ...actionClass(action, matchingIntent(action), trace, commands),
      reachable: indexSites(trace.reachable, functionSets),
      unresolved: indexSites(trace.unresolved, unresolvedSets),
    };
  }).sort(byId);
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

function site({ file, line }) {
  return '[`' + file + ':' + line + '`](../../' + file + '#L' + line + ')';
}

function cell(value) {
  return String(value ?? '').replaceAll('|', '\\|').replaceAll('\n', ' ');
}

function markdown(data) {
  const totals = { 'same path': 0, divergent: 0, P1: 0, P2: 0, P3: 0 };
  for (const action of data.actions) totals[action.priority || action.classification]++;
  const lines = [
    introduction,
    '## Static inventory',
    '',
    'The registry contains **' + data.commands.length + ' commands**, of which **'
      + data.commands.filter(command => command.apiOnly).length + '** are API-only. The census found **'
      + data.actions.length + '** interface action registrations, including static controls without a resolved registration.',
    '',
    '| Same path | Divergent | P1 gaps | P2 gaps | P3 gaps |',
    '| ---: | ---: | ---: | ---: | ---: |',
    '| ' + Object.values(totals).join(' | ') + ' |',
    '',
    'Action rows identify source registrations and factory instances. Repeated rows rendered from data, such as one orbital row per MO, are represented by the shared registration. The JSON includes the static markup controls, the full potential reachability sets and unresolved sites. A fallback control row marks a control without a statically paired listener. Read bindings have no frame-wait check.',
    '',
    'A command counterpart is matched by intent. The trace checks every adapter target for a shared function or an identical read binding. The static graph overapproximates calls through conditional branches. It records unresolved callees at their source.',
    '',
    '| Command | Adapter targets | Interface counterparts | Frame waits |',
    '| --- | --- | ---: | --- |',
  ];
  for (const command of data.commands) {
    const sites = command.targets.map(link => '`' + link.target + '` at ' + site(link.implementation || link.binding));
    const waits = command.frameWaits?.length ? command.frameWaits.map(site).join(', ') : command.frameWaits ? 'None found' : 'Property read';
    lines.push('| `' + command.id + '` | ' + sites.join(', ') + ' | '
      + (command.apiOnly ? 'API-only' : command.interfaceActions.length) + ' | ' + waits + ' |');
  }
  lines.push('', '## Divergent interface and command pairs', '',
    '| Source | Action | Interface implementation | Command | Command implementation |',
    '| --- | --- | --- | --- | --- |');
  for (const action of data.actions) {
    for (const row of action.counterparts || []) {
      if (row.classification !== 'divergent') continue;
      const implementations = row.commandImplementations.map(id => data.functions[id]).filter(Boolean);
      lines.push('| ' + site(action.registration) + ' | ' + cell(action.event + ' ' + action.target)
        + ' | ' + cell(row.interfaceImplementation) + ' | `' + row.command + '` | '
        + implementations.map(item => '`' + item.name + '` at ' + site(item)).join(', ') + ' |');
    }
  }
  lines.push('', '## Unresolved calls', '', Object.keys(data.unresolvedCalls).length
    + ' call sites are unresolved. Each site has a source location, expression and reason in the [JSON inventory](command-census.json).',
  '', conclusion);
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

function main(check) {
  const data = census();
  const json = path.join(reportDir, 'command-census.json');
  const md = path.join(reportDir, 'command-census.md');
  const outputs = [[json, jsonInventory(data)], [md, updateMarkdown(md, markdown(data))]];
  if (check) {
    for (const [file, value] of outputs) {
      if (!fs.existsSync(file) || fs.readFileSync(file, 'utf8') !== value) {
        throw new Error(path.relative(root, file) + ' is stale. Run make census.');
      }
    }
  } else {
    for (const [file, value] of outputs) fs.writeFileSync(file, value);
  }
  console.log('Command census ' + (check ? 'verified' : 'generated') + ': ' + data.commands.length
    + ' commands and ' + data.actions.length + ' interface registrations.');
}

if (process.argv.length > 3 || process.argv[2] && process.argv[2] !== '--check') {
  throw new Error('Usage: node tools/census/command_census.cjs [--check]');
}
main(process.argv[2] === '--check');
