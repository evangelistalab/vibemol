(function (global) {
  'use strict';

  const SECTIONS = {
    stage: [['stages'], 'id'],
    set: [['orbitals', 'sets'], 'id'],
    space: [['orbitals', 'spaces'], 'id'],
    sector: [['sectors'], 'id'],
    state: [['states'], 'index'],
    ensemble: [['stateAveraging'], 'id'],
    transition: [['transitions'], null],
    spectrum: [['orbitals', 'spectra'], 'id'],
    property: [['properties', 'entries'], null],
  };
  const pathKey = path => JSON.stringify(path);
  const isRecord = value => value !== null && typeof value === 'object' && !Array.isArray(value);
  const has = (value, key) => Object.hasOwn(value, key);
  const prefix = (path, base) => base.length <= path.length && base.every((part, i) => path[i] === part);
  const validId = value => typeof value === 'string' || Number.isInteger(value);

  class Entry {
    constructor(path, values) {
      this.path = path;
      this.values = values;
    }

    field(name) {
      return this.path.concat(name);
    }
  }

  class Relations {
    constructor(document, shape) {
      this.document = document;
      this.shape = shape;
      this.report = shape.report;
      this.errors = new Map(this.report.diagnostics.filter(item => item.severity === 'error').map(item => [pathKey(item.path), item.path]));
      this.entries = {};
      this.indices = {};
      this.references = [];
      this.propertySchemas = new Map();
      this.multistage = Array.isArray(document?.stages) && document.stages.length > 1;
      for (const [name, [path, identity]] of Object.entries(SECTIONS)) {
        this.entries[name] = this.at(path);
        this.indices[name] = identity ? this.unique(this.entries[name], identity) : new Map();
      }
    }

    read(path, fallback) {
      let value = this.document;
      for (const part of path) {
        if ((isRecord(value) || (typeof part === 'number' && Array.isArray(value))) && has(value, part)) value = value[part];
        else return fallback;
      }
      return value;
    }

    at(path) {
      const value = this.read(path);
      if (!Array.isArray(value) || this.report.skipped.has(pathKey(path))) return [];
      return value.flatMap((item, i) => isRecord(item) ? [new Entry(path.concat(i), item)] : []);
    }

    error(path, code, message) {
      this.errors.set(pathKey(path), path);
      this.report.emit(code, path, message);
    }

    valid(path, subtree = false) {
      if (!this.report.usable(path)) return false;
      for (const error of this.errors.values()) {
        if (prefix(path, error) || (subtree && prefix(error, path))) return false;
      }
      return true;
    }

    unique(entries, identity) {
      const index = new Map();
      for (const entry of entries) {
        const value = entry.values[identity];
        if (!validId(value)) continue;
        if (index.has(value)) {
          const at = entry.field(identity);
          if (!this.errors.has(pathKey(at))) this.error(at, 'duplicate', 'The identifier is already in use.');
        } else {
          index.set(value, entry);
        }
      }
      return index;
    }

    rows(entry) {
      const value = this.shape.value(entry.field('coefficients'), entry.values.coefficients);
      return Array.isArray(value) ? value.length : undefined;
    }

    link(kind, source, field, table, code = 'invalid-reference') {
      const name = this.read(field);
      const target = table.get(name);
      this.references.push({ kind, source, field, target: target?.path });
      if (!target && this.valid(field, true)) this.error(field, code, `Reference ${name} is not defined.`);
      return target;
    }

    energy(source, field, records, total = false) {
      const target = this.link('energy', source, field, records, 'missing-energy-reference');
      if (total && target && this.valid(target.field('kind')) && target.values.kind !== 'total') {
        this.error(field, 'invalid-energy-record', 'This reference requires a total energy record.');
      }
    }

    stage(entry, field = 'stage', required = false) {
      const path = entry.field(field);
      if (has(entry.values, field)) {
        return this.link('stage', entry.path, path, this.indices.stage, 'missing-stage-reference');
      }
      if (required && this.multistage) {
        this.error(path, 'missing-stage-reference', 'A multistage document must name the producing stage.');
        this.references.push({ kind: 'stage', source: entry.path, field: path });
      }
      return undefined;
    }

    relativistic(field) {
      const stages = this.entries.stage;
      const stage = this.indices.stage.get(this.read(field)) ?? (stages.length === 1 ? stages[0] : undefined);
      if (stage) return stage.values.hamiltonian?.relativistic != null && stage.values.hamiltonian.relativistic !== 'none';
      return stages.length === 0 && this.entries.set.some(item => item.values.relativistic != null && item.values.relativistic !== 'none');
    }

    density(item, kind = 'set-density') {
      const field = item.field('density');
      const value = item.values.density;
      if (!isRecord(value)) {
        this.references.push({ kind, source: item.path, field });
      } else if (has(value, 'state')) {
        this.link(kind, item.path, field.concat('state'), this.indices.state);
      } else if (has(value, 'ensemble')) {
        this.link(kind, item.path, field.concat('ensemble'), this.indices.ensemble);
      }
    }
  }

  // Strongly connected components mark only cycle members, including self loops.
  function cycleMembers(edges) {
    const incoming = new Map();
    for (const [node, targets] of edges) {
      for (const target of targets) {
        if (!incoming.has(target)) incoming.set(target, []);
        incoming.get(target).push(node);
      }
    }
    const visited = new Set();
    const completed = [];
    for (const root of new Set([...edges.keys(), ...incoming.keys()])) {
      const stack = [[root, false]];
      while (stack.length) {
        const [node, visitedChildren] = stack.pop();
        if (visitedChildren) {
          completed.push(node);
        } else if (!visited.has(node)) {
          visited.add(node);
          stack.push([node, true]);
          for (const target of edges.get(node) ?? []) stack.push([target, false]);
        }
      }
    }

    visited.clear();
    const cyclic = [];
    for (const root of completed.reverse()) {
      if (visited.has(root)) continue;
      const group = [];
      const stack = [root];
      while (stack.length) {
        const node = stack.pop();
        if (!visited.has(node)) {
          visited.add(node);
          group.push(node);
          for (const parent of incoming.get(node) ?? []) stack.push(parent);
        }
      }
      if (group.length > 1 || (edges.get(root) ?? []).includes(root)) cyclic.push(...group);
    }
    return cyclic.map(path => JSON.parse(path));
  }

  function validateStages(relations) {
    const edges = new Map();
    for (const item of relations.entries.stage) {
      if (has(item.values, 'parent')) {
        const target = relations.stage(item, 'parent');
        if (target) edges.set(pathKey(item.path), [pathKey(target.path)]);
      }
    }
    for (const path of cycleMembers(edges)) relations.error(path.concat('parent'), 'invalid-stage', 'Stage parent references form a cycle.');
  }

  function validateSets(relations) {
    for (const item of relations.entries.set) {
      relations.stage(item, 'stage', true);
      if (has(item.values, 'density')) relations.density(item);
      if (!has(item.values, 'partner')) continue;
      const field = item.field('partner');
      const target = relations.link('partner', item.path, field, relations.indices.set, 'invalid-partner');
      if (!target) continue;
      const spin = item.values.spin;
      const otherSpin = spin === 'alpha' ? 'beta' : 'alpha';
      const count = relations.rows(item);
      const targetCount = relations.rows(target);
      if (!['alpha', 'beta'].includes(spin) || target.values.spin !== otherSpin
        || target.values.partner !== item.values.id || (count !== undefined && targetCount !== undefined && count !== targetCount)) {
        relations.error(field, 'invalid-partner', 'Partner sets must be reciprocal, opposite-spin and have equal row counts.');
      }
    }
  }

  function checkedRows(relations, path, limit, { ascending = false, distinct = false, code = 'invalid-reference' } = {}) {
    const values = relations.read(path);
    if (!Array.isArray(values) || !relations.valid(path, true)) return undefined;
    if ((limit !== undefined && values.some(row => row >= limit))
      || (ascending && values.some((value, i) => i > 0 && values[i - 1] >= value))) {
      relations.error(path, code, 'Rows must reference existing orbitals and satisfy the required order.');
      return undefined;
    }
    if (distinct && new Set(values).size !== values.length) {
      relations.error(path, code, 'Rows must be distinct.');
      return undefined;
    }
    return values;
  }

  function validateSpaces(relations) {
    for (const item of relations.entries.space) {
      const field = item.field('subspaces');
      const subspaces = relations.at(field);
      relations.unique(subspaces, 'id');
      const target = relations.link('space-set', item.path, item.field('set'), relations.indices.set);
      if (!target) continue;
      const count = relations.rows(target);
      const covered = new Set();
      let complete = true;
      for (const subspace of subspaces) {
        const at = subspace.field('orbitals');
        const listed = checkedRows(relations, at, count, { ascending: true, code: 'invalid-space-partition' });
        if (!listed) complete = false;
        else if (listed.some(row => covered.has(row))) {
          relations.error(at, 'invalid-space-partition', 'Subspaces cannot share a row.');
          complete = false;
        } else {
          listed.forEach(row => covered.add(row));
        }
      }
      if (complete && count !== undefined && covered.size !== count && relations.valid(field, true)) {
        relations.error(field, 'invalid-space-partition', 'Subspaces must cover every orbital row.');
      }
      if (has(item.values, 'omitted') && target.values.partial !== true) {
        relations.error(item.field('omitted'), 'invalid-space-partition', 'Only a partial set can omit rows.');
      }
      const frozen = item.path.concat('optimization', 'frozenRows');
      if (relations.read(frozen) != null) checkedRows(relations, frozen, count, { ascending: true, code: 'invalid-space-partition' });
    }
  }

  function checkPairedSector(relations, item, [left, right]) {
    const alpha = relations.indices.set.get(left.values.set);
    const beta = relations.indices.set.get(right.values.set);
    const active = space => relations.at(space.field('subspaces')).filter(row => row.values.role === 'active').map(row => row.values.id);
    if (alpha && beta && (alpha.values.spin !== 'alpha' || beta.values.spin !== 'beta'
      || alpha.values.partner !== right.values.set || beta.values.partner !== left.values.set
      || JSON.stringify(active(left)) !== JSON.stringify(active(right)))) {
      relations.error(item.field('space'), 'invalid-sector', 'Paired spaces must use partnered sets and matching active subspaces.');
    }
  }

  function validateSectors(relations) {
    for (const item of relations.entries.sector) {
      relations.stage(item, 'stage', true);
      const paired = isRecord(item.values.space);
      const field = item.field('space');
      const paths = paired ? [field.concat('alpha'), field.concat('beta')] : [field];
      const spaces = paths.map(at => relations.link('sector-space', item.path, at, relations.indices.space));
      if (spaces.some(space => !space)) continue;
      if (paired) checkPairedSector(relations, item, spaces);
      const subspaces = relations.unique(relations.at(spaces[0].field('subspaces')), 'id');
      const seen = new Set();
      for (const limit of relations.at(item.field('limits'))) {
        const at = limit.field('subspace');
        const target = relations.link('limit-subspace', limit.path, at, subspaces);
        if (!target) continue;
        if (relations.valid(target.field('role')) && target.values.role !== 'active') {
          relations.error(at, 'invalid-sector', 'Limits must name an active subspace.');
        }
        const key = pathKey(target.path);
        if (seen.has(key)) relations.error(at, 'duplicate', 'The subspace already has a limit.');
        seen.add(key);
      }
    }
  }

  function energyRecords(relations, item) {
    const entries = relations.at(item.field('energies'));
    const index = relations.unique(entries, 'id');
    const edges = new Map();
    for (const record of entries) {
      relations.stage(record);
      if (!Array.isArray(record.values.components)) continue;
      const source = pathKey(record.path);
      const connected = [];
      record.values.components.forEach((_, i) => {
        const at = record.path.concat('components', i);
        const target = relations.link('component', record.path, at, index, 'missing-energy-reference');
        if (!target) return;
        const destination = pathKey(target.path);
        if (source === destination || connected.includes(destination)) {
          relations.error(at, 'invalid-energy-record', 'Components must be distinct other records.');
        } else {
          connected.push(destination);
        }
      });
      edges.set(source, connected);
    }
    for (const path of cycleMembers(edges)) relations.error(path.concat('components'), 'invalid-energy-record', 'The components form a cycle.');
    if (has(item.values, 'displayEnergy')) relations.energy(item.path, item.field('displayEnergy'), index, true);
    return index;
  }

  function validateStateSector(relations, item, roots) {
    if (!has(item.values, 'sector')) return;
    const target = relations.link('state-sector', item.path, item.field('sector'), relations.indices.sector);
    if (!target) return;
    for (const key of ['multiplicity', 'twiceMs', 'symmetry']) {
      if (has(item.values, key) && item.values[key] !== target.values[key]) {
        relations.error(item.field(key), 'invalid-sector', `${key} must agree with the sector.`);
      }
    }
    if (validId(item.values.root) && relations.valid(item.field('root'))) {
      const pair = pathKey([target.path, item.values.root]);
      if (roots.has(pair)) relations.error(item.field('root'), 'duplicate', 'The sector already has this root.');
      roots.add(pair);
    }
  }

  function validateStatesAndEnsembles(relations) {
    const records = new Map();
    const roots = new Set();
    for (const item of relations.entries.state) {
      validateStateSector(relations, item, roots);
      const hasRecords = has(item.values, 'energies');
      if (relations.multistage && !hasRecords) {
        relations.error(item.field('energies'), 'missing-stage-reference', 'A multistage state requires staged energy records.');
      }
      if (hasRecords && !has(item.values, 'displayEnergy')) {
        relations.error(item.field('displayEnergy'), 'missing-energy-reference', 'Select the display energy record.');
      }
      const index = energyRecords(relations, item);
      records.set(pathKey(item.path), index);
      if (has(item.values, 'gradientOf')) {
        relations.energy(item.path, item.field('gradientOf'), index);
      } else if (has(item.values, 'gradient') && hasRecords) {
        relations.error(item.field('gradientOf'), 'missing-energy-reference', 'Name the differentiated energy record.');
      }
      const dipole = has(item.values, 'dipole');
      relations.stage(item, 'dipoleStage', dipole);
      if (dipole && !has(item.values, 'dipolePictureChange') && relations.relativistic(item.field('dipoleStage'))) {
        relations.error(item.field('dipolePictureChange'), 'missing-field', 'A relativistic dipole requires a picture-change flag.');
      }
    }
    for (const item of relations.entries.ensemble) {
      relations.stage(item, 'stage', true);
      energyRecords(relations, item);
      const seen = new Set();
      for (const member of relations.at(item.field('members'))) {
        const target = relations.link('ensemble-member', item.path, member.field('state'), relations.indices.state);
        if (!target) continue;
        const key = pathKey(target.path);
        if (seen.has(key)) relations.error(member.field('state'), 'duplicate', 'The ensemble already contains this state.');
        seen.add(key);
      }
    }
    return records;
  }

  function validateTransitions(relations, records) {
    const pairs = new Set();
    for (const item of relations.entries.transition) {
      relations.stage(item, 'stage', true);
      const [left, right] = ['from', 'to'].map(key => relations.link('transition-state', item.path, item.field(key), relations.indices.state));
      if (!left || !right) continue;
      if (left === right) {
        relations.error(item.path, 'self-transition', 'The transition must connect two distinct states.');
      } else {
        const key = pathKey([pathKey(left.path), pathKey(right.path)].sort());
        if (pairs.has(key)) relations.error(item.path, 'duplicate', 'The document already has a transition for this pair.');
        pairs.add(key);
      }
      if (!has(item.values, 'pictureChange') && relations.relativistic(item.field('stage'))) {
        relations.error(item.field('pictureChange'), 'missing-field', 'A relativistic transition requires a picture-change flag.');
      }
      const gap = item.values.gap;
      if (isRecord(gap) && has(gap, 'value')) {
        relations.stage(new Entry(item.field('gap'), gap), 'stage', true);
      } else if (isRecord(gap)) {
        relations.energy(item.path, item.path.concat('gap', 'from'), records.get(pathKey(left.path)), true);
        relations.energy(item.path, item.path.concat('gap', 'to'), records.get(pathKey(right.path)), true);
      } else if (!has(item.values, 'gap') && (has(left.values, 'energies') || has(right.values, 'energies'))) {
        relations.error(item.field('gap'), 'missing-energy-reference', 'A transition between states with records requires an energy gap.');
      }
    }
  }

  function validateSpectra(relations) {
    for (const item of relations.entries.spectrum) {
      relations.stage(item, 'stage', true);
      const space = relations.link('spectrum-space', item.path, item.field('space'), relations.indices.space);
      relations.density(item, 'spectrum-density');
      if (!space || !relations.valid(space.field('subspaces'), true)) continue;
      const active = relations.at(space.field('subspaces')).filter(row => row.values.role === 'active');
      const activeCount = active.reduce((count, row) => count + row.values.orbitals.length, 0);
      const occupations = item.values.occupations;
      if (Array.isArray(occupations) && occupations.length !== activeCount) {
        relations.error(item.field('occupations'), 'invalid-spectrum', 'Expected one occupation per active orbital.');
      }
    }
  }

  function validateConfigurations(relations) {
    for (const state of relations.entries.state) {
      const path = state.field('configurations');
      const values = state.values.configurations;
      if (!isRecord(values) || relations.report.skipped.has(pathKey(path))) continue;
      const item = new Entry(path, values);
      const target = relations.link('configurations-set', path, item.field('set'), relations.indices.set);
      if (!target || !relations.report.usable(target.path)) continue;
      const rows = checkedRows(relations, item.field('rows'), relations.rows(target), {
        distinct: true, code: 'invalid-configurations',
      });
      const { spin, partner } = target.values;
      const pairedAlpha = spin === 'alpha' && typeof partner === 'string' && relations.valid(target.field('partner'));
      let alphabet;
      if (spin === 'restricted' || pairedAlpha) alphabet = '2ab0';
      else if (spin === 'spinor' || spin === 'general') alphabet = '10';
      else {
        relations.error(item.field('set'), 'invalid-configurations',
          'Configurations require a restricted set, partnered alpha set, spinor set, or general set.');
        continue;
      }
      let previous;
      for (const entry of relations.at(item.field('entries'))) {
        const { occupation, weight } = entry.values;
        if (typeof occupation === 'string' && rows
          && (occupation.length !== rows.length || [...occupation].some(symbol => !alphabet.includes(symbol)))) {
          relations.error(entry.field('occupation'), 'invalid-configurations', 'Occupation characters must match the set and rows.');
        }
        const weightPath = entry.field('weight');
        if (relations.valid(weightPath) && typeof weight === 'number') {
          if (previous !== undefined && weight > previous) {
            relations.error(weightPath, 'invalid-configurations', 'Configuration weights must descend.');
          }
          previous = weight;
        }
      }
    }
  }

  // Scientific conventions and units from the revision 1 registry (§8.2).
  const propertyRegistry = new Map([
    ['charges.mulliken', { owner: 'atom', shape: ['N'], unit: 'e',
      convention: 'q_A = Z′_A − Σ_{μ on A} (D·S)_μμ, with D the spin-summed AO density matrix and S the AO overlap' }],
    ['charges.iao', { owner: 'atom', shape: ['N'], unit: 'e',
      convention: 'q_A = Z′_A − Σ_{ρ on A} D^IAO_ρρ, with D^IAO the spin-summed density in orthonormal intrinsic atomic orbitals' }],
    ['quadrupole.traceless', { owner: 'state', shape: [3, 3], unit: 'e·bohr²', originDependent: true, pictureChange: 'applies',
      convention: 'Total (nuclear plus electronic) Q_ij = ½·(3·M_ij − δ_ij·tr M), with M_ij = Σ_A Z′_A·(R_A − O)_i·(R_A − O)_j − ∫ ρ(r)·(r − O)_i·(r − O)_j dr' }],
    ['correlation.total', { owner: 'state', shape: [], unit: 'dimensionless', required: ['set', 'rows', 'measure'],
      convention: 'Total correlation over the analyzed rows (§8.3)' }],
    ['correlation.orbital', { owner: 'orbital', shape: ['K'], unit: 'dimensionless', required: ['measure'],
      convention: 'Single-orbital correlation M1 of each row (§8.3)' }],
    ['correlation.pair', { owner: 'orbital-pair', shape: ['K', 'K'], unit: 'dimensionless', required: ['measure'],
      convention: 'Mutual correlation M2 of each pair of rows (§8.3)' }],
    ['selection.score', { owner: 'orbital', shape: ['K'], unit: 'dimensionless', required: ['space', 'measure'],
      convention: 'The score of each row in the selection of the space named by space' }],
  ]);
  const densityProperties = new Set(['charges.mulliken', 'charges.iao', 'correlation.orbital', 'correlation.pair']);
  const propertyIdentityFields = ['property', 'state', 'ensemble', 'stage', 'set', 'space', 'measure'];

  function propertySchema(relations, name) {
    const registered = propertyRegistry.get(name);
    if (registered) return registered;
    const path = ['properties', 'definitions', name];
    const definition = relations.read(path);
    if (!name.startsWith('x-') || !isRecord(definition) || !relations.valid(path, true)) return undefined;
    const { owner, shape, unit, convention, originDependent, pictureChange } = definition;
    return { owner, shape, unit, convention, originDependent, pictureChange, custom: true };
  }

  function validatePropertyMetadata(relations, item, schema) {
    const { values } = item;
    const needed = new Set(schema.required);
    if (schema.owner === 'orbital' || schema.owner === 'orbital-pair' || needed.has('set')) needed.add('set').add('rows');
    if (has(values, 'set')) needed.add('rows');
    if (schema.owner === 'state') needed.add('state');
    if (schema.pictureChange === 'applies' && relations.relativistic(item.field('stage'))) needed.add('pictureChange');
    for (const field of [...needed].sort()) {
      if (!has(values, field)) relations.error(item.field(field), 'missing-field', 'The property requires this key.');
    }
    if (has(values, 'origin') && !schema.originDependent) {
      relations.report.emit('ignored-key', item.field('origin'), 'This property does not use an origin.', { severity: 'warning' });
    }
    if (densityProperties.has(values.property) && !has(values, 'state') && !has(values, 'ensemble')) {
      relations.error(item.field('state'), 'missing-field', 'A density-derived property names its state or ensemble.');
    }
  }

  function validatePropertyReferences(relations, item, owner) {
    const { values, path } = item;
    relations.stage(item, 'stage', true);
    const target = has(values, 'set') ? relations.link('property-set', path, item.field('set'), relations.indices.set) : undefined;
    if (has(values, 'space')) relations.link('property-space', path, item.field('space'), relations.indices.space);
    if (has(values, 'state')) {
      const kind = owner === 'state' ? 'property-owned-state' : 'property-annotation';
      relations.link(kind, path, item.field('state'), relations.indices.state);
    }
    if (has(values, 'ensemble')) relations.link('property-annotation', path, item.field('ensemble'), relations.indices.ensemble);
    if (values.measure === 'cumulant-norm-v1'
      && (!has(values, 'state') || has(values, 'ensemble') || target?.values.spin !== 'restricted' || target.values.orthonormal === false)) {
      relations.error(item.field('measure'), 'invalid-property', 'This measure needs a state and a restricted orthonormal set.');
    }
    return target;
  }

  function validatePropertyValues(relations, item, schema, dimensions) {
    if (!has(item.values, 'values')) return;
    const at = item.field('values');
    const start = relations.report.diagnostics.length;
    const values = relations.shape.propertyValues(item.values.values, at, dimensions);
    const errors = relations.report.diagnostics.slice(start).filter(issue => issue.severity === 'error');
    for (const issue of errors) relations.errors.set(pathKey(issue.path), issue.path);
    if (errors.length || !schema.custom || schema.owner !== 'orbital-pair' || dimensions.length !== 2
      || !Array.isArray(values) || !values.length || !values.every(row => Array.isArray(row) && row.length === values.length)) return;

    let maxValue = 1;
    let asymmetry = 0;
    for (const [i, row] of values.entries()) {
      for (const [j, value] of row.entries()) {
        maxValue = Math.max(maxValue, Math.abs(value));
        asymmetry = Math.max(asymmetry, Math.abs(value - values[j][i]));
      }
    }
    if (asymmetry > 1e-10 * maxValue) {
      relations.error(at, 'invalid-value', 'Orbital-pair values must be symmetric.');
    }
  }

  function validateProperties(relations) {
    const centers = relations.document.structure.atomicNumbers.length;
    const identities = new Set();
    for (const item of relations.entries.property) {
      const name = item.values.property;
      if (typeof name !== 'string') continue;
      const schema = propertySchema(relations, name);
      if (!schema) {
        relations.report.emit('unknown-property', item.field('property'), `Unrecognized property ${name}.`, { severity: 'warning' });
        continue;
      }
      relations.propertySchemas.set(item.path[2], schema);
      validatePropertyMetadata(relations, item, schema);
      const target = validatePropertyReferences(relations, item, schema.owner);
      const rows = checkedRows(relations, item.field('rows'), target ? relations.rows(target) : undefined, {
        distinct: true, code: 'invalid-property',
      });
      const dimensions = schema.shape.map(dimension => dimension === 'N' ? centers : dimension === 'K' ? rows?.length : dimension);
      validatePropertyValues(relations, item, schema, dimensions);
      if (!relations.valid(item.path, true)) continue;
      const origin = schema.originDependent ? item.values.origin ?? relations.read(['properties', 'dipoleOrigin'], [0, 0, 0]) : undefined;
      const identity = pathKey([
        ...propertyIdentityFields.map(field => item.values[field]), rows?.slice().sort((a, b) => a - b),
        Array.isArray(origin) && origin.every(value => typeof value === 'number') ? origin : undefined,
      ]);
      if (identities.has(identity)) relations.error(item.path, 'duplicate', 'A property entry already has this identity.');
      identities.add(identity);
    }
  }

  function validateVibrations(relations, records) {
    const value = relations.document.vibrations;
    if (!isRecord(value)) return;
    const entry = new Entry(['vibrations'], value);
    if (!has(relations.document.structure, 'masses')) {
      relations.error(['structure', 'masses'], 'missing-field', 'Vibrations require masses.');
    }
    const states = relations.entries.state;
    const state = has(value, 'state') ? relations.link('vibrations-state', entry.path, entry.field('state'), relations.indices.state)
      : states.length === 1 ? states[0] : undefined;
    if (!has(value, 'state') && states.length > 1) {
      relations.error(entry.field('state'), 'missing-field', 'Vibrations must name a state when several are present.');
    }
    if (has(value, 'energy')) {
      relations.energy(entry.path, entry.field('energy'), state ? records.get(pathKey(state.path)) : new Map());
    } else if (state && has(state.values, 'energies')) {
      relations.error(entry.field('energy'), 'missing-energy-reference', 'Vibrations must name the energy record.');
    }
  }

  function validateProbeTargets(relations, path) {
    const values = relations.read(path.concat('values'));
    for (const entry of relations.at(path.concat('orbitals'))) {
      const target = relations.link('probe-set', entry.path, entry.field('set'), relations.indices.set);
      if (!target) continue;
      const count = relations.rows(target);
      const row = entry.values.index;
      const indexPath = entry.field('index');
      if (relations.valid(indexPath) && validId(row) && count !== undefined && row >= count) {
        relations.error(indexPath, 'invalid-reference', 'The referenced orbital does not exist.');
      }
      const i = entry.path.at(-1);
      const components = target.values.spin === 'spinor' ? 4 : target.values.spin === 'general' ? 2 : 0;
      if (!Array.isArray(values) || !Array.isArray(values[i])) continue;
      values[i].forEach((value, j) => {
        const at = path.concat('values', i, j);
        if (components && (!Array.isArray(value) || value.length !== components)) {
          relations.error(at, 'invalid-shape', `Expected ${components} probe components.`);
        } else if (!components && Array.isArray(value)) {
          relations.error(at, 'invalid-type', 'Expected a scalar probe value.');
        }
      });
    }
  }

  function validateCertificate(relations) {
    const probe = ['checks', 'gradientProbe'];
    if (relations.read(probe.concat('state')) != null) {
      relations.link('gradient-probe-state', probe, probe.concat('state'), relations.indices.state);
    }
    if (relations.read(['checks', 'aoOverlap']) != null && !has(relations.document, 'basis') && !relations.errors.has(pathKey(['basis']))) {
      relations.error(['basis'], 'missing-field', 'AO overlap requires a basis.');
    }
    const probes = ['checks', 'probes'];
    if (relations.read(probes) != null && !has(relations.document, 'orbitals')) {
      relations.error(['orbitals'], 'missing-field', 'Probes require orbital sets.');
    } else {
      validateProbeTargets(relations, probes);
    }
    const counts = relations.read(['checks', 'electronCounts']);
    if (!isRecord(counts)) return;
    for (const key of Object.keys(counts)) {
      const target = relations.indices.set.get(key);
      const path = ['checks', 'electronCounts', key];
      if (!target) relations.error(path, 'invalid-reference', `No set named ${key}.`);
      else if (!has(target.values, 'occupations')) relations.error(path, 'invalid-value', 'An electron count requires occupations.');
    }
  }

  function validateLegacyRelationships(relations) {
    for (const item of relations.entries.transition) {
      for (const key of ['from', 'to']) {
        if (has(item.values, key)) relations.link('transition-state', item.path, item.field(key), relations.indices.state);
      }
    }
    const value = relations.document.vibrations;
    if (has(relations.document, 'states') && isRecord(value) && has(value, 'state')) {
      relations.link('vibrations-state', ['vibrations'], ['vibrations', 'state'], relations.indices.state);
    }
  }

  function validateRelations(document, shape) {
    const relations = new Relations(document, shape);
    if (relations.report.fatal) return relations;
    if (document.version === 1) {
      validateLegacyRelationships(relations);
      return relations;
    }
    for (const item of relations.at(['source', 'basisSets'])) {
      if (has(item.values, 'atoms')) checkedRows(relations, item.field('atoms'), document.structure.atomicNumbers.length);
    }
    validateStages(relations);
    validateSets(relations);
    validateSpaces(relations);
    validateSectors(relations);
    const records = validateStatesAndEnsembles(relations);
    validateTransitions(relations, records);
    validateSpectra(relations);
    validateConfigurations(relations);
    validateProperties(relations);
    validateVibrations(relations, records);
    validateCertificate(relations);
    return relations;
  }

  global.VibeMolResultsRelations = Object.freeze({ validateRelations });
})(typeof window !== 'undefined' ? window : globalThis);
