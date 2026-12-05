(function (global) {
  'use strict';

  /**
   * Create one edit-state controller that owns history stacks and editable-record bootstrap.
   * App-specific scene/UI side effects are injected through callbacks.
   * @param {{
   *   getVolumes:()=>Array<any>,
   *   getCurrentIndex:()=>number,
   *   setCurrentIndex:(index:number)=>void,
   *   ensureVolumeSchema:(vol:any, options?:object)=>any,
   *   normalizeVolumeAtom:(atom:any)=>any,
   *   cloneJsonLike:(value:any)=>any,
   *   cloneBondSnapshot:(vol:any)=>Array<object>,
   *   bondSnapshotsEqual:(a:Array<object>, b:Array<object>)=>boolean,
   *   atomsSnapshotsEqual:(a:Array<object>, b:Array<object>)=>boolean,
   *   coordinateSnapshotsEqual:(a:any, b:any)=>boolean,
   *   createAtomSnapshotCommand:(options:any)=>any,
   *   pruneBuilderOperationsForVolume:(vol:any)=>void,
   *   syncBuilderExtensionFromVolumes:()=>void,
   *   activateVolumeIndex:(index:number, options?:object)=>void,
   *   clearTransientInteractionState:(options?:object)=>void,
   *   syncActiveVolumeControls:()=>void,
   *   rebuildScene:(options?:object)=>void,
   *   updateSidePanel:()=>void,
   *   setHintMessage:(message:string)=>void,
   *   hasVolumetricGrid:(vol:any)=>boolean,
   *   editHistoryLimit?:number,
   * }} options
   */
  function createEditStateController(options = {}) {
    const getVolumes = typeof options.getVolumes === 'function' ? options.getVolumes : (() => []);
    const getCurrentIndex = typeof options.getCurrentIndex === 'function' ? options.getCurrentIndex : (() => -1);
    const setCurrentIndex = typeof options.setCurrentIndex === 'function' ? options.setCurrentIndex : (() => {});
    const ensureVolumeSchema = typeof options.ensureVolumeSchema === 'function' ? options.ensureVolumeSchema : (() => null);
    const normalizeVolumeAtom = typeof options.normalizeVolumeAtom === 'function' ? options.normalizeVolumeAtom : ((atom) => atom);
    const cloneJsonLike = typeof options.cloneJsonLike === 'function' ? options.cloneJsonLike : ((value) => value);
    const cloneBondSnapshot = typeof options.cloneBondSnapshot === 'function' ? options.cloneBondSnapshot : (() => []);
    const bondSnapshotsEqual = typeof options.bondSnapshotsEqual === 'function' ? options.bondSnapshotsEqual : (() => false);
    const atomsSnapshotsEqual = typeof options.atomsSnapshotsEqual === 'function' ? options.atomsSnapshotsEqual : (() => false);
    const coordinateSnapshotsEqual = typeof options.coordinateSnapshotsEqual === 'function' ? options.coordinateSnapshotsEqual : (() => false);
    const createAtomSnapshotCommand = typeof options.createAtomSnapshotCommand === 'function' ? options.createAtomSnapshotCommand : (() => null);
    const pruneBuilderOperationsForVolume = typeof options.pruneBuilderOperationsForVolume === 'function' ? options.pruneBuilderOperationsForVolume : (() => {});
    const syncBuilderExtensionFromVolumes = typeof options.syncBuilderExtensionFromVolumes === 'function' ? options.syncBuilderExtensionFromVolumes : (() => {});
    const activateVolumeIndex = typeof options.activateVolumeIndex === 'function' ? options.activateVolumeIndex : (() => {});
    const clearTransientInteractionState = typeof options.clearTransientInteractionState === 'function' ? options.clearTransientInteractionState : (() => {});
    const syncActiveVolumeControls = typeof options.syncActiveVolumeControls === 'function' ? options.syncActiveVolumeControls : (() => {});
    const rebuildScene = typeof options.rebuildScene === 'function' ? options.rebuildScene : (() => {});
    const updateSidePanel = typeof options.updateSidePanel === 'function' ? options.updateSidePanel : (() => {});
    const setHintMessage = typeof options.setHintMessage === 'function' ? options.setHintMessage : (() => {});
    const hasVolumetricGrid = typeof options.hasVolumetricGrid === 'function' ? options.hasVolumetricGrid : (() => false);
    const editHistoryLimit = Math.max(1, Number(options.editHistoryLimit) || 200);
    const onHistoryChange = options.onHistoryChange || (() => {});

    const editUndoStack = [];
    const editRedoStack = [];
    let applyingHistory = false;
    let coalesceWith = null;

    function pushHistoryCommand(command) {
      if (applyingHistory || !command || typeof command.undo !== 'function' || typeof command.redo !== 'function') return false;
      const previous = editUndoStack.at(-1);
      if (command.transaction && coalesceWith && previous === coalesceWith && previous.transaction === command.transaction) {
        editUndoStack[editUndoStack.length - 1] = { ...command, undo: previous.undo };
      } else {
        editUndoStack.push(command);
        if (editUndoStack.length > editHistoryLimit) editUndoStack.shift();
      }
      coalesceWith = editUndoStack.at(-1);
      editRedoStack.length = 0;
      onHistoryChange();
      return true;
    }

    function pruneEditHistory() {
      const volumes = getVolumes();
      for (const stack of [editUndoStack, editRedoStack]) {
        for (let i = stack.length - 1; i >= 0; i--) {
          if (stack[i].record && !volumes.includes(stack[i].record)) stack.splice(i, 1);
        }
      }
    }

    function clearEditHistory() {
      editUndoStack.length = 0;
      editRedoStack.length = 0;
      coalesceWith = null;
      onHistoryChange();
    }

    function historyState() {
      pruneEditHistory();
      return {
        undo: editUndoStack.length, redo: editRedoStack.length,
        nextUndo: editUndoStack.length ? editUndoStack.at(-1).label || 'Edit' : null,
        nextRedo: editRedoStack.length ? editRedoStack.at(-1).label || 'Edit' : null,
      };
    }

    function pushEditHistoryEntry(record, beforeAtoms, afterAtoms, label, historyOptions = {}) {
      if (!record || !record.vol) return;
      if (!Array.isArray(beforeAtoms) || !Array.isArray(afterAtoms)) return;
      const hasOwn = (key) => Object.prototype.hasOwnProperty.call(historyOptions, key);
      const cloneOptionalArray = (key) => {
        if (!hasOwn(key)) return undefined;
        const value = historyOptions[key];
        if (value === null) return null;
        return Array.isArray(value) ? cloneJsonLike(value) : undefined;
      };
      const cloneOptionalObject = (key) => {
        if (!hasOwn(key)) return undefined;
        const value = historyOptions[key];
        if (value === null) return null;
        return value && typeof value === 'object' ? cloneJsonLike(value) : undefined;
      };
      const serializeOptionalSnapshot = (value) => (value === undefined ? '__undefined__' : JSON.stringify(value));
      const beforeFragmentOps = cloneOptionalArray('beforeFragmentOps');
      const afterFragmentOps = cloneOptionalArray('afterFragmentOps');
      const beforeBonds = cloneOptionalArray('beforeBonds');
      const afterBonds = cloneOptionalArray('afterBonds');
      const beforeAnnotations = cloneOptionalObject('beforeAnnotations');
      const afterAnnotations = cloneOptionalObject('afterAnnotations');
      const { beforeVectors: before, afterVectors: after } = historyOptions;
      const { xyzVectors, arrows } = record.vol;
      const unchangedVectors = before === undefined && after === undefined
        ? (xyzVectors || arrows ? structuredClone({ xyzVectors, arrows }) : undefined)
        : {};
      const beforeVectors = before === undefined ? unchangedVectors : structuredClone(before ?? {});
      const afterVectors = after === undefined ? unchangedVectors : structuredClone(after ?? {});
      if (atomsSnapshotsEqual(beforeAtoms, afterAtoms)) {
        const beforeJson = serializeOptionalSnapshot(beforeFragmentOps);
        const afterJson = serializeOptionalSnapshot(afterFragmentOps);
        const beforeBondJson = serializeOptionalSnapshot(beforeBonds);
        const afterBondJson = serializeOptionalSnapshot(afterBonds);
        const beforeAnnotationJson = serializeOptionalSnapshot(beforeAnnotations);
        const afterAnnotationJson = serializeOptionalSnapshot(afterAnnotations);
        const vectorsEqual = beforeVectors === undefined && afterVectors === undefined
          || coordinateSnapshotsEqual({ atoms: beforeAtoms, vectors: beforeVectors }, { atoms: afterAtoms, vectors: afterVectors });
        if (beforeJson === afterJson && beforeBondJson === afterBondJson && beforeAnnotationJson === afterAnnotationJson && vectorsEqual) return;
      }
      const command = createAtomSnapshotCommand({
        record,
        before: beforeAtoms,
        after: afterAtoms,
        beforeFragmentOps,
        afterFragmentOps,
        beforeBonds,
        afterBonds,
        beforeAnnotations,
        afterAnnotations,
        beforeVectors,
        afterVectors,
        label: String(label || 'Edit'),
        at: Date.now(),
      });
      if (!command) return;
      pushHistoryCommand(command);
    }

    function pushCoordinateSnapshotHistoryEntry(record, before, after, label) {
      if (!record || !record.vol || !before || !after) return;
      if (!Array.isArray(before.atoms) || !Array.isArray(after.atoms)) return;
      const tracksVectors = before.vectors !== undefined || after.vectors !== undefined;
      const previous = tracksVectors ? { ...before, vectors: before.vectors ?? {} } : before;
      const next = tracksVectors ? { ...after, vectors: after.vectors ?? {} } : after;
      if (coordinateSnapshotsEqual(previous, next)) return;
      pushHistoryCommand({
        type: 'coordinate_snapshot',
        record,
        before: previous,
        after: next,
        label: String(label || 'Edit'),
        at: Date.now(),
        undo(ctx) {
          const apply = ctx && ctx.applyStructureSnapshotToRecord;
          if (typeof apply !== 'function') return false;
          return !!apply(record, previous);
        },
        redo(ctx) {
          const apply = ctx && ctx.applyStructureSnapshotToRecord;
          if (typeof apply !== 'function') return false;
          return !!apply(record, next);
        },
      });
    }

    function applyRecordSpatialState(record, atoms, grid = null, fragmentOps = undefined, bonds = undefined, annotations = undefined, vectors = undefined) {
      if (!record || !record.vol || !Array.isArray(atoms)) return false;
      const volumes = getVolumes();
      const idx = Array.isArray(volumes) ? volumes.indexOf(record) : -1;
      if (idx < 0) return false;
      record.vol.atoms = atoms.map((atom) => normalizeVolumeAtom(atom));
      if (fragmentOps === null) {
        record.vol.fragmentOps = [];
      } else if (Array.isArray(fragmentOps)) {
        record.vol.fragmentOps = cloneJsonLike(fragmentOps) || [];
      } else if (!Array.isArray(record.vol.fragmentOps)) {
        record.vol.fragmentOps = [];
      }
      pruneBuilderOperationsForVolume(record.vol);
      if (grid && hasVolumetricGrid(record.vol)) {
        record.vol.origin = [
          Number(grid.origin && grid.origin[0]) || 0,
          Number(grid.origin && grid.origin[1]) || 0,
          Number(grid.origin && grid.origin[2]) || 0,
        ];
        record.vol.axes = [
          [Number(grid.axes && grid.axes[0] && grid.axes[0][0]) || 0, Number(grid.axes && grid.axes[0] && grid.axes[0][1]) || 0, Number(grid.axes && grid.axes[0] && grid.axes[0][2]) || 0],
          [Number(grid.axes && grid.axes[1] && grid.axes[1][0]) || 0, Number(grid.axes && grid.axes[1] && grid.axes[1][1]) || 0, Number(grid.axes && grid.axes[1] && grid.axes[1][2]) || 0],
          [Number(grid.axes && grid.axes[2] && grid.axes[2][0]) || 0, Number(grid.axes && grid.axes[2] && grid.axes[2][1]) || 0, Number(grid.axes && grid.axes[2] && grid.axes[2][2]) || 0],
        ];
      }
      if (bonds === null) {
        record.vol.bonds = [];
      } else if (Array.isArray(bonds)) {
        record.vol.bonds = cloneJsonLike(bonds) || [];
      }
      if (annotations === null) {
        record.vol.annotations = {};
      } else if (annotations && typeof annotations === 'object') {
        record.vol.annotations = cloneJsonLike(annotations) || {};
      }
      if (vectors !== undefined) global.VibeMolVectorsModel.restore(record.vol, vectors);
      record.vol.natoms = record.vol.atoms.length;
      ensureVolumeSchema(record.vol, { inferMissingBonds: false });
      syncBuilderExtensionFromVolumes();
      setCurrentIndex(idx);
      clearTransientInteractionState();
      syncActiveVolumeControls();
      rebuildScene({ preserveView: true });
      updateSidePanel();
      return true;
    }

    function applyAtomsSnapshotToRecord(record, atoms, fragmentOps = undefined, bonds = undefined, annotations = undefined, vectors = undefined) {
      return applyRecordSpatialState(record, atoms, null, fragmentOps, bonds, annotations, vectors);
    }

    function applyStructureSnapshotToRecord(record, snapshot) {
      if (!snapshot || !Array.isArray(snapshot.atoms)) return false;
      return applyRecordSpatialState(record, snapshot.atoms, snapshot.grid || null, undefined, undefined, undefined, snapshot.vectors);
    }

    function withoutHistory(action) {
      const wasApplying = applyingHistory;
      applyingHistory = true;
      try { return action(); }
      finally { applyingHistory = wasApplying; }
    }

    function navigateHistory(operation, source, target) {
      if (applyingHistory) return null;
      pruneEditHistory();
      const command = source.at(-1);
      if (!command) {
        setHintMessage(`Nothing to ${operation}.`);
        return null;
      }
      const verb = operation === 'undo' ? 'Undo' : 'Redo';
      coalesceWith = null;
      applyingHistory = true;
      try {
        if (command.record) {
          const index = getVolumes().indexOf(command.record);
          if (index !== getCurrentIndex()) activateVolumeIndex(index, { preserveView: true });
        }
        if (!command[operation]({ applyAtomsSnapshotToRecord, applyStructureSnapshotToRecord })) {
          setHintMessage(`${verb} failed: target structure is no longer available.`);
          return null;
        }
        source.pop();
        target.push(command);
        const label = command.label || 'Edit';
        onHistoryChange();
        setHintMessage(`${verb}: ${label}`);
        return label;
      } finally {
        applyingHistory = false;
      }
    }

    function undo({ returnLabel = false } = {}) {
      const label = navigateHistory('undo', editUndoStack, editRedoStack);
      return returnLabel ? label : label !== null;
    }

    function redo({ returnLabel = false } = {}) {
      const label = navigateHistory('redo', editRedoStack, editUndoStack);
      return returnLabel ? label : label !== null;
    }

    function createEmptyEditableVolume() {
      const idx0 = () => 0;
      return {
        title: 'Untitled molecule',
        comment: 'Created in edit mode',
        natoms: 0,
        origin: [0, 0, 0],
        nxyz: [0, 0, 0],
        axes: [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
        atoms: [],
        bonds: [],
        annotations: { builder: { byAtomId: {} }, coordination: { byAtomId: {} } },
        fragmentOps: [],
        data: new Float32Array(0),
        idx: idx0,
        units: 'angstrom',
        isoHint: null,
      };
    }

    function getNextUntitledFileName() {
      const volumes = getVolumes();
      const used = new Set((Array.isArray(volumes) ? volumes : []).map((record) => String((record && record.name) || '').trim().toLowerCase()));
      let n = 1;
      while (used.has(`untitled-${n}.xyz`)) n += 1;
      return `untitled-${n}.xyz`;
    }

    function createNewEditableVolumeRecord(createOptions = {}) {
      const volumes = getVolumes();
      if (!Array.isArray(volumes)) return null;
      const preferred = String(createOptions.name || '').trim();
      const name = preferred || getNextUntitledFileName();
      const record = { name, vol: createEmptyEditableVolume() };
      ensureVolumeSchema(record.vol, { inferMissingBonds: false });
      createOptions.onCreate?.(record);
      volumes.push(record);
      activateVolumeIndex(volumes.length - 1, { rebuild: false });
      return record;
    }

    function ensureEditableVolumeRecord(createOptions) {
      const currentIndex = getCurrentIndex();
      const volumes = getVolumes();
      if (currentIndex >= 0 && Array.isArray(volumes) && volumes[currentIndex] && volumes[currentIndex].vol) return volumes[currentIndex];
      return createNewEditableVolumeRecord(createOptions);
    }

    return {
      createNewEditableVolumeRecord,
      ensureEditableVolumeRecord,
      pushHistoryCommand,
      pushEditHistoryEntry,
      pushCoordinateSnapshotHistoryEntry,
      applyAtomsSnapshotToRecord,
      applyStructureSnapshotToRecord,
      clearEditHistory,
      pruneEditHistory,
      historyState,
      isApplyingHistory: () => applyingHistory,
      withoutHistory,
      undo,
      redo,
    };
  }

  global.VibeMolEditState = Object.freeze({
    createEditStateController,
  });
})(window);
