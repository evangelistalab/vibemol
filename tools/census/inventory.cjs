'use strict';

const { family } = require('./interface-contract.cjs');

const compare = (a, b) => a < b ? -1 : a > b ? 1 : 0;

function registrationKeys(actions) {
  const parts = actions.map(action => [
    action.registration.file, action.enclosingFunction, action.event,
    action.source === 'shortcut' ? [action.target, action.mode, action.label].filter(Boolean).join(' ') : action.target,
  ]);
  const groups = parts.map(fields => JSON.stringify(fields));
  const counts = new Map();
  const ordinals = new Map();
  for (const group of groups) counts.set(group, (counts.get(group) || 0) + 1);
  return groups.map((group, index) => {
    if (counts.get(group) === 1) return group;
    // Discovery order distinguishes registrations with otherwise identical
    // keys. Different selectors and functions do not share an ordinal.
    const ordinal = (ordinals.get(group) || 0) + 1;
    ordinals.set(group, ordinal);
    return JSON.stringify([...parts[index], ordinal]);
  });
}

function stableInventory({ commands, actions }) {
  const links = new Map(commands.map(command => [command.id, []]));
  const divergentPairs = [];
  const counts = new Map();
  const registrations = [...actions].sort((a, b) => compare(a.key, b.key)).map(action => {
    const actionFamily = action.family || family(action);
    if (action.priority) {
      if (!counts.has(actionFamily)) counts.set(actionFamily, { P1: 0, P2: 0, P3: 0 });
      counts.get(actionFamily)[action.priority]++;
    }
    const counterparts = [...(action.counterparts || [])].sort((a, b) => compare(a.command, b.command));
    for (const link of counterparts) {
      links.get(link.command).push({ key: action.key, classification: link.classification });
      if (link.classification === 'divergent') divergentPairs.push({ key: action.key, command: link.command });
    }
    return {
      key: action.key, family: actionFamily, priority: action.priority ?? null,
      matchedCommands: counterparts.map(link => link.command),
    };
  });
  return {
    format: 2,
    commands: [...commands].sort((a, b) => compare(a.id, b.id)).map(command => {
      const counterparts = links.get(command.id);
      const statuses = new Set(counterparts.map(link => link.classification));
      const targets = new Map(command.targets.map(link => {
        const binding = { name: link.target, file: link.binding.file, kind: link.kind };
        return [JSON.stringify(binding), binding];
      }));
      return {
        id: command.id, title: command.title, mutates: command.mutates, undo: command.undo, target: command.target,
        targets: [...targets.keys()].sort(compare).map(key => targets.get(key)),
        status: statuses.size > 1 ? 'mixed' : [...statuses][0] || 'API-only',
        counterparts: counterparts.map(link => link.key),
      };
    }),
    registrations,
    divergentPairs,
    gapCounts: Object.fromEntries([...counts].sort(([a], [b]) => compare(a, b))),
  };
}

function serializeInventory(inventory) {
  // One line per registration keeps a change to a single listener readable.
  const { registrations, ...sections } = inventory;
  const lines = registrations.map(row => '    ' + JSON.stringify(row));
  return JSON.stringify(sections, null, 2).slice(0, -2)
    + ',\n  "registrations": [\n' + lines.join(',\n') + '\n  ]\n}\n';
}

function changedRows(before, after, key, label) {
  const previous = new Map(before.map(row => [row[key], row]));
  const current = new Map(after.map(row => [row[key], row]));
  const changes = [];
  for (const [id, row] of current) {
    const old = previous.get(id);
    if (!old) {
      changes.push('Added ' + label + ' ' + id);
      continue;
    }
    const fields = Object.keys(row).filter(field => JSON.stringify(old[field]) !== JSON.stringify(row[field]));
    if (!fields.length) continue;
    const bindings = value => value.targets.map(link => link.name + ' (' + link.file + ', ' + link.kind + ')').join(', ');
    const targetChange = fields.includes('targets') ? ' [' + bindings(old) + ' → ' + bindings(row) + ']'
      : fields.includes('target') ? ' [' + old.target + ' → ' + row.target + ']' : '';
    changes.push('Changed ' + label + ' ' + id + ' (' + fields.join(', ') + ')' + targetChange);
  }
  for (const id of previous.keys()) if (!current.has(id)) changes.push('Removed ' + label + ' ' + id);
  return changes;
}

function checkInventory(text, inventory, file) {
  if (text === serializeInventory(inventory)) return;
  const changes = [];
  let before;
  try { before = JSON.parse(text); } catch { /* Report missing or invalid JSON below. */ }
  if (before?.format === inventory.format && Array.isArray(before.commands) && Array.isArray(before.registrations)) {
    changes.push(...changedRows(before.commands, inventory.commands, 'id', 'command'));
    changes.push(...changedRows(before.registrations, inventory.registrations, 'key', 'registration'));
    const pairKey = ({ key, command }) => command + ' ↔ ' + key;
    const pairs = rows => (rows || []).map(row => ({ id: pairKey(row) }));
    changes.push(...changedRows(pairs(before.divergentPairs), pairs(inventory.divergentPairs), 'id', 'divergent pair'));
    for (const name of new Set([...Object.keys(before.gapCounts || {}), ...Object.keys(inventory.gapCounts)])) {
      if (JSON.stringify(before.gapCounts?.[name]) !== JSON.stringify(inventory.gapCounts[name])) {
        changes.push('Changed gap counts for ' + name);
      }
    }
  } else {
    changes.push('The inventory is missing or has a different format.');
  }
  if (!changes.length) changes.push('The serialized inventory differs.');
  const sample = changes.slice(0, 20);
  if (sample.length < changes.length) sample.push('… and ' + (changes.length - sample.length) + ' more changes.');
  throw new Error(file + ' is stale. Run make census.\n' + sample.join('\n'));
}

module.exports = { checkInventory, registrationKeys, serializeInventory, stableInventory };
