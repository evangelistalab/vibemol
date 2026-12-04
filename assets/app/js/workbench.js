(function (global) {
  'use strict';
  const params = new URLSearchParams(global.location.search);
  const host = global.VibeMolWorkbenchHost;
  const model = global.VibeMolWorkbenchModel;
  if (!host?.enabled || !model) return;
  const storageKey = 'vibemol.workbench.lab.v1';
  let stored = {};
  try { stored = JSON.parse(localStorage.getItem(storageKey)) || {}; } catch (_) { /* Browser storage is optional. */ }
  let state = model.normalize(stored.last);
  let saved = Array.isArray(stored.saved) ? stored.saved.filter(item => typeof item?.name === 'string')
    .slice(0, 8).map(item => ({ name: item.name.slice(0, 48), layout: model.normalize(item.layout) })) : [];
  let focus = false, compactBeforeFocus = false, sidebarBeforeFocus = false, scheduled = false, saving = 0, lastRegionKey = '';
  let menuReturn = null, snapPlace = null, draggingId = null, narrow = global.innerWidth < 760;
  let panelMenuAnchor = null, panelMenuDock = null;
  const noPanels = document.createElement('p');
  const pending = new Set(state.open);
  const restorePositions = new Set(Object.keys(state.positions));
  const previousOpen = new Set();
  let windowStates = new Map();
  const entries = model.catalog.map(item => ({ ...item, root: document.getElementById(item.panel), entry: host.windows.getEntry(item.id) }));
  const byId = new Map(entries.map(item => [item.id, item]));
  const body = document.body;
  body.classList.add('vm-workbench');
  const canvas = document.getElementById('canvas');
  canvas.addEventListener('pointerdown', () => canvas.focus({ preventScroll: true }), { capture: true });
  if (narrow) host.setSidebarCollapsed(true);

  function icon(name) {
    const span = document.createElement('span'); span.className = 'material-symbols-rounded';
    span.setAttribute('aria-hidden', 'true'); span.textContent = name; return span;
  }
  function button(label, symbol, action, className = '') {
    const el = document.createElement('button'); el.type = 'button';
    el.className = 'vm-btn vm-btn--ghost ' + className; el.setAttribute('aria-label', label);
    if (symbol) el.append(icon(symbol));
    el.addEventListener('click', action); return el;
  }
  function label(el, text, className = '') {
    const span = document.createElement('span'); span.className = className; span.textContent = text; el.append(span); return span;
  }
  const bar = document.createElement('nav'); bar.className = 'wb-bar'; bar.id = 'workbenchBar'; bar.setAttribute('aria-label', 'Workbench tools');
  const brand = document.createElement('div'); brand.className = 'wb-brand';
  const modes = document.getElementById('toolbarModeRow');
  const oldModeSection = modes.closest('.tb-modes');
  bar.append(modes); oldModeSection?.remove();
  modes.setAttribute('role', 'radiogroup');
  // A real backing element lets contrast audits resolve the shortcut badges' colors.
  const modeHighlight = label(modes, '', 'wb-mode-highlight');
  modeHighlight.setAttribute('aria-hidden', 'true');
  const modeButtons = [...modes.querySelectorAll('.tb-modeBtn')];
  for (const control of modeButtons) {
    control.setAttribute('role', 'radio'); control.removeAttribute('aria-pressed');
  }
  modes.querySelector('#modeDisplayBtn').setAttribute('aria-label', 'View mode');
  const tools = document.createElement('div'); tools.className = 'wb-tools'; bar.append(tools, brand);
  host.editTool.mountToolbar(tools, document.getElementById('editAdaptiveAddAtomBtn'));
  const editTools = document.createElement('div'); editTools.className = 'wb-context-tools'; editTools.hidden = true; tools.append(editTools);
  editTools.setAttribute('role', 'group'); editTools.setAttribute('aria-label', 'Mode actions');
  for (const id of ['editAdaptiveSymmetryBtn', 'editAdaptiveCleanStructureBtn']) {
    const control = document.getElementById(id); control.classList.add('vm-btn', 'vm-btn--ghost', 'wb-tool', 'wb-edit-tool');
    control.setAttribute('data-tooltip-placement', 'bottom'); editTools.append(control);
  }
  const editPanelButtons = new Map(entries.filter(item => item.mode === 'edit' && item.id !== 'buildPanel')
    .map(item => [item.id, item.entry.buttonEl]));
  for (const [id, control] of editPanelButtons) control.setAttribute('aria-controls', byId.get(id).panel);
  const clearMeasurements = button('Clear measurements', 'backspace', () => host.clearMeasurements(), 'wb-tool');
  clearMeasurements.id = 'workbenchClearMeasurements'; clearMeasurements.hidden = true;
  clearMeasurements.setAttribute('data-tooltip', 'Clear all measurements (undo available in Measurements)'); label(clearMeasurements, 'Clear measurements', 'wb-tool-label'); editTools.append(clearMeasurements);
  const calculationTools = document.createElement('div'); calculationTools.className = 'wb-context-tools';
  calculationTools.setAttribute('role', 'group'); calculationTools.setAttribute('aria-label', 'Calculation actions'); calculationTools.hidden = true; tools.append(calculationTools);
  const subspaceButton = button('Subspace', 'science', () => reveal('subspacePanel'), 'wb-tool');
  subspaceButton.id = 'workbenchSubspace'; label(subspaceButton, 'Subspace'); subspaceButton.setAttribute('aria-controls', 'subspacePanel');
  const planesButton = button('π planes', 'layers', () => { reveal('subspacePanel'); host.calculations.showPlanes(); }, 'wb-tool'); label(planesButton, 'π planes');
  const clearSubspace = button('Clear subspace', 'backspace', () => host.calculations.clear(), 'wb-tool'); label(clearSubspace, 'Clear');
  calculationTools.append(subspaceButton, planesButton, clearSubspace);
  // Reuse the real buttons and their chemistry/camera handlers. Quick actions
  // are commands in the bar, so they no longer occupy a saved dock or window.
  const quickActions = document.createElement('div'); quickActions.id = 'workbenchQuickActions';
  quickActions.className = 'wb-context-tools'; quickActions.setAttribute('role', 'group');
  quickActions.setAttribute('aria-label', 'Quick actions'); tools.append(quickActions);
  const quickActionsSource = document.getElementById('viewInspectorBtn');
  const quickButtons = [...document.querySelectorAll('#viewInspector .tb-quickActionBtn')];
  for (const control of quickButtons) {
    control.classList.remove('secondary'); control.classList.add('vm-btn', 'vm-btn--ghost', 'wb-tool');
    control.classList.add('wb-quick-icon');
    control.setAttribute('data-tooltip-placement', 'bottom'); quickActions.append(control);
  }
  document.getElementById('viewInspector').hidden = true;
  const panelsButton = button('Panels', 'view_quilt', () => togglePanelsMenu(), 'wb-tool wb-panels-trigger');
  panelsButton.id = 'workbenchPanelsBtn'; panelsButton.setAttribute('aria-haspopup', 'menu');
  panelsButton.setAttribute('aria-expanded', 'false'); panelsButton.setAttribute('aria-controls', 'workbenchPanelsMenu');
  label(panelsButton, 'Panels');
  const panelsCount = label(panelsButton, '', 'wb-panel-count'); panelsCount.id = 'workbenchPanelsCount';
  panelsButton.setAttribute('aria-describedby', panelsCount.id); panelsButton.append(icon('expand_more')); tools.append(panelsButton);
  const overflowButton = button('More actions', 'keyboard_double_arrow_right', () => toggleOverflow(), 'wb-tool');
  overflowButton.id = 'workbenchOverflowBtn'; overflowButton.hidden = true;
  overflowButton.setAttribute('aria-haspopup', 'menu'); overflowButton.setAttribute('aria-expanded', 'false');
  overflowButton.setAttribute('aria-controls', 'workbenchOverflowMenu'); tools.insertBefore(overflowButton, panelsButton);
  const overflowMenu = document.createElement('div'); overflowMenu.id = 'workbenchOverflowMenu';
  overflowMenu.className = 'vm-popover wb-menu wb-panels-menu'; overflowMenu.hidden = true;
  overflowMenu.setAttribute('role', 'menu'); overflowMenu.setAttribute('aria-labelledby', overflowButton.id); body.append(overflowMenu);
  let overflowSources = [];
  // Keep the real commands and their handlers authoritative. Only their
  // presentation moves into the shared menu shell when icon-only cannot fit.
  function fitTools() {
    const groups = [quickActions, editTools, calculationTools, arrange, focusButton, preferencesButton];
    groups.forEach(group => group.classList.remove('wb-overflowed'));
    bar.classList.remove('wb-icon-tools'); overflowButton.hidden = true;
    const fits = () => tools.scrollWidth <= tools.clientWidth + 1;
    if (!fits()) bar.classList.add('wb-icon-tools');
    const sources = [];
    for (const group of groups) {
      if (fits()) break;
      if (group.hidden) continue;
      sources.push(...(group.matches('button') ? [group] : [...group.children].filter(control => !control.hidden)));
      group.classList.add('wb-overflowed'); overflowButton.hidden = false;
    }
    const changed = sources.length !== overflowSources.length || sources.some((source, i) => source !== overflowSources[i]);
    overflowSources = sources;
    if (changed) {
      closeOverflow(); overflowMenu.replaceChildren();
      for (const source of sources) {
        const name = source.getAttribute('aria-label') || source.getAttribute('data-tooltip') || source.textContent.trim();
        const row = button(name, source.querySelector('.material-symbols-rounded')?.textContent,
          () => { closeOverflow(true); source.click(); }, 'wb-panel-option');
        row.setAttribute('role', 'menuitem'); row.tabIndex = -1; label(row, name); overflowMenu.append(row);
      }
    }
    [...overflowMenu.children].forEach((row, i) => {
      row.disabled = sources[i].disabled;
      for (const attr of ['aria-expanded', 'aria-controls']) {
        if (sources[i].hasAttribute(attr)) row.setAttribute(attr, sources[i].getAttribute(attr)); else row.removeAttribute(attr);
      }
    });
  }
  function closeOverflow(restoreFocus = false) {
    overflowMenu.hidden = true; overflowButton.setAttribute('aria-expanded', 'false');
    if (restoreFocus) overflowButton.focus({ preventScroll: true });
  }
  function toggleOverflow(last = false) {
    if (!overflowMenu.hidden) { closeOverflow(true); return; }
    closePanelsMenu(); closeMenu(); overflowMenu.hidden = false; overflowButton.setAttribute('aria-expanded', 'true');
    const rect = overflowButton.getBoundingClientRect();
    overflowMenu.style.left = Math.max(12, Math.min(innerWidth - overflowMenu.offsetWidth - 12, rect.left)) + 'px';
    overflowMenu.style.top = rect.bottom + 8 + 'px';
    overflowMenu.style.maxHeight = Math.max(80, innerHeight - rect.bottom - 20) + 'px';
    const rows = [...overflowMenu.children].filter(row => !row.disabled); (last ? rows.at(-1) : rows[0])?.focus();
  }
  overflowButton.addEventListener('keydown', event => {
    if (!['ArrowDown', 'ArrowUp'].includes(event.key)) return;
    event.preventDefault(); if (overflowMenu.hidden) toggleOverflow(event.key === 'ArrowUp');
  });
  overflowMenu.addEventListener('keydown', event => {
    event.stopPropagation();
    const rows = [...overflowMenu.children].filter(row => !row.disabled), index = rows.indexOf(document.activeElement);
    if (['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(event.key)) {
      event.preventDefault();
      rows[event.key === 'Home' ? 0 : event.key === 'End' ? rows.length - 1 : (index + (event.key === 'ArrowDown' ? 1 : -1) + rows.length) % rows.length]?.focus();
    } else if (event.key === 'Escape' || event.key === 'Tab') { closeOverflow(true); if (event.key === 'Escape') event.preventDefault(); }
  });
  const actions = document.createElement('div'); actions.className = 'wb-bar-actions'; bar.append(actions);
  const arrange = button('Layout', 'dashboard_customize', () => openArrange(), 'wb-arrange');
  arrange.id = 'workbenchArrange'; arrange.setAttribute('aria-haspopup', 'dialog'); label(arrange, 'Layout');
  const preferencesButton = button('App settings', 'settings', () => openPreferences());
  preferencesButton.id = 'workbenchPreferences'; preferencesButton.setAttribute('aria-haspopup', 'dialog');
  preferencesButton.setAttribute('data-tooltip', 'App settings');
  const focusButton = button('Focus on molecule', 'fullscreen', () => setFocus(!focus));
  focusButton.id = 'workbenchFocus'; const focusLabel = label(focusButton, 'Focus'); actions.append(arrange, focusButton, preferencesButton);
  const utilities = document.getElementById('topRightUtilities'); if (utilities) actions.append(utilities);
  bar.querySelector('#themeToggleInput')?.setAttribute('aria-label', 'Dark mode');
  const sidebarButton = document.getElementById('toolbarShowBtn');
  if (sidebarButton) { sidebarButton.setAttribute('aria-label', 'Show scenes'); bar.prepend(sidebarButton); }
  body.append(bar);

  function dock(place, title) {
    const el = document.createElement('section'); el.className = 'wb-dock wb-dock--' + place;
    el.id = 'workbenchDock' + (place === 'right' ? 'Right' : 'Bottom'); el.setAttribute('aria-label', title); el.hidden = true;
    const tabs = document.createElement('div'); tabs.className = 'wb-tabs wb-dock-tabs'; tabs.setAttribute('role', 'tablist'); tabs.setAttribute('aria-label', title);
    const add = button('Add panel to ' + title.toLowerCase(), 'add', event => togglePanelsMenu(false, event.currentTarget, place), 'wb-dock-action');
    add.setAttribute('aria-haspopup', 'menu'); add.setAttribute('aria-controls', 'workbenchPanelsMenu'); add.setAttribute('aria-expanded', 'false');
    add.setAttribute('data-tooltip', 'Add panel');
    const more = button('Panel options', 'more_horiz', event => {
      const id = tabs.querySelector('[aria-selected="true"]')?.dataset.window;
      if (id) openWindowMenu(byId.get(id), event.currentTarget);
    }, 'wb-dock-action');
    more.setAttribute('aria-haspopup', 'dialog'); more.setAttribute('data-tooltip', 'Panel options');
    const slot = document.createElement('div'); slot.className = 'wb-slot';
    const grip = document.createElement('div'); grip.className = 'wb-resize'; grip.tabIndex = 0;
    grip.setAttribute('role', 'separator'); grip.setAttribute('aria-label', 'Resize ' + title.toLowerCase());
    grip.setAttribute('aria-orientation', place === 'right' ? 'vertical' : 'horizontal');
    grip.setAttribute('aria-valuemin', place === 'right' ? '300' : '180'); grip.setAttribute('aria-valuemax', place === 'right' ? '680' : '480');
    const rail = document.createElement('span'); rail.className = 'wb-dock-rail'; rail.setAttribute('aria-hidden', 'true');
    el.append(tabs, add, more, slot, grip, rail); body.append(el); installResize(grip, place);
    return { el, tabs, add, more, slot, grip, key: '' };
  }
  const docks = { right: dock('right', 'Right dock'), bottom: dock('bottom', 'Bottom dock') };
  const menu = document.createElement('section'); menu.id = 'workbenchMenu'; menu.className = 'vm-popover wb-menu';
  menu.hidden = true; menu.setAttribute('role', 'dialog'); menu.setAttribute('aria-label', 'Workspace options'); body.append(menu);
  const menuMover = global.VibeMolFloatingPanels.register(menu, { label: 'Workspace options', handle: '.wb-menu-title' });
  // VmListPopover is a table/inline editor; this small menu reuses the popover
  // shell with menu keyboard behavior instead of introducing table semantics.
  const panelsMenu = document.createElement('div'); panelsMenu.id = 'workbenchPanelsMenu';
  panelsMenu.className = 'vm-popover wb-menu wb-panels-menu'; panelsMenu.hidden = true;
  panelsMenu.setAttribute('role', 'menu'); panelsMenu.setAttribute('aria-label', panelsButton.ariaLabel); body.append(panelsMenu);
  for (const item of entries) {
    const row = button(item.label, 'check', () => {
      const dockPlace = panelMenuDock;
      closePanelsMenu();
      if (dockPlace) { place(item.id, dockPlace); reveal(item.id); }
      else if (windowStates.get(item.id).open) close(item.id);
      else reveal(item.id);
    }, 'wb-panel-option');
    row.setAttribute('role', 'menuitemcheckbox'); row.dataset.window = item.id; row.tabIndex = -1;
    label(row, item.label); const detail = label(row, '', 'wb-panel-location'); detail.id = 'wb-location-' + item.id;
    row.setAttribute('aria-describedby', detail.id); panelsMenu.append(row); item.menuRow = row; item.menuDetail = detail;
  }
  noPanels.className = 'wb-status'; noPanels.setAttribute('role', 'status');
  noPanels.textContent = 'All available panels are open.'; noPanels.hidden = true; panelsMenu.append(noPanels);
  const snap = document.createElement('div'); snap.className = 'wb-snap'; snap.id = 'workbenchSnap'; snap.hidden = true;
  const snapLabel = label(snap, ''); body.append(snap);

  function available(item) {
    if (item.mode && item.mode !== host.getMode()) return false;
    if (item.id === 'subspacePanel' || item.id === 'figurePanel') return true;
    if (host.getMode() === 'calculations' && ['moldenInspector','trajectoryPanel','vibrationPanel','spinorInfo','measurementsPanel'].includes(item.id)) return false;
    if (item.id === 'measurementsPanel') return host.getMode() !== 'edit';
    return item.id === 'inspector' || (item.entry.buttonEl && !item.entry.buttonEl.hidden);
  }
  function open(item) { return !!item.entry.isOpen(); }
  function isParked(id) { return state.parked.includes(id); }
  function compact() { return focus ? compactBeforeFocus : model.regions({ width: innerWidth, height: innerHeight, sidebar: sidebarWidth() }).compact; }
  function sidebarWidth() { return body.classList.contains('sidebar-collapsed') ? 0 : document.getElementById('toolbar').getBoundingClientRect().right; }
  function effectivePlace(id) { return compact() ? 'bottom' : state.placements[id]; }
  function snapshot() {
    const positions = { ...state.positions };
    for (const item of entries) {
      const point = global.VibeMolFloatingPanels.get(item.root)?.getPosition();
      if (point) positions[item.id] = point;
    }
    return model.normalize({ ...state, positions, open: [...entries.filter(open).map(item => item.id), ...pending] });
  }
  function persist() {
    clearTimeout(saving);
    saving = setTimeout(() => {
      try { localStorage.setItem(storageKey, JSON.stringify({ last: snapshot(), saved })); }
      catch (_) { /* Layout remains usable when browser storage is blocked. */ }
    }, 180);
  }
  function schedule() { if (!scheduled) { scheduled = true; queueMicrotask(sync); } }
  function activate(id) {
    const place = effectivePlace(id);
    if (place === 'right') state.activeRight = id;
    if (place === 'bottom') state.activeBottom = id;
  }
  function reveal(id, takeFocus = true) {
    if (id === 'viewInspector') { focusQuickActions(); return; }
    id = model.resolveId(id);
    const item = byId.get(id); if (!item || !available(item)) return;
    state.parked = state.parked.filter(value => value !== id); pending.delete(id);
    item.entry.setOpen(true); activate(id); sync();
    if (takeFocus) {
      const floating = effectivePlace(id) === 'float';
      const target = floating ? item.header : document.getElementById('wb-tab-' + id);
      if (!floating) target?.parentElement.scrollIntoView({ block: 'nearest', inline: 'nearest' });
      target?.focus({ preventScroll: true });
    }
  }
  function close(id, returnDock) {
    id = model.resolveId(id); pending.delete(id); byId.get(id)?.entry.setOpen(false);
    state.parked = state.parked.filter(value => value !== id); sync();
    const next = returnDock && docks[returnDock].tabs.querySelector('[aria-selected="true"]');
    (next || panelsButton).focus({ preventScroll: true });
  }
  function park(id) {
    id = model.resolveId(id); if (!isParked(id)) state.parked.push(id); closeMenu(); sync(); panelsButton.focus({ preventScroll: true }); }
  function place(id, placement, { drag = false } = {}) {
    id = model.resolveId(id);
    const item = byId.get(id); if (!item) return;
    state.placements[id] = placement; state.parked = state.parked.filter(value => value !== id);
    item.root.removeAttribute('data-wb-placement'); item.root.removeAttribute('data-wb-hidden');
    activate(id); closeMenu(); sync();
    if (placement === 'float' && !drag) {
      const stage = document.getElementById('drop').getBoundingClientRect();
      const mover = global.VibeMolFloatingPanels.get(item.root), point = mover?.getPosition() || state.positions[id];
      mover?.moveTo(point?.left ?? stage.left + 32, point?.top ?? stage.top + 32);
    }
    persist();
  }
  function renderTabs(place, items) {
    const target = docks[place], key = items.map(item => item.id).join('|');
    if (key !== target.key) {
      target.tabs.replaceChildren(); target.key = key;
      for (const item of items) {
        const entry = document.createElement('div'); entry.className = 'wb-dock-tab'; entry.setAttribute('role', 'presentation');
        const grip = document.createElement('span'); grip.className = 'wb-tab-grip'; grip.setAttribute('aria-hidden', 'true');
        grip.setAttribute('data-tooltip', 'Drag to move ' + item.label);
        grip.addEventListener('pointerdown', event => {
          if (compact() || event.button !== 0 || !event.isPrimary) return;
          reveal(item.id, false);
          global.VibeMolFloatingPanels.get(item.root)?.startDrag(event, item.header);
        });
        const tab = button(item.label, null, () => reveal(item.id), 'wb-tab');
        tab.setAttribute('role', 'tab'); tab.dataset.window = item.id; tab.id = 'wb-tab-' + item.id;
        tab.setAttribute('aria-controls', item.panel); label(tab, item.label);
        const closeTab = button('Close ' + item.label, 'close', () => close(item.id, place), 'wb-dock-action wb-tab-close');
        closeTab.setAttribute('data-tooltip', 'Close ' + item.label);
        entry.append(grip, tab, closeTab); target.tabs.append(entry);
      }
    }
    for (const tab of target.tabs.querySelectorAll('[role="tab"]')) {
      const selected = windowStates.get(tab.dataset.window).active; tab.setAttribute('aria-selected', String(selected)); tab.tabIndex = selected ? 0 : -1;
      if (selected) target.more.setAttribute('aria-label', 'Window options for ' + byId.get(tab.dataset.window).label);
    }
  }
  function sync() {
    scheduled = false;
    body.dataset.wbMode = host.getMode();
    const isCompact = compact(); body.dataset.wbCompact = String(isCompact);
    calculationTools.hidden = host.getMode() !== 'calculations';
    editTools.hidden = !['edit','measure'].includes(host.getMode()); clearMeasurements.hidden = host.getMode() !== 'measure';
    for (const control of quickButtons) control.disabled = quickActionsSource.hidden;
    for (const control of editTools.children) control.removeAttribute('aria-pressed');
    for (const control of modeButtons) {
      const checked = control.classList.contains('active');
      control.setAttribute('aria-checked', String(checked)); control.tabIndex = checked ? 0 : -1;
    }
    modes.style.setProperty('--wb-mode-index', modeButtons.findIndex(control => control.classList.contains('active')));
    for (const item of entries) {
      const requested = !host.awaitingRecovery() && pending.has(item.id) && available(item);
      const restoring = requested && !open(item);
      if (requested) { pending.delete(item.id); if (restoring) item.entry.setOpen(true); }
      const isOpen = open(item);
      if (isOpen && !previousOpen.has(item.id) && !restoring) activate(item.id);
      if (isOpen) previousOpen.add(item.id); else { previousOpen.delete(item.id); if (!pending.has(item.id)) state.parked = state.parked.filter(id => id !== item.id); }
    }
    const placementFor = id => isCompact ? 'bottom' : state.placements[id];
    // Recovery delays restoring saved windows above, not windows opened for the
    // current workspace. A pending recovery choice must not hide live panels.
    const live = entries.filter(item => open(item) && available(item) && !isParked(item.id));
    const right = live.filter(item => placementFor(item.id) === 'right');
    const bottom = live.filter(item => placementFor(item.id) === 'bottom');
    // Keep a suspended inspector's preferred tab so it returns with its mode.
    for (const [key, items] of [['activeRight', right], ['activeBottom', bottom]]) {
      const selected = byId.get(state[key]);
      if (!selected || (!open(selected) && !pending.has(selected.id))) state[key] = items[0]?.id || null;
    }
    const activeRight = right.some(item => item.id === state.activeRight) ? state.activeRight : right[0]?.id;
    const activeBottom = bottom.some(item => item.id === state.activeBottom) ? state.activeBottom : bottom[0]?.id;
    // Derive one presentation record from the existing window host and layout.
    // Inactive dock tabs stay open. Minimizing removes a panel from the workspace
    // until its unchecked menu row restores it; the underlying inspector is retained.
    windowStates = new Map(entries.map(item => {
      const placement = placementFor(item.id), isOpen = open(item) && !isParked(item.id);
      return [item.id, { open: isOpen, dock: placement === 'float' ? null : placement,
        active: isOpen && available(item) && (placement === 'float' || item.id === (placement === 'right' ? activeRight : activeBottom)) }];
    }));
    subspaceButton.setAttribute('aria-expanded', String(windowStates.get('subspacePanel').active && !focus));
    for (const [id, control] of editPanelButtons) {
      control.setAttribute('aria-expanded', String(windowStates.get(id).active && !focus));
      if (placementFor(id) === 'float') control.setAttribute('aria-haspopup', 'dialog');
      else control.removeAttribute('aria-haspopup');
    }
    const regions = model.regions({ width: innerWidth, height: innerHeight, sidebar: sidebarWidth(), right: !!right.length,
      bottom: !!bottom.length, rightWidth: state.rightWidth, bottomHeight: state.bottomHeight, focus, top: bar.getBoundingClientRect().height });
    const key = JSON.stringify(regions);
    body.style.setProperty('--wb-left', regions.left + 'px'); body.style.setProperty('--wb-right', regions.right + 'px'); body.style.setProperty('--wb-bottom', regions.bottom + 'px');
    body.style.setProperty('--wb-top', regions.top + 'px');
    docks.right.el.hidden = !regions.right; docks.bottom.el.hidden = !regions.bottom;
    renderTabs('right', right); renderTabs('bottom', bottom);
    for (const item of entries) {
      const placement = placementFor(item.id), isOpen = open(item);
      const hidden = !windowStates.get(item.id).active || focus;
      item.root.dataset.wbHidden = String(hidden); item.root.dataset.wbPlacement = placement;
      item.root.toggleAttribute('data-vm-floating-docked', placement !== 'float');
      item.root.toggleAttribute('data-vm-floating-drag-disabled', isCompact);
      const handle = item.header;
      if (handle) {
        const floating = placement === 'float';
        handle.tabIndex = floating ? 0 : -1;
        handle.setAttribute('aria-label', floating ? 'Move ' + item.label : item.label + ' controls');
        if (floating) handle.setAttribute('data-tooltip', 'Drag to move. Release near the right or bottom edge to dock.');
        else handle.removeAttribute('data-tooltip');
      }
      if (placement !== 'float') {
        item.root.setAttribute('role', 'tabpanel'); item.root.setAttribute('aria-labelledby', 'wb-tab-' + item.id);
      } else {
        if (item.role) item.root.setAttribute('role', item.role); else item.root.removeAttribute('role');
        if (item.labelledBy) item.root.setAttribute('aria-labelledby', item.labelledBy); else item.root.removeAttribute('aria-labelledby');
      }
      if (isOpen && placement === 'float' && restorePositions.has(item.id)) {
        const point = state.positions[item.id];
        global.VibeMolFloatingPanels.get(item.root)?.moveTo(point.left, point.top); restorePositions.delete(item.id);
      }
      if (isOpen && available(item) && placement !== 'float') {
        const box = docks[placement].slot.getBoundingClientRect();
        for (const [name, value] of Object.entries({ left: box.left, top: box.top, width: box.width, height: box.height })) item.root.style.setProperty('--wb-panel-' + name, value + 'px');
      }
    }
    docks.right.grip.setAttribute('aria-valuenow', String(Math.round(regions.right)));
    docks.bottom.grip.setAttribute('aria-valuenow', String(Math.round(regions.bottom)));
    syncPanelsMenu();
    fitTools();
    if (key !== lastRegionKey) { lastRegionKey = key; host.resize(); }
    persist();
  }

  function panelRows() {
    return [...panelsMenu.querySelectorAll('button[role^="menuitem"]')].filter(row => !row.hidden);
  }
  function focusPanelRow(row) {
    for (const option of panelRows()) option.tabIndex = option === row ? 0 : -1;
    row?.focus({ preventScroll: true }); row?.scrollIntoView({ block: 'nearest' });
  }
  function syncResultsMenuItem() {
    const resultsSource = document.getElementById('resultsPanelBtn');
    const existing = panelsMenu.querySelector('[data-window="resultsPanel"]');
    if (!resultsSource || resultsSource.hidden || panelMenuDock) {
      existing?.remove();
      return false;
    }
    const open = document.getElementById('resultsPanel').classList.contains('open');
    const row = existing || button('Results', 'check', () => {
      closePanelsMenu(true);
      resultsSource.click();
    }, 'wb-panel-option');
    if (!existing) {
      row.dataset.window = 'resultsPanel'; row.tabIndex = -1;
      row.setAttribute('role', 'menuitemcheckbox');
      label(row, 'Results');
      noPanels.before(row);
    }
    row.setAttribute('aria-checked', String(open));
    return open;
  }
  function syncPanelsMenu() {
    let count = 0;
    for (const item of entries) {
      const value = windowStates.get(item.id), visible = available(item);
      item.menuRow.hidden = !visible || !!(panelMenuDock && value.open);
      item.menuRow.setAttribute('role', panelMenuDock ? 'menuitem' : 'menuitemcheckbox');
      if (panelMenuDock) item.menuRow.removeAttribute('aria-checked');
      else item.menuRow.setAttribute('aria-checked', String(value.open));
      item.menuDetail.textContent = value.open ? '· ' + (value.dock === 'right' ? 'Right' : value.dock === 'bottom' ? 'Bottom' : 'Floating')
        : isParked(item.id) ? '· Minimized' : '';
      if (visible && value.open) count++;
    }
    if (syncResultsMenuItem()) count++;
    panelsCount.textContent = count; panelsCount.hidden = !count;
    panelsCount.setAttribute('aria-label', count + (count === 1 ? ' panel open' : ' panels open'));
    noPanels.hidden = !panelMenuDock || !!panelRows().length;
    if (!panelsMenu.hidden && document.activeElement?.hidden && panelsMenu.contains(document.activeElement)) focusPanelRow(panelRows()[0]);
  }
  function closePanelsMenu(restoreFocus = false) {
    const anchor = panelMenuAnchor;
    panelsMenu.hidden = true; anchor?.setAttribute('aria-expanded', 'false');
    panelMenuAnchor = null; panelMenuDock = null;
    if (restoreFocus) anchor?.focus({ preventScroll: true });
  }
  function togglePanelsMenu(last = false, anchor = panelsButton, dockPlace = null) {
    const toggling = !panelsMenu.hidden && panelMenuAnchor === anchor;
    closePanelsMenu(toggling);
    if (toggling) return;
    closeOverflow(); closeMenu(); panelMenuAnchor = anchor; panelMenuDock = dockPlace;
    panelsMenu.setAttribute('aria-label', anchor.ariaLabel);
    syncPanelsMenu(); panelsMenu.hidden = false; anchor.setAttribute('aria-expanded', 'true');
    const trigger = anchor.getBoundingClientRect();
    panelsMenu.style.left = Math.max(12, Math.min(innerWidth - panelsMenu.offsetWidth - 12, trigger.left)) + 'px';
    const below = innerHeight - trigger.bottom - 20;
    const above = dockPlace && below < Math.min(panelsMenu.scrollHeight, trigger.top - 20);
    panelsMenu.style.maxHeight = Math.max(80, above ? trigger.top - 20 : below) + 'px';
    panelsMenu.style.top = (above ? trigger.top - panelsMenu.offsetHeight - 8 : trigger.bottom + 8) + 'px';
    const rows = panelRows(); focusPanelRow(last ? rows[rows.length - 1] : rows[0]);
  }
  function closeMenu(restoreFocus = false) {
    menu.hidden = true; menu.setAttribute('aria-hidden', 'true');
    if (menuReturn && menuReturn !== arrange) menuReturn.setAttribute('aria-expanded', 'false');
    if (restoreFocus) (menuReturn?.classList.contains('wb-overflowed') ? overflowButton : menuReturn)?.focus({ preventScroll: true });
  }
  function startMenu(trigger, title) {
    closePanelsMenu(); closeMenu(); menuReturn = trigger;
    menu.setAttribute('aria-label', title);
    if (trigger !== arrange) trigger.setAttribute('aria-expanded', 'true'); menu.replaceChildren();
    const heading = document.createElement('div'); heading.className = 'wb-menu-title'; heading.textContent = title; menu.append(heading);
    menu.hidden = false; menu.setAttribute('aria-hidden', 'false'); menuMover.reset();
    const box = (trigger.classList.contains('wb-overflowed') ? overflowButton : trigger).getBoundingClientRect();
    menu.style.left = Math.max(12, Math.min(innerWidth - 292, box.right - 280)) + 'px'; menu.style.top = Math.min(innerHeight - 300, box.bottom + 8) + 'px';
  }
  function menuAction(text, symbol, action, detail = '') {
    const actionButton = button(text, symbol, action); const content = label(actionButton, text);
    if (detail) { const sub = document.createElement('small'); sub.textContent = detail; content.append(sub); }
    menu.append(actionButton); return actionButton;
  }
  function finishMenu() {
    const box = menu.getBoundingClientRect(); menuMover.moveTo(box.left, box.top);
    menu.querySelector('button:not(:disabled)')?.focus();
  }
  function openWindowMenu(item, trigger) {
    if (!menu.hidden && menuReturn === trigger) { closeMenu(true); return; }
    startMenu(trigger, item.label);
    for (const [placement, name, symbol] of [['right', 'Dock right', 'dock_to_right'], ['bottom', 'Dock below', 'dock_to_bottom'], ['float', 'Float window', 'picture_in_picture_alt']]) {
      const action = menuAction(name, symbol, () => place(item.id, placement)); action.dataset.placement = placement;
      action.disabled = compact() && placement !== 'bottom';
    }
    menu.append(document.createElement('hr'));
    menuAction('Minimize to Panels menu', 'minimize', () => park(item.id));
    menuAction('Close window', 'close', () => { closeMenu(); close(item.id); });
    finishMenu();
  }
  function applyLayout(layout) {
    if (focus) setFocus(false);
    for (const item of entries) { item.entry.setOpen(false); global.VibeMolFloatingPanels.get(item.root)?.reset(); }
    state = model.normalize(layout); pending.clear(); state.open.forEach(id => pending.add(id));
    restorePositions.clear(); Object.keys(state.positions).forEach(id => restorePositions.add(id));
    previousOpen.clear(); closeMenu(); sync();
  }
  function preset(name) {
    const next = model.normalize();
    if (name === 'analyze') {
      next.open = ['moldenInspector', 'viewPanel'].filter(id => available(byId.get(id))).slice(0, 1);
      const table = ['vibrationPanel', 'trajectoryPanel', 'coordsPanel'].find(id => available(byId.get(id)));
      if (table) { next.open.push(table); next.placements[table] = 'right'; next.activeRight = table; }
      next.rightWidth = 340;
    }
    if (name === 'style') { next.open = ['inspector']; host.properties.setTab('look'); next.rightWidth = 560; }
    if (name === 'explore' && available(byId.get('moldenInspector'))) next.open = ['moldenInspector'];
    applyLayout(next);
  }
  function openArrange() {
    if (!menu.hidden && menuReturn === arrange) { closeMenu(true); return; }
    startMenu(arrange, 'Arrange your workspace');
    menuAction('Explore', 'deployed_code', () => preset('explore'), 'Keep the molecule in view');
    menuAction('Analyze', 'view_quilt', () => preset('analyze'), 'Inspect data alongside the molecule');
    menuAction('Presentation', 'palette', () => preset('style'), 'Edit the look alongside the molecule');
    if (saved.length) {
      menu.append(document.createElement('hr'));
      for (const item of saved) menuAction(item.name, 'bookmark', () => applyLayout(item.layout));
    }
    menu.append(document.createElement('hr'));
    const form = document.createElement('form'); form.className = 'wb-save';
    const input = document.createElement('input'); input.type = 'text'; input.placeholder = 'Name this workspace'; input.setAttribute('aria-label', 'Workspace name'); input.maxLength = 48; input.required = true;
    const save = button('Save workspace', 'bookmark_add', () => {}); save.type = 'submit';
    const status = document.createElement('div'); status.className = 'wb-status'; status.setAttribute('role', 'status');
    form.append(input, save); menu.append(form, status);
    form.addEventListener('submit', event => {
      event.preventDefault(); const name = input.value.trim(); if (!name) return;
      saved = saved.filter(item => item.name !== name); saved.push({ name, layout: snapshot() }); saved = saved.slice(-8);
      try { localStorage.setItem(storageKey, JSON.stringify({ last: snapshot(), saved })); status.textContent = 'Workspace saved in this browser.'; }
      catch (_) { status.textContent = 'Browser storage is unavailable. This layout is kept for this tab.'; }
    });
    menuAction('Reset window positions', 'restart_alt', () => {
      for (const item of entries) global.VibeMolFloatingPanels.get(item.root)?.reset();
      preset('explore');
    });
    finishMenu();
  }
  function openPreferences() {
    if (!menu.hidden && menuReturn === preferencesButton) { closeMenu(true); return; }
    startMenu(preferencesButton, 'App settings');
    menu.append(host.properties.preferences);
    const note = document.createElement('p'); note.className = 'vm-helper-text';
    note.textContent = 'Theme and typeface are browser preferences, independent of molecules, looks, and workspace layouts.';
    menu.append(note, document.createElement('hr'));
    menuAction('Download preset', 'tune', () => {
      closeMenu();
      global.VibeMolPreset.download();
    }, 'Save the current visualization settings as JSON');
    const resetStatus = document.createElement('div');
    resetStatus.className = 'wb-status';
    resetStatus.setAttribute('role', 'status');
    menuAction('Reset all options', 'restart_alt', () => {
      if (!global.confirm('Reset the theme, typeface, visualization settings, and window layout? Loaded files, measurements, and your saved looks, materials, and layouts will be kept.')) return;
      try {
        host.properties.resetOptions();
      } catch (error) {
        resetStatus.textContent = error.message;
        return;
      }
      host.properties.setTab('object');
      preset('explore');
      host.setSidebarCollapsed(innerWidth < 760);
      closeMenu(true);
    }, 'Restore the app defaults');
    menu.append(resetStatus);
    finishMenu();
  }
  function setFocus(value) {
    const next = !!value; if (focus === next) return;
    if (next) compactBeforeFocus = compact();
    closePanelsMenu(); closeMenu(); focus = next; body.dataset.wbFocus = String(focus);
    if (focus) { sidebarBeforeFocus = body.classList.contains('sidebar-collapsed'); host.setSidebarCollapsed(true); }
    else host.setSidebarCollapsed(sidebarBeforeFocus);
    focusLabel.textContent = focus ? 'Back to workspace' : 'Focus';
    focusButton.setAttribute('aria-label', focus ? 'Return to workspace' : 'Focus on molecule'); sync();
  }
  function focusQuickActions() {
    if (quickActionsSource.hidden) return;
    setFocus(false);
    const index = overflowSources.indexOf(quickButtons[0]);
    if (index >= 0) { if (overflowMenu.hidden) toggleOverflow(); overflowMenu.children[index]?.focus({ preventScroll: true }); }
    else quickButtons[0]?.focus({ preventScroll: true });
  }
  function installResize(grip, placement) {
    let gesture = null;
    const set = value => { state[placement === 'right' ? 'rightWidth' : 'bottomHeight'] = Math.max(placement === 'right' ? 300 : 180, Math.min(placement === 'right' ? 680 : 480, value)); sync(); };
    grip.addEventListener('pointerdown', event => {
      if (event.button !== 0) return;
      gesture = { id: event.pointerId, start: placement === 'right' ? event.clientX : event.clientY, size: placement === 'right' ? state.rightWidth : state.bottomHeight };
      grip.setPointerCapture(event.pointerId); event.preventDefault(); event.stopPropagation();
    });
    grip.addEventListener('pointermove', event => { if (gesture?.id === event.pointerId) { set(gesture.size + gesture.start - (placement === 'right' ? event.clientX : event.clientY)); event.stopPropagation(); } });
    for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) grip.addEventListener(type, () => { gesture = null; });
    grip.addEventListener('keydown', event => {
      const direction = placement === 'right' ? { ArrowLeft: 1, ArrowRight: -1 } : { ArrowUp: 1, ArrowDown: -1 };
      if (direction[event.key]) { set((placement === 'right' ? state.rightWidth : state.bottomHeight) + direction[event.key] * (event.shiftKey ? 1 : 10)); event.preventDefault(); event.stopPropagation(); }
    });
  }
  for (const item of entries) {
    item.role = item.root.getAttribute('role'); item.labelledBy = item.root.getAttribute('aria-labelledby');
    item.root.dataset.wbPanel = item.id;
    const header = item.header = item.root.querySelector('[data-vm-drag-handle]');
    if (item.mode === 'edit') {
      item.role = 'dialog'; item.root.setAttribute('aria-label', item.label);
      if (item.id === 'symmetryPanel') {
        // Keep the existing drag handle, with the scientific summary in the
        // scrolling body and the window controls always within reach.
        document.getElementById('editSymmetryHeader').prepend(document.getElementById('editSymmetryTargetSummary'));
        item.root.prepend(header);
      }
      if (header) { header.textContent = ''; label(header, item.label, 'wb-window-title'); }
      const closeButton = button('Close ' + item.label, 'close', () => close(item.id), 'wb-window-close');
      header?.append(closeButton);
    }
    header?.classList.add('wb-window-header');
    header?.querySelectorAll('button.secondary').forEach(control => control.classList.add('vm-btn', 'vm-btn--ghost'));
    const windowMenu = button('Window options for ' + item.label, 'more_horiz', () => openWindowMenu(item, windowMenu), 'wb-window-menu');
    windowMenu.setAttribute('aria-haspopup', 'dialog'); windowMenu.setAttribute('data-tooltip', 'Dock, float, or minimize');
    const actionGroup = header?.querySelector('.vm-list-popover__actions, .motionPanelHeaderActions, .vm-popover__actions, .actions');
    const closeSelector = 'button:is(.wb-window-close, .motionPanelClose, [aria-label="Close"], [aria-label^="Close "])';
    for (const control of header?.querySelectorAll(closeSelector) || []) control.classList.add('wb-panel-chrome');
    if (header?.querySelector('button:not(.wb-panel-chrome), input, select')) header.classList.add('wb-panel-toolbar');
    (actionGroup || header)?.append(windowMenu);
    windowMenu.classList.add('wb-panel-chrome');
    header?.setAttribute('data-tooltip', 'Drag to move. Release near the right or bottom edge to dock. Use window options for other placements.');
    const observer = new MutationObserver(schedule);
    observer.observe(item.root, { attributes: true, attributeFilter: ['class', 'aria-hidden'] });
    if (item.entry.buttonEl) observer.observe(item.entry.buttonEl, { attributes: true, attributeFilter: ['hidden'] });
  }
  document.querySelector('#sidePanel > header > h2').textContent = 'Camera';
  const editObserver = new MutationObserver(schedule);
  editObserver.observe(document.getElementById('editToolStrip'), { childList: true, subtree: true, characterData: true,
    attributes: true, attributeFilter: ['hidden', 'aria-checked'] });
  document.fonts?.ready.then(schedule);
  for (const control of editTools.children) if (control !== clearMeasurements) editObserver.observe(control, { attributes: true, attributeFilter: ['hidden', 'class'] });
  editObserver.observe(document.getElementById('editAdaptiveAddAtomPopover'), { attributes: true, attributeFilter: ['aria-hidden'] });
  modes.addEventListener('keydown', event => {
    if (event.altKey || event.ctrlKey || event.metaKey) return;
    const index = modeButtons.indexOf(event.target);
    if (index < 0 || !['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'Home', 'End'].includes(event.key)) return;
    const next = event.key === 'Home' ? 0 : event.key === 'End' ? modeButtons.length - 1 : (index + (['ArrowRight', 'ArrowDown'].includes(event.key) ? 1 : -1) + modeButtons.length) % modeButtons.length;
    event.preventDefault(); event.stopPropagation(); modeButtons[next].click(); modeButtons[next].focus();
  });
  const sidebarObserver = new MutationObserver(schedule); sidebarObserver.observe(body, { attributes: true, attributeFilter: ['class'] });
  const modeObserver = new MutationObserver(schedule); modeObserver.observe(document.getElementById('displayWindowAdaptiveMenu'), { attributes: true, attributeFilter: ['data-mode'] });
  modeObserver.observe(document.getElementById('resultsPanelBtn'), { attributes: true, attributeFilter: ['hidden'] });
  modeObserver.observe(document.getElementById('resultsPanel'), { attributes: true, attributeFilter: ['class'] });
  modeObserver.observe(quickActionsSource, { attributes: true, attributeFilter: ['hidden'] });
  // Width changes may move commands between the bar and its overflow menu.
  let barResizeFrame = 0;
  const barObserver = global.ResizeObserver && new global.ResizeObserver(() => {
    if (!barResizeFrame) barResizeFrame = requestAnimationFrame(() => { barResizeFrame = 0; schedule(); });
  });
  barObserver?.observe(bar);
  for (const target of Object.values(docks)) target.tabs.addEventListener('keydown', event => {
    const tabs = [...target.tabs.querySelectorAll('[role="tab"]')], index = tabs.indexOf(event.target);
    if (index < 0 || !['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
    const next = event.key === 'Home' ? 0 : event.key === 'End' ? tabs.length - 1 : (index + (event.key === 'ArrowRight' ? 1 : -1) + tabs.length) % tabs.length;
    reveal(tabs[next].dataset.window, false);
    tabs[next].parentElement.scrollIntoView({ block: 'nearest', inline: 'nearest' });
    tabs[next].focus({ preventScroll: true }); event.preventDefault(); event.stopPropagation();
  });
  for (const [anchor, place] of [[panelsButton, null], ...Object.entries(docks).map(([place, target]) => [target.add, place])]) {
    anchor.addEventListener('keydown', event => {
      if (!['ArrowDown', 'ArrowUp'].includes(event.key)) return;
      event.preventDefault(); event.stopPropagation();
      if (panelsMenu.hidden) togglePanelsMenu(event.key === 'ArrowUp', anchor, place);
    });
  }
  let menuSearch = '', menuSearchTime = 0;
  panelsMenu.addEventListener('keydown', event => {
    event.stopPropagation();
    const rows = panelRows(), index = rows.indexOf(document.activeElement);
    if (['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(event.key)) {
      const next = event.key === 'Home' ? 0 : event.key === 'End' ? rows.length - 1 : (index + (event.key === 'ArrowDown' ? 1 : -1) + rows.length) % rows.length;
      event.preventDefault(); focusPanelRow(rows[next]);
    } else if (event.key === 'Tab') closePanelsMenu(true);
    else if (event.key.length === 1 && event.key !== ' ' && !event.ctrlKey && !event.metaKey && !event.altKey) {
      const now = performance.now(), char = event.key.toLowerCase();
      menuSearch = now - menuSearchTime > 700 || menuSearch === char ? char : menuSearch + char; menuSearchTime = now;
      const candidates = [...rows.slice(index + 1), ...rows.slice(0, index + 1)];
      const match = candidates.find(row => row.getAttribute('aria-label').toLowerCase().startsWith(menuSearch));
      if (match) focusPanelRow(match); event.preventDefault();
    }
  });
  panelsMenu.addEventListener('focusout', event => {
    if (event.relatedTarget && !panelsMenu.contains(event.relatedTarget) && event.relatedTarget !== panelMenuAnchor) closePanelsMenu();
  });
  document.addEventListener('pointerdown', event => {
    if (!overflowMenu.hidden && !overflowMenu.contains(event.target) && !overflowButton.contains(event.target)) closeOverflow();
    if (!menu.hidden && !menu.contains(event.target) && !menuReturn?.contains(event.target)) closeMenu();
    if (!panelsMenu.hidden && !panelsMenu.contains(event.target) && !panelMenuAnchor.contains(event.target)) closePanelsMenu();
  });
  document.addEventListener('vm-escape-offers', event => {
    const context = event.detail;
    context.offer('menu.overflow', !overflowMenu.hidden, () => { closeOverflow(true); });
    context.offer('menu.panels', !panelsMenu.hidden, () => { closePanelsMenu(true); });
    context.offer('menu.window-options', !menu.hidden, () => { closeMenu(true); });
    context.offer('focus.exit', focus, () => { setFocus(false); focusButton.focus(); });
    const id = context.target?.closest('[data-wb-panel]')?.dataset.wbPanel;
    const item = byId.get(id);
    const applicable = !!item && open(item) && item.root.getClientRects().length > 0;
    context.offer('panel.workbench', applicable, () => { close(id); });
  });
  menu.addEventListener('keydown', event => event.stopPropagation());
  document.addEventListener('vm-floating-drag', event => {
    const id = event.target.dataset.wbPanel; if (!byId.has(id) || compact()) return;
    const { phase, x, y } = event.detail;
    if (phase === 'start') { draggingId = id; place(id, 'float', { drag: true }); }
    if (phase === 'move') {
      snapPlace = x > innerWidth - 64 ? 'right' : y > innerHeight - 64 ? 'bottom' : null;
      snap.hidden = !snapPlace;
      if (snapPlace) {
        const region = model.regions({ width: innerWidth, height: innerHeight, sidebar: sidebarWidth(), right: snapPlace === 'right', bottom: snapPlace === 'bottom', rightWidth: state.rightWidth, bottomHeight: state.bottomHeight, top: bar.getBoundingClientRect().height });
        const left = snapPlace === 'right' ? innerWidth - region.right : region.left;
        const top = snapPlace === 'right' ? region.top : innerHeight - region.bottom;
        Object.assign(snap.style, { left: left + 'px', top: top + 'px', width: (innerWidth - left) + 'px', height: (innerHeight - top) + 'px' });
        snapLabel.textContent = 'Release to dock ' + (snapPlace === 'right' ? 'right' : 'below');
      }
    }
    if (phase === 'end' || phase === 'cancel') {
      const target = snapPlace; snap.hidden = true; snapPlace = null; draggingId = null;
      if (target && phase === 'end') place(id, target); else persist();
    }
  });
  global.addEventListener('resize', () => {
    const nextNarrow = innerWidth < 760; if (nextNarrow && !narrow) host.setSidebarCollapsed(true); narrow = nextNarrow;
    closePanelsMenu(); closeMenu(); sync();
  });
  global.VibeMolWorkbench = Object.freeze({
    beforeModeChange: () => {
      closePanelsMenu(); closeMenu();
    },
    afterModeChange: sync, refresh: schedule,
    manages: id => byId.has(model.resolveId(id)),
    isDocked: id => byId.has(model.resolveId(id)) && effectivePlace(model.resolveId(id)) !== 'float',
    restoreIfHidden: id => { id = model.resolveId(id); const item = byId.get(id); if (item && open(item) && item.root.dataset.wbHidden === 'true' && !focus) { reveal(id); return true; } return false; },
    open: reveal, close, place, park, setFocus, focusQuickActions, applyLayout, preset,
    snapshot: () => ({ ...snapshot(), focus, compact: compact(), draggingId }),
  });
  sync();
  if (params.get('workspaceDemo') === '1' && !global.VibeMolTesting.getSceneGraphSnapshot().scenes.length) {
    fetch(window.VibeMolAssets.url('assets/data/methane/canonical_4.cube')).then(response => { if (!response.ok) throw new Error('Demo file unavailable'); return response.text(); })
      .then(text => global.VibeMolEmbed.loadFiles([{ name: 'Methane · orbital.cube', text }], { clearFirst: false }))
      .then(result => {
        if (!result.ok) throw new Error('Demo import failed');
        global.VibeMolAppearanceLooks.apply('classic'); preset('style'); reveal('coordsPanel', false);
      })
      .catch(error => { brand.title = error.message; });
  }
})(window);
