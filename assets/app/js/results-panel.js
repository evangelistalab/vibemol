/* exported vmResultsPanel */
let vmResultsPanel;
(function () {
  'use strict';

  const panels = new WeakMap();
  const connected = new WeakSet();
  const format = (number, digits) => number == null ? '—' : Number(number.toPrecision(digits)).toString();

  function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  // Decimals shown for each kind of quantity. The exact value is in the tooltip.
  const decimals = { hartree: 8, electronvolt: 4, nanometre: 2, standard: 4 };

  /** Decimals that suit a whole set of values. A set of small values gets more, so that it does not turn into zeros. */
  function decimalsFor(values) {
    const largest = Math.max(0, ...[values].flat(Infinity).map(Math.abs));
    return largest === 0 || largest >= 0.01 ? decimals.standard : 3 - Math.floor(Math.log10(largest));
  }

  function fixed(value, places) {
    // Beyond eight decimals, leading zeros are harder to read than an exponent.
    const text = value && places > decimals.hartree ? value.toExponential(3) : value.toFixed(Math.min(places, decimals.hartree));
    return Number(text) === 0 ? text.replace('-', '') : text;
  }

  function withExact(text, exact) {
    const node = element('span', text);
    if (text !== exact) {
      node.title = exact;
      node.dataset.tooltip = exact;
    }
    return node;
  }

  /** A rounded number that shows its exact value on hover. */
  function rounded(value, places = decimals.standard) {
    return value == null ? '—' : withExact(fixed(value, places), String(value));
  }

  function table(title, headings) {
    const figure = element('div', undefined, 'resultsTable');
    const node = element('table');
    node.append(element('caption', title));
    const head = node.createTHead().insertRow();
    for (const heading of headings) {
      const cell = element('th', heading);
      cell.scope = 'col';
      head.append(cell);
    }
    figure.append(node);
    return { figure, body: node.createTBody() };
  }

  function rowWithValues(body, label, values) {
    const row = body.insertRow();
    const heading = element('th', label);
    heading.scope = 'row';
    row.append(heading);
    for (const value of values) row.insertCell().append(value);
    return row;
  }

  function markField(cell, mark) {
    if (!mark) return;
    const details = [mark.status, mark.code ?? mark.reason].filter(Boolean).join(' · ');
    cell.title = details;
    cell.dataset.tooltip = details;
    if (mark.status !== 'rejected') cell.append(element('small', ` · ${mark.status}`));
  }

  function addDiagnostics(body, description) {
    const stages = element('ul');
    for (const stage of description.stages) stages.append(element('li', `${stage.id} · ${stage.method}`));
    if (stages.childElementCount) body.append(stages);
    const { report } = description;
    const counts = { verified: 0, unverified: 0, inconsistent: 0 };
    for (const { status } of report.checks) counts[status]++;
    const details = element('details');
    details.append(element('summary', [
      `${counts.verified} verified`, `${counts.unverified} unverified`, `${counts.inconsistent} inconsistent`,
      `${report.rejected.length} rejected`,
    ].join(' · ')));
    const diagnostics = element('ul');
    for (const { severity, code, path, message } of report.diagnostics) {
      diagnostics.append(element('li', `${severity} · ${code} · ${path} · ${message}`));
    }
    if (!diagnostics.childElementCount) diagnostics.append(element('li', 'No diagnostics'));
    details.append(diagnostics);
    body.append(details);
    const nuclear = report.diagnostics.find(item => item.code === 'nuclear-repulsion-mismatch');
    if (nuclear) body.append(element('p', nuclear.message));
  }

  function appendEnergyRecords(cell, state, hasMultipleStages) {
    if (!state.energies?.length) return;
    const details = element('details');
    details.append(element('summary', 'Energy records'));
    const groups = new Map();
    for (const energy of state.energies) {
      const stage = energy.stage ?? (hasMultipleStages || energy.marks?.stage ? 'Unavailable stage' : 'Energy');
      if (!groups.has(stage)) groups.set(stage, element('ul'));
      const display = energy.id === state.displayEnergy ? ' · display' : '';
      const line = element('li', `${energy.label ?? energy.id} · ${energy.kind} · `);
      line.append(rounded(energy.value, decimals.hartree), ` Eh${display}`);
      markField(line, energy.marks?.value);
      groups.get(stage).append(line);
    }
    for (const [stage, values] of groups) details.append(element('p', stage), values);
    cell.append(details);
  }

  function addSwitch(row, panelState, vector, text, params, reason) {
    const cell = row.insertCell();
    if (!vector) {
      if (reason) {
        const control = element('input');
        control.type = 'checkbox';
        control.disabled = true;
        control.setAttribute('aria-label', text);
        cell.title = reason;
        cell.dataset.tooltip = reason;
        cell.append(control);
      } else cell.textContent = '—';
      return cell;
    }
    const input = element('input');
    input.type = 'checkbox';
    input.setAttribute('aria-label', text);
    const label = element('label', undefined, 'resultsSwitch');
    label.append(input);
    cell.append(label);
    if (reason) {
      input.disabled = true;
      label.title = reason;
      label.dataset.tooltip = reason;
    }
    input.onchange = () => {
      const result = panelState.change(params, input.checked);
      panelState.message.textContent = result.ok ? '' : result.error.message;
      // A shared command may refuse without triggering an outliner refresh.
      if (!result.ok) input.checked = panelState.visibility.get(vector.name) ?? false;
    };
    panelState.switches.push({ input, name: vector.name });
    return cell;
  }

  function orbitalLabel(index, set, context) {
    return context.sets.length > 1 ? `Orbital ${index} in ${set}` : `Orbital ${index}`;
  }

  function orbitalButton(indices, text, label, context, message) {
    const button = element('button', text);
    button.type = 'button';
    button.setAttribute('aria-label', label);
    const surfaces = indices.map(index => context.orbitals.get(index)?.surface);
    if (surfaces.some(surface => !surface?.available)) {
      const code = surfaces.find(surface => surface?.available === false)?.code;
      const reason = code ? `Orbital surface unavailable (${code}).` : 'Orbital surface unavailable.';
      button.disabled = true;
      button.title = reason;
      button.dataset.tooltip = reason;
    } else {
      button.onclick = async () => {
        const result = await window.VibeMolOrbitals.show({ indices, exclusive: true });
        message.textContent = result.ok ? '' : result.error.message;
      };
    }
    return button;
  }

  function configurationOrbital(index, set, context, message) {
    return orbitalButton([index], String(index), orbitalLabel(index, set, context), context, message);
  }

  function configurationCoefficient({ coefficient, coefficientImag }) {
    if (coefficientImag === undefined) return rounded(coefficient);
    if (coefficient === undefined) return withExact(`${fixed(coefficientImag, decimals.standard)}i`, `${coefficientImag}i`);
    const sign = coefficientImag < 0 ? '−' : '+';
    const text = write => `${write(coefficient)} ${sign} ${write(Math.abs(coefficientImag))}i`;
    return withExact(text(value => fixed(value, decimals.standard)), text(String));
  }

  function appendConfigurations(cell, config, context, message) {
    if (!config) return;
    const details = element('details');
    details.append(element('summary', 'Leading configurations'));
    const set = context.sets.find(item => item.id === config.set);
    const layout = element('p', `Set ${config.set}`);
    const legend = ['spinor', 'general'].includes(set?.spin) ? '1 occupied · 0 empty' : '2 doubly occupied · a alpha · b beta · 0 empty';
    details.append(layout, element('p', set?.spin === 'alpha' ? `Partner set ${set.partner} · ${legend}` : legend));

    const tableWrap = element('div', undefined, 'resultsTable');
    const node = element('table');
    node.setAttribute('aria-label', 'Leading configurations');
    const headings = node.createTHead().insertRow();
    for (const index of config.orbitalIndices) {
      const header = element('th');
      header.scope = 'col';
      header.append(configurationOrbital(index, config.set, context, message));
      headings.append(header);
    }
    const hasCoefficient = config.entries.some(entry => entry.coefficient !== undefined || entry.coefficientImag !== undefined);
    for (const name of hasCoefficient ? ['Weight', 'Coefficient (informational)'] : ['Weight']) {
      const header = element('th', name);
      header.scope = 'col';
      headings.append(header);
      if (name.startsWith('Coefficient')) {
        const hint = 'The sign depends on the producer’s ordering of creation operators.';
        header.title = hint;
        header.dataset.tooltip = hint;
      }
    }

    const rows = node.createTBody();
    for (const entry of config.entries) {
      const row = rows.insertRow();
      row.setAttribute('aria-label', entry.occupation);
      for (const character of entry.occupation) row.insertCell().append(element('code', character));
      row.insertCell().append(rounded(entry.weight));
      if (hasCoefficient) row.insertCell().append(configurationCoefficient(entry));
    }
    tableWrap.append(node);
    details.append(tableWrap);
    const footer = element('p', 'Represented weight ');
    footer.append(rounded(config.representedWeight), ...[
      config.truncation,
      config.totalCount === undefined ? undefined : `${config.totalCount} total determinants`,
    ].filter(Boolean).map(text => ` · ${text}`));
    markField(footer, config.marks.configurations);
    details.append(footer);
    cell.append(details);
  }

  function addStates(body, panelState, states, charge, stageCount, version, orbitalContext) {
    if (!states.length) return;
    const { figure, body: rows } = table('States', ['State', 'Energy (Eh)', 'Excitation (eV)', 'Multiplicity', 'Forces', 'Dipole']);
    const ground = states.reduce((lowest, state) => state.marks?.energy?.status === 'inconsistent'
      ? lowest : Math.min(lowest, state.energy), Infinity);
    for (const state of states) {
      const label = window.VibeMolResultsModel.label(state, version);
      const energyMark = state.marks?.energy;
      const excitation = energyMark?.status === 'inconsistent' || !Number.isFinite(ground) ? null
        : (state.energy - ground) * window.VibeMolResultsModel.hartreeEv;
      const row = rowWithValues(rows, label, [rounded(state.energy, decimals.hartree),
        rounded(excitation, decimals.electronvolt), state.multiplicity ?? '—']);
      markField(row.cells[1], energyMark);
      appendEnergyRecords(row.cells[1], state, stageCount > 1);
      if (orbitalContext) appendConfigurations(row.cells[1], state.configurations, orbitalContext, panelState.message);
      const forces = addSwitch(row, panelState, state.vectors.forces, `${label} forces`, { quantity: 'forces', state: state.index });
      markField(forces, state.marks?.gradient);
      if (state.marks?.gradientOf) {
        forces.append(element('small', ' · energy target unknown'));
        markField(forces, state.marks.gradientOf);
      }
      const dipole = addSwitch(row, panelState, state.vectors.dipole, `${label} dipole`, { quantity: 'dipole', state: state.index },
        charge && state.vectors.dipole ? window.VibeMolResultsModel.chargedDipole : null);
      markField(dipole, state.marks?.dipole);
      if (state.marks?.dipoleStage) dipole.append(element('small', ' · stage unavailable'));
    }
    body.append(figure);
  }

  function addTransitions(body, panelState, states, transitions, version) {
    if (!transitions.length) return;
    const labels = new Map(states.map(state => [state.index, window.VibeMolResultsModel.label(state, version)]));
    const { figure, body: rows } = table('Transitions', ['Transition', 'Excitation (eV)', 'Wavelength (nm)', 'f', 'Transition dipole']);
    for (const transition of transitions) {
      const { from, to } = transition;
      const label = `${labels.get(from)} → ${labels.get(to)}`;
      const row = rowWithValues(rows, label, [rounded(transition.excitationEnergyEv, decimals.electronvolt),
        rounded(transition.wavelengthNm, decimals.nanometre), rounded(transition.oscillatorStrength)]);
      markField(row.cells[3], transition.marks?.oscillatorStrength);
      const dipole = addSwitch(row, panelState, transition.vectors.transitionDipole, `${label} transition dipole`,
        { quantity: 'transitionDipole', from, to }, transition.dipoleUnavailableReason);
      if (transition.dipoleMagnitude !== undefined) dipole.append(' ', rounded(transition.dipoleMagnitude), ' e·bohr');
      markField(dipole, transition.marks?.dipole);
      if (transition.marks?.stage) dipole.append(element('small', ' · stage unavailable'));
    }
    body.append(figure);
  }

  function addSpectra(body, description) {
    if (!description.spectra?.length) return;
    const labels = new Map(description.states.map(state => [state.index, window.VibeMolResultsModel.label(state, description.version)]));
    const multistage = description.stages.length > 1;
    const { figure, body: rows } = table('Natural occupations', [
      'Density', 'Space', ...(multistage ? ['Stage'] : []), 'Label', 'K', 'Occupations', 'Status',
    ]);
    figure.append(element('p', 'Eigenvalues of the active density block, in descending order. Spectra do not identify orbital rows.'));
    for (const spectrum of description.spectra) {
      const { density, space, stage, label, occupations, marks } = spectrum;
      const owner = Object.hasOwn(density, 'state') ? labels.get(density.state) : `ensemble ${density.ensemble}`;
      const row = rowWithValues(rows, owner, [space, ...(multistage ? [stage ?? '—'] : []), label ?? '—',
        String(occupations.length), occupations.map(value => fixed(value, decimals.standard)).join(', ')]);
      if (multistage) markField(row.cells[2], marks.stage);
      const values = row.cells[row.cells.length - 1];
      values.title = occupations.join(', ');
      values.dataset.tooltip = values.title;
      markField(row.insertCell(), marks.occupations);
    }
    body.append(figure);
  }

  function propertyHeading(row, labels, multistage) {
    const density = row.state !== undefined ? labels.get(row.state) : row.ensemble;
    return [row.property, row.custom ? 'custom' : null, density, multistage ? row.stage : null, row.measure, row.space]
      .filter(Boolean).join(' · ');
  }

  function markProperty(node, entry, showUnit = true) {
    for (const mark of Object.values(entry.marks)) markField(node, mark);
    const marks = Object.values(entry.marks).map(mark => [mark.status, mark.code ?? mark.reason].filter(Boolean).join(' · '));
    const details = [showUnit ? entry.unit : null, entry.convention, entry.label, ...marks].filter(Boolean).join(' · ');
    node.title = details;
    node.dataset.tooltip = details;
  }

  function propertyTable(title, first, entries, labels, multistage) {
    const headings = [first, ...entries.map(entry => propertyHeading(entry, labels, multistage))];
    const result = table(title, headings);
    const columns = result.body.parentElement.tHead.rows[0].cells;
    entries.forEach((entry, index) => markProperty(columns[index + 1], entry));
    return result;
  }

  function addAtomProperties(section, entries, atomicNumbers, labels, multistage) {
    if (!entries.length) return;
    const { figure, body } = propertyTable('Atom properties', 'Center', entries, labels, multistage);
    const places = entries.map(entry => decimalsFor(entry.values));
    atomicNumbers.forEach((number, index) => {
      const symbol = window.VibeMolElementUtils.getElementSymbol(number, window.ATOM_Z_TO_DATA);
      const row = rowWithValues(body, `${index} · ${symbol}`, entries.map(() => ''));
      entries.forEach((entry, column) => propertyValue(row.cells[column + 1], entry.values[index], places[column]));
    });
    section.append(figure);
  }

  function propertyValue(cell, value, places) {
    if (!Array.isArray(value)) {
      cell.append(rounded(value, places));
      return;
    }
    if (!Array.isArray(value[0])) {
      cell.append(withExact(value.map(number => fixed(number, places)).join(', '), value.join(', ')));
      return;
    }
    const grid = element('div', undefined, 'resultsPropertyGrid');
    grid.style.gridTemplateColumns = `repeat(${value[0].length}, max-content)`;
    grid.append(...value.flat().map(number => rounded(number, places)));
    cell.append(grid);
  }

  function addStateProperties(section, entries, labels, multistage) {
    if (!entries.length) return;
    const { figure, body } = table('State properties', ['Property', 'Value', 'Unit', 'Origin (bohr)', 'Picture change', 'Set', 'Status']);
    for (const entry of entries) {
      const row = rowWithValues(body, propertyHeading(entry, labels, multistage), [
        '', entry.unit, entry.origin ? '' : '—',
        entry.pictureChange === undefined ? '—' : entry.pictureChange ? 'Applied' : 'Not applied', entry.set ?? '—', '',
      ]);
      propertyValue(row.cells[1], entry.values, decimalsFor(entry.values));
      if (entry.origin) propertyValue(row.cells[3], entry.origin, decimals.standard);
      markProperty(row.cells[6], entry, false);
      markField(row.cells[3], entry.marks.origin);
    }
    section.append(figure);
  }

  function addOrbitalProperties(section, entries, labels, multistage, orbitals, message) {
    const groups = new Map();
    for (const entry of entries) {
      const key = JSON.stringify([entry.set, entry.rows]);
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(entry);
    }
    for (const group of groups.values()) {
      const { set, orbitalIndices } = group[0];
      const { figure, body } = propertyTable(`Orbital properties · ${set}`, 'Orbital', group, labels, multistage);
      const places = group.map(entry => decimalsFor(entry.values));
      orbitalIndices.forEach((index, rowIndex) => {
        const row = rowWithValues(body, '', group.map(() => ''));
        group.forEach((entry, column) => propertyValue(row.cells[column + 1], entry.values[rowIndex], places[column]));
        const label = orbitalLabel(index, set, orbitals);
        row.cells[0].append(orbitalButton([index], label, label, orbitals, message));
      });
      section.append(figure);
    }
  }

  function pairMaximum(matrix) {
    let maximum = 0;
    for (const [i, row] of matrix.entries()) {
      for (const [j, value] of row.entries()) {
        if (i !== j) maximum = Math.max(maximum, Math.abs(value));
      }
    }
    return maximum;
  }

  function pairCell(cell, i, j, entry, maximum, places, orbitals, message) {
    if (i === j) return;
    const { orbitalIndices, set, values } = entry;
    const indices = [orbitalIndices[i], orbitalIndices[j]];
    const value = values[i][j];
    const label = `${orbitalLabel(indices[0], set, orbitals)} × ${orbitalLabel(indices[1], set, orbitals)}: ${value}`;
    const button = orbitalButton(indices, fixed(value, places), label, orbitals, message);
    const tip = button.title ? `${label} · ${button.title}` : label;
    button.title = tip;
    button.dataset.tooltip = tip;
    cell.classList.add('resultsPairCell');
    cell.style.setProperty('--results-pair-color', value < 0 ? 'var(--vm-brand-negative)' : 'var(--vm-brand-positive)');
    cell.style.setProperty('--results-pair-strength', `${maximum ? Math.abs(value) / maximum * 34 : 0}%`);
    cell.append(button);
  }

  function addPairProperties(section, entries, labels, multistage, orbitals, message) {
    for (const entry of entries) {
      const { orbitalIndices, values, set } = entry;
      const labelsByOrbital = orbitalIndices.map(index => orbitalLabel(index, set, orbitals));
      const title = `${propertyHeading(entry, labels, multistage)} · ${set}`;
      const { figure, body } = table(title, ['Orbital', ...labelsByOrbital]);
      const maximum = pairMaximum(values);
      const signed = values.some((row, i) => row.some((value, j) => i !== j && value < 0));
      const places = decimalsFor(maximum);
      const legend = element('p', `Magnitude 0 to ${fixed(maximum, places)} · ${signed ? 'blue positive · gold negative' : 'darker blue means larger'}`);
      markProperty(legend, entry);
      figure.append(legend);
      labelsByOrbital.forEach((label, i) => {
        const row = rowWithValues(body, label, []);
        for (let j = 0; j < orbitalIndices.length; j++) pairCell(row.insertCell(), i, j, entry, maximum, places, orbitals, message);
      });
      section.append(figure);
    }
  }

  function addProperties(body, description, orbitals, message) {
    if (!description.properties?.length) return;
    const section = element('section');
    section.setAttribute('aria-label', 'Properties');
    section.append(element('h4', 'Properties'));
    const labels = new Map(description.states.map(state => [state.index, window.VibeMolResultsModel.label(state, description.version)]));
    const multistage = description.stages.length > 1;
    const entries = owner => description.properties.filter(property => property.owner === owner);
    addAtomProperties(section, entries('atom'), description.structure.atomicNumbers, labels, multistage);
    addStateProperties(section, entries('state'), labels, multistage);
    addOrbitalProperties(section, entries('orbital'), labels, multistage, orbitals, message);
    addPairProperties(section, entries('orbital-pair'), labels, multistage, orbitals, message);
    body.append(section);
  }

  function addScales(body, description) {
    const visibleScales = [
      ['Forces', 'Eₕ/bohr', 'forces', description.states.some(row => row.vectors.forces)],
      ['Dipoles', 'e·bohr', 'dipole', description.states.some(row => row.vectors.dipole)],
      ['Transition dipoles', 'e·bohr', 'transitionDipole', description.transitions.some(row => row.vectors.transitionDipole)],
    ];
    const scales = element('ul', undefined, 'resultsScales');
    for (const [label, unit, key, available] of visibleScales) {
      if (available) scales.append(element('li', `${label} · 1 Å = ${format(1 / description.scales[key], 4)} ${unit}`));
    }
    if (scales.childElementCount) body.append(scales);
  }

  function render(panel, vol, description, change, openFrequencies) {
    const body = panel.querySelector('.motionPanelBody');
    const panelState = { results: vol.results, switches: [], visibility: new Map(), change,
      hasVibrations: !!description.modeCount, message: element('p', undefined, 'resultsMessage') };
    panelState.message.setAttribute('role', 'status');
    const source = vol.results.source;
    body.replaceChildren(
      element('h3', vol.results.title || 'Results'),
      element('p', [source.program, source.programVersion, source.method].filter(Boolean).join(' · '), 'resultsSource'),
      panelState.message,
    );
    if (description.version === 2) addDiagnostics(body, description);
    const hasOrbitalReferences = description.states.some(state => state.configurations)
      || description.properties?.some(entry => entry.owner === 'orbital' || entry.owner === 'orbital-pair');
    const orbitalContext = description.version === 2 && hasOrbitalReferences ? {
      sets: vol.results.orbitals.sets,
      orbitals: new Map((window.VibeMolOrbitals.list().value?.orbitals ?? []).map(orbital => [orbital.index, orbital])),
    } : null;
    addStates(body, panelState, description.states, vol.results.structure.charge,
      description.stages?.length ?? 0, description.version, orbitalContext);
    addTransitions(body, panelState, description.states, description.transitions, description.version);
    addSpectra(body, description);
    addProperties(body, description, orbitalContext, panelState.message);
    addScales(body, description);
    if (panelState.hasVibrations) {
      const button = element('button', 'Open Frequencies');
      button.type = 'button';
      button.onclick = openFrequencies;
      body.append(button);
    }
    panels.set(panel, panelState);
    return panelState;
  }

  function sync(panel, vol, description, change, openFrequencies) {
    let state = panels.get(panel);
    if (state?.results !== vol.results || state.hasVibrations !== !!description.modeCount) {
      state = render(panel, vol, description, change, openFrequencies);
    }
    for (const row of [...description.states, ...description.transitions]) {
      for (const vector of Object.values(row.vectors)) state.visibility.set(vector.name, vector.visible);
    }
    for (const { input, name } of state.switches) input.checked = state.visibility.get(name) ?? false;
  }

  function connect(panel, setOpen) {
    if (!panel || connected.has(panel)) return;
    const trigger = document.getElementById('resultsPanelBtn');
    const close = document.getElementById('resultsPanelClose');
    trigger.addEventListener('click', () => setOpen(!panel.classList.contains('open')));
    close.addEventListener('click', () => {
      setOpen(false);
      const focusTarget = trigger.getClientRects().length ? trigger : document.getElementById('workbenchPanelsBtn');
      focusTarget?.focus({ preventScroll: true });
    });
    connected.add(panel);
  }

  vmResultsPanel = Object.freeze({ sync, connect });
})();
