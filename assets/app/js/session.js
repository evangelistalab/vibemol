(function (global) {
  'use strict';

  const FORMAT = global.VibeMolSessionFormat;
  const VOLUME_FIELDS = ['title', 'comment', 'natoms', 'units', 'kind', 'origin', 'axes', 'nxyz', 'atoms',
    'bonds', 'annotations', 'results', 'fragmentOps', 'xyzVectors', 'arrows', 'vectorDisplay', 'isoHint', 'data', 'isTwoComponent', 'alphaRe', 'alphaIm', 'betaRe', 'betaIm'];
  const RECORD_FIELDS = ['moldenMoIndex', 'moldenGridStepAng', 'moldenGridPaddingAng',
    'calculations', 'measurements', 'measurementLabelOffsets', 'pubchemMeta', '_sceneGraphHasOrbitalsGroup', '_sceneGraphLayerState', '_moldenSceneGraphLayerStateByMo'];
  const SCENE_FIELDS = ['id', 'name', 'visible', 'expanded', 'sceneKey', 'sourceFile', 'kind', 'meta',
    'moleculeLayerId', 'orbitalsGroupId', 'measurementsGroupId', 'activeLayerId'];
  const LAYER_FIELDS = ['id', 'sceneId', 'parentId', 'kind', 'name', 'visible', 'expanded', 'labelId',
    'moldenMoIndex', 'isSceneGraphDuplicate', 'atomCount', 'operation', 'inputs', 'nameUserEdited', 'cubeDataValid', 'moleculeDisplay', 'sceneLook'];
  const VIBRATION_FIELDS = ['kind', 'sourceName', 'units', 'atomCount', 'atomSymbols', 'modes',
    'modeIndex', 'amplitude', 'speed', 'phase', 'equilibrium', 'showArrows'];
  const disabledVibrations = new WeakMap();

  function pick(value, keys) {
    const out = {};
    for (const key of keys) if (value && value[key] !== undefined) out[key] = value[key];
    return out;
  }

  function normalizeRecordSurfaceState(recordState) {
    const out = { ...recordState };
    const normalize = state => {
      if (!state || typeof state !== 'object') return state;
      const appearance = global.VibeMolSceneGraph.createCubeAppearance(state);
      return { ...state, ...pick(appearance, ['colorScheme', 'posColor', 'negColor']) };
    };
    if (out._sceneGraphLayerState) out._sceneGraphLayerState = normalize(out._sceneGraphLayerState);
    if (out._moldenSceneGraphLayerStateByMo) out._moldenSceneGraphLayerStateByMo = Object.fromEntries(
      Object.entries(out._moldenSceneGraphLayerStateByMo).map(([index, state]) => [index, normalize(state)]));
    return out;
  }

  function captureVibration(vibration) {
    const captured = pick(vibration, VIBRATION_FIELDS);
    if (captured.showArrows !== true) delete captured.showArrows;
    return captured;
  }

  function captureVolume(vol, copies = new WeakMap()) {
    const out = pick(vol, VOLUME_FIELDS);
    out.natoms = vol.atoms.length;
    out.units = vol.units || 'bohr';
    out.bonds = vol.bonds || [];
    if (vol.isTwoComponent) out.data = vol.alphaRe;
    if (vol.trajectory) {
      out.trajectory = Object.assign(pick(vol.trajectory, ['frames', 'comments', 'fps', 'loop', 'syncEnabled']), {
        frameIndex: vol.trajectory.currentFrame ?? vol.trajectory.frameIndex ?? 0,
        fps: vol.trajectory.fps || 12,
        playing: false,
      });
    }
    if (vol.vibration) out.vibration = captureVibration(vol.vibration);
    else if (disabledVibrations.has(vol)) out.disabledVibration = disabledVibrations.get(vol);
    const resultsV2 = out.results?.version === 2;
    if (resultsV2) copies.set(out.results, structuredClone(out.results));
    if (vol.kind === 'molden') {
      if (!resultsV2) out.molden = pick(vol.molden, ['atomUnit', 'angularFlags', 'basis', 'basisCount', 'moCount', 'mos']);
      // The selected orbital's compatibility grid is a disposable cache.
      Object.assign(out, { data: new Float32Array(0), nxyz: [0, 0, 0], origin: [0, 0, 0], axes: [[1, 0, 0], [0, 1, 0], [0, 0, 1]] });
    }
    // Retained-session-capture case: do not rely on encode copying before its
    // first await. Capture itself owns numeric arrays, frame containers and
    // basis metadata, even if a caller holds it while live state changes.
    return global.VibeMolStructureCore.cloneStructuredData(out, copies);
  }

  function activeContext(graph) {
    const state = graph.getState(), scenes = graph.getScenes();
    let scene = scenes.find(s => s.id === state.focusedSceneId) || scenes.find(s => s.id === state.activeSceneId);
    if (!scene || scene.visible === false) scene = scenes.find(s => s.id === state.activeSceneId && s.visible !== false)
      || scenes.find(s => s.visible !== false) || scene || scenes[0];
    const layer = scene?.layers.find(l => l.id === state.activeLayerId) || scene?.layers.find(l => l.id === scene.activeLayerId)
      || scene?.layers.find(l => l.kind === 'molecule');
    return { scene, layer, record: layer?.record || scene?.moleculeRecord || null };
  }
  function sessionName(graph) {
    const scenes = graph.getScenes(), active = activeContext(graph).scene;
    return scenes.length > 1 ? `${scenes.length} scenes · ${active?.name || 'workspace'}` : active?.name || 'VibeMol session';
  }
  function snapshotName(text) {
    // Read only metadata: opening and validating the numeric data still requires consent.
    try {
      const snapshot = JSON.parse(text), state = snapshot.graph;
      if (snapshot.kind !== FORMAT.KIND || !Array.isArray(state?.scenes) || !state.scenes.length) return null;
      return sessionName({ getState: () => state, getScenes: () => state.scenes });
    } catch (_) { return null; }
  }
  // Keep the colour envelope readable by all 0.12 clients. Never modify
  // the live Structure, whose history and renderer share a single sceneLook.
  function captureSceneLook(out) {
    if (!out.sceneLook) return;
    const { styleRef, settings } = out.sceneLook;
    const rendering = settings['appearance.rendering'];
    const style = pick(settings, ['molecule.style', 'molecule.atomRadiusScale', 'molecule.bondRadiusScale', 'surface.opacity',
      'surface.colorScheme', 'surface.posColor', 'surface.negColor']);
    if (styleRef) style['appearance.rendering'] = pick(rendering, ['geometry', 'material', 'effects', 'surfaceMaterial']);
    if (Object.keys(style).length) {
      out.sceneStyle = styleRef ? { styleRef, settings: style } : { settings: style };
      const colors = { ...settings };
      for (const key of Object.keys(style)) delete colors[key];
      if (rendering?.coloring) colors['appearance.rendering'] = { coloring: rendering.coloring };
      out.sceneLook = { ...out.sceneLook, settings: colors };
      delete out.sceneLook.styleRef;
    }
    if (!out.sceneLook.colorsRef && !Object.keys(out.sceneLook.settings).length) delete out.sceneLook;
  }

  function capture({ graph, sources, records, activeRecord, preset, view, appVersion }) {
    const volumeCopies = new WeakMap();
    const scenes = graph.getScenes();
    const recordsToSave = new Set(records);
    for (const scene of scenes) {
      if (scene.moleculeRecord) recordsToSave.add(scene.moleculeRecord);
      for (const layer of scene.layers) if (layer.record) recordsToSave.add(layer.record);
    }
    const ids = new Map();
    const entries = [];
    const sceneKeys = new Set(scenes.map(scene => scene.sceneKey));
    for (const record of recordsToSave) {
      const source = sources.register(record);
      ids.set(record, source.id);
      // An orphaned source belongs to a surviving scene for legacy record access,
      // while its source ID and the graph's actual layer membership stay intact.
      const owner = scenes.find(scene => scene.moleculeRecord === record || scene.layers.some(layer => layer.record === record));
      const sceneKey = sceneKeys.has(record._sceneGraphSceneKey) ? record._sceneGraphSceneKey : owner && owner.sceneKey;
      const recordState = normalizeRecordSurfaceState(pick(record, RECORD_FIELDS));
      if (record.vol.kind === 'molden') Object.assign(recordState, {
        moldenMoIndex: record.moldenMoIndex ?? -1,
        moldenGridStepAng: record.moldenGridStepAng ?? 0.35,
        moldenGridPaddingAng: record.moldenGridPaddingAng ?? 3,
      });
      entries.push({ id: source.id, name: record.name, sceneKey, recordState, volume: captureVolume(record.vol, volumeCopies) });
    }
    const state = graph.getState();
    const context = activeContext(graph);
    activeRecord = context.record || activeRecord;
    const sessionVersion = entries.some(entry => entry.volume.results?.version === 2) ? 3
      : entries.some(entry => entry.volume.results !== undefined) ? FORMAT.RESULTS_VERSION : FORMAT.VERSION;
    const captured = {
      kind: FORMAT.KIND, sessionVersion, appVersion,
      name: sessionName(graph), savedAt: new Date().toISOString(),
      sources: entries, records: Array.from(recordsToSave, record => ids.get(record)), activeSourceId: ids.get(activeRecord) || null,
      graph: Object.assign(pick(state, ['activeSceneId', 'activeLayerId', 'focusedSceneId', 'selectedLayerIds']), {
        activeSceneId: context.scene?.id || null, focusedSceneId: context.scene?.id || null, activeLayerId: context.layer?.id || null,
        selectedLayerIds: context.scene?.id !== state.focusedSceneId && context.layer ? [context.layer.id] : state.selectedLayerIds,
        syncMaster: { frame: state.syncMaster.frame || 0, fps: state.syncMaster.fps || 12 },
        scenes: scenes.map(scene => Object.assign(pick(scene, SCENE_FIELDS), {
          moleculeSourceId: ids.get(scene.moleculeRecord),
          layers: scene.layers.map(layer => {
            const out = Object.assign(pick(layer, LAYER_FIELDS), { sourceId: ids.get(layer.record) || null });
            captureSceneLook(out);
            if (graph.isCubeLikeLayer(layer)) Object.assign(out, graph.createCubeAppearance(layer));
            if (layer.cubeData && (layer.kind === 'arithmetic' || (!layer.record
              || (layer.isSceneGraphDuplicate && layer.record.vol.kind !== 'molden' && layer.cubeData !== layer.record.vol)))) {
              out.volume = captureVolume(layer.cubeData, volumeCopies);
            }
            return out;
          }),
        })),
      }),
      preset, view,
    };
    // Volumes already own their copies. Copy the remaining graph, record,
    // preset and view metadata without copying those large arrays twice.
    const copiedVolumes = new WeakMap(entries.map(entry => [entry.volume, entry.volume]));
    for (const scene of captured.graph.scenes) for (const layer of scene.layers) {
      if (layer.volume) copiedVolumes.set(layer.volume, layer.volume);
    }
    return global.VibeMolStructureCore.cloneStructuredData(captured, copiedVolumes);
  }

  function restoreVolume(vol, prepareVolume) {
    const { vibration, disabledVibration, ...structure } = vol;
    const symbols = vibration?.atomSymbols;
    const atomOrderMismatch = Array.isArray(symbols) && symbols.length > 0 && (
      symbols.length !== vol.atoms.length || vol.atoms.some((atom, i) => {
        const symbol = global.VibeMolElementUtils.getElementSymbol(atom.Z, global.ATOM_Z_TO_DATA);
        return symbol.toUpperCase() !== String(symbols[i]).trim().toUpperCase();
      })
    );
    const affected = atomOrderMismatch || disabledVibration;
    let restored = affected ? structure : vol;
    if (vol.results?.version === 2) {
      const { molden, resultsDisplay } = global.VibeMolResultsFormat.toRecords(vol.results).volume;
      restored = { ...restored, ...(molden ? { molden } : {}), resultsDisplay };
    }
    restored.idx = (i, j, k) => (i * restored.nxyz[1] + j) * restored.nxyz[2] + k;
    const prepared = prepareVolume(restored);
    if (affected) {
      // Keep the saved modes out of the live volume and its playback paths.
      const savedModes = disabledVibration || { ...vibration, atomCount: vol.atoms.length };
      const retained = global.VibeMolStructureCore.cloneStructuredData(captureVibration(savedModes));
      disabledVibrations.set(prepared, retained);
    }
    return prepared;
  }

  function getVibrationOrderWarning(records) {
    const affected = records.filter(record => disabledVibrations.has(record.vol));
    if (!affected.length) return '';
    const subject = affected.length === 1 ? `Vibration playback for ${affected[0].name}` : `Vibration playback for ${affected.length} structures`;
    return `${subject} is disabled because the saved atom order differs from the structure. Load a vibration file with matching atom order to restore playback.`;
  }

  function hydrate(session, { prepareVolume = value => value } = {}) {
    FORMAT.validate(session);
    const sources = session.sources.map(source => {
      const vol = source.volume;
      if (vol.trajectory) Object.assign(vol.trajectory, { currentFrame: vol.trajectory.frameIndex, playing: false, _lastStepMs: 0 });
      const record = Object.assign({}, normalizeRecordSurfaceState(source.recordState), { name: source.name, vol: restoreVolume(vol, prepareVolume), _sceneGraphSceneKey: source.sceneKey });
      if (record.measurements) record.measurements = global.VibeMolMeasurements.normalize(record.measurements);
      if (record.calculations && global.VibeMolCalculationsModel) record.calculations = global.VibeMolCalculationsModel.normalize(record.calculations);
      return { id: source.id, record };
    });
    const byId = new Map(sources.map(source => [source.id, source.record]));
    const graph = global.VibeMolSceneGraph.createSceneGraphController();
    for (const saved of session.graph.scenes) {
      const scene = Object.assign(graph.createScene(saved), { sceneKey: saved.sceneKey, moleculeRecord: byId.get(saved.moleculeSourceId) });
      if (scene.kind === 'trajectory') scene.trajectory = scene.moleculeRecord.vol.trajectory;
      for (const entry of saved.layers) {
        const { volume, sceneStyle, ...fields } = entry;
        if (sceneStyle !== undefined) {
          const look = global.VibeMolLooks.createReferenceController().validateSceneLook(entry.sceneLook, { stored: true, sceneStyle });
          if (look.colorsRef || Object.keys(look.settings).length) fields.sceneLook = look;
        }
        const record = byId.get(entry.sourceId) || null;
        let cubeData = volume || (record && record.vol.kind !== 'molden' && entry.kind === 'cube' ? record.vol : null);
        if (volume) cubeData = restoreVolume(volume, prepareVolume);
        graph.addLayer(scene, Object.assign({}, fields, { record, cubeData, surfaceMetricCache: new Map() }));
      }
      graph.addScene(scene);
    }
    Object.assign(graph.getState(), pick(session.graph, ['activeSceneId', 'activeLayerId', 'focusedSceneId', 'selectedLayerIds']), {
      syncMaster: Object.assign({}, session.graph.syncMaster, { playing: false, lastStepMs: 0 }),
    });
    const context = activeContext(graph), state = graph.getState();
    const repaired = state.activeSceneId !== context.scene?.id || state.focusedSceneId !== context.scene?.id;
    if (context.layer) {
      graph.setActiveLayer(context.layer.id);
      if (repaired) graph.setSelection([context.layer.id]);
    }
    if (context.scene && context.record) context.scene.moleculeRecord = context.record;
    return { graph: graph.getState(), sources, records: session.records.map(key => byId.get(key)),
      activeRecord: context.record || byId.get(session.activeSourceId) || null, preset: session.preset, view: session.view, name: session.name, appVersion: session.appVersion,
      vibrationWarning: getVibrationOrderWarning(sources.map(source => source.record)) };
  }

  function createSessionController(deps) {
    let opening = false;
    const busyReason = () => opening ? 'A session is being opened.' : deps.getBusyReason && deps.getBusyReason();
    async function exportText(options = {}) {
      const reason = busyReason();
      if (reason) throw new Error(reason);
      const snapshot = capture(deps.getState());
      FORMAT.validate(snapshot);
      return FORMAT.encode(snapshot, options);
    }
    async function importText(text) {
      const reason = busyReason();
      if (reason) throw new Error(reason);
      opening = true;
      if (deps.setOpening) deps.setOpening(true);
      try {
        const decoded = await FORMAT.decode(text);
        const staged = hydrate(decoded, { prepareVolume: deps.prepareVolume });
        await deps.applyState(staged);
        if (deps.onOpened) deps.onOpened(staged);
        return { ok: true, name: decoded.name, sceneCount: decoded.graph.scenes.length, sourceCount: decoded.sources.length,
          ...(staged.vibrationWarning ? { vibrationWarning: staged.vibrationWarning } : {}) };
      } finally {
        opening = false;
        if (deps.setOpening) deps.setOpening(false);
      }
    }
    return Object.freeze({
      kind: FORMAT.KIND, version: FORMAT.VERSION, exportText, importText,
      export: async options => JSON.parse(await exportText(options)),
      import: envelope => importText(JSON.stringify(envelope)),
      validateText: async text => {
        const session = await FORMAT.decode(text);
        return { ok: true, sceneCount: session.graph.scenes.length, sourceCount: session.sources.length };
      },
      isOpening: () => opening,
      getVibrationOrderWarning,
      hasDisabledVibration: vol => disabledVibrations.has(vol),
      clearDisabledVibration: vol => disabledVibrations.delete(vol),
    });
  }

  global.VibeMolSessionModule = Object.freeze({ capture, captureVolume, hydrate, activeContext, sessionName, snapshotName, createSessionController });
})(typeof window !== 'undefined' ? window : globalThis);
