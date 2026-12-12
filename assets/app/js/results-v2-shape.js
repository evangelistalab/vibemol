(function (global) {
  'use strict';

  const UNITS = { length: 'bohr', energy: 'hartree', gradient: 'hartree/bohr', dipole: 'e*bohr', frequency: 'cm^-1', mass: 'amu' };
  const ROOT_FIELDS = ['schema', 'version', 'title', 'source', 'units', 'structure'];
  const ROLES = ['frozen_core', 'core', 'active', 'virtual', 'frozen_virtual'];
  const BLOCKS = {
    'orbitals.embeddings': [['orbitals', 'embeddings']],
    'orbitals.spectra': [['orbitals', 'spectra']],
    'properties.entries': [['properties', 'entries'], ['properties', 'definitions']],
    'states.configurations': [['states', null, 'configurations']],
  };
  const pathKey = path => JSON.stringify(path);
  const isRecord = value => value !== null && typeof value === 'object' && !Array.isArray(value);
  const lengthOf = value => Array.isArray(value) ? value.length : undefined;
  const strings = names => Object.fromEntries(names.split(' ').map(name => [name, string]));
  const string = (value, path, shape) => typeof value === 'string' || shape.error(path, 'invalid-type', 'Expected a string.');
  const boolean = (value, path, shape) => typeof value === 'boolean' || shape.error(path, 'invalid-type', 'Expected a boolean.');
  const object = (value, path, shape) => isRecord(value) || shape.error(path, 'invalid-type', 'Expected an object.');

  function numberRule({ min = -Infinity, max = Infinity, positive = false, integral = false } = {}) {
    return (value, path, shape) => {
      if (typeof value !== 'number') return shape.error(path, 'invalid-type', 'Expected a number.');
      if (!Number.isFinite(value)) return shape.error(path, 'non-finite', 'Expected a finite number.');
      if (value < min || value > max || (positive && value <= 0) || (integral && !Number.isInteger(value))) {
        return shape.error(path, 'out-of-range', 'Number is outside the allowed range.');
      }
      return true;
    };
  }

  const number = numberRule();
  const nonnegative = numberRule({ min: 0 });
  const positive = numberRule({ positive: true });
  const integer = numberRule({ integral: true });
  const ordinal = numberRule({ min: 0, integral: true });
  const natural = numberRule({ min: 1, integral: true });
  const choice = (values, code = 'invalid-value') => (value, path, shape) => values.includes(value)
    || shape.error(path, code, 'Expected one of ' + values.join(', ') + '.');

  function arrayOf(visit, { length, nonempty = false } = {}) {
    return (value, path, shape) => {
      if (!Array.isArray(value)) {
        shape.error(path, 'invalid-type', 'Expected an array.');
        return undefined;
      }
      if ((length !== undefined && value.length !== length) || (nonempty && value.length === 0)) {
        shape.error(path, 'invalid-shape', length === undefined ? 'Expected at least one item.' : `Expected ${length} items.`);
      }
      value.forEach((item, index) => visit(item, path.concat(index), shape));
      return value;
    };
  }

  const vector = arrayOf(number, { length: 3 });
  const coordinates = count => arrayOf(vector, { length: count });
  const rows = arrayOf(ordinal);
  const hasErrors = (report, start) => report.diagnostics.slice(start).some(item => item.severity === 'error');

  class Shape {
    constructor(report) {
      this.report = report;
      this.decoded = new Map();
    }

    error(path, code, message) {
      this.report.emit(code, path, message);
      return false;
    }

    record(value, path, required = [], optional = [], deprecated = []) {
      if (!object(value, path, this)) return false;
      for (const key of required) {
        if (!Object.hasOwn(value, key)) this.error(path.concat(key), 'missing-field', 'Required field is missing.');
      }
      for (const key of Object.keys(value)) {
        if (deprecated.includes(key)) {
          this.report.emit('deprecated-key', path.concat(key), 'This field is deprecated.', { severity: 'warning' });
        } else if (!required.includes(key) && !optional.includes(key)) {
          this.report.emit('unknown-key', path.concat(key), 'Unrecognized field.', { severity: 'warning' });
        }
      }
      return true;
    }

    fields(record, path, rules) {
      for (const [key, visit] of Object.entries(rules)) {
        if (Object.hasOwn(record, key)) visit(record[key], path.concat(key), this);
      }
    }

    buffer(value, path, dimensions) {
      const required = ['type', 'shape', 'data', 'checksum'];
      const start = this.report.diagnostics.length;
      if (!this.record(value, path, required) || required.some(key => !Object.hasOwn(value, key))) return undefined;
      if (value.type !== 'Float64Array') this.error(path.concat('type'), 'invalid-value', 'Expected Float64Array.');
      const shape = value.shape;
      if (!Array.isArray(shape) || shape.length !== dimensions.length || shape.some(n => !Number.isInteger(n) || n <= 0)) {
        this.error(path.concat('shape'), 'buffer-shape', 'Expected positive integer dimensions.');
        return undefined;
      }
      if (dimensions.some((expected, i) => expected !== undefined && shape[i] !== expected)) {
        this.error(path.concat('shape'), 'buffer-shape', 'Dimensions do not match the owning field.');
      }
      const hasData = string(value.data, path.concat('data'), this);
      const hasChecksum = string(value.checksum, path.concat('checksum'), this);
      if (!hasData || !hasChecksum) return undefined;
      const numerics = global.VibeMolResultsNumerics;
      let raw;
      try {
        raw = numerics.decodeBase64(value.data);
      } catch {
        this.error(path.concat('data'), 'invalid-value', 'Expected base64 data.');
        return undefined;
      }
      if (raw.length !== 8 * shape.reduce((a, b) => a * b, 1)) {
        this.error(path.concat('shape'), 'buffer-shape', 'Dimensions do not match the encoded byte count.');
        return undefined;
      }
      if (value.checksum !== numerics.fnv1a(raw)) {
        this.error(path.concat('checksum'), 'buffer-checksum', 'The buffer checksum does not match.');
      }
      let values = numerics.readFloat64(raw);
      if (values.some(value => !Number.isFinite(value))) {
        this.error(path.concat('data'), 'non-finite', 'Decoded values must be finite.');
      }
      if (hasErrors(this.report, start)) return undefined;
      if (shape.length === 2) values = Array.from({ length: shape[0] }, (_, i) => values.slice(i * shape[1], (i + 1) * shape[1]));
      this.decoded.set(pathKey(path), values);
      return values;
    }

    propertyValues(value, path, dimensions) {
      const rules = dimensions.reduceRight((visit, length) => arrayOf(visit, { length }), number);
      if (dimensions.length && isRecord(value)) return this.buffer(value, path, dimensions);
      if (!dimensions.length) return rules(value, path, this) ? value : undefined;
      return rules(value, path, this);
    }

    matrix(value, path, height, width, nonempty = false) {
      if (isRecord(value)) return this.buffer(value, path, [height, width]);
      return arrayOf(arrayOf(number, { length: width }), { length: height, nonempty })(value, path, this);
    }

    value(path, original) {
      return this.decoded.get(pathKey(path)) ?? original;
    }
  }

  function source(value, path, shape) {
    const required = ['program', 'programVersion', 'method', 'producer', 'created'];
    if (!shape.record(value, path, required, ['basisSets', 'integrals', 'pointGroup'])) return;
    shape.fields(value, path, {
      ...strings('program programVersion method producer pointGroup'),
      created: (created, at, s) => {
        if (string(created, at, s) && !isoTimestamp(created)) {
          s.error(at, 'invalid-value', 'Expected an ISO 8601 timestamp.');
        }
      },
      basisSets: arrayOf((entry, at, s) => {
        if (s.record(entry, at, ['role', 'name'], ['atoms'])) {
          s.fields(entry, at, { role: choice(['orbital', 'auxiliary', 'minimal', 'other']), name: string, atoms: rows });
        }
      }),
      integrals: (entry, at, s) => {
        if (s.record(entry, at, ['approximation'], ['threshold'])) {
          s.fields(entry, at, { approximation: choice(['exact', 'density-fitting', 'cholesky', 'other']), threshold: positive });
        }
      },
    });
  }

  function isoTimestamp(text) {
    const match = /^(\d{4})(-?)(\d{2})\2(\d{2})(?:.([0-9]{2})(:?)([0-9]{2})?(?:\6([0-9]{2}))?(?:[.,]\d+)?(?:Z|([+-])([0-9]{2})(:?)([0-9]{2})?(?:\11([0-9]{2}))?(?:[.,]\d+)?)?)?$/u.exec(text);
    if (!match) return false;
    const year = Number(match[1]);
    const month = Number(match[3]);
    const day = Number(match[4]);
    const leap = year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0);
    const days = [31, leap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
    return year > 0 && day > 0 && day <= days[month - 1]
      && Number(match[5] ?? 0) < 24 && Number(match[7] ?? 0) < 60 && Number(match[8] ?? 0) < 60
      && Number(match[10] ?? 0) < 24;
  }

  function structure(value, path, shape) {
    const optional = ['ghost', 'charge', 'multiplicity', 'masses', 'ecpElectrons', 'nuclearModel', 'nuclearExponents'];
    if (!shape.record(value, path, ['atomicNumbers', 'coordinates'], optional)) return undefined;
    const count = lengthOf(value.atomicNumbers);
    shape.fields(value, path, {
      atomicNumbers: arrayOf(numberRule({ min: 1, max: 118, integral: true }), { nonempty: true }),
      coordinates: coordinates(count), ghost: arrayOf(boolean, { length: count }),
      charge: integer, multiplicity: natural, masses: arrayOf(nonnegative, { length: count }),
      ecpElectrons: arrayOf(ordinal, { length: count }), nuclearModel: choice(['point', 'gaussian']),
      nuclearExponents: arrayOf(positive, { length: count }),
    });
    if (Object.hasOwn(value, 'nuclearExponents') && (!Object.hasOwn(value, 'nuclearModel') || value.nuclearModel === 'point')) {
      shape.error(path.concat('nuclearExponents'), 'invalid-value', 'Exponents require a Gaussian nuclear model.');
    }
    for (const field of ['masses', 'ecpElectrons']) {
      if (!Array.isArray(value[field])) continue;
      value[field].forEach((item, i) => {
        if (typeof item !== 'number') return;
        const ghost = value.ghost?.[i] === true;
        if (ghost && item !== 0) shape.error(path.concat(field, i), 'invalid-ghost-center', 'Ghost centers have zero mass and ECP electrons.');
        if (!ghost && field === 'masses' && item === 0) shape.error(path.concat(field, i), 'out-of-range', 'A real atom has positive mass.');
      });
    }
    return count;
  }

  function basis(value, path, shape, count) {
    const start = shape.report.diagnostics.length;
    if (!shape.record(value, path, ['conventions', 'shells'])) return undefined;
    const convention = value.conventions;
    const conventionPath = path.concat('conventions');
    const evaluator = global.VibeMolResultsBasis;
    if (Object.hasOwn(value, 'conventions')
      && shape.record(convention, conventionPath, ['primitives'], ['cartesianNormalization', 'pureOrder', 'cartesianOrder'])) {
      shape.fields(convention, conventionPath, {
        primitives: choice(['normalized'], 'invalid-conventions'),
        cartesianNormalization: choice(['unit', 'axial'], 'invalid-conventions'),
        pureOrder: (item, at) => evaluator.validateOrders(item, at, shape.report, true),
        cartesianOrder: (item, at) => evaluator.validateOrders(item, at, shape.report, false),
      });
    }
    if (!Object.hasOwn(value, 'shells')) return undefined;
    const shells = arrayOf((item, at, s) => {
      if (!s.record(item, at, ['atom', 'l', 'pure', 'exponents', 'coefficients'])) return;
      s.fields(item, at, {
        atom: numberRule({ min: 0, max: count === undefined ? Infinity : count - 1, integral: true }),
        l: ordinal, pure: boolean, exponents: arrayOf(positive, { nonempty: true }),
        coefficients: arrayOf(number, { length: lengthOf(item.exponents) }),
      });
    })(value.shells, path.concat('shells'), shape);
    if (!shells || hasErrors(shape.report, start)) return undefined;
    return shells.reduce((count, shell) => count + evaluator.shellWidth(shell.l, shell.pure), 0);
  }

  function density(value, path, shape) {
    if (!shape.record(value, path, [], ['state', 'ensemble'])) return;
    if (Object.hasOwn(value, 'state') === Object.hasOwn(value, 'ensemble')) {
      shape.error(path, 'invalid-shape', 'Expected exactly one state or ensemble.');
    }
    shape.fields(value, path, { state: ordinal, ensemble: string });
  }

  function orbitalSet(value, path, shape, nbf) {
    const optional = [
      'reference', 'relativistic', 'stage', 'group', 'partner', 'density', 'label', 'coefficientsImag',
      'energies', 'energyDefinition', 'occupations', 'occupationDefinition', 'symmetries', 'partial', 'orthonormal',
    ];
    if (!shape.record(value, path, ['id', 'kind', 'spin', 'coefficients'], optional, ['spaces'])) return;
    shape.fields(value, path, {
      ...strings('id relativistic stage group partner label'),
      kind: choice(['canonical', 'natural', 'semicanonical', 'localized', 'other']),
      spin: choice(['restricted', 'alpha', 'beta', 'spinor', 'general']),
      reference: choice(['RHF', 'ROHF', 'UHF', 'GHF', 'RKS', 'ROKS', 'UKS', 'GKS', 'other']),
      energyDefinition: choice(['fock-eigenvalue', 'generalized-fock-diagonal', 'unavailable']),
      occupationDefinition: choice(['determinant', 'density-diagonal', 'natural', 'block-natural', 'unavailable']),
      partial: boolean, orthonormal: boolean, density,
    });
    if (!Object.hasOwn(value, 'density') && (value.kind === 'natural'
      || ['natural', 'block-natural', 'density-diagonal'].includes(value.occupationDefinition))) {
      shape.error(path.concat('density'), 'missing-field', 'This set requires a density.');
    }
    const width = nbf === undefined ? undefined : nbf * (['spinor', 'general'].includes(value.spin) ? 2 : 1);
    const coefficients = value.coefficients;
    let count = lengthOf(coefficients);
    if (isRecord(coefficients) && lengthOf(coefficients.shape) === 2
      && Number.isInteger(coefficients.shape[0]) && coefficients.shape[0] > 0) count = coefficients.shape[0];
    if (Object.hasOwn(value, 'coefficients')) shape.matrix(coefficients, path.concat('coefficients'), undefined, width, true);
    if (value.spin === 'spinor') {
      if (!Object.hasOwn(value, 'coefficientsImag')) {
        shape.error(path.concat('coefficientsImag'), 'missing-field', 'Spinors require imaginary coefficients.');
      } else {
        shape.matrix(value.coefficientsImag, path.concat('coefficientsImag'), count, width);
      }
    } else if (Object.hasOwn(value, 'coefficientsImag')) {
      shape.error(path.concat('coefficientsImag'), 'invalid-value', 'Only spinors carry imaginary coefficients.');
    }
    const capacity = value.spin === 'restricted' ? 2 : 1;
    const population = numberRule({ min: -1e-6, max: capacity + 1e-6 });
    for (const [field, def] of [['energies', 'energyDefinition'], ['occupations', 'occupationDefinition']]) {
      const at = path.concat(field);
      if (value[def] === 'unavailable') {
        if (Object.hasOwn(value, field)) shape.error(at, 'invalid-value', 'Omit the unavailable column.');
      } else if (!Object.hasOwn(value, field)) {
        shape.error(at, 'missing-field', 'Required orbital column is missing.');
      } else {
        const visit = field === 'energies' ? number : (item, key, s) => {
          if (population(item, key, s) && value[def] === 'determinant'
            && (!Number.isInteger(item) || item < 0 || item > capacity)) {
            s.error(key, 'invalid-value', 'Determinant occupations are exact integers.');
          }
        };
        arrayOf(visit, { length: count })(value[field], at, shape);
      }
    }
    if (Object.hasOwn(value, 'symmetries')) arrayOf(string, { length: count })(value.symmetries, path.concat('symmetries'), shape);
  }

  function space(value, path, shape) {
    if (!shape.record(value, path, ['id', 'set', 'type', 'subspaces'], ['omitted', 'optimization', 'selection', 'label'])) return;
    shape.fields(value, path, {
      ...strings('id set label'), type: choice(['CAS', 'RAS', 'GAS', 'other']),
      subspaces: arrayOf((entry, at, s) => {
        if (s.record(entry, at, ['id', 'role', 'orbitals'])) s.fields(entry, at, { id: string, role: choice(ROLES), orbitals: rows });
      }),
      omitted: (entry, at, s) => {
        if (s.record(entry, at, [], ROLES)) s.fields(entry, at, Object.fromEntries(ROLES.map(role => [role, ordinal])));
      },
      optimization: (entry, at, s) => {
        if (s.record(entry, at, [], ['frozenRows', 'interActiveRotations'])) {
          s.fields(entry, at, { frozenRows: rows, interActiveRotations: boolean });
        }
      },
      selection: (entry, at, s) => {
        if (s.record(entry, at, ['method'], ['parameters'])) s.fields(entry, at, { method: string, parameters: object });
      },
    });
  }

  function spectrum(value, path, shape) {
    if (!shape.record(value, path, ['id', 'density', 'space', 'occupations'], ['stage', 'label'])) return;
    shape.fields(value, path, { ...strings('id space stage label'), density, occupations: arrayOf(number) });
  }

  function orbitals(value, path, shape, nbf) {
    if (!shape.record(value, path, ['sets'], ['spaces', 'embeddings', 'spectra'])) return;
    shape.fields(value, path, {
      sets: arrayOf((entry, at, s) => orbitalSet(entry, at, s, nbf), { nonempty: true }),
      spaces: arrayOf(space),
    });
    const spectra = path.concat('spectra');
    if (Object.hasOwn(value, 'spectra') && !shape.report.skipped.has(JSON.stringify(spectra))) {
      arrayOf(spectrum)(value.spectra, spectra, shape);
    }
  }

  function stage(value, path, shape) {
    const optional = ['parent', 'solver', 'converged', 'iterations', 'hamiltonian', 'settings', 'label'];
    if (!shape.record(value, path, ['id', 'method'], optional)) return;
    shape.fields(value, path, {
      ...strings('id method parent solver label'), converged: boolean, iterations: ordinal,
      hamiltonian: (entry, at, s) => {
        if (!s.record(entry, at, ['relativistic'], ['spin', 'decoupling', 'twoElectronSpinOrbit'])) return;
        s.fields(entry, at, { ...strings('relativistic decoupling twoElectronSpinOrbit'), spin: choice(['spin-free', 'spin-orbit']) });
        if (typeof entry.relativistic === 'string' && entry.relativistic !== 'none' && !Object.hasOwn(entry, 'spin')) {
          s.error(at.concat('spin'), 'missing-field', 'A relativistic Hamiltonian requires spin treatment.');
        }
      },
      settings: (entry, at, s) => {
        if (object(entry, at, s)) s.fields(entry, at, {
          flowParameter: positive, variationalThreshold: positive, perturbativeThreshold: positive,
          relaxationIterations: ordinal, referenceRelaxation: choice(['none', 'once', 'twice', 'iterate']),
        });
      },
    });
  }

  function sector(value, path, shape) {
    const optional = ['multiplicity', 'twiceMs', 'symmetry', 'pointGroup', 'limits', 'stage', 'label'];
    if (!shape.record(value, path, ['id', 'space', 'electrons'], optional)) return;
    shape.fields(value, path, {
      ...strings('id symmetry pointGroup stage label'), multiplicity: natural, twiceMs: integer, electrons: ordinal,
      space: (entry, at, s) => {
        if (!isRecord(entry)) {
          string(entry, at, s);
          return;
        }
        s.record(entry, at, ['alpha', 'beta']);
        s.fields(entry, at, strings('alpha beta'));
        if (!Object.hasOwn(value, 'twiceMs')) s.error(path.concat('twiceMs'), 'missing-field', 'An unrestricted sector requires twiceMs.');
      },
      limits: arrayOf((entry, at, s) => {
        const keys = ['minElectrons', 'maxElectrons', 'cumulativeMinElectrons', 'cumulativeMaxElectrons'];
        if (s.record(entry, at, ['subspace'], keys)) {
          s.fields(entry, at, { subspace: string, ...Object.fromEntries(keys.map(key => [key, integer])) });
        }
      }),
    });
  }

  function energy(value, path, shape) {
    if (!shape.record(value, path, ['id', 'stage', 'kind', 'value'], ['components', 'label'])) return;
    shape.fields(value, path, {
      ...strings('id stage label'), value: number, kind: choice(['total', 'correction'], 'invalid-energy-record'),
      components: arrayOf(string),
    });
    if (value.kind === 'correction' && Object.hasOwn(value, 'components')) {
      shape.error(path.concat('components'), 'invalid-energy-record', 'Only total energies can name components.');
    }
  }

  function configurations(value, path, shape) {
    const required = ['set', 'rows', 'basis', 'entries', 'representedWeight', 'truncation'];
    if (!shape.record(value, path, required, ['totalCount'])) return;
    shape.fields(value, path, {
      set: string, rows, basis: choice(['determinant']), representedWeight: number, truncation: string, totalCount: integer,
      entries: arrayOf((entry, at, s) => {
        if (!s.record(entry, at, ['occupation', 'weight'], ['coefficient', 'coefficientImag'])) return;
        s.fields(entry, at, {
          occupation: string, weight: numberRule({ min: -1e-8, max: 1 + 1e-8 }),
          coefficient: number, coefficientImag: number,
        });
      }),
    });
  }

  function state(value, path, shape, count) {
    const optional = [
      'energies', 'displayEnergy', 'sector', 'root', 'multiplicity', 'twiceMs', 'symmetry',
      'spinSquared', 'gradient', 'gradientOf', 'gradientMethod', 'dipole', 'dipoleStage', 'dipolePictureChange', 'configurations',
    ];
    if (!shape.record(value, path, ['index', 'label', 'energy'], optional)) return;
    shape.fields(value, path, {
      ...strings('label displayEnergy sector symmetry gradientOf dipoleStage'),
      index: ordinal, root: ordinal, multiplicity: natural, twiceMs: integer, energy: number,
      energies: arrayOf(energy), spinSquared: numberRule({ min: -1e-8 }),
      gradient: coordinates(count), dipole: vector, dipolePictureChange: boolean,
      gradientMethod: (entry, at, s) => {
        if (s.record(entry, at, ['kind'], ['step', 'stencilPoints'])) {
          s.fields(entry, at, { kind: choice(['analytic', 'finite-difference']), step: positive, stencilPoints: natural });
        }
      },
    });
    if (Object.hasOwn(value, 'sector') && !Object.hasOwn(value, 'root')) {
      shape.error(path.concat('root'), 'missing-field', 'A state with a sector requires a root ordinal.');
    }
    const pathToConfigurations = path.concat('configurations');
    if (Object.hasOwn(value, 'configurations') && !shape.report.skipped.has(JSON.stringify(pathToConfigurations))) {
      configurations(value.configurations, pathToConfigurations, shape);
    }
  }

  function ensemble(value, path, shape) {
    if (!shape.record(value, path, ['id', 'members'], ['complete', 'stage', 'energies', 'displayEnergy', 'label'])) return;
    shape.fields(value, path, {
      ...strings('id stage displayEnergy label'), complete: boolean, energies: arrayOf(energy),
      members: arrayOf((entry, at, s) => {
        if (s.record(entry, at, ['state', 'weight'])) s.fields(entry, at, { state: ordinal, weight: number });
      }),
    });
  }

  function transition(value, path, shape) {
    const required = ['from', 'to', 'dipole', 'oscillatorStrength'];
    if (!shape.record(value, path, required, ['dipoleImag', 'gap', 'gauge', 'stage', 'pictureChange'])) return;
    shape.fields(value, path, {
      from: ordinal, to: ordinal, dipole: vector, dipoleImag: vector, oscillatorStrength: nonnegative,
      gauge: choice(['length', 'velocity', 'mixed']), stage: string, pictureChange: boolean,
      gap: (entry, at, s) => {
        if (isRecord(entry) && Object.hasOwn(entry, 'value')) {
          s.record(entry, at, ['value'], ['stage', 'label']);
          s.fields(entry, at, { value: nonnegative, stage: string, label: string });
        } else if (s.record(entry, at, ['from', 'to'])) {
          s.fields(entry, at, strings('from to'));
        }
      },
    });
  }

  function vibrations(value, path, shape, count) {
    const optional = ['state', 'energy', 'reducedMasses', 'irIntensities', 'rigidMotionsProjected', 'constants', 'hessian'];
    if (!shape.record(value, path, ['method', 'frequencies', 'modes'], optional)) return;
    const modes = lengthOf(value.frequencies);
    const dimensions = count === undefined ? undefined : 3 * count;
    shape.fields(value, path, {
      method: string, state: ordinal, energy: string, rigidMotionsProjected: boolean, constants: string,
      frequencies: arrayOf(number), reducedMasses: arrayOf(number, { length: modes }),
      irIntensities: arrayOf(number, { length: modes }),
      modes: (entry, at, s) => {
        if (isRecord(entry)) {
          const matrix = s.buffer(entry, at, [modes, dimensions]);
          if (matrix) s.decoded.set(pathKey(at), matrix.map(row => Array.from(
            { length: row.length / 3 }, (_, i) => row.slice(i * 3, i * 3 + 3),
          )));
        } else {
          arrayOf(coordinates(count), { length: modes })(entry, at, s);
        }
      },
      hessian: (entry, at, s) => {
        const start = s.report.diagnostics.length;
        const matrix = s.matrix(entry, at, dimensions, dimensions);
        if (!matrix?.length || hasErrors(s.report, start) || matrix.some(row => row.length !== matrix.length)) return;
        let scale = 1;
        let asymmetry = 0;
        matrix.forEach((row, i) => row.forEach((item, j) => {
          scale = Math.max(scale, Math.abs(item));
          asymmetry = Math.max(asymmetry, Math.abs(item - matrix[j][i]));
        }));
        if (asymmetry > 1e-12 * scale) s.error(at, 'invalid-value', 'Hessian must be symmetric.');
      },
    });
  }

  function certificate(value, path, shape, count, nbf) {
    const allowed = ['nuclearRepulsion', 'nuclearRepulsionInteraction', 'electronCounts', 'probes', 'aoOverlap', 'gradientProbe'];
    if (!shape.record(value, path, [], allowed)) return;
    shape.fields(value, path, {
      nuclearRepulsion: number, nuclearRepulsionInteraction: choice(['point', 'gaussian']),
      electronCounts: (entry, at, s) => {
        if (object(entry, at, s)) for (const [key, item] of Object.entries(entry)) number(item, at.concat(key), s);
      },
      aoOverlap: (entry, at, s) => {
        if (!s.record(entry, at, ['lower']) || !Object.hasOwn(entry, 'lower')) return;
        const length = nbf === undefined ? undefined : (nbf * (nbf + 1)) / 2;
        if (isRecord(entry.lower)) s.buffer(entry.lower, at.concat('lower'), [length]);
        else arrayOf(number, { length })(entry.lower, at.concat('lower'), s);
      },
      gradientProbe: (entry, at, s) => {
        if (!s.record(entry, at, ['state', 'direction', 'step', 'energies'])) return;
        s.fields(entry, at, {
          state: ordinal, step: positive, energies: arrayOf(number, { length: 2 }),
          direction: (items, key, inner) => {
            const start = inner.report.diagnostics.length;
            const row = arrayOf(number, { length: count === undefined ? undefined : 3 * count })(items, key, inner);
            if (row && !hasErrors(s.report, start) && Math.abs(row.reduce((length, component) => Math.hypot(length, component), 0) - 1) > 1e-9) {
              inner.error(key, 'invalid-value', 'The probe direction must have unit norm.');
            }
          },
        });
      },
      probes: (entry, at, s) => {
        if (!s.record(entry, at, ['points', 'orbitals', 'values'])) return;
        s.fields(entry, at, {
          points: coordinates(),
          orbitals: arrayOf((target, key, inner) => {
            if (inner.record(target, key, ['set', 'index'])) inner.fields(target, key, { set: string, index: ordinal });
          }),
          values: arrayOf(arrayOf((item, key, inner) => {
            if (Array.isArray(item)) arrayOf(number)(item, key, inner);
            else number(item, key, inner);
          }, { length: lengthOf(entry.points) }), { length: lengthOf(entry.orbitals) }),
        });
      },
    });
  }

  function extensions(document, report) {
    const declared = new Set();
    if (Array.isArray(document.requires)) {
      document.requires.forEach((name, i) => {
        if (typeof name !== 'string') return;
        declared.add(name);
        report.emit('unsupported-feature', ['requires', i], `Required feature ${name} is unavailable.`);
        report.fatal = true;
      });
    }
    if (Array.isArray(document.structure?.ghost) && document.structure.ghost.includes(true) && !declared.has('ghost-centers')) {
      report.emit('missing-required-feature', ['structure', 'ghost'], 'Ghost centers require a ghost-centers declaration.');
      report.emit('unsupported-feature', ['structure', 'ghost'], 'Ghost centers are unavailable.');
      report.fatal = true;
    }
    const revisions = isRecord(document.blockRevisions) ? document.blockRevisions : {};
    for (const [name, patterns] of Object.entries(BLOCKS)) {
      const declaredRevision = Object.hasOwn(revisions, name);
      const revision = revisions[name];
      if (declaredRevision && Number.isInteger(revision) && report.capabilities.includes(`block:${name}@${revision}`)) continue;
      const code = declaredRevision ? 'unsupported-block' : 'undeclared-block';
      const severity = declaredRevision ? 'warning' : 'error';
      for (const pattern of patterns) {
        for (const path of expand(document, pattern, [])) {
          report.emit(code, path, declaredRevision ? `Revision of ${name} is unavailable.` : `Declare a revision for ${name}.`, { severity });
          report.skip(path, code);
        }
      }
    }
  }

  function* expand(value, pattern, path) {
    if (!pattern.length) {
      yield path;
      return;
    }
    const [part, ...remaining] = pattern;
    if (part === null && Array.isArray(value)) {
      for (let i = 0; i < value.length; i++) yield* expand(value[i], remaining, path.concat(i));
    } else if (isRecord(value) && Object.hasOwn(value, part)) {
      yield* expand(value[part], remaining, path.concat(part));
    }
  }

  function propertyDefinition(value, path, shape) {
    if (!shape.record(value, path, ['owner', 'shape', 'unit', 'convention'], ['originDependent', 'pictureChange'])) return;
    shape.fields(value, path, {
      owner: choice(['atom', 'orbital', 'orbital-pair', 'state']),
      shape: arrayOf((dimension, at, s) => {
        if (dimension !== 'N' && dimension !== 'K') natural(dimension, at, s);
      }),
      ...strings('unit convention'),
      originDependent: boolean,
      pictureChange: choice(['applies', 'not applicable']),
    });
  }

  function propertyEntry(value, path, shape) {
    const optional = ['state', 'ensemble', 'stage', 'set', 'rows', 'space', 'origin', 'pictureChange', 'measure', 'label'];
    if (!shape.record(value, path, ['property', 'values'], optional)) return;
    shape.fields(value, path, {
      ...strings('property ensemble stage set space measure label'),
      state: ordinal, rows, origin: vector, pictureChange: boolean,
    });
    if (Object.hasOwn(value, 'state') && Object.hasOwn(value, 'ensemble')) {
      shape.error(path, 'invalid-property', 'Use one state or ensemble.');
    }
  }

  function properties(value, path, shape) {
    if (!shape.record(value, path, [], ['dipoleOrigin', 'definitions', 'entries'])) return;
    shape.fields(value, path, { dipoleOrigin: vector });
    const definitions = path.concat('definitions');
    if (Object.hasOwn(value, 'definitions') && !shape.report.skipped.has(pathKey(definitions))
      && object(value.definitions, definitions, shape)) {
      for (const [name, definition] of Object.entries(value.definitions)) {
        const at = definitions.concat(name);
        if (!name.startsWith('x-')) shape.error(at, 'invalid-property', 'Custom property names start with x-.');
        propertyDefinition(definition, at, shape);
      }
    }
    const entries = path.concat('entries');
    if (Object.hasOwn(value, 'entries') && !shape.report.skipped.has(pathKey(entries))) {
      arrayOf(propertyEntry)(value.entries, entries, shape);
    }
  }

  function validateShape(document, report) {
    const shape = new Shape(report);
    const optional = [
      'requires', 'blockRevisions', 'basis', 'stages', 'orbitals', 'properties', 'sectors', 'states',
      'stateAveraging', 'transitions', 'vibrations', 'checks',
    ];
    if (isRecord(document) && document.version === 2) extensions(document, report);
    if (!shape.record(document, [], ROOT_FIELDS, optional)) {
      report.fatal = true;
      return shape;
    }
    if (Object.hasOwn(document, 'schema') && document.schema !== 'vibemol.results') {
      shape.error(['schema'], 'invalid-schema', 'Expected vibemol.results.');
    }
    if (Object.hasOwn(document, 'version') && document.version !== 2) {
      shape.error(['version'], 'unsupported-version', 'Expected results format version 2.');
    }
    let count;
    shape.fields(document, [], {
      title: (value, path, s) => {
        if (string(value, path, s) && value.trim() === '') s.error(path, 'invalid-value', 'Title must not be blank.');
      },
      source,
      units: (value, path, s) => {
        if (!s.record(value, path, Object.keys(UNITS))) return;
        for (const [key, expected] of Object.entries(UNITS)) {
          if (Object.hasOwn(value, key) && value[key] !== expected) s.error(path.concat(key), 'invalid-units', `Expected ${expected}.`);
        }
      },
      structure: (value, path, s) => { count = structure(value, path, s); },
      requires: arrayOf(string),
      blockRevisions: (value, path, s) => {
        if (!object(value, path, s)) return;
        for (const [name, revision] of Object.entries(value)) {
          if (Object.hasOwn(BLOCKS, name)) natural(revision, path.concat(name), s);
          else report.emit('unknown-key', path.concat(name), 'Unrecognized analysis block.', { severity: 'warning' });
        }
      },
    });
    if (report.diagnostics.some(item => item.severity === 'error' && item.code !== 'missing-required-feature'
      && (!item.path.length || ROOT_FIELDS.includes(item.path[0])))) report.fatal = true;
    if (report.fatal) return shape;
    const nbf = Object.hasOwn(document, 'basis') ? basis(document.basis, ['basis'], shape, count) : undefined;
    if (Object.hasOwn(document, 'orbitals') && !Object.hasOwn(document, 'basis')) {
      shape.error(['basis'], 'missing-field', 'Orbitals require a basis.');
    }
    shape.fields(document, [], {
      stages: arrayOf(stage), sectors: arrayOf(sector), states: arrayOf((value, at, s) => state(value, at, s, count)),
      stateAveraging: arrayOf(ensemble), transitions: arrayOf(transition),
      orbitals: (value, at, s) => orbitals(value, at, s, nbf),
      properties,
      vibrations: (value, at, s) => vibrations(value, at, s, count),
      checks: (value, at, s) => certificate(value, at, s, count, nbf),
    });
    return shape;
  }

  function legacyPath(path) {
    return Array.from(path.matchAll(/\.([^.[\]]+)|\[(\d+)\]/g), ([, field, index]) => index === undefined ? field : Number(index));
  }

  function legacyBlock(document, name, shape, context = {}) {
    // Reuse the shipped v1 shape checks, isolating each independent block so
    // a malformed one does not prevent the report from visiting the others.
    const source = { program: '', programVersion: '', method: '', producer: '', created: '' };
    const legacy = {
      schema: 'vibemol.results', version: 1, title: 'Results', source, units: UNITS,
      structure: { atomicNumbers: [1], coordinates: [[0, 0, 0]] }, ...context, [name]: document[name],
    };
    try {
      const { warnings } = global.VibeMolResultsFormat.validate(legacy);
      for (const warning of warnings) {
        const path = legacyPath(warning.path);
        if (path[0] === name) shape.report.emit(warning.code, path, 'Unrecognized field.', { severity: 'warning' });
      }
      return true;
    } catch (error) {
      if (error.name !== 'ResultsError') throw error;
      return shape.error(legacyPath(error.path), error.code, error.message);
    }
  }

  const legacyIndex = numberRule({ min: 0, max: Number.MAX_SAFE_INTEGER, integral: true });

  function legacyReference(value, path, shape, indices, optional = false) {
    return legacyIndex(value, path, shape) && (optional || indices?.has(value)
      || shape.error(path, 'invalid-reference', 'State index is not defined.'));
  }

  function legacyTransitions(value, path, shape, indices) {
    const pairs = new Set();
    const required = ['from', 'to', 'dipole', 'oscillatorStrength'];
    arrayOf((item, at, s) => {
      if (!s.record(item, at, required) || required.some(key => !Object.hasOwn(item, key))) return;
      const from = legacyReference(item.from, at.concat('from'), s, indices);
      const to = legacyReference(item.to, at.concat('to'), s, indices);
      if (!from || !to) return;
      if (item.from === item.to) {
        s.report.emit('ignored-self-transition', at, 'Ignored a transition to the same state.', { severity: 'warning' });
        return;
      }
      const identifier = pathKey([item.from, item.to]);
      if (pairs.has(identifier)) {
        s.error(at, 'duplicate', 'Value already appears in this section.');
        return;
      }
      pairs.add(identifier);
      vector(item.dipole, at.concat('dipole'), s);
      number(item.oscillatorStrength, at.concat('oscillatorStrength'), s);
    })(value, path, shape);
  }

  function legacyVibrations(value, path, shape, count, indices, hasStates) {
    if (!shape.record(value, path, ['method', 'frequencies', 'modes'], ['state', 'reducedMasses', 'irIntensities'])) return;
    const length = lengthOf(value.frequencies);
    shape.fields(value, path, {
      method: string, state: (item, at, s) => legacyReference(item, at, s, indices, !hasStates),
      frequencies: arrayOf(number, { nonempty: true }),
      modes: arrayOf(coordinates(count), { length }),
      reducedMasses: arrayOf(number, { length }), irIntensities: arrayOf(number, { length }),
    });
  }

  function validateLegacyShape(document, report) {
    const shape = new Shape(report);
    shape.record(document, [], ROOT_FIELDS, ['basis', 'orbitals', 'states', 'transitions', 'vibrations']);
    if (Object.hasOwn(document, 'schema') && document.schema !== 'vibemol.results') {
      shape.error(['schema'], 'invalid-schema', 'Expected vibemol.results.');
    }
    shape.fields(document, [], {
      title: (value, path, s) => {
        if (string(value, path, s) && value.trim() === '') s.error(path, 'invalid-value', 'Title must not be blank.');
      },
      source: (value, path, s) => {
        if (s.record(value, path, ['program', 'programVersion', 'method', 'producer', 'created'])) {
          s.fields(value, path, strings('program programVersion method producer created'));
        }
      },
    });
    if (Object.hasOwn(document, 'units')) legacyBlock(document, 'units', shape);
    if (Object.hasOwn(document, 'structure')) legacyBlock(document, 'structure', shape);
    if (report.diagnostics.some(item => item.severity === 'error' && ROOT_FIELDS.includes(item.path[0]))) {
      report.fatal = true;
      return { shape, model: document };
    }

    const context = { structure: document.structure };
    const hasBasis = Object.hasOwn(document, 'basis');
    const basisUsable = !hasBasis || legacyBlock(document, 'basis', shape, context);
    if (Object.hasOwn(document, 'orbitals') && basisUsable) {
      const candidate = hasBasis ? { ...context, basis: document.basis } : context;
      legacyBlock(document, 'orbitals', shape, candidate);
    }
    const hasStates = Object.hasOwn(document, 'states');
    if (hasStates) legacyBlock(document, 'states', shape, context);
    const indices = Array.isArray(document.states) ? new Set(document.states.filter(item => isRecord(item)
      && Number.isSafeInteger(item.index) && item.index >= 0).map(item => item.index)) : undefined;
    if (Object.hasOwn(document, 'transitions')) legacyTransitions(document.transitions, ['transitions'], shape, indices);
    if (Object.hasOwn(document, 'vibrations')) {
      legacyVibrations(document.vibrations, ['vibrations'], shape, document.structure.atomicNumbers.length, indices, hasStates);
    }
    const model = { ...document };
    if (isRecord(document.orbitals) && Array.isArray(document.orbitals.sets)) {
      const spins = new Set(document.orbitals.sets.filter(isRecord).map(item => item.spin));
      const paired = spins.has('alpha') && spins.has('beta');
      model.orbitals = { ...document.orbitals, sets: document.orbitals.sets.map(item => {
        if (!isRecord(item) || !['restricted', 'alpha', 'beta'].includes(item.spin)) return item;
        const result = { ...item, id: item.spin, kind: 'other', group: 'v1' };
        if (paired && item.spin !== 'restricted') result.partner = item.spin === 'alpha' ? 'beta' : 'alpha';
        return result;
      }) };
    }
    return { shape, model };
  }

  global.VibeMolResultsShape = Object.freeze({ validateShape, validateLegacyShape });
})(typeof window !== 'undefined' ? window : globalThis);
