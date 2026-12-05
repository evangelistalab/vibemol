'use strict';

// Match intent before inspecting graph reachability. Much of the UI eventually
// reaches rebuildScene or captures a preset for history. Those incidental
// calls do not make an unrelated action a preset export or import.
const APP = 'assets/app/js/app.js';
const moduleFile = name => 'assets/app/js/' + name + '.js';
const at = (action, file, line) => [action.binding, action.registration]
  .some(site => site?.file === file && site.line === line);
const target = (action, ...selectors) => selectors.includes(action.target);
const counterpart = (commands, native) => ({ commands, native });

function matchingIntent(action) {
  if (action.readBindings?.includes('VibeMolAssets.version')) return counterpart(['app.info'], 'VibeMolAssets.version');
  if (action.event === 'click' && target(action, '#modeDisplayBtn', '#modeMeasureBtn', '#modeEditBtn', '#modeCalculationsBtn')) {
    return counterpart(action.target === '#modeEditBtn' ? ['view.setMode', 'edit.enter'] : ['view.setMode'], 'setMode');
  }
  if (action.source === 'shortcut' && action.registration.file === APP
      && [26440, 26441, 26442, 26443, 26444, 26469, 26572, 26573].includes(action.registration.line)) {
    return counterpart([26440, 26442, 26573].includes(action.registration.line)
      ? ['view.setMode', 'edit.enter'] : ['view.setMode'], 'setMode');
  }
  if (action.event === 'change' && target(action, '#fileInput')) return counterpart(['files.load', 'preset.import'], 'handleFiles');
  if (action.event === 'drop' && (at(action, moduleFile('file-loader'), 519) || action.handler === 'handleFileDrop')) {
    return counterpart(['files.load'], 'handleFileDrop');
  }
  if (action.event === 'change' && target(action, '#sessionFileInput')) return counterpart(['session.import'], 'handleFiles');
  if (action.event === 'click' && target(action, '#saveSessionBtn')) return counterpart(['session.export'], 'save-session download');
  if (action.event === 'click' && target(action, '#recoverSessionBtn')) return counterpart(['session.import'], 'recover saved session');
  if (action.event === 'click' && target(action, '#saveStructureBtn')) return counterpart(['structure.export'], 'saveCurrentStructureToFile');
  if (action.event === 'click' && target(action, '#saveBtn')) return counterpart(['view.snapshot'], 'readViewportPng');
  if (action.event === 'click' && at(action, moduleFile('axis-gizmo'), 83)) return counterpart(['view.set'], 'setCameraAxisPreset');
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
  if (action.event === 'change' && at(action, moduleFile('results-panel'), 57)) {
    return counterpart(['results.show', 'results.hide'], 'changeProductResult');
  }
  if (action.event === 'click' && at(action, moduleFile('scene-outliner'), 824)) {
    return counterpart(['vectors.show', 'vectors.hide'], 'setProductVectorVisibility');
  }
  if (action.event === 'click' && action.registration.line === 797 && at(action, moduleFile('scene-outliner'), 849)) {
    return counterpart(['vectors.remove'], 'removeProductVector');
  }
  if (action.event === 'click' && action.registration.line === 862 && at(action, moduleFile('scene-outliner'), 623)) {
    return counterpart(['orbitals.show', 'orbitals.hide'], 'orbitals group / layer visibility branch');
  }
  if (action.event === 'click' && at(action, 'src/components/VmListPopover.js', 581)
      && action.target === '#moldenInspectorBody') {
    return counterpart(['orbitals.show'], 'activateMoldenOrbitalRow');
  }
  if (target(action, '#iso', '#opacity') && ['input', 'change'].includes(action.event)) {
    return counterpart(['orbitals.configure'], action.target === '#iso' ? 'isoInput.oninput' : 'handleOpacityInput');
  }
  if (at(action, moduleFile('calculations-panel'), 49) && action.event === 'change') {
    return counterpart(['calculations.configure'], 'field change handler');
  }
  if (at(action, moduleFile('calculations-panel'), 160) && action.event === 'click') {
    return counterpart(['forte2.export'], 'generate');
  }
  if (at(action, moduleFile('calculations-picker'), 60) && action.event === 'click') {
    return counterpart(['calculations.selectShell'], 'Calculations picker shell toggle');
  }
  if (at(action, APP, 26274) && action.event === 'pointerup') {
    return counterpart(['edit.setSelection', 'edit.clearSelection'], 'canvas Edit selection branch');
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

module.exports = { category, gap, matchingIntent };
