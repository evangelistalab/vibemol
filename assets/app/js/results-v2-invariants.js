(function (global) {
  'use strict';

  const BASIS = ['basis'];
  const PROBES = ['checks', 'probes'];
  const OCCUPIED = ['core', 'frozen_core'];
  const CORRELATION_PROPERTIES = new Set(['correlation.total', 'correlation.orbital', 'correlation.pair']);
  const key = path => JSON.stringify(path);
  const has = (value, name) => Object.hasOwn(value, name);
  const missing = value => value === undefined || value === null;
  const isRecord = value => value !== null && typeof value === 'object' && !Array.isArray(value);
  const parity = value => ((value % 2) + 2) % 2;
  const sum = values => Array.from(values).reduce((a, b) => a + b, 0);
  const capacity = orbitals => orbitals.values.spin === 'restricted' ? 2 : 1;

  function largestMagnitude(values) {
    return values.reduce((largest, value) => Math.max(largest, Math.abs(value)), 0);
  }

  function weightedMode(mode, weights, maxWeight, minWeight) {
    const magnitude = largestMagnitude(mode);
    if (magnitude <= 2 ** 250 && maxWeight <= 2 ** 250
        && (magnitude >= 2 ** -250 || magnitude === 0) && minWeight >= 2 ** -250) {
      return mode.map((value, i) => value * weights[i]);
    }
    const binaryExponent = value => Math.min(1023, Math.floor(Math.log2(Math.abs(value))));
    const components = mode.map((value, i) => {
      const weight = weights[i];
      if (value === 0 || weight === 0) return { mantissa: 0, exponent: -Infinity };
      const valueExponent = binaryExponent(value);
      const weightExponent = binaryExponent(weight);
      return {
        mantissa: (value / 2 ** valueExponent) * (weight / 2 ** weightExponent),
        exponent: valueExponent + weightExponent,
      };
    });
    const scale = components.reduce((largest, { exponent }) => Math.max(largest, exponent), -Infinity);
    return components.map(({ mantissa, exponent }) => mantissa === 0 ? 0 : mantissa * 2 ** (exponent - scale));
  }

  class Invariants {
    constructor(relations, transitionGaps) {
      this.relations = relations;
      this.entries = relations.entries;
      this.report = relations.report;
      this.document = relations.document;
      this.version = this.document.version;
      this.positions = this.document.structure.coordinates;
      this.charges = this.document.structure.atomicNumbers.map((number, i) => number - (this.document.structure.ecpElectrons?.[i] ?? 0));
      this.failures = [];
      this.transitionGaps = transitionGaps;
    }

    ready(...paths) {
      return paths.every(path => !missing(this.relations.read(path)) && this.relations.valid(path, true));
    }

    check(name, path, valid, message, owner) {
      if (valid) this.report.invariant(name, path, 'verified');
      else this.failures.push({ name, path, message, owner });
    }

    applyFailures() {
      for (const entry of this.failures) global.VibeMolResultsContainment.rejectInvariant(this.relations, entry, this.version);
      this.failures.length = 0;
    }

    indexed(namespace, id) {
      return this.relations.indices[namespace].get(id);
    }

    stateSector(state) {
      if (!state || !this.ready(state.field('sector'))) return undefined;
      const sector = this.indexed('sector', state.values.sector);
      return sector && this.report.usable(sector.path) ? sector : undefined;
    }

    missingSector(state) {
      return state && has(state.values, 'sector') && !this.stateSector(state);
    }

    densityMembers(ensemble) {
      if (!ensemble || ensemble.values.complete === false || !this.ready(ensemble.field('members'))) return undefined;
      const members = [];
      for (const member of this.relations.at(ensemble.field('members'))) {
        const state = this.indexed('state', member.values.state);
        if (!state || !this.report.usable(state.path) || !this.ready(member.field('weight'))) return undefined;
        members.push({ state, weight: member.values.weight });
      }
      return members;
    }

    expectedElectrons(state, ensemble) {
      const molecular = this.ready(['structure', 'charge'])
        ? global.VibeMolResultsNumerics.fsum(this.charges) - this.document.structure.charge : undefined;
      if (ensemble) {
        const complete = ensemble.field('complete');
        if (this.ready(complete) && ensemble.values.complete === false) return { applies: false };
        const members = this.densityMembers(ensemble);
        if (!members || !this.relations.valid(complete)) return {};
        const sectors = members.map(({ state, weight }) => ({ sector: this.stateSector(state), weight }));
        if (sectors.some(({ sector }) => Boolean(sector)) && members.some(({ state }) => !has(state.values, 'sector'))) {
          return { applies: false };
        }
        if (members.some(({ state }) => this.missingSector(state))) return {};
        if (sectors.length && sectors.every(({ sector }) => Boolean(sector))) {
          if (sectors.some(({ sector }) => !this.ready(sector.field('electrons')))) return {};
          return { total: global.VibeMolResultsNumerics.fsum(sectors.map(({ sector, weight }) => sector.values.electrons * weight)) };
        }
        return { total: molecular };
      }
      if (this.missingSector(state)) return {};
      const sector = this.stateSector(state);
      if (sector) return {
        total: this.ready(sector.field('electrons')) ? sector.values.electrons : undefined,
        spin: this.ready(sector.field('twiceMs')) ? sector.values.twiceMs : undefined,
      };
      return {
        total: molecular,
        spin: state && this.ready(state.field('twiceMs')) ? state.values.twiceMs : undefined,
      };
    }

    matchingSpaceStage(orbitals, space, state) {
      const sector = this.stateSector(state);
      if (!sector) return this.missingSector(state) ? undefined : false;
      const value = sector.values.space;
      const matches = isRecord(value) ? Object.values(value).includes(space.values.id) : value === space.values.id;
      if (!matches || !this.relations.multistage) return matches;
      if (!this.ready(sector.field('stage'), orbitals.field('stage'))) return undefined;
      return sector.values.stage === orbitals.values.stage;
    }

    omittedCount(orbitals, state, ensemble, densityReady) {
      if (!this.relations.valid(orbitals.field('partial'))) return {};
      if (orbitals.values.partial !== true) return { omitted: 0 };
      const spaces = this.entries.space.filter(item => item.values.set === orbitals.values.id && this.report.usable(item.path));
      if (spaces.length > 1) return { applies: false };
      if (spaces.length === 0) return {};
      const space = spaces[0];
      const omitted = this.ready(space.field('omitted')) ? space.values.omitted : undefined;
      if (omitted && has(omitted, 'active')) return { applies: false };
      if (!this.relations.valid(orbitals.field('occupationDefinition'))) return {};
      if (orbitals.values.occupationDefinition !== 'determinant') {
        if (!densityReady) return {};
        let states = state ? [state] : [];
        if (ensemble) {
          const members = this.densityMembers(ensemble);
          if (!members || !this.relations.valid(ensemble.field('complete'))) return {};
          states = members.map(member => member.state);
        }
        const matches = states.map(item => this.matchingSpaceStage(orbitals, space, item));
        if (matches.length === 0 || matches.includes(false)) return { applies: false };
        if (matches.includes(undefined)) return {};
      }
      if (!omitted) return {};
      return { omitted: capacity(orbitals) * sum(OCCUPIED.map(role => omitted[role] ?? 0)) };
    }

    electronTotal(orbitals, certificate, countReady) {
      const at = orbitals.field('occupations');
      const density = orbitals.field('density');
      const densityReady = this.relations.valid(density, true) && this.relations.references.every(reference => (
        reference.kind !== 'set-density' || key(reference.source) !== key(orbitals.path) || this.report.usable(reference.field)
      ));
      const reference = densityReady ? this.relations.read(density) : undefined;
      const state = this.indexed('state', reference?.state);
      const ensemble = this.indexed('ensemble', reference?.ensemble);
      const { total, spin: difference, applies: densityApplies = true } = this.expectedElectrons(state, ensemble);
      const { omitted, applies: reconstructionApplies = true } = this.omittedCount(orbitals, state, ensemble, densityReady);
      let applies = densityApplies && reconstructionApplies;
      let hasInput = countReady && densityReady && total !== undefined && omitted !== undefined;
      let partnerTotal = 0;
      if (orbitals.values.spin === 'alpha') {
        const partner = this.ready(orbitals.field('partner')) ? this.indexed('set', orbitals.values.partner) : undefined;
        if (!partner) {
          applies = applies && has(orbitals.values, 'partner');
          hasInput = false;
        } else {
          const { omitted: betaOmitted, applies: betaApplies = true } = this.omittedCount(partner, state, ensemble, densityReady);
          const path = ['checks', 'electronCounts', partner.values.id];
          const betaReady = betaOmitted !== undefined && this.ready(partner.field('occupations'), path);
          applies = applies && betaApplies;
          hasInput = hasInput && betaReady;
          if (betaReady) partnerTotal = this.relations.read(path) + betaOmitted;
        }
      }
      if (this.report.unverifiedIf('electron-count-total', at, { applies, hasInput })) return;
      const declared = this.relations.read(certificate) + omitted;
      const actual = declared + partnerTotal;
      const spinOk = difference === undefined || orbitals.values.spin !== 'alpha'
        || Math.abs(declared - partnerTotal - difference) <= 1e-6;
      this.check('electron-count-total', at, spinOk && Math.abs(total - actual) <= 1e-6,
        `Expected ${total} electrons, reconstructed ${actual}. Spin difference agrees: ${spinOk}.`);
    }

    electronCounts() {
      for (const orbitals of this.entries.set) {
        if (!this.report.usable(orbitals.path) || orbitals.values.occupationDefinition === 'unavailable') continue;
        const at = orbitals.field('occupations');
        const certificate = ['checks', 'electronCounts', orbitals.values.id];
        const hasInput = this.ready(at, certificate);
        if (!this.report.unverifiedIf('electron-count-sum', at, { hasInput })) {
          const stored = this.relations.read(certificate);
          const visible = global.VibeMolResultsNumerics.fsum(orbitals.values.occupations);
          this.check('electron-count-sum', at, Math.abs(stored - visible) <= 1e-6,
            `Stored ${stored} electrons, occupation sum ${visible}.`);
        }
        if (this.version === 1 || orbitals.values.spin === 'beta') {
          this.report.unverifiedIf('electron-count-total', at, { hasInput });
        } else {
          this.electronTotal(orbitals, certificate, hasInput);
        }
      }
    }

    nuclearRepulsion() {
      const name = 'nuclear-repulsion';
      const path = ['checks', 'nuclearRepulsion'];
      const interactionPath = ['checks', 'nuclearRepulsionInteraction'];
      const model = this.relations.read(['structure', 'nuclearModel'], 'point');
      const interaction = this.relations.read(interactionPath, model);
      const interactionUsable = this.relations.valid(interactionPath);
      const gaussian = interactionUsable && interaction === 'gaussian';
      const exponentsPath = ['structure', 'nuclearExponents'];
      const exponents = this.relations.read(exponentsPath);
      const applies = !(gaussian && missing(exponents));
      const hasInput = interactionUsable && this.ready(path) && (!gaussian || this.ready(exponentsPath));
      if (this.report.unverifiedIf(name, path, { applies, hasInput })) return;
      const { erf, fsum } = global.VibeMolResultsNumerics;
      const terms = [];
      for (let b = 0; b < this.positions.length; b++) {
        for (let a = 0; a < b; a++) {
          const product = this.charges[a] * this.charges[b];
          if (!product) continue;
          const distance = Math.hypot(...this.positions[a].map((value, i) => value - this.positions[b][i]));
          if (gaussian) {
            const low = Math.min(exponents[a], exponents[b]);
            const scale = Math.sqrt(low / (1 + low / Math.max(exponents[a], exponents[b])));
            terms.push(product * (distance ? erf(scale * distance) / distance : 2 * scale / Math.sqrt(Math.PI)));
          } else {
            terms.push(product / distance);
          }
        }
      }
      const expected = fsum(terms);
      const stored = this.relations.read(path);
      const tolerance = 1e-8 * Math.max(1, Math.abs(stored));
      this.check(name, path, Math.abs(expected - stored) <= tolerance,
        `Stored ${stored}, recomputed ${expected}, tolerance ${tolerance}.`);
    }

    gradients() {
      const { cross, fsum } = global.VibeMolResultsNumerics;
      const axes = [0, 1, 2];
      const center = axes.map(i => sum(this.positions.map(point => point[i])) / this.positions.length);
      const centered = this.positions.map(point => point.map((coordinate, i) => coordinate - center[i]));
      const certificate = ['checks', 'gradientProbe'];
      const probe = this.relations.read(certificate);
      for (const state of this.entries.state) {
        if (!has(state.values, 'gradient')) continue;
        const at = state.field('gradient');
        const gradient = state.values.gradient;
        if (this.ready(at)) {
          const translation = Math.hypot(...axes.map(i => sum(gradient.map(row => row[i]))));
          const torques = gradient.map((row, i) => cross(centered[i], row));
          const torque = Math.hypot(...axes.map(i => sum(torques.map(row => row[i]))));
          this.check('gradient-invariance', at, translation <= 1e-6 && torque <= 1e-6,
            `Translation residual ${translation}, torque residual ${torque}.`);
        }
        const hasInput = isRecord(probe) && probe.state === state.values.index && this.ready(certificate, at)
          && (!has(state.values, 'energies') || this.ready(state.field('gradientOf')));
        if (this.report.unverifiedIf('gradient-probe', at, { hasInput })) continue;
        const derivative = (probe.energies[0] - probe.energies[1]) / (2 * probe.step);
        const projected = fsum(gradient.flat().map((value, i) => value * probe.direction[i]));
        const tolerance = 1e-5 + 1e-3 * Math.abs(projected);
        this.check('gradient-probe', at, Math.abs(derivative - projected) <= tolerance,
          `Finite difference ${derivative}, projected gradient ${projected}, tolerance ${tolerance}.`);
      }
    }

    energies() {
      const { fsum } = global.VibeMolResultsNumerics;
      for (const item of [...this.entries.state, ...this.entries.ensemble]) {
        const records = new Map(this.relations.at(item.field('energies'))
          .filter(entry => this.ready(entry.field('id'))).map(entry => [entry.values.id, entry]));
        const display = item.values.displayEnergy;
        if (typeof display === 'string' && has(item.values, 'energy')) {
          const record = records.get(display);
          const at = item.field('energy');
          const hasInput = Boolean(record) && this.ready(item.field('displayEnergy'), at, record.field('value'));
          if (!this.report.unverifiedIf('display-energy', at, { hasInput })) {
            this.check('display-energy', at, item.values.energy === record.values.value,
              `Display energy ${item.values.energy}, named record ${record.values.value}.`);
          }
        }
        for (const record of records.values()) {
          if (!has(record.values, 'components')) continue;
          const at = record.field('value');
          const identifiers = record.values.components;
          const hasInput = this.ready(record.field('components'), at)
            && identifiers.every(id => records.has(id) && this.ready(records.get(id).field('value')));
          if (this.report.unverifiedIf('energy-components', at, { hasInput })) continue;
          const values = identifiers.map(id => records.get(id).values.value);
          const actual = fsum(values);
          const stored = record.values.value;
          const tolerance = 1e-10 + 4 * (values.length + 1) * Number.EPSILON * (Math.abs(stored) + fsum(values.map(Math.abs)));
          this.check('energy-components', at, Math.abs(actual - stored) <= tolerance,
            `Stored total ${stored}, component sum ${actual}, tolerance ${tolerance}.`);
        }
      }
    }

    transitionGap(item, left, right) {
      if (!has(item.values, 'gap')) {
        if (has(left.values, 'energies') || has(right.values, 'energies')
          || !this.ready(left.field('energy'), right.field('energy'))) return undefined;
        return Math.abs(right.values.energy - left.values.energy);
      }
      const gap = item.values.gap;
      if (!isRecord(gap) || !this.ready(item.field('gap'))) return undefined;
      if (has(gap, 'value')) return gap.value;
      const from = this.relations.at(left.field('energies')).find(entry => entry.values.id === gap.from);
      const to = this.relations.at(right.field('energies')).find(entry => entry.values.id === gap.to);
      if (!from || !to || !this.ready(from.field('value'), to.field('value'))) return undefined;
      return Math.abs(to.values.value - from.values.value);
    }

    transitions() {
      for (const item of this.entries.transition) {
        if (!this.report.usable(item.path)) continue;
        const at = item.field('oscillatorStrength');
        const gaugeValid = this.relations.valid(item.field('gauge'));
        const applies = !(gaugeValid && ['velocity', 'mixed'].includes(item.values.gauge));
        const left = this.indexed('state', item.values.from);
        const right = this.indexed('state', item.values.to);
        const gap = left && right ? this.transitionGap(item, left, right) : undefined;
        if (this.transitionGaps && Number.isFinite(gap)) this.transitionGaps.set(item.path[1], gap);
        const hasInput = gaugeValid && gap !== undefined && this.ready(at, item.field('dipole'))
          && (!has(item.values, 'dipoleImag') || this.ready(item.field('dipoleImag')));
        if (this.report.unverifiedIf('oscillator-strength', at, { applies, hasInput })) continue;
        const values = [...item.values.dipole, ...(item.values.dipoleImag ?? [])];
        const magnitude = global.VibeMolResultsNumerics.fsum(values.map(value => value * value));
        const actual = (2 / 3) * gap * magnitude;
        const stored = item.values.oscillatorStrength;
        const scale = Math.max(Math.abs(stored), Math.abs(actual));
        const tolerance = scale >= 1e-8 ? 1e-6 * scale : 1e-14;
        this.check('oscillator-strength', at, Number.isFinite(actual) && Math.abs(stored - actual) <= tolerance,
          `Stored strength ${stored}, recomputed ${actual}, tolerance ${tolerance}.`);
      }
    }

    modes() {
      const { dot, rigidMotionBasis } = global.VibeMolResultsNumerics;
      const at = ['vibrations', 'modes'];
      if (!this.ready(at)) return;
      const modes = this.relations.shape.value(at, this.document.vibrations.modes);
      if (!modes.length) return;
      const flattened = modes.map(mode => mode.flat());
      const normErrors = flattened.map(mode => {
        const scale = largestMagnitude(mode);
        const scaled = scale > 2 ** 250 ? mode.map(value => value / scale) : mode;
        const norm = Math.sqrt(dot(scaled, scaled)) * (scaled === mode ? 1 : scale);
        return Math.abs(norm - 1);
      });
      const error = normErrors.reduce((largest, current) => Math.max(largest, current), 0);
      this.check('mode-norm', at, error <= 1e-9, `Largest Euclidean norm deviation ${error}.`);
      const massPath = ['structure', 'masses'];
      if (!this.ready(massPath)) {
        this.report.unverifiedIf('mode-orthogonality', at, { hasInput: false });
        this.report.unverifiedIf('mode-rigid-motion', at, { hasInput: false });
        return;
      }
      const masses = this.relations.read(massPath);
      const weights = masses.flatMap(mass => {
        const weight = Math.sqrt(mass);
        return [weight, weight, weight];
      });
      const maxWeight = largestMagnitude(weights);
      const minWeight = weights.reduce((smallest, weight) => Math.min(smallest, weight), 1);
      const weighted = flattened.map(mode => weightedMode(mode, weights, maxWeight, minWeight));
      const lengths = weighted.map(mode => Math.sqrt(dot(mode, mode)));
      if (lengths.includes(0)) {
        this.report.unverifiedIf('mode-orthogonality', at, { applies: false });
        this.report.unverifiedIf('mode-rigid-motion', at, { applies: false });
        return;
      }
      const q = weighted.map((mode, i) => mode.map(value => value / lengths[i]));
      let overlap = 0;
      for (let i = 0; i < q.length; i++) {
        for (let j = i + 1; j < q.length; j++) overlap = Math.max(overlap, Math.abs(dot(q[i], q[j])));
      }
      this.check('mode-orthogonality', at, overlap <= 1e-6, `Largest mass-weighted overlap ${overlap}.`);
      const rigid = rigidMotionBasis(this.positions, masses);
      const contamination = rigid
        ? q.reduce((largest, mode) => Math.max(largest, Math.hypot(...rigid.map(vector => dot(vector, mode)))), 0)
        : NaN;
      this.check('mode-rigid-motion', at, Number.isFinite(contamination) && contamination <= 1e-6, `Largest projection norm ${contamination}.`);
    }

    channel(space) {
      const orbital = this.indexed('set', space.values.set);
      if (!orbital || !this.report.usable(orbital.path)) return undefined;
      const active = new Map();
      let core = 0;
      for (const group of this.relations.at(space.field('subspaces'))) {
        if (!this.ready(group.field('orbitals'), group.field('role'), group.field('id'))) return undefined;
        const length = group.values.orbitals.length;
        if (OCCUPIED.includes(group.values.role)) core += length;
        else if (group.values.role === 'active') active.set(group.values.id, length);
      }
      const omitted = space.values.omitted ?? {};
      if (!isRecord(omitted) || (has(space.values, 'omitted') && !this.ready(space.field('omitted')))) return undefined;
      core += sum(OCCUPIED.map(role => omitted[role] ?? 0));
      return { active, cap: capacity(orbital), occupied: core * capacity(orbital) };
    }

    sectorData(sector) {
      const space = sector.values.space;
      const ids = isRecord(space) ? [space.alpha, space.beta] : [space];
      const channels = [];
      for (const id of ids) {
        const target = this.indexed('space', id);
        if (!target || !this.report.usable(target.path)) return undefined;
        const channel = this.channel(target);
        if (!channel) return undefined;
        channels.push(channel);
      }
      if (!this.ready(sector.field('electrons'))) return undefined;
      const paired = channels.length === 2;
      if (paired && !this.ready(sector.field('twiceMs'))) return undefined;
      const { electrons, twiceMs } = sector.values;
      const totals = paired ? [(electrons + twiceMs) / 2, (electrons - twiceMs) / 2] : [electrons];
      return { channels, electrons: totals.map((total, i) => total - channels[i].occupied) };
    }

    spaces() {
      for (const item of this.entries.space) {
        const at = item.field('type');
        const type = item.values.type;
        if (!this.ready(at, item.field('subspaces')) || !['CAS', 'RAS'].includes(type)) continue;
        const active = this.relations.at(item.field('subspaces')).filter(row => row.values.role === 'active').length;
        const limits = type === 'CAS' && this.entries.sector.some(sector => {
          const space = sector.values.space;
          const ids = isRecord(space) ? Object.values(space) : [space];
          return has(sector.values, 'limits') && ids.includes(item.values.id);
        });
        this.check('space-type', at, active === (type === 'CAS' ? 1 : 3) && !limits,
          `${type} partition has ${active} active subspaces and sector limits present: ${limits}.`);
      }
    }

    sector(item) {
      if (!this.report.usable(item.path)) return;
      const at = item.field('electrons');
      const data = this.sectorData(item);
      if (this.report.unverifiedIf('sector-bookkeeping', at, { hasInput: Boolean(data) })) return;
      const { channels, electrons } = data;
      const capacities = channels.map(({ cap, active }) => cap * sum(active.values()));
      const n = item.values.electrons;
      const spin = item.values.twiceMs;
      const multiplicity = item.values.multiplicity;
      const hasSpin = typeof spin === 'number' || typeof spin === 'boolean';
      const hasMultiplicity = typeof multiplicity === 'number' || typeof multiplicity === 'boolean';
      let spinOk = !hasSpin || parity(spin) === parity(n);
      if (hasMultiplicity) spinOk = spinOk && parity(multiplicity - 1) === parity(n) && (!hasSpin || Math.abs(spin) <= multiplicity - 1);
      if (channels.length === 1 && hasSpin && channels[0].cap === 2) {
        const active = sum(channels[0].active.values());
        spinOk = spinOk && [(electrons[0] + spin) / 2, (electrons[0] - spin) / 2]
          .every(value => Number.isInteger(value) && value >= 0 && value <= active);
      }
      if (hasSpin || hasMultiplicity) {
        this.check('sector-spin', item.field(hasSpin ? 'twiceMs' : 'multiplicity'), spinOk,
          `Sector electrons ${n}, twiceMs ${spin}, multiplicity ${multiplicity}.`, item.path);
      }
      this.check('sector-bookkeeping', at, electrons.every((value, i) => value >= 0 && value <= capacities[i]),
        `Active electrons ${electrons}, active capacities ${capacities}.`, item.path);
      if (has(item.values, 'limits') && this.ready(item.field('limits'))) this.sectorLimits(item, channels, electrons);
    }

    sectorLimits(item, channels, electrons) {
      const limits = new Map(this.relations.at(item.field('limits')).map(entry => [entry.values.subspace, entry.values]));
      let previousMin = 0;
      let previousMax = 0;
      let explicitMin = 0;
      let explicitMax = 0;
      let possible = true;
      for (const name of channels[0].active.keys()) {
        const cap = sum(channels.map(channel => channel.cap * channel.active.get(name)));
        const limit = limits.get(name) ?? {};
        const low = limit.minElectrons ?? 0;
        const high = limit.maxElectrons ?? cap;
        possible = possible && low >= 0 && low <= high && high <= cap;
        const minimum = limit.cumulativeMinElectrons ?? previousMin;
        const maximum = limit.cumulativeMaxElectrons ?? previousMax + high;
        possible = possible && minimum >= explicitMin && maximum >= explicitMax && minimum <= maximum;
        if (has(limit, 'cumulativeMinElectrons')) explicitMin = minimum;
        if (has(limit, 'cumulativeMaxElectrons')) explicitMax = maximum;
        previousMin = Math.max(previousMin + low, minimum);
        previousMax = Math.min(previousMax + high, maximum);
        possible = possible && previousMin <= previousMax;
      }
      const count = sum(electrons);
      const valid = possible && previousMin <= count && count <= previousMax;
      this.check('sector-limits', item.field('limits'), valid,
        `Limits must admit ${count} active electrons, feasible range [${previousMin}, ${previousMax}].`);
    }

    stateSpins() {
      for (const item of this.entries.state) {
        const at = item.field('twiceMs');
        if (!this.ready(at) || this.stateSector(item)) continue;
        if (this.missingSector(item)) {
          this.report.unverifiedIf('state-spin', at, { hasInput: false });
          continue;
        }
        const spin = item.values.twiceMs;
        const multiplicity = item.values.multiplicity;
        const n = has(this.document.structure, 'charge')
          ? global.VibeMolResultsNumerics.fsum(this.charges) - this.document.structure.charge : undefined;
        const valid = (n === undefined || parity(spin) === parity(n))
          && (!this.ready(item.field('multiplicity')) || Math.abs(spin) <= multiplicity - 1);
        if (valid && this.report.unverifiedIf('state-spin', at, { hasInput: n !== undefined })) continue;
        this.check('state-spin', at, valid, `Structure electrons ${n}, twiceMs ${spin}, multiplicity ${multiplicity}.`);
      }
    }

    ensembles() {
      for (const item of this.entries.ensemble) {
        const at = item.field('members');
        const members = this.relations.at(at);
        const hasInput = this.ready(at) && members.every(member => this.ready(member.field('weight'), member.field('state')));
        if (this.report.unverifiedIf('ensemble-weights', at, { hasInput })) continue;
        const weights = members.map(member => member.values.weight);
        const total = global.VibeMolResultsNumerics.fsum(weights);
        const close = (item.values.complete ?? true) ? Math.abs(total - 1) <= 1e-10 : total <= 1 + 1e-10;
        this.check('ensemble-weights', at, close && weights.every(weight => weight >= -1e-10),
          `Ensemble weight sum ${total}.`);
      }
    }

    activeTotal(state, space) {
      const sector = this.stateSector(state);
      if (!sector || (space !== undefined && sector.values.space !== space)) return undefined;
      const data = this.sectorData(sector);
      return data ? sum(data.electrons) : undefined;
    }

    spectrumTotal(state, ensemble, space) {
      if (state) return { total: this.activeTotal(state), applies: has(state.values, 'sector') };
      if (!ensemble) return {};
      const complete = ensemble.field('complete');
      if (this.ready(complete) && ensemble.values.complete === false) return { applies: false };
      const members = this.densityMembers(ensemble);
      if (!members || !this.relations.valid(complete)) return {};
      const terms = [];
      for (const { state, weight } of members) {
        const sector = this.stateSector(state);
        if (!has(state.values, 'sector') || (sector && sector.values.space !== space)) return { applies: false };
        terms.push({ total: this.activeTotal(state, space), weight });
      }
      if (terms.some(({ total }) => total === undefined)) return {};
      return { total: global.VibeMolResultsNumerics.fsum(terms.map(({ total, weight }) => total * weight)) };
    }

    spectra() {
      for (const item of this.entries.spectrum) {
        const at = item.field('occupations');
        const space = this.indexed('space', item.values.space);
        const orbital = this.indexed('set', space?.values.set);
        if (!this.ready(at, item.field('density')) || !orbital) {
          this.report.unverifiedIf('spectrum', at, { hasInput: false });
          continue;
        }
        const cap = capacity(orbital);
        const values = item.values.occupations;
        const valid = values.every((value, i) => value >= -1e-6 && value <= cap + 1e-6
          && (i === 0 || values[i - 1] + 1e-6 >= value));
        const density = item.values.density;
        const state = this.indexed('state', density.state);
        const ensemble = this.indexed('ensemble', density.ensemble);
        const { total, applies } = this.spectrumTotal(state, ensemble, space.values.id);
        const summed = global.VibeMolResultsNumerics.fsum(values);
        if (!valid || (total !== undefined && Math.abs(summed - total) > 1e-6)) {
          this.check('spectrum', at, false,
            `Occupations [${values}], capacity ${cap}, sum ${summed}, expected ${total ?? 'unavailable'}.`, item.path);
        } else if (!this.report.unverifiedIf('spectrum', at, { applies, hasInput: total !== undefined })) {
          this.check('spectrum', at, true);
        }
      }
    }

    configurationActiveTotal(state, sector, config) {
      const space = sector?.values.space;
      const partition = this.indexed('space', isRecord(space) ? space.alpha : space);
      if (!partition || partition.values.set !== config.set) return undefined;
      const active = new Set(this.relations.at(partition.field('subspaces'))
        .filter(row => row.values.role === 'active').flatMap(row => row.values.orbitals));
      const rows = new Set(config.rows);
      if (rows.size !== active.size || ![...rows].every(row => active.has(row))) return undefined;
      return this.activeTotal(state);
    }

    configurations() {
      for (const state of this.entries.state) {
        const path = state.field('configurations');
        if (!this.ready(path)) continue;
        if (this.missingSector(state)) {
          this.report.unverifiedIf('configurations', path, { hasInput: false });
          continue;
        }
        const config = state.values.configurations;
        const entries = this.relations.at(path.concat('entries'));
        const counts = new Set();
        const spins = new Set();
        for (const entry of entries) {
          const characters = Array.from(entry.values.occupation);
          const count = symbol => characters.filter(character => character === symbol).length;
          counts.add(2 * count('2') + count('a') + count('b') + count('1'));
          spins.add(count('a') - count('b'));
        }
        const sector = this.stateSector(state);
        const spinOwner = sector ?? state;
        const orbital = this.indexed('set', config.set);
        const compareSpin = spins.size && orbital && !['spinor', 'general'].includes(orbital.values.spin);
        if (compareSpin && !this.relations.valid(spinOwner.field('twiceMs'))) {
          this.report.unverifiedIf('configurations', path, { hasInput: false });
          continue;
        }
        const spin = spinOwner.values.twiceMs;
        const expected = this.configurationActiveTotal(state, sector, config);
        const weights = global.VibeMolResultsNumerics.fsum(entries.map(entry => entry.values.weight));
        const stored = config.representedWeight;
        const countsAgree = counts.size <= 1 && (expected === undefined || !counts.size || counts.has(expected));
        const spinsAgree = !compareSpin || missing(spin) || (spins.size === 1 && spins.has(spin));
        this.check('configurations', path, countsAgree && spinsAgree && Math.abs(weights - stored) <= 1e-8 && stored <= 1 + 1e-8,
          `Counts [${[...counts]}], expected ${expected}, twiceMs [${[...spins]}], expected ${spin}, weight sum ${weights}, represented weight ${stored}.`, path);
      }
    }

    propertyMatrix(item, matrix, tensor) {
      const diagonal = [];
      let symmetry = 0;
      let largestDiagonal = 0;
      for (const [i, row] of matrix.entries()) {
        diagonal.push(row[i]);
        largestDiagonal = Math.max(largestDiagonal, Math.abs(row[i]));
        for (const [j, value] of row.entries()) symmetry = Math.max(symmetry, Math.abs(value - matrix[j][i]));
      }
      // The kit computes the tensor trace with np.trace and takes the maximum
      // absolute diagonal element for a pair matrix.
      const other = tensor ? Math.abs(sum(diagonal)) : largestDiagonal;
      const limit = tensor ? 1e-8 : 1e-10;
      this.check(tensor ? 'quadrupole' : 'correlation-pair', item.field('values'), Math.max(symmetry, other) <= limit,
        `Symmetry residual ${symmetry}, ${tensor ? 'trace' : 'diagonal'} residual ${other}, limit ${limit}.`, item.path);
    }

    propertyCharge(item, values) {
      const { state, ensemble } = item.values;
      const reference = item.field(has(item.values, 'state') ? 'state' : 'ensemble');
      const path = item.field('values');
      if (!this.ready(reference) || !['state', 'ensemble'].every(name => this.relations.valid(item.field(name)))) {
        this.report.unverifiedIf('charge-sum', path, { hasInput: false });
        return;
      }
      const { total, applies } = this.expectedElectrons(this.indexed('state', state), this.indexed('ensemble', ensemble));
      if (this.report.unverifiedIf('charge-sum', path, { applies, hasInput: total !== undefined })) return;
      const { fsum } = global.VibeMolResultsNumerics;
      const actual = fsum(values);
      const expected = fsum(this.charges) - total;
      this.check('charge-sum', path, Math.abs(actual - expected) <= 1e-6, `Atomic charge sum ${actual}, expected ${expected}.`);
    }

    propertyCorrelation(entries) {
      let negative = false;
      let total;
      const parts = [];
      for (const { name, values } of entries) {
        if (name === 'correlation.total') {
          total = values;
          negative ||= values < -1e-8;
        } else if (name === 'correlation.orbital') {
          for (const value of values) {
            negative ||= value < -1e-8;
            parts.push(value);
          }
        } else {
          for (const [i, row] of values.entries()) {
            for (const [j, value] of row.entries()) {
              negative ||= value < -1e-8;
              if (j > i) parts.push(value);
            }
          }
        }
      }
      const subtotal = global.VibeMolResultsNumerics.fsum(parts);
      for (const { item } of entries) {
        const path = item.field('values');
        if (negative || (total !== undefined && subtotal > total + 1e-8)) {
          this.check('correlation-bound', path, false,
            `Negative value: ${negative}, sum of one- and two-orbital terms ${subtotal}, total ${total}.`);
        } else if (!this.report.unverifiedIf('correlation-bound', path, { hasInput: total !== undefined })) {
          this.check('correlation-bound', path, true);
        }
      }
    }

    properties() {
      const groups = new Map();
      for (const item of this.entries.property) {
        const at = item.field('values');
        if (!this.relations.propertySchemas.has(item.path[2]) || !this.ready(at)) continue;
        const field = item.values;
        const name = field.property;
        const values = this.relations.shape.value(at, field.values);
        if (name === 'quadrupole.traceless' || name === 'correlation.pair') {
          this.propertyMatrix(item, values, name === 'quadrupole.traceless');
        }
        if (name === 'charges.mulliken' || name === 'charges.iao') this.propertyCharge(item, values);
        if (!CORRELATION_PROPERTIES.has(name) || field.measure !== 'cumulant-norm-v1') continue;
        const groupFields = ['state', 'stage', 'set', 'rows'];
        if (!groupFields.every(name => this.relations.valid(item.field(name), true))) {
          this.report.unverifiedIf('correlation-bound', at, { hasInput: false });
          continue;
        }
        const rows = field.rows?.slice().sort((a, b) => a - b);
        const groupKey = key([field.state, field.stage, field.set, rows, field.measure]);
        if (!groups.has(groupKey)) groups.set(groupKey, []);
        groups.get(groupKey).push({ item, name, values });
      }
      for (const entries of groups.values()) this.propertyCorrelation(entries);
    }

    occupationRoles() {
      for (const space of this.entries.space) {
        const orbital = this.indexed('set', space.values.set);
        if (!orbital || !this.report.usable(space.path)) continue;
        const { kind, occupationDefinition: definition, occupations } = orbital.values;
        if (!['determinant', 'natural', 'block-natural'].includes(definition)
          && !(missing(definition) && ['canonical', 'natural'].includes(kind))) continue;
        const at = orbital.field('occupations');
        if (this.report.unverifiedIf('role-occupations', at, { hasInput: this.ready(at, space.field('subspaces')) })) continue;
        const invalid = [];
        for (const group of this.relations.at(space.field('subspaces'))) {
          const role = group.values.role;
          if (role === 'active') continue;
          const expected = OCCUPIED.includes(role) ? capacity(orbital) : 0;
          for (const row of group.values.orbitals) {
            if (Math.abs(occupations[row] - expected) > 1e-6) invalid.push(row);
          }
        }
        this.check('role-occupations', at, invalid.length === 0,
          `Partition ${space.values.id} has unexpected occupations at rows ${invalid}.`);
      }
    }

    probeRows() {
      const points = PROBES.concat('points');
      const rows = new Map();
      if (!this.ready(points) || this.relations.read(points).length === 0) return rows;
      for (const entry of this.relations.at(PROBES.concat('orbitals'))) {
        const path = PROBES.concat('values', entry.path.at(-1));
        if (!this.ready(entry.path, path)) continue;
        const name = entry.values.set;
        if (!rows.has(name)) rows.set(name, []);
        rows.get(name).push([entry.values.index, this.relations.read(path)]);
      }
      return rows;
    }

    prepareAOs(records) {
      const { AOConvention, prepareShell, evaluateBasis } = global.VibeMolResultsBasis;
      const shells = [];
      for (const record of records) {
        try {
          shells.push(prepareShell(record.values, this.positions));
        } catch (error) {
          const severity = this.version === 1 ? 'warning' : 'error';
          const cause = this.report.emit('invalid-value', record.field('coefficients'), error.message, { severity });
          if (severity === 'error') global.VibeMolResultsContainment.rejectBasis(this.relations, cause);
          return null;
        }
      }
      const conventions = this.version === 2 ? this.document.basis.conventions : {};
      return {
        converter: new AOConvention(records.map(record => record.values), conventions),
        values: evaluateBasis(shells, this.relations.read(PROBES.concat('points'))),
      };
    }

    verifyProbes(orbital, probes, ao) {
      const path = orbital.field('coefficients');
      const coefficients = ao.converter.coefficients(this.relations.shape.value(path, orbital.values.coefficients));
      let worst = -Infinity;
      let summary = '';
      for (const [row, expected] of probes) {
        ao.values.forEach((basis, point) => {
          const terms = coefficients[row].map((coefficient, i) => coefficient * basis[i]);
          const amplitude = sum(terms);
          const bound = 2 ** -23 * sum(terms.map(Math.abs)) + 1e-12;
          const ratio = Math.abs(amplitude - expected[point]) / bound;
          if (ratio > worst || Number.isNaN(ratio)) {
            worst = ratio;
            summary = `Set ${orbital.values.id}, orbital ${row}, point ${point}: producer ${expected[point]}, reader ${amplitude}, bound ${bound}, ratio ${ratio}.`;
          }
        });
      }
      this.check('probes', path, worst <= 1, summary, orbital.path);
    }

    certificate() {
      const overlap = ['checks', 'aoOverlap'];
      this.report.unverifiedIf('ao-overlap', overlap, { hasInput: this.ready(BASIS, overlap), capable: false });
      const records = this.relations.at(BASIS.concat('shells'));
      let canEvaluate = this.report.capabilities.includes('ao-evaluation:4');
      if (canEvaluate && this.ready(BASIS)) {
        for (const shell of records) {
          const l = shell.values.l;
          if (l <= 4) continue;
          canEvaluate = false;
          this.report.emit('unsupported-angular-momentum', shell.field('l'),
            `Angular momentum ${l} exceeds the supported limit 4.`, { severity: 'warning' });
        }
      }
      const probes = this.probeRows();
      let ao;
      for (const orbital of this.entries.set) {
        if (!this.report.usable(orbital.path)) continue;
        const path = orbital.field('coefficients');
        const { spin, orthonormal } = orbital.values;
        const twoComponent = ['spinor', 'general'].includes(spin);
        if (twoComponent) this.report.emit('two-component-not-rendered', orbital.field('spin'),
          'This reader does not render two-component orbitals.', { severity: 'warning' });
        let hasInput = this.ready(BASIS, path) && (spin !== 'spinor' || this.ready(orbital.field('coefficientsImag')));
        const capable = canEvaluate && !twoComponent;
        const listed = probes.get(orbital.values.id);
        if (hasInput && listed?.length && capable) {
          if (ao === undefined) ao = this.prepareAOs(records);
          hasInput = ao !== null;
        }
        if (!this.report.unverifiedIf('probes', path, { hasInput: hasInput && Boolean(listed?.length), capable })) {
          this.verifyProbes(orbital, listed, ao);
        }
        const flagUsable = this.relations.valid(orbital.field('orthonormal'));
        this.report.unverifiedIf('orthonormality', path, {
          applies: !(flagUsable && orthonormal === false), hasInput: hasInput && flagUsable, capable: false,
        });
      }
    }

    run() {
      this.spaces();
      for (const sector of this.entries.sector) this.sector(sector);
      this.applyFailures();
      global.VibeMolResultsContainment.containReferences(this.relations);

      this.nuclearRepulsion();
      this.electronCounts();
      this.certificate();
      this.gradients();
      this.energies();
      this.transitions();
      this.modes();
      this.stateSpins();
      this.ensembles();
      this.spectra();
      if (this.version === 2) {
        this.configurations();
        this.properties();
      }
      this.occupationRoles();
      this.applyFailures();
    }
  }

  function evaluateInvariants(relations, transitionGaps) {
    new Invariants(relations, transitionGaps).run();
  }

  global.VibeMolResultsInvariants = Object.freeze({ evaluateInvariants });
})(typeof window !== 'undefined' ? window : globalThis);
