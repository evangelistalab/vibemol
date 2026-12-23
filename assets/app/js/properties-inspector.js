(function (global) {
  'use strict';

  function readXyzCharge(vol) {
    if (vol.kind !== 'xyz' || typeof vol.comment !== 'string') return null;
    // Keep quoted metadata values together so text inside them isn't read as charge.
    const tokens = vol.comment.match(/(?:[^\s"']|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')+/g) || [];
    const charges = tokens.filter(token => /^charge=/i.test(token));
    if (charges.length !== 1) return null;
    const match = /^charge=(["']?)([+-]?\d+)\1$/i.exec(charges[0]);
    const charge = match ? Number(match[2]) : NaN;
    return Number.isSafeInteger(charge) ? charge : null;
  }

  function renderStructureSummary(summary, vol) {
    const counts = new Map();
    let atomicNumbers = 0, formalCharge = 0, hasFormalCharge = false;
    for (const atom of vol?.atoms || []) {
      if (atom.Z <= 0) continue; // Dummy atoms are not chemical elements.
      const symbol = global.VibeMolElementUtils.getElementSymbol(atom.Z, global.ATOM_Z_TO_DATA);
      counts.set(symbol, (counts.get(symbol) || 0) + 1);
      const charge = atom.formalCharge || 0;
      atomicNumbers += atom.Z;
      formalCharge += charge;
      hasFormalCharge ||= charge !== 0;
    }
    summary.hidden = !counts.size;
    summary.replaceChildren();
    if (summary.hidden) return;

    const first = counts.has('C') ? ['C', 'H'].filter(symbol => counts.has(symbol)) : [];
    const symbols = [...first, ...[...counts.keys()].filter(symbol => !first.includes(symbol)).sort()];
    const formula = document.createElement('strong');
    for (const symbol of symbols) {
      formula.append(symbol);
      if (counts.get(symbol) === 1) continue;
      const subscript = document.createElement('sub');
      subscript.textContent = counts.get(symbol);
      formula.append(subscript);
    }
    const fileCharge = readXyzCharge(vol);
    const electrons = atomicNumbers - (fileCharge ?? formalCharge);
    const count = electrons < 0 ? 'electron count unavailable' : `${electrons} electron${electrons === 1 ? '' : 's'}`;
    const assumption = fileCharge === null && !hasFormalCharge ? ' (neutral assumed)' : '';
    summary.append(formula, ` · ${count}${assumption}`);
  }

  // The window is built once. Selection changes update existing controls, so
  // disclosure, scroll positions, keyboard focus, and slider gestures survive.
  function createController(deps) {
    const $ = id => document.getElementById(id);
    const old = $('displayInspector'), studio = $('styleStudio');
    const panel = document.createElement('section');
    panel.id = 'inspector'; panel.className = 'motionPanel vm-list-popover';
    panel.setAttribute('role', 'dialog'); panel.setAttribute('aria-modal', 'false');
    panel.setAttribute('aria-labelledby', 'inspectorTitle'); panel.setAttribute('aria-hidden', 'true');
    panel.innerHTML = `
      <header class="motionPanelHeader vm-list-popover__header">
        <div class="title vm-list-popover__title" id="inspectorTitle">Properties</div>
        <div class="actions vm-list-popover__actions"><button id="inspectorClose" class="motionPanelClose vm-list-popover__close" type="button" aria-label="Close Properties"><span class="material-symbols-rounded" aria-hidden="true">close</span></button></div>
      </header>
      <div class="wb-tabs vm-properties-tabs" role="tablist" aria-label="Property scope">
        <button id="inspectorObjectTab" class="wb-tab" type="button" role="tab" aria-selected="true" aria-controls="inspectorObject">Object</button>
        <button id="inspectorLookTab" class="wb-tab" type="button" role="tab" aria-selected="false" aria-controls="inspectorLook" tabindex="-1">Look</button>
      </div>
      <div id="inspectorObject" class="vm-properties-body" role="tabpanel" aria-labelledby="inspectorObjectTab">
        <p id="inspectorSelection" class="vm-stat-label" aria-live="polite"></p>
        <p id="inspectorEmpty" class="vm-helper-text">Select a structure or orbital in Scenes to edit its properties. Use ⌘/Ctrl-click to select several objects.</p>
        <section id="inspectorSelectionSection" class="vm-appearance-section"><div id="inspectorVisibilityFields"></div></section>
        <section id="inspectorStructure" class="vm-appearance-section">
          <h3 id="inspectorStructureTitle" class="vm-section-label">Structure</h3>
          <p class="vm-helper-text vm-structure-summary" hidden></p>
          <div id="inspectorStructureFields"></div>
        </section>
        <section class="vm-appearance-section vm-scene-look" aria-label="Scene look" hidden>
          <h3 class="vm-section-label">Scene look</h3>
          <label class="vm-field-row"><span class="vm-field-label">Style</span>
            <select class="vm-scene-style" aria-label="Scene style"></select>
          </label>
          <div class="vm-scene-sizes"></div>
          <label class="vm-field-row"><span class="vm-field-label">Colours</span>
            <select class="vm-scene-scheme" aria-label="Scene colours"></select>
          </label>
          <p class="vm-helper-text" hidden></p>
          <div class="vm-scene-elements"></div>
        </section>
      </div>
      <div id="inspectorLook" class="vm-properties-body" role="tabpanel" aria-labelledby="inspectorLookTab" hidden>
        <p class="vm-helper-text vm-properties-scope">Style and color scheme apply across the workspace. Object colors and opacity can override them.</p>
      </div>`;
    document.body.append(panel);
    const lookBody = $('inspectorLook'), objectBody = $('inspectorObject');
    const structureSummary = objectBody.querySelector('.vm-structure-summary');
    lookBody.append($('looksPanel'));
    const surfaces = $('appearanceSurfacesSection'); objectBody.append(surfaces);
    const box = $('showBox').closest('.vm-field-row'); surfaces.append(box);
    box.querySelector('.vm-field-label').textContent = 'Simulation box';
    // These selects are backing state for the existing, accessible button groups.
    for (const id of ['renderMode', 'cloudType']) { const el = $(id); el.hidden = true; surfaces.append(el); }
    for (const id of ['surfBtn', 'surfaceMaterialPreset']) $(id).closest('.vm-field-row').remove();
    $('surfaceUseStyleColors').parentElement.remove();
    for (const id of ['surfaceScopeLabel', 'surfaceStyleScopeStatus']) $(id).remove();
    const camera = $('appearanceCameraSection'); camera.classList.add('vm-view-section');
    camera.querySelector('.vm-section-label').textContent = 'Projection & focus';
    camera.append($('showAxes').closest('.vm-field-row'));
    const focusMode = $('dofFocusMode'); focusMode.hidden = true; camera.append(focusMode);
    $('viewControls').append(camera);
    // Typeface is an application preference, exposed by App settings.
    const preferences = $('appearancePreferencesSection'); preferences.remove();
    const twoComponent = $('appearanceTwoComponentSection');
    twoComponent.querySelector('.vm-section-label').textContent = 'Two-component display';
    $('twoComponentModeRow').querySelector('.vm-field-label').textContent = 'Component';
    const twoNote = document.createElement('p'); twoNote.className = 'vm-helper-text';
    twoNote.textContent = 'Applies to all loaded two-component files.'; twoComponent.append(twoNote);
    $('appearanceBackgroundColor').setAttribute('data-tooltip', 'Workspace background, included in the color scheme.');
    // Legacy preset adapters retain their bound backing values off-DOM. The
    // visible editor has one owner for every property and no mirrored controls.
    old.closest('.tb-appearance').remove(); studio.remove();

    let tab = 'object', pending = false;
    const controls = [];
    function toggle(parent, id, title, values, setter, disabled = () => false) {
      const row = document.createElement('div'); row.className = 'vm-field-row';
      row.innerHTML = `<label class="vm-field-label" for="${id}">${title}</label><div class="vm-field-control"><label class="vm-toggle"><input id="${id}" type="checkbox" class="vm-toggle__input" aria-label="${title}"><span class="vm-toggle__thumb" aria-hidden="true"></span></label></div>`;
      $(parent).append(row); const control = $(id);
      control.onchange = () => { if (!control.disabled) setter(control.checked); };
      controls.push(state => {
        const all = values(state), mixed = all.some(value => value !== all[0]);
        control.checked = !!all[0]; control.indeterminate = mixed;
        control.setAttribute('aria-checked', mixed ? 'mixed' : String(!!all[0]));
        control.disabled = !all.length || disabled(state);
        row.dataset.disabled = String(control.disabled);
      });
    }
    toggle('inspectorVisibilityFields', 'inspectorVisible', 'Visible', s => s.objects.map(layer => layer.visible !== false), deps.setVisible);
    for (const [key, label] of [['showAtoms', 'Show atoms'], ['showBonds', 'Show bonds'], ['showHydrogenBonds', 'Hydrogen bonds'], ['showAtomLabels', 'Atom labels'],
      ['showAtomLabelNumbers', 'Atom numbers'], ['showMultiBonds', 'Multiple bonds']]) {
      toggle('inspectorStructureFields', 'inspector' + key[0].toUpperCase() + key.slice(1), label,
        s => s.molecules.map(layer => deps.getMoleculeDisplay(layer)[key]), value => deps.editMoleculeDisplay(key, value),
        s => key === 'showAtomLabelNumbers' && s.molecules.some(layer => !deps.getMoleculeDisplay(layer).showAtomLabels));
    }

    const sceneGroup = objectBody.querySelector('.vm-scene-look');
    const sceneStyle = sceneGroup.querySelector('.vm-scene-style');
    const sceneScheme = sceneGroup.querySelector('.vm-scene-scheme');
    sceneStyle.addEventListener('change', () => {
      deps.editMoleculeDisplay('sceneLook', { style: sceneStyle.value || null });
    });
    const sizes = ['atomScale', 'bondScale'].map(key => {
      const name = key === 'atomScale' ? 'Atom size' : 'Bond size';
      const row = document.createElement('div');
      row.className = 'vm-scene-size';
      row.innerHTML = `<label class="vm-field-label">${name}
        <input type="range" min="0.60" max="1.60" step="0.01" aria-label="Scene ${name.toLowerCase()}"></label>
        <output></output><button type="button" aria-label="Inherit ${name.toLowerCase()}" class="vm-btn vm-btn--ghost vm-btn--sm">Inherit</button>`;
      const slider = row.querySelector('input'), output = row.querySelector('output'), inherit = row.querySelector('button');
      const commit = value => deps.editMoleculeDisplay('sceneLook', { [key]: value });
      slider.addEventListener('input', () => { output.value = slider.valueAsNumber.toFixed(2); });
      slider.addEventListener('change', () => commit(slider.valueAsNumber));
      inherit.addEventListener('click', () => commit(null));
      sceneGroup.querySelector('.vm-scene-sizes').append(row);
      return looks => {
        const first = looks[0][key], mixed = looks.some(look => look[key].value !== first.value);
        inherit.disabled = looks.every(look => look[key].source === 'workspace');
        slider.value = first.value;
        output.value = mixed ? 'Mixed' : first.value.toFixed(2);
        slider.setAttribute('aria-valuetext', output.value + (inherit.disabled ? ' (inherited)' : ''));
      };
    });

    function syncStyle(looks) {
      for (const sync of sizes) sync(looks);
      const { styleRef, styleModified } = looks[0];
      const mixed = looks.some(look => look.styleRef?.id !== styleRef?.id || look.styleModified !== styleModified);
      const saved = global.VibeMolAppearanceLooks?.describe().value?.saved || [];
      const signature = JSON.stringify([mixed, styleRef, styleModified, saved]);
      if (signature !== sceneStyle.dataset.options) {
        sceneStyle.replaceChildren(new Option('Inherit', ''));
        for (const item of [...global.VibeMolLooks.builtins, ...saved]) sceneStyle.add(new Option(item.name, item.id));
        if (mixed || styleModified) {
          const option = new Option(mixed ? 'Mixed' : styleRef.name + ' (copy)', 'recorded');
          option.disabled = true;
          sceneStyle.add(option);
        }
        sceneStyle.dataset.options = signature;
      }
      sceneStyle.value = mixed || styleModified ? 'recorded' : styleRef?.id || '';
    }

    const sceneNotice = sceneGroup.querySelector('p');
    const sceneElements = sceneGroup.querySelector('.vm-scene-elements');
    const mixedScheme = new Option('Mixed', 'mixed');
    mixedScheme.disabled = true;
    sceneScheme.add(mixedScheme);
    sceneScheme.add(new Option('Inherit', ''));
    for (const item of global.VibeMolLooks.builtins) sceneScheme.add(new Option(item.name, item.id));
    sceneScheme.addEventListener('change', () => {
      deps.editMoleculeDisplay('sceneLook', { colors: sceneScheme.value || null });
    });
    function elementRow({ Z, element }) {
      const row = document.createElement('div');
      row.className = 'vm-scene-element';
      row.dataset.z = String(Z);
      row.innerHTML = '<strong></strong><span class="vm-helper-text"></span><input type="color"><button type="button" class="vm-btn vm-btn--ghost vm-btn--sm">Inherit</button>';
      row.querySelector('strong').textContent = element;
      const swatch = row.querySelector('input'), inherit = row.querySelector('button');
      swatch.setAttribute('aria-label', element + ' colour');
      inherit.setAttribute('aria-label', 'Inherit ' + element + ' colour');
      const commit = color => deps.editMoleculeDisplay('sceneLook', { elementColors: [{ Z, color }] });
      // The native picker emits input while dragging. Only commit a confirmed colour.
      swatch.addEventListener('change', () => commit(swatch.value));
      inherit.addEventListener('click', () => commit(null));
      return row;
    }
    function syncSceneLook(molecules) {
      sceneGroup.hidden = !molecules.length;
      if (!molecules.length) return;
      const looks = molecules.map(layer => deps.getMoleculeDisplay(layer, { inspect: true }).sceneLook);
      syncStyle(looks);
      const mixed = looks.some(look => look.colorsRef !== looks[0].colorsRef);
      mixedScheme.hidden = !mixed;
      sceneScheme.value = mixed ? 'mixed' : looks[0].colorsRef || '';
      const inactive = looks.filter(look => !look.elementColoring).length;
      sceneNotice.hidden = !inactive;
      sceneNotice.textContent = inactive === looks.length
        ? 'Element colouring is off. Swatches are inactive.'
        : 'Element colouring is off for some selected structures.';
      const elements = new Map();
      for (const look of looks) for (const entry of look.elements) {
        if (!elements.has(entry.Z)) elements.set(entry.Z, []);
        elements.get(entry.Z).push(entry);
      }
      const rows = Array.from(elements.values()).filter(entries => entries.some(entry => entry.atoms))
        .sort((a, b) => a[0].Z - b[0].Z);
      // Preserve focus and any open native picker across unrelated syncs.
      const keys = rows.map(entries => entries[0].Z).join(',');
      if (sceneElements.dataset.keys !== keys) {
        sceneElements.replaceChildren(...rows.map(entries => elementRow(entries[0])));
        sceneElements.dataset.keys = keys;
      }
      rows.forEach((entries, index) => {
        const row = sceneElements.children[index], first = entries[0];
        const swatch = row.querySelector('input'), inherit = row.querySelector('button');
        const mixed = entries.some(e => e.color !== first.color || e.source !== first.source || e.active !== first.active);
        const status = mixed ? 'Mixed' : first.source === 'scene-element' ? 'Set' : 'Inherited';
        row.querySelector('span').textContent = status;
        row.dataset.mixed = String(mixed);
        swatch.disabled = !entries.some(e => e.active);
        if (document.activeElement !== swatch || swatch.dataset.effective !== first.color) swatch.value = first.color;
        swatch.dataset.effective = first.color;
        swatch.title = mixed ? 'Mixed colours' : first.color;
        inherit.disabled = !entries.some(e => e.source === 'scene-element');
      });
    }

    const numbersRow = $('inspectorShowAtomLabelNumbers').closest('.vm-field-row');
    numbersRow.querySelector('.vm-field-label').textContent = '↳ Atom numbers';
    numbersRow.setAttribute('data-tooltip', 'Enable Atom labels on all selected structures to show atom numbers.');
    numbersRow.id = 'inspectorAtomNumbersRow';
    $('inspectorShowAtomLabelNumbers').setAttribute('aria-describedby', 'inspectorAtomNumbersHelp');
    const help = document.createElement('span'); help.id = 'inspectorAtomNumbersHelp'; help.className = 'vm-visually-hidden';
    help.textContent = 'Requires Atom labels on all selected structures.'; numbersRow.append(help);
    $('inspectorShowHydrogenBonds').closest('.vm-field-row').setAttribute('data-tooltip',
      'Dashed D–H···A contacts within this structure: H···A ≤ 2.5 Å, D···A ≤ 3.5 Å, angle ≥ 120°. Requires explicit H on N/O/F/S and a suitable acceptor.');

    const bindingRows = [];
    for (const [id, group, label] of [['schemeSelect', 'colors', 'surface colors'], ['posColor', 'colors', 'surface colors'],
      ['negColor', 'colors', 'surface colors'], ['opacity', 'opacity', 'surface opacity']]) {
      const row = $(id).closest('.vm-field-row'); row.classList.add('vm-style-property');
      const reset = document.createElement('button'); reset.type = 'button';
      reset.className = 'vm-btn vm-btn--icon vm-property-reset'; reset.hidden = true;
      reset.innerHTML = '<span class="material-symbols-rounded" aria-hidden="true">restart_alt</span>';
      const scope = group === 'colors' ? 'color scheme' : 'look';
      reset.setAttribute('aria-label', 'Reset ' + label + ' to ' + scope);
      reset.setAttribute('data-tooltip', 'Use ' + scope + ' defaults for selected ' + label + '. Use Undo to restore the previous settings.');
      reset.onclick = () => deps.resetSurfaceOverrides([group]); row.append(reset);
      bindingRows.push({ row, reset, group });
    }
    const mover = global.VibeMolFloatingPanels.register(panel, { label: 'Properties', handle: '.vm-list-popover__header' });
    const isOpen = () => panel.classList.contains('open');
    function setOpen(value, { focus = true } = {}) {
      const next = !!value;
      if (next === isOpen()) return;
      panel.classList.toggle('open', next); panel.setAttribute('aria-hidden', String(!next));
      if (next) { sync(); deps.syncLook(); mover.refresh(); }
      else mover.cancelDrag();
      if (focus) (next ? $(tab === 'object' ? 'inspectorObjectTab' : 'inspectorLookTab') : $('workbenchPanelsBtn'))?.focus({ preventScroll: true });
    }
    function setTab(value) {
      if (!['object', 'look'].includes(value)) return;
      // Saved styles can change on the Look tab without changing the scene.
      if (value === 'object' && tab !== value) {
        syncSceneLook(deps.getObjects().filter(layer => layer.kind === 'molecule'));
      }
      tab = value;
      for (const [key, label] of [['object', 'Object'], ['look', 'Look']]) {
        const active = key === tab, button = $('inspector' + label + 'Tab');
        button.setAttribute('aria-selected', String(active)); button.tabIndex = active ? 0 : -1;
        $('inspector' + label).hidden = !active;
      }
    }
    $('inspectorClose').onclick = () => global.VibeMolWorkbench ? global.VibeMolWorkbench.close('inspector') : setOpen(false);
    for (const [id, key] of [['inspectorObjectTab', 'object'], ['inspectorLookTab', 'look']]) $(id).onclick = () => setTab(key);
    panel.querySelector('[role="tablist"]').addEventListener('keydown', event => {
      if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
      event.preventDefault(); event.stopPropagation();
      setTab(event.key === 'Home' ? 'object' : event.key === 'End' ? 'look' : tab === 'object' ? 'look' : 'object');
      $(tab === 'object' ? 'inspectorObjectTab' : 'inspectorLookTab').focus();
    });
    panel.addEventListener('keydown', event => { event.stopPropagation(); if (event.key === 'Escape' && !event.defaultPrevented) { event.preventDefault(); setOpen(false); } });
    panel.addEventListener('vm-escape-offers', event => {
      event.detail.offer('panel.properties', isOpen() && panel.getClientRects().length > 0, () => { setOpen(false); });
    });
    panel.addEventListener('keyup', event => event.stopPropagation());
    function sync() {
      pending = false;
      const objects = deps.getObjects(), molecules = objects.filter(layer => layer.kind === 'molecule');
      const surfaceLayers = objects.filter(layer => ['cube', 'arithmetic'].includes(layer.kind));
      $('inspectorSelection').textContent = !objects.length ? 'No object selected' : objects.length === 1
        ? objects[0].name : `${objects.length} selected · ${molecules.length} structure${molecules.length === 1 ? '' : 's'} · ${surfaceLayers.length} surface${surfaceLayers.length === 1 ? '' : 's'}`;
      $('inspectorEmpty').hidden = !!objects.length;
      $('inspectorSelectionSection').hidden = !objects.length;
      $('inspectorStructure').hidden = !molecules.length;
      $('inspectorStructureTitle').textContent = `Structure · ${molecules.length} selected`;
      renderStructureSummary(structureSummary, molecules.length === 1 ? molecules[0].record?.vol : null);
      syncSceneLook(molecules);
      surfaces.hidden = !surfaceLayers.length;
      surfaces.querySelector('.vm-section-label').textContent = `Surfaces · ${surfaceLayers.length} selected`;
      const state = { objects, molecules, surfaces: surfaceLayers }; for (const update of controls) update(state);
      for (const { row, reset, group } of bindingRows) {
        const overridden = surfaceLayers.filter(layer => deps.getOverrides(layer)[group]).length;
        row.dataset.styleState = overridden ? 'modified' : 'inherited'; reset.hidden = !overridden;
        const scope = group === 'colors' ? 'color scheme' : 'look';
        row.title = overridden ? `${overridden} selected surface${overridden === 1 ? '' : 's'} override the ${scope}` : `Follows the ${scope}`;
      }
      for (const [id, getter] of [['autoIsoBtn', layer => !!layer.autoIso], ['surfaceSignFlipBtn', layer => !!layer.signFlip],
        ['showBox', layer => deps.getBoxVisible(layer)]]) {
        const values = surfaceLayers.map(getter), mixed = values.some(value => value !== values[0]);
        $(id).indeterminate = mixed; $(id).setAttribute('aria-checked', mixed ? 'mixed' : String(!!values[0]));
      }
      // Scientific controls have no reset-to-look: iso, phase, box, and cloud
      // mode depend on loaded data and are not part of a portable Look.
      if (surfaceLayers.length) {
        const mixedScheme = surfaceLayers.some(layer => layer.colorScheme !== surfaceLayers[0].colorScheme);
        if (!$('schemeSelect').querySelector('option[value=""]')) {
          const mixed = new Option('Mixed', ''); mixed.disabled = true; $('schemeSelect').prepend(mixed);
        }
        if (mixedScheme) $('schemeSelect').value = '';
        for (const [id, field] of [['iso', 'iso'], ['opacity', 'opacity']]) {
          if (surfaceLayers.some(layer => layer[field] !== surfaceLayers[0][field]) && document.activeElement !== $(id)) $(id).value = 'Mixed';
        }
      }
      const hasTwoComponent = surfaceLayers.some(deps.isTwoComponent);
      twoComponent.hidden = !hasTwoComponent;
      $('twoComponentModeRow').classList.toggle('vm-appearance-hidden', !hasTwoComponent);
      $('twoComponentModeRow').style.display = hasTwoComponent ? 'grid' : 'none';
      if (hasTwoComponent) $('twoComponentModeSelect').value = deps.getComponentMode();
      $('schemeSelect').disabled = !!surfaceLayers.length && surfaceLayers.every(deps.usesIntrinsicColors);
    }
    function scheduleSync() { if (!pending) { pending = true; queueMicrotask(sync); } }
    document.addEventListener('change', scheduleSync);
    sync();
    return Object.freeze({ panel, preferences, isOpen, setOpen, setTab, sync, scheduleSync,
      snapshot: () => ({ tab, selected: deps.getObjects().map(layer => ({ id: layer.id, kind: layer.kind, name: layer.name })) }) });
  }
  global.VibeMolPropertiesInspector = Object.freeze({ createController });
})(window);
