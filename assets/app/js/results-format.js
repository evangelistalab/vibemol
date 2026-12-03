(function (global) {
  'use strict';

  const UNITS = Object.freeze({
    length: 'bohr', energy: 'hartree', gradient: 'hartree/bohr',
    dipole: 'e*bohr', frequency: 'cm^-1', mass: 'amu',
  });
  const CONVENTIONS = Object.freeze({
    sphericalOrder: 'cca', cartesianOrder: 'cca', primitives: 'normalized',
  });
  const SPINS = Object.freeze(['restricted', 'alpha', 'beta']);
  const SPACES = Object.freeze(['frozen_core', 'core', 'active', 'virtual', 'frozen_virtual']);

  class ResultsError extends Error {
    constructor(code, path, message) {
      super(message);
      this.name = 'ResultsError';
      this.code = code;
      this.path = path;
    }
  }

  function requireValue(condition, code, path, message) {
    if (!condition) throw new ResultsError(code, path, message);
  }

  function object(value, path) {
    requireValue(value !== null && typeof value === 'object' && !Array.isArray(value),
      'invalid-type', path, 'Expected an object.');
  }

  function string(value, path) {
    requireValue(typeof value === 'string', 'invalid-type', path, 'Expected a string.');
  }

  function number(value, path) {
    requireValue(typeof value === 'number', 'invalid-type', path, 'Expected a number.');
    requireValue(Number.isFinite(value), 'non-finite', path, 'Expected a finite number.');
  }

  function integer(value, path, min, max = Number.MAX_SAFE_INTEGER) {
    number(value, path);
    requireValue(Number.isSafeInteger(value) && value >= min && value <= max,
      'out-of-range', path, 'Integer is outside the allowed range.');
  }

  function array(values, path, visit, length) {
    requireValue(Array.isArray(values), 'invalid-type', path, 'Expected an array.');
    if (length !== undefined) {
      requireValue(values.length === length, 'invalid-shape', path, `Expected ${length} items.`);
    }
    values.forEach((value, index) => visit(value, `${path}[${index}]`, index));
  }

  function nonempty(values, path, visit) {
    array(values, path, visit);
    requireValue(values.length > 0, 'invalid-shape', path, 'Expected at least one item.');
  }

  function coordinates(values, path, atomCount) {
    array(values, path, (row, rowPath) => array(row, rowPath, number, 3), atomCount);
  }

  function own(value, key) {
    return Object.hasOwn(value, key);
  }

  function fields(value, path, required, optional, warnings) {
    object(value, path);
    for (const key of required) {
      requireValue(own(value, key), 'missing-field', `${path}.${key}`, 'Required field is missing.');
    }
    for (const key of Object.keys(value).sort()) {
      if (!required.includes(key) && !optional.includes(key)) {
        warnings.push({ code: 'unknown-key', path: `${path}.${key}` });
      }
    }
  }

  function exactFields(value, path, expected, code, warnings) {
    fields(value, path, Object.keys(expected), [], warnings);
    for (const [key, entry] of Object.entries(expected)) {
      requireValue(value[key] === entry, code, `${path}.${key}`, `Expected "${entry}".`);
    }
  }

  function validateStructure(value, warnings) {
    const path = '$.structure';
    fields(value, path, ['atomicNumbers', 'coordinates'], ['charge', 'multiplicity'], warnings);
    nonempty(value.atomicNumbers, `${path}.atomicNumbers`, (z, at) => integer(z, at, 1, 100));
    const atomCount = value.atomicNumbers.length;
    coordinates(value.coordinates, `${path}.coordinates`, atomCount);
    if (own(value, 'charge')) integer(value.charge, `${path}.charge`, -Number.MAX_SAFE_INTEGER);
    if (own(value, 'multiplicity')) integer(value.multiplicity, `${path}.multiplicity`, 1);
    return atomCount;
  }

  function validateBasis(value, atomCount, warnings) {
    const path = '$.basis';
    fields(value, path, ['conventions', 'shells'], [], warnings);
    exactFields(value.conventions, `${path}.conventions`, CONVENTIONS, 'invalid-conventions', warnings);
    let nbf = 0;
    nonempty(value.shells, `${path}.shells`, (shell, at) => {
      fields(shell, at, ['atom', 'l', 'pure', 'exponents', 'coefficients'], [], warnings);
      integer(shell.atom, `${at}.atom`, 0, atomCount - 1);
      integer(shell.l, `${at}.l`, 0, 4);
      requireValue(typeof shell.pure === 'boolean', 'invalid-type', `${at}.pure`, 'Expected a boolean.');
      nonempty(shell.exponents, `${at}.exponents`, (exponent, item) => {
        number(exponent, item);
        requireValue(exponent > 0, 'out-of-range', item, 'Exponent must be positive.');
      });
      array(shell.coefficients, `${at}.coefficients`, number, shell.exponents.length);
      nbf += shell.pure ? 2 * shell.l + 1 : (shell.l + 1) * (shell.l + 2) / 2;
    });
    return nbf;
  }

  function noDuplicate(set, value, path) {
    requireValue(!set.has(value), 'duplicate', path, 'Value already appears in this section.');
    set.add(value);
  }

  function validateOrbitals(value, nbf, warnings) {
    const path = '$.orbitals';
    requireValue(nbf !== undefined, 'missing-field', '$.basis', 'Orbitals require a basis.');
    fields(value, path, ['sets'], [], warnings);
    const seen = new Set();
    nonempty(value.sets, `${path}.sets`, (set, at) => {
      fields(set, at, ['spin', 'coefficients', 'energies', 'occupations'], ['symmetries', 'spaces'], warnings);
      requireValue(SPINS.includes(set.spin), 'invalid-value', `${at}.spin`, 'Unknown spin label.');
      noDuplicate(seen, set.spin, `${at}.spin`);
      nonempty(set.coefficients, `${at}.coefficients`, (row, item) => array(row, item, number, nbf));
      const nmo = set.coefficients.length;
      array(set.energies, `${at}.energies`, number, nmo);
      array(set.occupations, `${at}.occupations`, number, nmo);
      if (own(set, 'symmetries')) array(set.symmetries, `${at}.symmetries`, string, nmo);
      if (own(set, 'spaces')) array(set.spaces, `${at}.spaces`, (space, item) => {
        requireValue(SPACES.includes(space), 'invalid-value', item, 'Unknown orbital space.');
      }, nmo);
    });
    requireValue(!seen.has('restricted') || seen.size === 1,
      'invalid-value', `${path}.sets`, 'Restricted and spin-separated sets cannot be combined.');
  }

  function validateStates(value, atomCount, warnings) {
    const indices = new Set();
    array(value, '$.states', (state, path) => {
      fields(state, path, ['index', 'label', 'energy'], ['multiplicity', 'gradient', 'dipole'], warnings);
      integer(state.index, `${path}.index`, 0);
      noDuplicate(indices, state.index, `${path}.index`);
      string(state.label, `${path}.label`);
      number(state.energy, `${path}.energy`);
      if (own(state, 'multiplicity')) integer(state.multiplicity, `${path}.multiplicity`, 1);
      if (own(state, 'gradient')) coordinates(state.gradient, `${path}.gradient`, atomCount);
      if (own(state, 'dipole')) array(state.dipole, `${path}.dipole`, number, 3);
    });
    return indices;
  }

  function stateReference(indices, index, path) {
    integer(index, path, 0);
    requireValue(indices?.has(index), 'invalid-reference', path, 'State index is not defined.');
  }

  function validateTransitions(value, indices, warnings) {
    const pairs = new Set();
    array(value, '$.transitions', (transition, path) => {
      fields(transition, path, ['from', 'to', 'dipole', 'oscillatorStrength'], [], warnings);
      stateReference(indices, transition.from, `${path}.from`);
      stateReference(indices, transition.to, `${path}.to`);
      noDuplicate(pairs, `${transition.from}:${transition.to}`, path);
      array(transition.dipole, `${path}.dipole`, number, 3);
      number(transition.oscillatorStrength, `${path}.oscillatorStrength`);
    });
  }

  function validateVibrations(value, atomCount, indices, warnings) {
    const path = '$.vibrations';
    fields(value, path, ['method', 'frequencies', 'modes'], ['state', 'reducedMasses', 'irIntensities'], warnings);
    string(value.method, `${path}.method`);
    if (own(value, 'state')) {
      if (indices) stateReference(indices, value.state, `${path}.state`);
      else integer(value.state, `${path}.state`, 0);
    }
    nonempty(value.frequencies, `${path}.frequencies`, number);
    const modeCount = value.frequencies.length;
    array(value.modes, `${path}.modes`, (mode, at) => {
      coordinates(mode, at, atomCount);
      const magnitude = Math.sqrt(mode.reduce((sum, row) => sum + row.reduce((s, x) => s + x * x, 0), 0));
      requireValue(Math.abs(magnitude - 1) <= 1e-9, 'non-normalized', at, 'Mode must have unit Euclidean norm.');
    }, modeCount);
    for (const key of ['reducedMasses', 'irIntensities']) {
      if (own(value, key)) array(value[key], `${path}.${key}`, number, modeCount);
    }
  }

  function validate(doc) {
    const warnings = [];
    fields(doc, '$', ['schema', 'version', 'title', 'source', 'units', 'structure'],
      ['basis', 'orbitals', 'states', 'transitions', 'vibrations'], warnings);
    requireValue(doc.schema === 'vibemol.results', 'invalid-schema', '$.schema', 'Expected vibemol.results.');
    requireValue(doc.version === 1, 'unsupported-version', '$.version', 'Only results format version 1 is supported.');
    string(doc.title, '$.title');
    requireValue(doc.title.trim().length > 0, 'invalid-value', '$.title', 'Title must not be blank.');
    const sourceKeys = ['program', 'programVersion', 'method', 'producer', 'created'];
    fields(doc.source, '$.source', sourceKeys, [], warnings);
    for (const key of sourceKeys) string(doc.source[key], `$.source.${key}`);
    exactFields(doc.units, '$.units', UNITS, 'invalid-units', warnings);
    const atomCount = validateStructure(doc.structure, warnings);
    const nbf = own(doc, 'basis') ? validateBasis(doc.basis, atomCount, warnings) : undefined;
    if (own(doc, 'orbitals')) validateOrbitals(doc.orbitals, nbf, warnings);
    const indices = own(doc, 'states') ? validateStates(doc.states, atomCount, warnings) : undefined;
    if (own(doc, 'transitions')) validateTransitions(doc.transitions, indices, warnings);
    if (own(doc, 'vibrations')) validateVibrations(doc.vibrations, atomCount, indices, warnings);
    return { warnings };
  }

  global.VibeMolResultsFormat = Object.freeze({ validate });
})(typeof window !== 'undefined' ? window : globalThis);
