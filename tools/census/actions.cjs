'use strict';

const { at, call, displayName, key, location, member, spelling } = require('./graph.cjs');
const { resolveElement } = require('./trace.cjs');

const nativeEvent = /^(?:click|dblclick|auxclick|contextmenu|mouse\w+|pointer\w+|lostpointercapture|touch\w+|wheel|key\w+|input|beforeinput|change|submit|focus\w*|blur|drag\w*|drop|copy|cut|paste|resize|scroll|toggle|vm-[\w-]+)$/;
const versionBinding = 'VibeMolAssets.version';

function isListener(p) {
  if (!call(p)) return false;
  const callee = p.get('callee');
  return member(callee) && key(callee.get('property'), callee.node.computed) === 'addEventListener';
}

function eventValues(p) {
  if (p.isStringLiteral()) return [p.node.value];
  if (p.isIdentifier()) {
    const binding = p.scope.getBinding(p.node.name)?.path;
    const loop = binding?.findParent(parent => parent.isForOfStatement());
    const rhs = loop?.get('right');
    if (rhs?.isArrayExpression()) return rhs.get('elements').filter(x => x.isStringLiteral()).map(x => x.node.value);
  }
  return [p.toString()];
}

function elementDescription(graph, site, env) {
  return resolveElement(graph, graph.ref(site, env)) || site.toString();
}

function lexicalHandlers(graph, callback, env) {
  return graph.values(graph.ref(callback, env)).filter(value => value.p.isFunction());
}

function enclosingFunction(site) {
  const names = [];
  for (let fn = site.getFunctionParent(); fn; fn = fn.getFunctionParent()) {
    names.unshift(displayName(fn));
  }
  return names.join(' > ') || '<module>';
}

function functionContext(graph) {
  const contexts = new WeakMap();
  const directCaller = new WeakMap();
  function record(map, fn, value) {
    const list = map.get(fn.node) || [];
    list.push(value);
    map.set(fn.node, list);
  }

  for (const { program } of graph.modules.values()) {
    program.traverse({
      'CallExpression|OptionalCallExpression'(p) {
        const callee = p.get('callee');
        const name = spelling(callee).split('.').pop();
        // Component factories receive the DOM elements and implementation
        // callbacks as a dependency object. UI helpers take the click action
        // as a parameter. Keep their statically visible instantiations.
        if (!/^(?:create|install|append|build|bind|wire|mount|render|button|offer)/i.test(name || '')) return;
        for (const fn of lexicalHandlers(graph, callee, null)) {
          const args = p.get('arguments').map(a => graph.ref(a));
          record(contexts, fn.p, graph.bindArgs(fn.p, args, fn.env, p));
          record(directCaller, fn.p, p);
        }
      },
    });
  }
  return { contexts, directCaller };
}

function contextsFor(site, contexts) {
  for (let owner = site.getFunctionParent(); owner; owner = owner.getFunctionParent()) {
    const matches = contexts.get(owner.node);
    if (matches?.length) return [...matches];
  }
  return [null];
}

function unwrapElement(p, graph, env, visited = new Set()) {
  if (!p?.node || visited.has(p.node)) return [];
  visited.add(p.node);
  const selector = resolveElement(graph, graph.ref(p, env));
  if (selector && !selector.startsWith('<')) return [selector];
  if (call(p) && spelling(p.get('callee')).endsWith('.querySelectorAll')) {
    const arg = p.get('arguments')[0];
    if (arg?.isStringLiteral()) return [arg.node.value];
  }
  if (p.isIdentifier()) {
    const declaration = p.scope.getBinding(p.node.name)?.path;
    const loop = declaration?.findParent(parent => parent.isForOfStatement());
    if (declaration?.isVariableDeclarator() && !declaration.get('init').node && loop) {
      return unwrapElement(loop.get('right'), graph, env, visited);
    }
  }
  if (p.isArrayExpression()) return p.get('elements').flatMap(value => unwrapElement(value, graph, env, visited));
  return graph.values(graph.ref(p, env)).filter(value => value.p.node !== p.node)
    .flatMap(value => unwrapElement(value.p, graph, value.env, visited));
}

