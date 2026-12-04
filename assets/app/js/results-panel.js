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
    for (const value of values) row.insertCell().textContent = value;
    return row;
  }

  function addSwitch(row, panelState, vector, text, params, reason) {
    const cell = row.insertCell();
    if (!vector) {
      cell.textContent = '—';
      return;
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
  }

  function addStates(body, panelState, states, charge) {
    if (!states.length) return;
    const { figure, body: rows } = table('States', ['State', 'Energy (Eh)', 'Excitation (eV)', 'Multiplicity', 'Forces', 'Dipole']);
    const ground = states.reduce((lowest, state) => Math.min(lowest, state.energy), Infinity);
    for (const state of states) {
      const label = window.VibeMolResultsModel.label(state);
      const row = rowWithValues(rows, label, [String(state.energy),
        format((state.energy - ground) * window.VibeMolResultsModel.hartreeEv, 14), state.multiplicity ?? '—']);
      addSwitch(row, panelState, state.vectors.forces, `${label} forces`, { quantity: 'forces', state: state.index });
      addSwitch(row, panelState, state.vectors.dipole, `${label} dipole`, { quantity: 'dipole', state: state.index },
        charge ? window.VibeMolResultsModel.chargedDipole : null);
    }
    body.append(figure);
  }

  function addTransitions(body, panelState, states, transitions) {
    if (!transitions.length) return;
    const labels = new Map(states.map(state => [state.index, window.VibeMolResultsModel.label(state)]));
    const { figure, body: rows } = table('Transitions', ['Transition', 'Excitation (eV)', 'Wavelength (nm)', 'f', 'Transition dipole']);
    for (const transition of transitions) {
      const { from, to } = transition;
      const label = `${labels.get(from)} → ${labels.get(to)}`;
      const row = rowWithValues(rows, label, [format(transition.excitationEnergyEv, 14),
        format(transition.wavelengthNm, 14), String(transition.oscillatorStrength)]);
      addSwitch(row, panelState, transition.vectors.transitionDipole, `${label} transition dipole`,
        { quantity: 'transitionDipole', from, to });
    }
    body.append(figure);
  }

  function addScales(body, description) {
    const visibleScales = [
      ['Forces', 'Eₕ/bohr', 'forces', description.states.some(row => row.vectors.forces)],
      ['Dipoles', 'e·bohr', 'dipole', description.states.some(row => row.vectors.dipole)],
      ['Transition dipoles', 'e·bohr', 'transitionDipole', description.transitions.length > 0],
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
    addStates(body, panelState, description.states, vol.results.structure.charge);
    addTransitions(body, panelState, description.states, description.transitions);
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
