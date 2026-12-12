(function (global) {
  'use strict';

  const units = [
    [['orbitals', 'sets', null], ['id', 'kind', 'spin', 'coefficients', 'coefficientsImag', 'energies', 'occupations'], ['density', 'partner', 'stage']],
    [['stages', null], ['id', 'method'], ['parent']],
    [['orbitals', 'spaces', null], ['id', 'set', 'type', 'subspaces'], []],
    [['orbitals', 'spectra', null], ['id', 'space', 'density', 'occupations'], ['stage']],
    [['sectors', null], ['id', 'space', 'electrons'], ['stage']],
    [['states', null, 'configurations'], ['set', 'rows', 'basis', 'entries', 'representedWeight', 'truncation'], []],
    [['states', null], ['index', 'label', 'energy', 'root'], ['sector', 'displayEnergy', 'gradientOf', 'dipoleStage']],
    [['stateAveraging', null], ['id', 'members'], ['stage', 'displayEnergy', 'members']],
    [['transitions', null], ['from', 'to', 'dipole', 'oscillatorStrength'], ['gap', 'stage']],
    [['properties', 'entries', null], ['property', 'values', 'set', 'rows', 'space', 'measure'], ['stage']],
    [['vibrations'], ['method', 'frequencies', 'modes', 'state'], ['energy']],
  ];
  const structural = new Set([
    'space-set', 'sector-space', 'limit-subspace', 'spectrum-space', 'spectrum-density',
    'property-set', 'property-space', 'property-owned-state', 'configurations-set', 'transition-state',
    'vibrations-state', 'probe-set',
  ]);
  const annotations = new Set([
    'set-density', 'partner', 'stage', 'state-sector', 'ensemble-member', 'property-annotation',
    'energy', 'component', 'gradient-probe-state',
  ]);
  const prefix = (path, base) => path.length >= base.length
    && base.every((part, i) => part === null ? typeof path[i] === 'number' : path[i] === part);

  const disposition = {
    'nuclear-repulsion': ['nuclear-repulsion-mismatch'],
    'electron-count-sum': ['electron-count-mismatch'],
    'electron-count-total': ['electron-count-mismatch'],
    probes: ['certificate-mismatch', 'error', 'coefficients'],
    'gradient-probe': ['gradient-probe-mismatch', 'error', 'field'],
    'display-energy': ['display-energy-mismatch'],
    'energy-components': ['energy-sum-mismatch'],
    'oscillator-strength': ['oscillator-strength-mismatch'],
    'mode-norm': ['non-normalized', 'error', 'field'],
    'mode-orthogonality': ['mode-not-orthogonal', 'error', 'field'],
    'mode-rigid-motion': ['mode-contaminated', 'warning'],
    'gradient-invariance': ['gradient-not-invariant', 'warning'],
    'sector-bookkeeping': ['sector-electron-mismatch', 'error', 'unit'],
    'sector-limits': ['invalid-occupation-limits', 'error', 'field'],
    'space-type': ['invalid-space-type'],
    'sector-spin': ['invalid-spin-sector', 'error', 'paired-sector'],
    'state-spin': ['invalid-spin-sector'],
    'ensemble-weights': ['invalid-state-averaging'],
    spectrum: ['invalid-spectrum', 'error', 'unit'],
    configurations: ['invalid-configurations', 'error', 'unit'],
    quadrupole: ['invalid-property', 'error', 'unit'],
    'correlation-pair': ['invalid-property', 'error', 'unit'],
    'correlation-bound': ['invalid-property'],
    'charge-sum': ['charge-sum-mismatch', 'warning'],
    'role-occupations': ['unexpected-occupation', 'warning'],
  };

  function rejectBasis(relations, cause) {
    relations.report.reject(['basis'], cause);
    for (const entry of relations.entries.set) {
      relations.report.reject(entry.field('coefficients'), cause);
      if (Object.hasOwn(entry.values, 'coefficientsImag')) relations.report.drop(entry.field('coefficientsImag'));
    }
  }

  function firstRejection(report, path) {
    let first;
    for (let length = path.length; length >= 0; length--) {
      const cause = report.rejected.get(JSON.stringify(path.slice(0, length)))?.cause;
      if (cause && (!first || report.compareDiagnostics(cause, first) < 0)) first = cause;
    }
    return first;
  }

  function containReferences(relations) {
    const { report, references } = relations;
    const cascades = new Map();
    let changed = true;
    while (changed) {
      changed = false;
      for (const link of references) {
        if (structural.has(link.kind)) {
          const cause = link.target ? firstRejection(report, link.target) : report.diagnostics
            .filter(item => item.severity === 'error' && prefix(item.path, link.field))
            .sort((a, b) => report.compareDiagnostics(a, b))[0];
          if (cause && report.reject(link.source, cause)) {
            cascades.set(JSON.stringify(link.source), link.source);
            changed = true;
          }
        } else if (annotations.has(link.kind) && (!link.target || !report.usable(link.target))) {
          report.drop(link.field);
        }
      }
    }
    for (const [key, path] of cascades) {
      if (report.rejected.get(key)?.cause === firstRejection(report, path.slice(0, -1))) report.rejected.delete(key);
    }
  }

  function containStructure(relations) {
    const { report } = relations;
    if (report.fatal) return;
    const diagnostics = report.diagnostics.slice().sort((a, b) => report.compareDiagnostics(a, b));
    for (const cause of diagnostics) {
      const { path, code, severity } = cause;
      if (code === 'ignored-self-transition') {
        report.reject(path, cause);
      } else if (severity !== 'error' || [...report.skipped.values()].some(item => prefix(path, item.path))) {
        continue;
      } else if (prefix(path, ['basis'])) {
        rejectBasis(relations, cause);
      } else if (!['undeclared-block', 'missing-required-feature'].includes(code)) {
        const [pattern, required, optionalRefs] = units.find(([base]) => prefix(path, base)) ?? [[], [], []];
        const unit = path.slice(0, pattern.length);
        const field = path[pattern.length];
        if (code === 'out-of-range' && prefix(path, ['orbitals', 'sets', null, 'occupations'])) {
          report.reject(path.slice(0, 4), cause);
        } else if (code === 'invalid-value' && prefix(path, ['checks', 'gradientProbe', 'direction'])) {
          report.reject(path.slice(0, 2), cause);
        } else if (code === 'missing-stage-reference' || code === 'missing-energy-reference' || optionalRefs.includes(field)) {
          report.drop(unit.concat(field === undefined ? [] : [field]));
        } else if (pattern.length && (field === undefined || required.includes(field)
          || (code === 'duplicate' && pattern[0] === 'properties'))) {
          report.reject(unit, cause);
        } else {
          report.reject(pattern.length ? path.slice(0, unit.length + 1) : path, cause);
        }
      }
    }
    containReferences(relations);
  }

  function rejectInvariant(relations, entry, version) {
    const { name, path, message, owner } = entry;
    const [code, defaultSeverity = 'error', effect] = disposition[name];
    const advisory = version === 1 && name !== 'mode-norm';
    const severity = advisory ? 'warning' : defaultSeverity;
    const report = relations.report;
    const cause = report.emit(code, path, message, { severity, check: name });
    report.invariant(name, path, 'inconsistent', { code });
    if (severity === 'warning') return;
    if (effect === 'coefficients') report.reject(owner.concat('coefficients'), cause);
    else if (effect === 'unit') report.reject(owner, cause);
    else if (effect === 'paired-sector') {
      const space = relations.read(owner.concat('space'));
      if (space !== null && typeof space === 'object' && !Array.isArray(space)) report.reject(owner, cause);
    } else if (effect === 'field') report.reject(path, cause);
  }

  global.VibeMolResultsContainment = Object.freeze({
    containStructure, containReferences, rejectBasis, rejectInvariant,
  });
})(typeof window !== 'undefined' ? window : globalThis);