function findActions(graph, html) {
  const result = [];
  const byTarget = new Map();
  const { contexts, directCaller } = functionContext(graph);

  function add(row, path, callback, env) {
    const selector = row.target;
    const roots = callback ? lexicalHandlers(graph, callback, env) : [];
    const binding = row.binding ? [row.binding.file, row.binding.line, row.binding.column].join(':') : at(path);
    const fingerprint = [at(path), binding, row.event, selector, row.label || ''].join('|');
    const priorAction = seen.get(fingerprint);
    if (priorAction) {
      for (const root of roots) {
        if (!priorAction.roots.some(old => old.p.node === root.p.node && old.env === root.env)) priorAction.roots.push(root);
      }
      priorAction.action.handlers = [...new Set(priorAction.roots.map(root => at(root.p)))];
      if (roots.length) delete priorAction.action.unresolvedHandler;
      return priorAction;
    }
    const action = {
      ...row,
      registration: location(path),
      enclosingFunction: enclosingFunction(path),
      ...(path.parentPath.isVariableDeclarator() && path.parentPath.get('id').isIdentifier()
        ? { registrationVariable: path.parentPath.node.id.name } : {}),
      handler: callback ? callback.toString().split('\n')[0] : row.handler,
      handlers: [...new Set(roots.map(root => at(root.p)))],
      ...(callback && !roots.length ? { unresolvedHandler: location(callback) } : {}),
    };
    const entry = { action, roots };
    result.push(entry);
    seen.set(fingerprint, entry);
    if (row.event === 'click' && selector && roots.length) {
      const prior = byTarget.get(selector) || [];
      prior.push(...roots);
      byTarget.set(selector, prior);
    }
    return entry;
  }

  const seen = new Map();
  const inactive = new Set();
  function registration(p, target, event, handler) {
    const sources = eventValues(event).filter(name => nativeEvent.test(name) || !event.isStringLiteral());
    if (!sources.length || !handler.node) return;
    const owner = p.getFunctionParent();
    const callers = owner ? directCaller.get(owner.node) || [] : [];
    const instances = contextsFor(p, contexts);
    for (const [index, env] of instances.entries()) {
      const eventTargets = [...new Set(unwrapElement(target, graph, env))];
      let origin = p;
      let label;
      if (callers[index] && (handler.isIdentifier() || target.isIdentifier() && resolveElement(graph, graph.ref(target, env)).startsWith('<'))) {
        origin = callers[index];
        const first = origin.get('arguments')[0];
        if (first?.isStringLiteral()) label = first.node.value;
      }
      const options = origin !== p ? origin.get('arguments')[0] : null;
      const groupVectorRow = owner && displayName(owner) === 'buildVectorRow' && options?.isObjectExpression()
        && options.get('properties').some(prop => prop.isObjectProperty()
          && key(prop.get('key'), prop.node.computed) === 'kind' && prop.get('value').isStringLiteral({ value: 'group' }));
      for (const type of sources) {
        for (const selector of eventTargets.length ? eventTargets : [elementDescription(graph, target, env)]) {
          const entry = add({ target: selector, ...(label ? { label } : {}), event: type,
            owner: owner ? displayName(owner) : null,
            receiver: spelling(target),
            ...(groupVectorRow ? { vectorGroup: true } : {}),
            source: 'listener', binding: location(p) }, origin, handler, env);
          // The vector-group factory invocation omits the optional remove
          // callback. Its conditional branch does not mount a Remove button.
          const guard = p.findParent(parent => parent.isIfStatement()
            && parent.get('test').isIdentifier({ name: 'remove' }));
          if (owner && displayName(owner) === 'buildVectorRow' && guard && options?.isObjectExpression()
              && options.get('properties').every(prop => prop.isObjectProperty() && key(prop.get('key'), prop.node.computed) !== 'remove')) {
            inactive.add(entry);
          }
        }
      }
    }
  }

  for (const { program } of graph.modules.values()) {
    program.traverse({
      FunctionDeclaration(p) {
        if (p.node.loc.filename !== 'assets/app/js/app.js'
            || !p.get('id').isIdentifier({ name: 'handleUndoRedoHotkey' })) return;
        for (const label of ['Cmd/Ctrl+Z', 'Cmd/Ctrl+Shift+Z / Ctrl+Y']) {
          add({ target: 'keyboard', event: 'keydown', label, source: 'shortcut', owner: 'handleUndoRedoHotkey' }, p, p, null);
        }
      },
      'CallExpression|OptionalCallExpression'(p) {
        const args = p.get('arguments');
        if (isListener(p) && args.length >= 2) {
          registration(p, p.get('callee').get('object'), args[0], args[1]);
          return;
        }
        if (p.node.loc.filename === 'assets/app/js/app.js' && p.get('callee').isIdentifier({ name: 'bind' })
            && args.length === 4 && ['down', 'up'].includes(args[0].node.value)) {
          add({
            event: args[0].node.value === 'down' ? 'keydown' : 'keyup',
            target: 'keyboard',
            label: args[2].node.value ?? args[2].toString(),
            mode: args[1].toString(),
            source: 'shortcut',
          }, p, args[3], null);
        }
      },
      AssignmentExpression(p) {
        const lhs = p.get('left');
        if (!member(lhs) || p.node.operator !== '=') return;
        const prop = key(lhs.get('property'), lhs.node.computed);
        if (prop?.startsWith('on') && nativeEvent.test(prop.slice(2))) {
          // The member name itself is the literal event for an on* binding.
          const event = lhs.get('property');
          const handler = p.get('right');
          const owner = p.getFunctionParent();
          const callers = owner ? directCaller.get(owner.node) || [] : [];
          for (const [index, env] of contextsFor(p, contexts).entries()) {
            const object = lhs.get('object');
            const selector = elementDescription(graph, object, env);
            const invocation = callers[index];
            const first = invocation?.get('arguments')[0];
            const label = first?.isStringLiteral() ? first.node.value : undefined;
            const origin = invocation && (handler.isIdentifier() || selector.startsWith('<')) ? invocation : p;
            add({ event: prop.slice(2), target: selector,
              ...(label ? { label } : {}), source: 'handler property',
              owner: owner ? displayName(owner) : null, receiver: spelling(object), binding: location(event) }, origin, handler, env);
          }
          return;
        }
        if (p.node.loc.filename === 'assets/app/js/app.js' && prop === 'textContent'
            && p.get('right').toString().includes('APP_VERSION')
            && p.scope.getBinding('APP_VERSION')?.path.get('init').toString() === 'window.VibeMolAssets.version') {
          add({ event: 'read', target: elementDescription(graph, lhs.get('object'), null),
            source: 'property read', readBindings: [versionBinding], handler: 'Read the stamped app version' }, p, null, null);
        }
      },
    });
  }

  const controls = html.controls.map(control => {
    const attrs = control.attributes;
    const target = attrs.id ? '#' + attrs.id : attrs['data-action'] ? '[data-action="' + attrs['data-action'] + '"]'
      : control.tag + '[role="' + attrs.role + '"]';
    const matched = result.filter(({ action }) => action.target === target).map(({ action }) => action.registration);
    if (!matched.length || Object.keys(control.events).length) {
      result.push({
        action: {
          ...control, target, event: Object.keys(control.events).map(name => name.slice(2)).join(', ') || 'native or delegated',
          handler: Object.values(control.events).join('; ') || null,
          registration: control.site, enclosingFunction: '<markup>', source: 'index.html control', handlers: [],
        },
        roots: [],
      });
    }
    return { ...control, target, registrations: matched };
  });

  for (const { action } of result) {
    const { file, line, column } = action.registration;
    action.id = [file, line, column, action.event, action.target].join(':');
  }
  const byId = new Map();
  for (const entry of result) {
    const collisions = byId.get(entry.action.id) || [];
    collisions.push(entry);
    byId.set(entry.action.id, collisions);
  }
  for (const collisions of byId.values()) {
    if (collisions.length < 2) continue;
    for (const [i, { action }] of collisions.entries()) action.id += ':' + (i + 1);
  }
  return { actions: result.filter(entry => !inactive.has(entry)), controls, byTarget };
}

module.exports = { findActions };
