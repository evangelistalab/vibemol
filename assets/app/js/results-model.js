(function (global) {
  'use strict';

  // CODATA 2018, in SI units.
  const hartreeJ = 4.3597447222071e-18;
  const elementaryCharge = 1.602176634e-19;
  const planckConstant = 6.62607015e-34;
  const speedOfLight = 299792458;
  const hartreeEv = hartreeJ / elementaryCharge;
  const hcEvNm = planckConstant * speedOfLight / elementaryCharge * 1e9;
  const longestArrows = Object.freeze({ forces: 1, dipole: 1.5, transitionDipole: 2.4 });
  // The first two colors match the tutorial. The others use the existing
  // brand positive/negative, tool active and accent palette tokens.
  const laterColors = ['#3b5bd9', '#ffc53a', '#087e8b', '#0c3575'];
  const chargedDipole = 'State dipoles depend on the origin for charged structures.';
  const complexDipole = 'complex transition dipole: no single direction';

  function label(state, version) {
    return version !== 2 && state.label === `Root ${state.index}` ? `S${state.index}` : state.label;
  }

  function magnitude(vector) {
    return vector ? Math.hypot(...vector) : 0;
  }

  function maximumScale(quantity, largest) {
    // A zero vector has no drawn length at any scale.
    return largest ? longestArrows[quantity] / largest : 1;
  }

  function fileTransitions(results) {
    // Sessions saved before 0.10.21 may already carry the legacy diagonal rows.
    return (results.transitions ?? []).filter(({ from, to }) => from !== to);
  }

  function scales(results) {
    let force = 0;
    let dipole = 0;
    let transitionDipole = 0;
    for (const state of results.states ?? []) {
      for (const gradient of state.gradient ?? []) force = Math.max(force, magnitude(gradient));
      dipole = Math.max(dipole, magnitude(state.dipole));
    }
    for (const transition of fileTransitions(results)) {
      if (!hasComplexDipole(transition)) transitionDipole = Math.max(transitionDipole, magnitude(transition.dipole));
    }
    return {
      forces: maximumScale('forces', force),
      dipole: maximumScale('dipole', dipole),
      transitionDipole: maximumScale('transitionDipole', transitionDipole),
    };
  }

  function stateColor(quantity, index) {
    if (index >= 2) return laterColors[(index - 2) % laterColors.length];
    return quantity === 'forces' ? ['#C57B20', '#B22D73'][index] : ['#8850A4', '#2365C6'][index];
  }

  function setForState(results, state, quantity, scale) {
    const name = `${label(state, results.version).trim()} ${quantity}`;
    const color = stateColor(quantity, state.index);
    if (quantity === 'forces') {
      if (!state.gradient) return undefined;
      return { name, color, scale, atomicNumbers: results.structure.atomicNumbers,
        values: state.gradient.map(vector => vector.map(component => -component || 0)) };
    }
    if (!state.dipole) return undefined;
    return { name, color, scale, vector: state.dipole, anchor: 'centerOfMass', heads: 'tip' };
  }

  function hasComplexDipole(transition) {
    return transition.dipoleImag?.some(value => value !== 0) ?? false;
  }

  function setForTransition(transition, from, to, scale, version) {
    if (!transition.dipole || hasComplexDipole(transition)) return undefined;
    return { name: `${label(from, version).trim()}→${label(to, version).trim()} transition dipole`, color: '#208375', scale,
      vector: transition.dipole, anchor: 'centerOfMass', heads: 'both' };
  }

  function sameComponents(left, right) {
    return left.length === right.length && left.every((value, index) => value === right[index]);
  }

  function matches(requested, existing, atomicNumbers) {
    if (!existing) return false;
    if (requested.values) {
      return existing.kind === 'atoms' && sameComponents(requested.atomicNumbers, atomicNumbers)
        && requested.values.length === existing.values.length
        && requested.values.every((row, index) => sameComponents(row, existing.values[index]));
    }
    return existing.kind === 'arrow' && requested.anchor === existing.anchor && requested.heads === existing.heads
      && sameComponents(requested.vector, existing.vector);
  }

  function readVector(requested, vectors) {
    const existing = vectors.sets.find(set => set.name === requested.name);
    const exists = matches(requested, existing, vectors.atomicNumbers);
    return { name: requested.name, exists, visible: exists && existing.visible };
  }

  function describe(results, vectors) {
    const sourceStates = results.states ?? [];
    const byIndex = new Map(sourceStates.map(state => [state.index, state]));
    const fileScales = scales(results);
    const v2 = results.version === 2;
    return {
      ...(v2 ? { version: 2, stages: results.stages, report: results.report,
        spectra: results.spectra ?? [], properties: results.properties ?? [] } : {}),
      states: sourceStates.map(({ gradient, ...state }) => {
        const forces = setForState(results, { ...state, gradient }, 'forces', fileScales.forces);
        const dipole = setForState(results, state, 'dipole', fileScales.dipole);
        return { ...state, vectors: {
          ...(forces ? { forces: readVector(forces, vectors) } : {}),
          ...(dipole ? { dipole: readVector(dipole, vectors) } : {}),
        } };
      }),
      transitions: fileTransitions(results).map(transition => {
        const from = byIndex.get(transition.from);
        const to = byIndex.get(transition.to);
        const { excitationEh, ...row } = transition;
        const gap = v2 ? excitationEh : to.energy - from.energy;
        const excitationEnergyEv = gap == null ? null : gap * hartreeEv;
        const request = setForTransition(transition, from, to, fileScales.transitionDipole, results.version);
        return { ...row, excitationEnergyEv, wavelengthNm: excitationEnergyEv ? hcEvNm / Math.abs(excitationEnergyEv) : null,
          vectors: request ? { transitionDipole: readVector(request, vectors) } : {},
          ...(v2 && hasComplexDipole(transition) ? {
            dipoleMagnitude: Math.hypot(...(transition.dipole ?? []), ...transition.dipoleImag),
            dipoleUnavailableReason: complexDipole,
          } : {}) };
      }),
      scales: fileScales,
    };
  }

  function invalid(field, reason, code = 'invalid-params') {
    throw Object.assign(new Error(reason), { field, code });
  }

  function requireResultField(row, field) {
    const mark = row.marks?.[field];
    if (mark?.status === 'rejected') {
      throw Object.assign(new Error(`This ${field} is unavailable (${mark.code}).`),
        { field: 'quantity', code: 'not-available', resultCode: mark.code });
    }
  }

  function resolve(results, input) {
    const { quantity, state, from, to } = input;
    if (typeof quantity !== 'string' || !Object.hasOwn(longestArrows, quantity)) {
      invalid('quantity', 'Expected forces, dipole or transitionDipole.');
    }
    const states = results.states ?? [];
    const fileScales = scales(results);
    if (quantity === 'transitionDipole') {
      if (state !== undefined) invalid('state', 'Use from and to for a transition dipole.');
      for (const field of ['from', 'to']) {
        if (!states.some(item => item.index === input[field])) invalid(field, 'Unknown transition state.');
      }
      const transition = fileTransitions(results).find(item => item.from === from && item.to === to);
      if (!transition) invalid('to', 'This transition has no dipole.');
      if (hasComplexDipole(transition)) invalid('quantity', complexDipole, 'not-available');
      requireResultField(transition, 'dipole');
      return setForTransition(transition, states.find(item => item.index === from), states.find(item => item.index === to),
        fileScales.transitionDipole, results.version);
    }
    if (from !== undefined) invalid('from', 'Use state for forces or a state dipole.');
    if (to !== undefined) invalid('to', 'Use state for forces or a state dipole.');
    const row = states.find(item => item.index === state);
    if (!row) invalid('state', 'Unknown state.');
    if (quantity === 'dipole' && results.structure.charge) invalid('quantity', chargedDipole, 'not-available');
    requireResultField(row, quantity === 'forces' ? 'gradient' : 'dipole');
    const requested = setForState(results, row, quantity, fileScales[quantity]);
    if (!requested) invalid('quantity', quantity === 'forces' ? 'This state has no gradient.' : 'This state has no dipole.');
    return requested;
  }

  global.VibeMolResultsModel = Object.freeze({ describe, resolve, matches, label, hartreeEv, chargedDipole });
})(typeof window !== 'undefined' ? window : globalThis);
