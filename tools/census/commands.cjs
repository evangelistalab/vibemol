'use strict';

const { at, call, describes, key, location, spelling } = require('./graph.cjs');

const definitionsFile = 'assets/app/js/commands.js';

function property(object, name) {
  return object.get('properties').find(field =>
    (field.isObjectProperty() || field.isObjectMethod())
    && key(field.get('key'), field.node.computed) === name);
}

function field(object, name) {
  const entry = property(object, name);
  return entry?.isObjectMethod() ? entry : entry?.get('value');
}

function requireLiteral(site, type) {
  if (site?.node?.type !== type) {
    throw new Error('Expected ' + type + ' at ' + (site?.node ? at(site) : 'missing declaration'));
  }
  return site.node.value;
}

function schema(site) {
  if (site.isStringLiteral() || site.isNumericLiteral() || site.isBooleanLiteral()) return site.node.value;
  // Babel represents the negative azimuth/elevation bound as unary minus.
  if (site.isUnaryExpression({ operator: '-' }) && site.get('argument').isNumericLiteral()) return -site.node.argument.value;
  if (site.isNullLiteral()) return null;
  if (site.isArrayExpression()) return site.get('elements').map(schema);
  if (site.isObjectExpression()) {
    const fields = {};
    for (const entry of site.get('properties')) {
      if (entry.isSpreadElement()) Object.assign(fields, schema(entry.get('argument')));
      else if (entry.isObjectProperty() && key(entry.get('key'), entry.node.computed) !== null) {
        fields[key(entry.get('key'), entry.node.computed)] = schema(entry.get('value'));
      } else throw new Error('Unsupported schema property at ' + at(entry));
    }
    return fields;
  }
  if (site.isIdentifier()) {
    const declaration = site.scope.getBinding(site.node.name)?.path;
    if (declaration?.isVariableDeclarator() && declaration.get('init').node) return schema(declaration.get('init'));
  }
  if (spelling(site) === 'Number.MAX_SAFE_INTEGER') return Number.MAX_SAFE_INTEGER;
  if (call(site)) {
    const name = spelling(site.get('callee'));
    const args = site.get('arguments').map(schema);
    // The registry's three declaration helpers construct JSON Schema only.
    // Validate the helper bodies below so their meaning cannot silently drift.
    if (name === 'object') return { type: 'object', properties: args[0] ?? {}, required: args[1] ?? [], additionalProperties: false };
    if (name === 'array') return { type: 'array', items: args[0], ...args[1] };
    if (name === 'choice') return { type: 'string', enum: args };
  }
  throw new Error('Unsupported command parameter expression at ' + at(site) + ': ' + site.toString());
}

function checkSchemaHelpers(scope) {
  const expected = {
    object: "(properties = {}, required = []) => ({ type: 'object', properties, required, additionalProperties: false })",
    array: "(items, bounds = {}) => ({ type: 'array', items, ...bounds })",
    choice: "(...values) => ({ type: 'string', enum: values })",
  };
  for (const [name, contract] of Object.entries(expected)) {
    const definition = scope.getBinding(name).path.get('init');
    const canonical = text => text.replace(/\s|,(?=\s*\})/g, '');
    if (canonical(definition.toString()) !== canonical(contract)) throw new Error('Review schema helper ' + at(definition));
  }
}

function flatDefinitions(array) {
  if (array.isIdentifier()) return flatDefinitions(array.scope.getBinding(array.node.name).path.get('init'));
  if (!array.isArrayExpression()) throw new Error('Expected a command definition array at ' + at(array));
  return array.get('elements').flatMap(entry =>
    entry.isSpreadElement() ? flatDefinitions(entry.get('argument')) : [entry]);
}

function customCalls(adapter) {
  const result = [];
  adapter.p.traverse({
    'CallExpression|OptionalCallExpression'(p) {
      const callee = spelling(p.get('callee'));
      if (!['api.call', 'api.read'].includes(callee)) return;
      result.push({
        operation: callee.slice(4),
        site: location(p),
        target: requireLiteral(p.get('arguments')[0], 'StringLiteral'),
      });
    },
  });
  return result;
}

