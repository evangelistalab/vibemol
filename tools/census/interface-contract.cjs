'use strict';

// Match intent before inspecting graph reachability. Much of the UI eventually
// reaches rebuildScene or captures a preset for history. Those incidental
// calls do not make an unrelated action a preset export or import.
const APP = 'assets/app/js/app.js';
const inModule = (action, name) => (action.binding || action.registration).file === 'assets/app/js/' + name + '.js';
const target = (action, ...selectors) => selectors.includes(action.target);
const counterpart = (commands, native) => ({ commands, native });

// These shortcuts match the mode-setting route in the browser probe. Edit's
// modifier-dependent Measure shortcut remains a separate interface action.
const shortcutModes = new Map([
  ['MODES.CALCULATIONS:e', 'edit'], ['MODES.CALCULATIONS:m', 'measure'],
  ['MODES.DISPLAY:e', 'edit'], ['MODES.DISPLAY:m', 'measure'],
  ["'global':v", 'view'], ['MODES.EDIT:e', 'view'],
  ['MODES.MEASURE:m', 'view'], ['MODES.MEASURE:e', 'edit'],
]);

function matchingIntent(action) {
  if (action.readBindings?.includes('VibeMolAssets.version')) return counterpart(['app.info'], 'VibeMolAssets.version');
  if (action.event === 'click') {
    if (target(action, '#measurementsPanelBtn')) return counterpart(['measure.list'], 'sync');
    if (inModule(action, 'measurements-panel')) {
      if (target(action, "action('clear')")) return counterpart(['measure.clear'], 'clear');
      if (target(action, "action('units')")) return counterpart(['measure.configure'], 'configure');
      if (action.owner === 'sync' && target(action, '<button>')) return counterpart(['measure.remove'], 'remove');
    }
    if (target(action, '#viewReset')) return counterpart(['view.pose'], 'resetFocusedView');
    if (target(action, '#clearBtn')) return counterpart(['session.clear'], 'clearWorkspace');
    if (target(action, '#vibrationResetBtn')) return counterpart(['vibrations.reset'], 'resetVibrationPlayback');
    if (target(action, '#emptyStateSampleBtn')) return counterpart(['files.importExample'], 'loadSampleCube');
    if (target(action, '#emptyStateMethaneBtn', '#emptyState2cBtn')) return counterpart(['files.importExample'], 'loadProductExample');
    if (inModule(action, 'pubchem') && action.receiver === 'els.pubchemLoadBtn') {
      return counterpart(['files.importPubChem'], 'loadPubChemCompound');
    }
    if (inModule(action, 'scene-outliner') && action.owner === 'buildOutlinerRow'
        && action.enclosingFunction.endsWith(' > renderSceneOutliner')) {
      if (action.receiver === 'row') return counterpart(['scene.activate'], 'setSceneHeaderActive');
      if (action.receiver === 'eye') return counterpart(['scene.setVisible'], 'toggleVisibility');
      if (action.receiver === 'twisty') return counterpart(['scene.list'], 'renderSceneOutliner');
    }
    if (inModule(action, 'looks-ui') && action.receiver === 'card') return counterpart(['looks.apply'], 'choose');
    if (target(action, '#styleStudioBtn')) return counterpart(['looks.list'], 'sync');
    if (inModule(action, 'figure-panel') && target(action, '[data-export]')) return counterpart(['figure.export'], 'compose');
    if (inModule(action, 'figure-panel') && target(action, '[data-refresh]')) return counterpart(['figure.targets', 'surfaces.list'], 'sync');
  }
  if (inModule(action, 'properties-inspector') && (
    (action.event === 'change' && ['sceneScheme', 'swatch'].includes(action.receiver))
    || (action.event === 'click' && action.receiver === 'inherit')
  )) return counterpart(['scene.setLook'], 'editMoleculeDisplay');
  if (action.event === 'change' && inModule(action, 'looks-ui')) {
    if (target(action, "$('lookPreset')", '#appearanceLookPreset')) return counterpart(['looks.apply'], 'choose');
    if (target(action, "$('lookColorPreset')")) return counterpart(['looks.apply'], 'chooseColors');
  }
  if (['input', 'keydown', 'blur'].includes(action.event) && target(action, '#moldenGridStep', '#moldenGridPadding')) {
    return counterpart(['orbitals.configureGrid'], 'applyMoldenGridSettings');
  }
  if (action.event === 'click' && target(action, '#undoBtn', '#redoBtn')) {
    return action.target === '#undoBtn' ? counterpart(['history.undo'], 'undoLastEditAction')
      : counterpart(['history.redo'], 'redoLastEditAction');
  }
  if (action.source === 'shortcut' && action.owner === 'handleUndoRedoHotkey') {
    return action.label === 'Cmd/Ctrl+Z' ? counterpart(['history.undo'], 'undoLastEditAction')
      : counterpart(['history.redo'], 'redoLastEditAction');
  }
  if (action.event === 'click' && target(action, '#modeDisplayBtn', '#modeMeasureBtn', '#modeEditBtn', '#modeCalculationsBtn')) {
    return counterpart(action.target === '#modeEditBtn' ? ['view.setMode', 'edit.enter'] : ['view.setMode'], 'setMode');
  }
  if (action.source === 'shortcut' && action.event === 'keydown' && action.registration.file === APP) {
    const mode = shortcutModes.get(action.mode + ':' + action.label);
    if (mode) return counterpart(mode === 'edit' ? ['view.setMode', 'edit.enter'] : ['view.setMode'], 'setMode');
  }
  if (action.event === 'change' && target(action, '#fileInput')) return counterpart(['files.load', 'preset.import'], 'handleFiles');
  if (action.event === 'drop' && inModule(action, 'file-loader') && action.handler === 'handleFileDrop') {
    return counterpart(['files.load'], 'handleFileDrop');
  }
  if (action.event === 'change' && target(action, '#sessionFileInput')) return counterpart(['session.import'], 'handleFiles');
  if (action.event === 'click' && target(action, '#saveSessionBtn')) return counterpart(['session.export'], 'save-session download');
  if (action.event === 'click' && target(action, '#recoverSessionBtn')) return counterpart(['session.import'], 'recover saved session');
  if (action.event === 'click' && target(action, '#saveStructureBtn')) return counterpart(['structure.export'], 'saveCurrentStructureToFile');
  if (action.event === 'click' && target(action, '#saveBtn')) return counterpart(['view.snapshot'], 'readViewportPng');
  if (action.event === 'click' && inModule(action, 'axis-gizmo') && action.receiver === 'button') {
    return counterpart(['view.set'], 'setCameraAxisPreset');
  }
  if (target(action, '#projectionPerspectiveBtn', '#projectionOrthographicBtn')
      || action.event === 'change' && target(action, '#viewProjectionMode', '#viewProjection')) {
    return counterpart(['view.set'], 'setProjectionMode');
  }
  if (action.event === 'change' && target(action, '#vibrationShowArrows', '#vibrationAmplitude', '#vibrationSpeed')) {
    return counterpart(['vibrations.set'], action.target === '#vibrationShowArrows' ? 'onDisplacementToggle' : 'applyVibrationPanelSettings');
  }
  if (action.event === 'click' && target(action, '#vibrationPlayBtn', '#vibrationModeTableBody')) {
    return counterpart(['vibrations.set'], 'applyVibrationPanelSettings');
  }
  if (action.event === 'change' && inModule(action, 'results-panel') && action.owner === 'addSwitch') {
    return counterpart(['results.show', 'results.hide'], 'changeProductResult');
  }
  if (action.event === 'click' && inModule(action, 'scene-outliner') && action.owner === 'buildVectorRow' && action.receiver === 'eye') {
    return counterpart(['vectors.show', 'vectors.hide'], 'setProductVectorVisibility');
  }
  if (action.event === 'click' && inModule(action, 'scene-outliner') && action.owner === 'buildVectorRow' && action.receiver === 'button') {
    return counterpart(['vectors.remove'], 'removeProductVector');
  }
  if (action.event === 'click' && inModule(action, 'scene-outliner') && action.owner === 'buildOutlinerRow'
      && action.receiver === 'eye' && action.enclosingFunction.endsWith(' > renderOutlinerLayer')) {
    return counterpart(['orbitals.show', 'orbitals.hide'], 'orbitals group / layer visibility branch');
  }
  if (action.event === 'click' && action.registration.file === 'src/components/VmListPopover.js'
      && action.target === '#moldenInspectorBody') {
    return counterpart(['orbitals.show'], 'activateMoldenOrbitalRow');
  }
  if (target(action, '#iso', '#opacity') && ['input', 'change'].includes(action.event)) {
    return counterpart(['orbitals.configure', 'surfaces.configure'], action.target === '#iso' ? 'isoInput.oninput' : 'handleOpacityInput');
  }
  if (inModule(action, 'measurements-panel') && action.event === 'change' && target(action, 'select')) {
    return counterpart(['measure.configure'], 'configure');
  }
  if (['input', 'change'].includes(action.event) && target(action, '#posColor', '#negColor', '#schemeSelect')) {
    return counterpart(['surfaces.configure'], 'editSurfaceStyle');
  }
  if (action.event === 'change' && target(action, '#autoIsoBtn')) {
    return counterpart(['surfaces.configure'], 'setLayerAutoIsoEnabled');
  }
  if (action.event === 'change' && target(action, 'input[name="enclosedPercent"]')) {
    return counterpart(['surfaces.configure'], 'editSurfaceIsovalue');
  }
  if (['change', 'click'].includes(action.event) && target(action, '#surfBtn')) {
    return counterpart(['surfaces.configure'], 'setActiveSurfaceToggleState');
  }
  if (action.event === 'change' && inModule(action, 'calculations-panel') && action.owner === 'field') {
    return counterpart(['calculations.configure'], 'field change handler');
  }
  if (action.event === 'click' && inModule(action, 'calculations-panel') && action.target === '[data-copy]') {
    return counterpart(['forte2.export'], 'generate');
  }
  if (action.event === 'click' && inModule(action, 'calculations-picker') && action.registrationVariable === 'chip') {
    return counterpart(['calculations.selectShell'], 'Calculations picker shell toggle');
  }
  // Enter commits the active Build operator. Input and blur only update the draft or its controls.
  if (action.event === 'keydown' && action.registration.file === APP && action.source === 'listener') {
    if (action.owner === 'bindAddAtomOperatorCoordInput') return counterpart(['build.apply'], 'finalizeAddAtomOperatorSession');
    if (action.owner === 'bindMoleculeOperatorInput') return counterpart(['build.apply'], 'commitMoleculePlacement');
    if (action.target === 'window' && action.handler === 'e => {') {
      return counterpart(['build.apply'], 'finalizeAddAtomOperatorSession / commitMoleculePlacement');
    }
  }
  if (inModule(action, 'edit-ui') && action.owner === 'createSelectionPositionController'
      && ['change', 'keydown'].includes(action.event)) {
    return counterpart(['edit.translate'], 'commit / setSelectionPosition');
  }
  if (action.registration.file === APP && action.target === 'window') {
    if (action.event === 'copy' && action.handler === 'handleStructureCopy') {
      return counterpart(['edit.copySelection'], 'copyEditSelectionToClipboard');
    }
    if (action.event === 'paste') return counterpart(['build.apply'], 'pasteEditClipboardSelection');
  }
  if (action.event === 'pointerdown' && action.registration.file === APP && action.target === '#canvas') {
    return counterpart(['build.apply'], 'commitAtomAtHaloGhost / commitFragmentAttachAtWorld');
  }
  // A move can still be cancelled until pointerup records the history entry.
  if (action.event === 'pointerup' && action.registration.file === APP && action.target === '#canvas') {
    return counterpart(['edit.setSelection', 'edit.clearSelection', 'build.apply', 'edit.translate', 'measure.add'],
      'canvas Edit selection branch / handleUnifiedEditControllerPointerUp / addEditSelection');
  }
  return null;
}

