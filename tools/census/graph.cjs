'use strict';

const fs = require('node:fs');
const path = require('node:path');

function babel(name) {
  return require(process.env.VIBEMOL_BABEL_ROOT
    ? path.join(process.env.VIBEMOL_BABEL_ROOT, name) : '@babel/' + name);
}
const parser = babel('parser');
const traverse = babel('traverse').default;

const member = p => p.isMemberExpression() || p.isOptionalMemberExpression();
const call = p => p.isCallExpression() || p.isOptionalCallExpression();
const transparent = new Set(['Object.freeze', 'Object.seal', 'Object.preventExtensions']);
const domCalls = new Set(['getElementById', 'querySelector', 'querySelectorAll', 'closest', 'createElement']);

function key(p, computed = false) {
  if (!p?.node) return null;
  if (p.isStringLiteral() || p.isNumericLiteral()) return String(p.node.value);
  return !computed && p.isIdentifier() ? p.node.name : null;
}

function spelling(p) {
  if (!p?.node) return '';
  if (p.isIdentifier()) return p.node.name;
  if (member(p)) {
    const name = key(p.get('property'), p.node.computed);
    if (name !== null) return spelling(p.get('object')) + '.' + name;
  }
  return '';
}

function location(p) {
  const { filename: file, start } = p.node.loc;
  return { file, line: start.line, column: start.column + 1 };
}

function at(p) {
  const { file, line, column } = location(p);
  return file + ':' + line + ':' + column;
}

function displayName(p) {
  if (p.node.id?.name) return p.node.id.name;
  if (p.isObjectMethod() || p.isClassMethod()) return key(p.get('key'), p.node.computed) || '<computed method>';
  if (p.parentPath?.isObjectProperty()) return key(p.parentPath.get('key'), p.parentPath.node.computed) || '<computed member>';
  if (p.parentPath?.isVariableDeclarator() && p.parentPath.get('id').isIdentifier()) return p.parentPath.node.id.name;
  if (p.parentPath?.isAssignmentExpression()) return spelling(p.parentPath.get('left')) || '<assigned handler>';
  return '<callback>';
}

function describes(p) {
  return { ...location(p), name: displayName(p) };
}

function returns(p) {
  const body = p.get('body');
  if (!body.isBlockStatement()) return [body];
  const values = [];
  body.traverse({
    Function(child) { child.skip(); },
    ReturnStatement(child) {
      const argument = child.get('argument');
      if (argument.node) values.push(argument);
    },
  });
  return values;
}

function unique(refs) {
  const seen = new Set();
  return refs.filter(ref => {
    if (!ref || seen.has(ref.p.node)) return false;
    seen.add(ref.p.node);
    return true;
  });
}

