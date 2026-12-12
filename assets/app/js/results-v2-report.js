(function (global) {
  'use strict';

  const BROWSER_CORE_CAPABILITIES = Object.freeze(['ao-evaluation:4']);
  const BROWSER_CAPABILITIES = Object.freeze([
    ...BROWSER_CORE_CAPABILITIES, 'block:orbitals.spectra@1', 'block:states.configurations@1',
    'block:properties.entries@1',
  ]);

  // §14.3 uses this order to break diagnostic ties at a single path.
  const checkIds = Object.freeze([
    'nuclear-repulsion', 'electron-count-sum', 'electron-count-total', 'probes', 'ao-overlap',
    'gradient-probe', 'display-energy', 'energy-components', 'oscillator-strength', 'mode-norm',
    'mode-orthogonality', 'ghost-modes', 'mode-rigid-motion', 'gradient-invariance', 'orthonormality',
    'sector-bookkeeping', 'sector-limits', 'space-type', 'sector-spin', 'state-spin',
    'ensemble-weights', 'spectrum', 'configurations', 'quadrupole', 'correlation-pair',
    'correlation-bound', 'charge-sum', 'role-occupations', 'embedding-coverage',
  ]);

  function unverifiedReason({ applies = true, hasInput = true, capable = true } = {}) {
    if (!applies) return 'precondition';
    if (!hasInput) return 'missing-input';
    return capable ? null : 'capability';
  }

  function pathString(path) {
    return '$' + path.map(part => typeof part === 'number' ? `[${part}]` : `.${part}`).join('');
  }

  function key(path) {
    return JSON.stringify(path);
  }

  function textCompare(left, right) {
    if (left === right) return 0;
    return left < right ? -1 : 1;
  }

  class DocumentOrder {
    constructor(document) {
      this.positions = new Map();
      this.record(document, []);
    }

    record(value, path) {
      this.positions.set(key(path), this.positions.size);
      if (Array.isArray(value)) {
        value.forEach((child, index) => this.record(child, [...path, index]));
      } else if (value && typeof value === 'object') {
        for (const [name, child] of Object.entries(value)) {
          this.record(child, [...path, name]);
        }
      }
    }

    position(path) {
      for (let length = path.length; length >= 0; length--) {
        const position = this.positions.get(key(path.slice(0, length)));
        if (position !== undefined) return position;
      }
      return 0;
    }

    compare(left, right) {
      return this.position(left) - this.position(right)
        || textCompare(pathString(left), pathString(right));
    }
  }

  class Report {
    constructor(document, { mode = 'strict', capabilities = BROWSER_CORE_CAPABILITIES } = {}) {
      if (mode !== 'strict' && mode !== 'interactive') throw new RangeError('Invalid validation mode.');
      if (!Array.isArray(capabilities) || capabilities.some(capability => !BROWSER_CAPABILITIES.includes(capability))) {
        throw new RangeError('Capability list exceeds the browser Results reader profile.');
      }
      this.mode = mode;
      this.capabilities = capabilities.slice();
      this.order = new DocumentOrder(document);
      this.diagnostics = [];
      this.checks = [];
      this.rejected = new Map();
      this.skipped = new Map();
      this.dropped = new Set();
      this.fatal = false;
    }

    compareDiagnostics(left, right) {
      return this.order.position(left.path) - this.order.position(right.path)
        || checkIds.indexOf(left.check) - checkIds.indexOf(right.check)
        || textCompare(pathString(left.path), pathString(right.path));
    }

    emit(code, path, message, { severity = 'error', check = null } = {}) {
      const diagnostic = { severity, code, path, message, check };
      this.diagnostics.push(diagnostic);
      return diagnostic;
    }

    reject(path, cause) {
      const pathKey = key(path);
      const previous = this.rejected.get(pathKey);
      if (previous && this.compareDiagnostics(cause, previous.cause) >= 0) return false;
      this.rejected.set(pathKey, { path, cause });
      return true;
    }

    skip(path, code) {
      this.skipped.set(key(path), { path, code });
    }

    drop(path) {
      this.dropped.add(key(path));
    }

    usable(path) {
      for (let length = path.length; length >= 0; length--) {
        const prefix = key(path.slice(0, length));
        if (this.rejected.has(prefix) || this.skipped.has(prefix) || this.dropped.has(prefix)) return false;
      }
      return true;
    }

    invariant(check, path, status, { reason, code } = {}) {
      const entry = { check, path: pathString(path), status };
      if (reason !== undefined) entry.reason = reason;
      if (code !== undefined) entry.code = code;
      this.checks.push({ path, entry });
    }

    unverifiedIf(check, path, conditions) {
      const reason = unverifiedReason(conditions);
      if (reason === null) return false;
      this.invariant(check, path, 'unverified', { reason });
      return true;
    }

    result() {
      const diagnostics = this.diagnostics.slice()
        .sort((left, right) => this.compareDiagnostics(left, right))
        .map(({ severity, code, path, message }) => ({ severity, code, path: pathString(path), message }));
      const checks = this.checks.slice()
        .sort((left, right) => this.order.compare(left.path, right.path)
          || textCompare(left.entry.check, right.entry.check))
        .map(row => row.entry);
      const ordered = records => Array.from(records.values())
        .sort((left, right) => this.order.compare(left.path, right.path));
      return {
        conforms: diagnostics.every(item => item.severity !== 'error'),
        mode: this.mode,
        capabilities: this.capabilities.slice(),
        diagnostics,
        checks,
        rejected: ordered(this.rejected).map(({ path, cause }) => ({ path: pathString(path), code: cause.code })),
        skipped: ordered(this.skipped).map(({ path, code }) => ({ path: pathString(path), code })),
      };
    }
  }

  global.VibeMolResultsReport = Object.freeze({ Report, BROWSER_CORE_CAPABILITIES, BROWSER_CAPABILITIES });
})(typeof window !== 'undefined' ? window : globalThis);