function category(action, intent) {
  const { event, target, owner, label, handler, registration } = action;
  const signature = [target, owner, label, handler].filter(Boolean).join(' ');
  const file = registration.file.replace(/^.*\//, '');
  if (intent?.commands.some(command => /^(?:files\.load|session\.import|preset\.import)$/.test(command))) return 'file or session I/O';
  if (intent?.commands.some(command => /(?:\.export$|\.snapshot$)/.test(command))) return 'export';
  if (intent?.commands.some(command => command.startsWith('view.'))) return 'view or camera';
  if (intent?.commands.some(command => command !== 'app.info')) return 'scene or data change';
  if (/copyViewVector|markSessionChanged/.test(signature)) return signature.includes('copyViewVector') ? 'export' : 'view or camera';
  if (/^(?:dragover|contextmenu|vm-escape-offers)$/.test(event)
      || /^(?:#(?:results|vibration|moldenInspector|measurements)Panel(?:Btn|Close)|#moldenInspector(?:Btn|Close)|#emptyStateOpenBtn|#openBtn|#openSessionBtn)$/.test(target)
      || event === 'click' && (label === 'Results' || handler === 'openFrequencies')) return 'interface-only';
  if (/\b(?:focus(?:in|out)?|blur|mouseenter|mouseleave|mouseover|pointerenter|pointerleave|scroll|resize)\b/.test(event)
      || /open[A-Z].*(?:Panel|Popover|Dialog)|close(?:[A-Z]|$)|tooltip|menu-toggle|focus\(|stopPropagation\(\)/i.test(signature)
      && /(?:Popover|Panel|Dialog|Menu)|tooltip|focus|[sS]topPropagation/.test(signature)) return 'interface-only';
  if (/export|download|save(?:Active|Btn)|toCsv/i.test(signature) || ['figure-panel.js', 'trajectory-video.js'].includes(file)) return 'export';
  if (/fileInput|load(?:Files|Example|Tutorial)|PubChem|session|recovery|handleFile/i.test(signature) || file === 'file-loader.js') return 'file or session I/O';
  if (/viewReset|axis|panCamera|projection|FitAtoms|fitCamera|zoom/i.test(signature)
      || file === 'axis-gizmo.js' || file === 'orbit-controls.global.js') return 'view or camera';
  if (event === 'read' || /^(?:dragover|dragstart|dragend|vm-escape-offers|contextmenu)$/.test(event)
      || /(?:appearanceDock|tab|help|panelSearch)/i.test(signature) && event === 'click') return 'interface-only';
  if (['keydown', 'keyup', 'change', 'input', 'click', 'pointerdown', 'pointerup', 'pointermove', 'drop', 'paste', 'toggle'].includes(event)
      || /slider|checkbox|color|number/.test(action.attributes?.type || '')) return 'scene or data change';
  return 'interface-only';
}

function family(action) {
  const name = [action.registration.file, action.target, action.owner, action.label, action.handler].join(' ');
  if (/handleUndoRedo|measurements-panel.*undo|measurements-panel.*redo/i.test(name)) return 'history';
  if (/canvas|orbit-controls|axis-gizmo|viewReset|projection|camera/i.test(name) && action.category === 'view or camera') return 'view';
  if (/look|appearance|style-studio|material|palette|posColor|negColor|bgColor|showAxes|showBox/i.test(name)) return 'looks';
  if (/copyViewVector/.test(name)) return 'view';
  if (/molden|orbital/i.test(name)) return 'orbitals';
  if (/figure|saveBtn|batch|export|download|video/i.test(name)) return 'export';
  if (/vibration|frequenc/i.test(name)) return 'vibrations';
  if (/result/i.test(name)) return 'results';
  if (/vector/i.test(name)) return 'vectors';
  if (/measur/i.test(name)) return 'measurements';
  if (/calculations|avas|minao/i.test(name)) return 'calculations';
  if (/session|recovery|autosave/i.test(name)) return 'session';
  if (/file|pubchem|sample|example|tutorial/i.test(name)) return 'files';
  if (/outliner|scene/i.test(name)) return 'scene';
  return action.category === 'interface-only' ? 'interface' : 'edit';
}

const agentFamilies = new Set(['history', 'looks', 'orbitals', 'view', 'export', 'vibrations', 'vectors', 'session', 'files']);

function gap(action) {
  const familyName = family(action);
  const priority = action.category === 'interface-only' ? 'P3'
    : agentFamilies.has(familyName) ? 'P1' : 'P2';
  return { family: familyName, priority };
}

module.exports = { category, family, gap, matchingIntent };
