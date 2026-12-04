'use strict';

const { at, call, describes, key, location, member, spelling } = require('./graph.cjs');

const FRAME_REQUEST = /(^|\.)requestAnimationFrame$/;
const callbacks = new Set([
  'every', 'filter', 'find', 'findIndex', 'flatMap', 'forEach', 'map', 'reduce',
  'some', 'sort', 'then', 'catch', 'finally', 'queueMicrotask', 'requestAnimationFrame',
  'setTimeout', 'setInterval', 'Promise', 'from',
]);
const nativeReceivers = new Set([
  'Array', 'Blob', 'console', 'CSS', 'document', 'JSON', 'Map', 'Math', 'Number',
  'Object', 'performance', 'Reflect', 'RegExp', 'Set', 'String', 'URL', 'URLSearchParams',
  'Date', 'Intl', 'THREE',
]);
const nativeCalls = new Set([
  'Array', 'BigInt', 'Boolean', 'decodeURIComponent', 'encodeURIComponent', 'Error',
  'fetch', 'isFinite', 'Number', 'parseFloat', 'parseInt', 'queueMicrotask',
  'requestAnimationFrame', 'cancelAnimationFrame', 'setTimeout', 'clearTimeout',
  'setInterval', 'clearInterval', 'String', 'structuredClone', 'TypeError',
]);

function memberName(p) {
  return p.isIdentifier() ? p.node.name : member(p) ? key(p.get('property'), p.node.computed) : null;
}

function waitedFrame(site) {
  if (!FRAME_REQUEST.test(spelling(site.get('callee')))) return false;
  for (let p = site.parentPath; p; p = p.parentPath) {
    if (p.isAwaitExpression() || p.isReturnStatement() && p.get('argument').node === site.node) return true;
    if (p.isNewExpression() && spelling(p.get('callee')) === 'Promise') return true;
    if (p.isFunction() && !p.parentPath.isNewExpression()) break;
  }
  return false;
}

function makeTracer(graph, actionsByTarget) {
  const functions = {};
  const unresolved = {};
  const knownCalls = new WeakMap();
  const actions = actionsByTarget || new Map();

  function showFunction(p) {
    const id = at(p);
    functions[id] ||= describes(p);
    return id;
  }

  function showUnresolved(p, reason) {
    const id = at(p);
    unresolved[id] ||= { ...location(p), expression: p.get('callee').toString(), reason };
    return id;
  }

  function matches(site, env) {
    const { node } = site;
    let entries = knownCalls.get(node);
    if (!entries) knownCalls.set(node, entries = new Map());
    if (entries.has(env)) return entries.get(env);
    const callee = site.get('callee');
    const name = memberName(callee);
    const known = graph.values(graph.ref(callee, env)).filter(r => r.p.isFunction());
    const paths = known.map(fn => graph.ref(fn.p, graph.bindArgs(fn.p,
      site.get('arguments').map(arg => graph.ref(arg, env)), fn.env, site)));
    const spelling_ = spelling(callee);
    const element = member(callee) && name === 'click'
      ? resolveElement(graph, graph.ref(callee.get('object'), env)) : '';
    const domActivation = element.startsWith('#') ? actions.get(element) || [] : [];
    const pathsThroughCallbacks = callbacks.has(name) ?
      site.get('arguments').flatMap(arg => graph.values(graph.ref(arg, env)).filter(r => r.p.isFunction()))
      : [];
    const dynamic = !known.length && !domActivation.length
      && (!spelling_ || !nativeReceivers.has(spelling_.split('.')[0])
        && !nativeCalls.has(spelling_) && !callbacks.has(name));
    const result = { paths: [...paths, ...pathsThroughCallbacks, ...domActivation], dynamic };
    entries.set(env, result);
    return result;
  }

  function collect(roots, activationSites = []) {
    const reachable = new Set();
    const dynamic = new Set();
    const frameWaits = new Map();
    const readBindings = new Set();
    const targetNodes = new Set();
    const pending = [...roots];

    function scan(p, env) {
      if (waitedFrame(p)) frameWaits.set(at(p), location(p));
      const { paths, dynamic: unresolvedCall } = matches(p, env);
      pending.push(...paths);
      if (unresolvedCall) dynamic.add(showUnresolved(p, member(p.get('callee')) && p.get('callee').node.computed
        ? 'computed member' : 'callee could not be determined statically'));
    }

    for (const site of activationSites) scan(site.p, site.env);
    while (pending.length) {
      const fn = pending.pop();
      if (!fn?.p.isFunction() || targetNodes.has(fn.p.node)) continue;
      targetNodes.add(fn.p.node);
      reachable.add(showFunction(fn.p));
      fn.p.traverse({
        Function(p) { p.skip(); },
        'CallExpression|OptionalCallExpression|NewExpression'(p) { scan(p, fn.env); },
        'MemberExpression|OptionalMemberExpression'(p) {
          const name = spelling(p);
          if (/^(window|global|globalThis)\.VibeMol\w+\.\w+$/.test(name)) {
            readBindings.add(name.replace(/^[^.]+\./, ''));
          }
        },
      });
    }
    return {
      reachable: [...reachable].sort(),
      unresolved: [...dynamic].sort(),
      frameWaits: [...frameWaits.values()],
      readBindings: [...readBindings].sort(),
    };
  }

  return { collect, functions, unresolved };
}

function resolveElement(graph, reference, visited = new Set()) {
  if (!reference) return '';
  const { p, env } = reference;
  if (visited.has(p.node)) return '';
  visited.add(p.node);
  if (call(p)) {
    const name = spelling(p.get('callee'));
    const argument = p.get('arguments')[0];
    const first = argument?.isStringLiteral() ? argument
      : graph.values(graph.ref(argument, env)).find(value => value.p.isStringLiteral())?.p;
    if (first?.isStringLiteral()) {
      if (/^document\.getElementById$/.test(name)) return '#' + first.node.value;
      if (/\.(querySelector|closest)$/.test(name)) return first.node.value;
      if (name === 'document.createElement') return '<' + first.node.value + '>';
    }
  }
  if (p.isIdentifier() && ['document', 'window', 'global', 'globalThis'].includes(p.node.name)) return p.node.name;
  const resolved = graph.values(reference);
  const alternatives = new Set(resolved
    .filter(r => r.p.node !== p.node)
    .map(r => resolveElement(graph, r, visited)).filter(Boolean));
  return alternatives.size === 1 ? [...alternatives][0] : '';
}

module.exports = { makeTracer, resolveElement };