function buildGraph(files, root) {
  const modules = new Map();
  const globals = new Map();
  const lexical = new Map();
  const declarations = [];
  let environmentSerial = 0;

  for (const file of files) {
    const source = fs.readFileSync(path.join(root, file), 'utf8');
    const ast = parser.parse(source, { sourceFilename: file, sourceType: 'unambiguous' });
    traverse(ast, {
      Program(p) {
        for (const [name, binding] of Object.entries(p.scope.bindings)) {
          if (lexical.has(name)) lexical.set(name, null);
          else lexical.set(name, binding);
        }
        modules.set(file, { source, ast, program: p });
      },
      AssignmentExpression(p) {
        const lhs = spelling(p.get('left'));
        const match = /^(?:global|window|globalThis)\.(\w+)$/.exec(lhs);
        if (p.node.operator === '=' && match) {
          const assignments = globals.get(match[1]) || [];
          assignments.push(p.get('right'));
          globals.set(match[1], assignments);
        }
      },
      Function(p) { declarations.push(p); },
    });
  }

  const cache = new WeakMap();
  const environments = new WeakMap();
  const ref = (p, env = null) => p?.node ? { p, env } : null;

  function bindArgs(fn, args, env, site) {
    // A factory or wrapper is evaluated only for the exact call site. Keep
    // lexical parameter bindings distinct across different factory instances.
    let bySite = environments.get(fn.node);
    if (!bySite) environments.set(fn.node, bySite = new Map());
    const id = at(site) + ':' + (env?.id || 0);
    if (bySite.has(id)) return bySite.get(id);
    const next = { id: ++environmentSerial, parent: env, values: new Map() };
    bySite.set(id, next);
    fn.get('params').forEach((param, i) => {
      const argument = args[i];
      const pattern = param.isAssignmentPattern() ? param.get('left') : param;
      const actual = argument || (param.isAssignmentPattern() ? ref(param.get('right'), next) : null);
      if (actual) bindPattern(pattern, actual, next);
    });
    return next;
  }

  function bindPattern(pattern, value, env) {
    if (pattern.isIdentifier()) {
      const binding = pattern.scope.getBinding(pattern.node.name);
      if (binding) env.values.set(binding, value);
    } else if (pattern.isObjectPattern()) {
      for (const field of pattern.get('properties')) {
        if (!field.isObjectProperty()) continue;
        const name = key(field.get('key'), field.node.computed);
        const selected = readMember(value, name);
        if (!selected.length) continue;
        const actual = field.get('value');
        bindPattern(actual.isAssignmentPattern() ? actual.get('left') : actual, selected[0], env);
      }
    }
  }

  function bindingRefs(binding, name, env) {
    for (let scope = env; scope; scope = scope.parent) {
      if (scope.values.has(binding)) return [scope.values.get(binding)];
    }
    if (!binding) return [];
    const p = binding.path;
    if (p.isFunctionDeclaration() || p.isClassDeclaration()) return [ref(p, env)];
    if (!p.isVariableDeclarator()) return [];
    const id = p.get('id');
    const init = p.get('init');
    const values = [];
    if (init.node && !init.isNullLiteral()) values.push(ref(init, env));
    for (const write of binding.constantViolations) {
      if (write.isAssignmentExpression({ operator: '=' }) && write.get('left').isIdentifier({ name })) {
        const right = write.get('right');
        if (!right.isNullLiteral()) values.push(ref(right, env));
      }
    }
    if (id.isIdentifier()) return values;
    if (!id.isObjectPattern()) return [];
    const field = id.get('properties').find(prop => {
      if (!prop.isObjectProperty()) return false;
      const value = prop.get('value');
      return (value.isAssignmentPattern() ? value.get('left') : value).isIdentifier({ name });
    });
    return field ? values.flatMap(value => readMember(value, key(field.get('key'), field.node.computed))) : [];
  }

  function readMember(holder, name, seen = new Set()) {
    if (!holder || name === null) return [];
    const { p, env } = holder;
    const token = at(p) + ':' + name;
    if (seen.has(token)) return [];
    const next = new Set(seen).add(token);
    if (p.isIdentifier() && /^(?:global|window|globalThis)$/.test(p.node.name)) {
      return (globals.get(name) || []).map(site => ref(site));
    }
    if (p.isObjectExpression()) {
      for (const field of p.get('properties').reverse()) {
        if (field.isSpreadElement()) {
          const matches = readMember(ref(field.get('argument'), env), name, next);
          if (matches.length) return matches;
        } else if (key(field.get('key'), field.node.computed) === name) {
          return [ref(field.isObjectMethod() ? field : field.get('value'), env)];
        }
      }
      return [];
    }
    if (call(p) && spelling(p.get('callee')) === 'Object.assign') {
      for (const source of [...p.get('arguments')].reverse()) {
        const matches = readMember(ref(source, env), name, next);
        if (matches.length) return matches;
      }
      return [];
    }
    return unique(values(holder).flatMap(value => value.p.node === p.node ? [] : readMember(value, name, next)));
  }

  function values(refValue) {
    if (!refValue) return [];
    const { p, env } = refValue;
    let entries = cache.get(p.node);
    if (!entries) cache.set(p.node, entries = new Map());
    if (entries.has(env)) return entries.get(env);
    entries.set(env, []);
    let result = [refValue];
    if (p.isIdentifier()) {
      const name = p.node.name;
      const binding = p.scope.getBinding(name) || lexical.get(name);
      result = bindingRefs(binding, name, env).flatMap(values);
    } else if (member(p)) {
      result = readMember(ref(p.get('object'), env), key(p.get('property'), p.node.computed)).flatMap(values);
    } else if (p.isAssignmentExpression({ operator: '=' })) {
      result = values(ref(p.get('right'), env));
    } else if (p.isLogicalExpression()) {
      result = [p.get('left'), p.get('right')].flatMap(child => values(ref(child, env)));
    } else if (p.isConditionalExpression()) {
      result = [p.get('consequent'), p.get('alternate')].flatMap(child => values(ref(child, env)));
    } else if (call(p)) {
      const callee = p.get('callee');
      const arguments_ = p.get('arguments');
      if (transparent.has(spelling(callee))) {
        result = values(ref(arguments_[0], env));
      } else if (member(callee) && domCalls.has(key(callee.get('property'), callee.node.computed))) {
        // The DOM call is the end of a selector trace, even through a helper.
        result = [refValue];
      } else if (member(callee) && key(callee.get('property'), callee.node.computed) === 'bind') {
        result = values(ref(callee.get('object'), env));
      } else if (spelling(callee) !== 'Object.assign') {
        result = values(ref(callee, env)).filter(value => value.p.isFunction()).flatMap(fn => {
          const next = bindArgs(fn.p, arguments_.map(arg => ref(arg, env)), fn.env, p);
          return returns(fn.p).flatMap(site => values(ref(site, next)));
        });
      }
    }
    result = unique(result);
    entries.set(env, result);
    return result;
  }

  function target(namespace, memberName) {
    const fromGlobal = globals.get(namespace) || [];
    const holders = fromGlobal.length ? fromGlobal.map(p => ref(p)) : bindingRefs(lexical.get(namespace), namespace, null);
    return unique(holders.flatMap(holder => readMember(holder, memberName)));
  }

  return { modules, globals, declarations, ref, values, target, bindArgs, readMember, bindingRefs };
}

module.exports = { at, buildGraph, call, describes, displayName, key, location, member, spelling };