function resolution(graph, entry, command) {
  const [namespace, name] = entry.target.split('.');
  const matches = graph.target(namespace, name);
  const resolved = matches.flatMap(graph.values);
  if (entry.operation === 'call') {
    if (resolved.length !== 1 || !resolved[0].p.isFunction()) {
      throw new Error(command + ': ' + entry.target + ' does not resolve to one function at '
        + entry.site.file + ':' + entry.site.line + ' (' + resolved.map(r => at(r.p)).join(', ') + ')');
    }
    const declaration = matches.find(match => graph.values(match).length).p;
    return { ...entry, kind: 'method', binding: location(declaration), implementation: describes(resolved[0].p), root: resolved[0] };
  }
  if (matches.length !== 1 || resolved.length !== 1 || resolved[0].p.isFunction()) {
    throw new Error(command + ': ' + entry.target + ' does not resolve to one declared value at '
      + entry.site.file + ':' + entry.site.line);
  }
  const value = resolved[0].p;
  const property = matches[0].p.parentPath;
  const declarator = value.parentPath?.isVariableDeclarator() ? value.parentPath : null;
  return {
    ...entry, kind: 'property-read',
    binding: location(property.isObjectProperty() ? property : matches[0].p),
    provenance: {
      ...location(declarator || value),
      ...(declarator?.get('id').isIdentifier() ? { name: declarator.node.id.name } : {}),
      type: value.node.type,
      ...('value' in value.node ? { value: value.node.value } : {}),
    },
  };
}

function readCommands(graph) {
  let scope;
  const { program } = graph.modules.get(definitionsFile);
  program.traverse({
    VariableDeclarator(p) {
      if (p.get('id').isIdentifier({ name: 'definitions' })) scope = p.scope;
    },
  });
  if (!scope) throw new Error('Command registry definition array is missing');
  checkSchemaHelpers(scope);
  const factory = scope.getBinding('command').path;
  let factoryCall;
  factory.traverse({
    CallExpression(p) { if (spelling(p.get('callee')) === 'api.call') factoryCall = p; },
  });
  if (!factoryCall || !factoryCall.get('arguments')[0].isIdentifier({ name: 'target' })) {
    throw new Error('Review the command factory at ' + at(factory));
  }

  const commands = flatDefinitions(scope.getBinding('definitions').path.get('init')).map(entry => {
    const standard = call(entry) && entry.get('callee').isIdentifier({ name: 'command' });
    const [idNode, titleNode, params, mutatesNode, undoNode, targetNode] = standard ? entry.get('arguments') :
      ['id', 'title', 'params', 'mutates', 'undo', 'target'].map(name => field(entry, name));
    const id = requireLiteral(idNode, 'StringLiteral');
    const title = requireLiteral(titleNode, 'StringLiteral');
    const target = requireLiteral(targetNode, 'StringLiteral');
    const mutates = requireLiteral(mutatesNode, 'BooleanLiteral');
    const undo = requireLiteral(undoNode, 'StringLiteral');
    const adapter = standard ? { p: factoryCall.getFunctionParent() } : graph.values(graph.ref(field(entry, 'run')))[0];
    if (!adapter?.p.isFunction()) throw new Error(id + ': missing adapter at ' + at(entry));
    const calls = standard ? [{ operation: 'call', target, site: location(factoryCall) }] : customCalls(adapter);
    if (!calls.some(item => item.target === target)) throw new Error(id + ': declared target is not used in adapter at ' + at(entry));
    const links = calls.map(item => resolution(graph, item, id));
    if (mutates && links.find(item => item.target === target).kind === 'property-read') {
      throw new Error(id + ': property read is marked mutating at ' + at(entry));
    }
    const definition = {
      adapter: describes(adapter.p), declared: location(entry), id, mutates, undo, params: schema(params), target, title,
      targetKind: links.find(item => item.target === target).kind,
      targets: links.map(({ root, ...link }) => link),
    };
    return { definition, roots: links.flatMap(link => link.root ? [link.root] : []), adapter };
  });
  if (new Set(commands.map(row => row.definition.id)).size !== commands.length) throw new Error('Duplicate command identifier');
  return commands.sort((a, b) => a.definition.id.localeCompare(b.definition.id, 'en'));
}

module.exports = { readCommands };
