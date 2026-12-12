(function (global) {
  'use strict';

  const UNITS = Object.freeze({
    length: 'bohr', energy: 'hartree', gradient: 'hartree/bohr',
    dipole: 'e*bohr', frequency: 'cm^-1', mass: 'amu',
  });
  const CONVENTIONS = Object.freeze({
    sphericalOrder: 'cca', cartesianOrder: 'cca', primitives: 'normalized',
  });
  const CARTESIAN_ORDERS = Object.freeze([
    [0], [0, 1, 2], [0, 3, 5, 1, 2, 4],
    [0, 6, 9, 3, 1, 2, 5, 8, 7, 4],
    [0, 10, 14, 1, 2, 6, 11, 9, 13, 3, 5, 12, 4, 7, 8],
  ]);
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
      if (transition.from === transition.to) {
        warnings.push({ code: 'ignored-self-transition', path });
        return;
      }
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

  function validateV1(doc) {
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

  function check(doc, options, readRecords) {
    return global.VibeMolResultsCore.check(doc, options, readRecords);
  }

  function validate(doc) {
    if (doc?.version !== 2) return validateV1(doc);
    const { diagnostics } = check(doc);
    const firstError = diagnostics.find(item => item.severity === 'error');
    if (firstError) throw new ResultsError(firstError.code, firstError.path, firstError.message);
    return { warnings: diagnostics.map(({ code, path, message }) => ({ code, path, message })) };
  }

  // Each list gives the CCA indices in the order used by the Molden evaluator.
  function shellOrder(l, pure) {
    if (!pure) return CARTESIAN_ORDERS[l];
    if (l === 1) return [2, 0, 1]; // +1, -1, 0 → x, y, z
    const order = [l];
    for (let m = 1; m <= l; m++) order.push(l + m, l - m);
    return order;
  }

  function shellLayout(shells) {
    const angularFlags = { d: 'cartesian', f: 'cartesian', g: 'cartesian' };
    const seen = new Map();
    for (const { l, pure } of shells) {
      if (l < 2 || seen.has(l)) continue;
      seen.set(l, pure);
      angularFlags['spdfg'[l]] = pure ? 'spherical' : 'cartesian';
    }
    // The Molden reader's [5D] tag also presets f when no f shell is written.
    if (angularFlags.d === 'spherical' && !seen.has(3)) angularFlags.f = 'spherical';
    const grouped = new Map();
    let offset = 0;
    for (const { atom, l, pure, exponents, coefficients } of shells) {
      const label = 'spdfg'[l];
      const representation = pure ? 'spherical' : 'cartesian';
      const indices = shellOrder(l, pure).map(i => i + offset);
      offset += indices.length;
      const shell = {
        label,
        primitiveCount: exponents.length,
        primitives: exponents.map((exponent, i) => ({ exponent, coefficients: [coefficients[i]] })),
      };
      normalizeGaussianContraction(shell.primitives, l);
      if (l >= 2 && representation !== angularFlags[label]) shell.angularRepresentation = representation;
      if (!grouped.has(atom)) grouped.set(atom, []);
      grouped.get(atom).push({ shell, indices });
    }
    return {
      angularFlags, aoCount: offset,
      atomBlocks: Array.from(grouped, ([atomIndex, entries]) => ({ atomIndex, shells: entries.map(item => item.shell) })),
      order: Array.from(grouped.values()).flatMap(entries => entries.flatMap(item => item.indices)),
    };
  }

  function makeOrbitalRecord(basis, orbitals) {
    const { angularFlags, aoCount, atomBlocks, order } = shellLayout(basis.shells);
    const mos = orbitals.sets.flatMap((set, setIndex) => set.coefficients.map((coefficients, index) => {
      const values = Float32Array.from(order, i => coefficients[i]);
      requireValue(values.every(Number.isFinite), 'out-of-range',
        `$.orbitals.sets[${setIndex}].coefficients[${index}]`, 'Coefficient exceeds the app orbital storage range.');
      return {
        symmetry: set.symmetries?.[index] ?? '',
        energy: set.energies[index], occupation: set.occupations[index],
        spin: set.spin === 'beta' ? 'Beta' : 'Alpha', coefficients: values,
      };
    }));
    return { atomUnit: 'AU', angularFlags, basis: { atomBlocks, aoCount }, basisCount: aoCount, moCount: mos.length, mos };
  }

  function vibrationInput(section, atomCount) {
    if (!section) return null;
    return {
      kind: 'vibemol.vibrations', version: 1, units: 'bohr', atomCount,
      frequencies: section.frequencies.slice(),
      modes: section.modes.map(mode => mode.map(vector => vector.slice())),
      ...(section.irIntensities ? { irIntensities: section.irIntensities.slice() } : {}),
    };
  }

  function knownFields(object, keys) {
    return Object.fromEntries(keys.filter(key => own(object, key)).map(key => [key, object[key]]));
  }

  function resultsMetadata(doc) {
    const metadata = {
      ...knownFields(doc, ['schema', 'version', 'title']),
      source: knownFields(doc.source, ['program', 'programVersion', 'method', 'producer', 'created']),
      units: { ...UNITS },
      structure: knownFields(doc.structure, ['atomicNumbers', 'coordinates', 'charge', 'multiplicity']),
    };
    if (doc.states) metadata.states = doc.states.map(state =>
      knownFields(state, ['index', 'label', 'energy', 'multiplicity', 'gradient', 'dipole']));
    if (doc.transitions) {
      metadata.transitions = doc.transitions.filter(({ from, to }) => from !== to).map(transition =>
        knownFields(transition, ['from', 'to', 'dipole', 'oscillatorStrength']));
    }
    if (doc.orbitals?.sets.some(set => set.spaces)) {
      metadata.orbitalSpaces = doc.orbitals.sets.map(set => set.spaces ?? null);
    }
    if (doc.vibrations) {
      metadata.vibrationInfo = knownFields(doc.vibrations, ['state', 'method', 'reducedMasses']);
    }
    return structuredClone(metadata);
  }

  function structureVolume(doc) {
    const { structure } = doc;
    const atoms = structure.coordinates.map(([x, y, z], i) => ({ Z: structure.atomicNumbers[i], x, y, z, formalCharge: 0 }));
    return {
      title: doc.title, comment: 'VibeMol results', natoms: atoms.length, atoms,
      origin: [0, 0, 0], nxyz: [0, 0, 0], axes: [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
      data: new Float32Array(0), idx: () => 0, units: 'bohr', kind: 'xyz',
    };
  }

  function toRecordsV1(doc) {
    const { warnings } = validateV1(doc);
    const volume = structureVolume(doc);
    volume.kind = doc.orbitals ? 'molden' : 'xyz';
    volume.results = resultsMetadata(doc);
    if (doc.orbitals) volume.molden = makeOrbitalRecord(doc.basis, doc.orbitals);
    return { volume, vibrationPayload: vibrationInput(doc.vibrations, volume.natoms), warnings };
  }

  function diagnosticPath(path) {
    return '$' + path.map(item => typeof item === 'number' ? `[${item}]` : `.${item}`).join('');
  }

  function readResultsFields(value, path, fields, reader) {
    return Object.fromEntries(fields.filter(field => own(value, field) && reader.usable(path.concat(field)))
      .map(field => [field, reader.decode(value[field], path.concat(field))]));
  }

  function readResultsRows(values, path, reader, project) {
    if (!Array.isArray(values) || !reader.usable(path)) return [];
    return values.flatMap((value, i) => {
      const at = path.concat(i);
      return reader.usable(at) ? [project(value, at, i)] : [];
    });
  }

  function makeV2OrbitalRecord(doc, reader, report) {
    const commonFault = report.rejected.find(({ path }) => path === '$.basis')?.code
      ?? report.diagnostics.find(({ code }) => code === 'unsupported-angular-momentum')?.code;
    const shellList = commonFault ? [] : doc.basis?.shells ?? [];
    const layout = shellLayout(shellList);
    const { angularFlags, aoCount, atomBlocks, order } = layout;
    const convention = shellList.length ? new global.VibeMolResultsBasis.AOConvention(shellList, doc.basis.conventions) : null;
    const mos = readResultsRows(doc.orbitals?.sets, ['orbitals', 'sets'], reader, (set, path) => {
      const at = path.concat('coefficients');
      const fault = report.rejected.find(entry => entry.path === diagnosticPath(at))?.code
        ?? commonFault ?? (['spinor', 'general'].includes(set.spin) ? 'two-component-not-rendered' : undefined);
      const count = Array.isArray(set.coefficients) ? set.coefficients.length : set.coefficients?.shape?.[0];
      const canonical = fault ? null : convention.coefficients(reader.decode(set.coefficients, at));
      const rows = readResultsFields(set, path,
        ['energies', 'occupations', 'symmetries', 'energyDefinition', 'occupationDefinition'], reader);
      return Array.from({ length: count }, (_, row) => {
        const coefficients = canonical ? Float32Array.from(order, i => canonical[row][i]) : new Float32Array(0);
        if (canonical) requireValue(coefficients.every(Number.isFinite), 'out-of-range',
          diagnosticPath(at.concat(row)), 'Coefficient exceeds the app orbital storage range.');
        return { set: set.id, row, symmetry: rows.symmetries?.[row] ?? '', energy: rows.energies?.[row] ?? null,
          occupation: rows.occupations?.[row] ?? null, energyDefinition: rows.energyDefinition,
          occupationDefinition: rows.occupationDefinition, spin: set.spin, coefficients,
          surface: fault ? { available: false, code: fault } : { available: true } };
      });
    }).flat();
    return { atomUnit: 'AU', angularFlags, basis: { atomBlocks, aoCount }, basisCount: aoCount, moCount: mos.length, mos };
  }

  function indexAnalysisOrbitals(display, mos) {
    const configurations = display.states.flatMap(state => state.configurations ? [state.configurations] : []);
    const properties = display.properties.filter(property => property.set !== undefined && property.rows);
    if (!configurations.length && !properties.length) return;
    const bySetAndRow = new Map();
    // These are the same canonical records and one-based indices used by orbitals.list.
    mos.forEach((orbital, index) => bySetAndRow.set(JSON.stringify([orbital.set, orbital.row]), index + 1));
    for (const entry of [...configurations, ...properties]) {
      entry.orbitalIndices = entry.rows.map(row => bySetAndRow.get(JSON.stringify([entry.set, row])));
    }
  }

  function toRecordsV2(doc) {
    const { reader, report, display } = global.VibeMolResultsCore.read(doc);
    if (reader.fatal) {
      const error = report.diagnostics.find(({ severity }) => severity === 'error');
      throw new ResultsError(error.code, error.path, error.message);
    }
    const volume = structureVolume(doc);
    volume.results = structuredClone(doc);
    const molden = makeV2OrbitalRecord(doc, reader, report);
    if (molden.moCount) {
      volume.kind = 'molden';
      volume.molden = molden;
    }
    indexAnalysisOrbitals(display, molden.mos);
    volume.resultsDisplay = structuredClone(display);
    const at = ['vibrations'];
    const vibrations = doc.vibrations && reader.usable(at) ? readResultsFields(doc.vibrations, at,
      ['method', 'state', 'frequencies', 'modes', 'reducedMasses', 'irIntensities'], reader) : null;
    const vibrationPayload = vibrations?.modes && vibrations.frequencies ? vibrationInput(vibrations, volume.natoms) : null;
    return { volume, vibrationPayload, warnings: report.diagnostics };
  }

  function toRecords(doc) {
    return doc?.version === 2 ? toRecordsV2(doc) : toRecordsV1(doc);
  }

  global.VibeMolResultsFormat = Object.freeze({
    validate,
    toRecords,
    check,
    BROWSER_CORE_CAPABILITIES: global.VibeMolResultsCore?.BROWSER_CORE_CAPABILITIES,
    BROWSER_CAPABILITIES: global.VibeMolResultsCore?.BROWSER_CAPABILITIES,
  });
})(typeof window !== 'undefined' ? window : globalThis);
