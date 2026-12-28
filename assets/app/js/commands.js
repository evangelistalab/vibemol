/* global vmVectorDisplay */
(function (global) {
  'use strict';

  const kind = 'vibemol.commands';
  const version = 1;
  const string = { type: 'string' };
  const boolean = { type: 'boolean' };
  const number = { type: 'number' };
  const index = { type: 'integer', minimum: 0, maximum: Number.MAX_SAFE_INTEGER };
  const data = { type: 'object' };
  const object = (properties = {}, required = []) => ({
    type: 'object', properties, required, additionalProperties: false,
  });
  const choice = (...values) => ({ type: 'string', enum: values });
  const array = (items, bounds = {}) => ({ type: 'array', items, ...bounds });
  const vec3 = array(number, { minItems: 3, maxItems: 3 });
  const quat = array(number, { minItems: 4, maxItems: 4 });
  const systemRef = object({ systemId: string, fingerprint: string, new: boolean });
  const nonemptyStrings = array(string, { minItems: 1 });

  // The product resolver checks kind-specific fields and nested predicates.
  // This schema checks the fields common to the documented predicate language.
  const predicate = object({
    kind: choice('all', 'ids', 'element', 'labels', 'fragment', 'component',
      'union', 'intersection', 'difference', 'piPlane'),
    ids: nonemptyStrings, labels: nonemptyStrings, element: string,
    instanceId: string, role: choice('owned', 'footprint'), members: nonemptyStrings,
    seed: data, selectors: array(data, { minItems: 2 }), left: data, right: data,
  }, ['kind']);

  function command(id, title, params, mutates, undo, target, { args = input => [input], outcome = 'value', report = false, before } = {}) {
    return {
      id, title, params, mutates, undo, target, outcome,
      run(input, api) {
        const invoke = () => api.call(target, ...args(input));
        const result = before ? before().then(invoke) : invoke();
        return report ? Promise.resolve(result).then(reportOutcome) : result;
      },
    };
  }
  const noArgs = () => [];
  const envelope = { outcome: 'envelope' };

  // Files and presets report a status alongside their readback rather than
  // returning a value/error pair. Preserve partial load and import receipts.
  function reportOutcome(result) {
    if (result?.ok === true) return { ok: true, value: result };
    if (result?.ok === false) return { ok: false, error: result };
    return null;
  }

  function assignedAtoms(state, shell) {
    return new Set(state.selections.filter(row => row.shells[shell] === 'all').map(row => row.id));
  }

  function toggleShell(requested, api) {
    const { index, shell } = requested;
    const before = assignedAtoms(api.call('VibeMolCalculations.state'), shell);
    api.call('VibeMolCalculations.selectShell', index, shell);
    const after = assignedAtoms(api.call('VibeMolCalculations.state'), shell);
    const changes = [...new Set([...before, ...after])].filter(id => before.has(id) !== after.has(id));
    const applied = changes.length === 1;
    const result = { requested, applied, assigned: applied && after.has(changes[0]) };
    return applied ? { ok: true, value: result }
      : { ok: false, error: { ...result, message: 'The requested shell toggle was not applied' } };
  }

  function configure(requested, api) {
    const before = api.call('VibeMolCalculations.state').options;
    api.call('VibeMolCalculations.configure', requested);
    const applied = api.call('VibeMolCalculations.state').options;
    const expected = { ...requested };
    if (Object.hasOwn(expected, 'total')) {
      // The public model derives the total when selection counting is enabled.
      if (expected.totalFollowsSelection === true) delete expected.total;
      else expected.totalFollowsSelection = false;
    }
    const differences = Object.keys(expected).filter(key => JSON.stringify(expected[key]) !== JSON.stringify(applied[key]));
    return differences.length ? { ok: false, error: { requested, before, applied, differences, message: 'Some Calculations options were not applied' } }
      : { ok: true, value: { requested, applied } };
  }

  const orbitalIndex = { type: 'integer', minimum: 1, maximum: Number.MAX_SAFE_INTEGER };
  const orbitalIndices = array(orbitalIndex, { minItems: 1 });
  const dimension = { type: 'integer', minimum: 1, maximum: 4096 };
  const nonnegative = { type: 'number', minimum: 0 };
  const vectorLength = { ...nonnegative, maximum: 20 };
  const enclosedPercent = { type: ['number', 'null'], minimum: 1, maximum: 99 };
  const step3bDefinitions = [
    command('orbitals.list', 'List orbitals for the active Molden source', object(),
      false, 'none', 'VibeMolOrbitals.list', envelope),
    command('orbitals.show', 'Present selected Molden orbitals', object({
      indices: array(orbitalIndex, { minItems: 1, maxItems: 8 }), exclusive: boolean,
    }, ['indices']), true, 'none', 'VibeMolOrbitals.show', envelope),
    command('orbitals.hide', 'Hide selected or all Molden orbitals', object({ indices: orbitalIndices }),
      true, 'none', 'VibeMolOrbitals.hide', envelope),
    command('orbitals.configure', 'Set Molden orbital appearance', object({
      indices: orbitalIndices, iso: nonnegative, opacity: { ...nonnegative, maximum: 1 }, enclosedPercent,
    }), true, 'step', 'VibeMolOrbitals.configure', envelope),
    command('view.set', 'Set the viewport projection, framing or axis', object({
      axis: choice('+x', '-x', '+y', '-y', '+z', '-z'), fit: boolean, projection: choice('perspective', 'orthographic'),
    }), true, 'none', 'VibeMolOrbitals.setView', envelope),
    command('view.setMode', 'Switch the viewport interaction mode', object({
      mode: choice('view', 'measure', 'edit', 'calculations'),
    }, ['mode']), true, 'none', 'VibeMolOrbitals.setMode', envelope),
    command('view.snapshot', 'Capture the current view as a PNG', object({
      width: dimension, height: dimension, transparent: boolean,
    }), false, 'none', 'VibeMolOrbitals.snapshot', envelope),
    command('vectors.list', 'List atom vector sets and free arrows', object(),
      false, 'none', 'VibeMolVectors.list', envelope),
    command('vectors.setAtoms', 'Set one vector per atom in structure order', object({
      name: string, color: string, values: array(vec3), scale: nonnegative, maxLength: vectorLength,
      atomicNumbers: array({ type: 'integer', minimum: 0, maximum: 100 }),
    }, ['name', 'color', 'values']), true, 'step', 'VibeMolVectors.setAtoms', envelope),
    command('vectors.setArrow', 'Set a free arrow on the active structure', object({
      name: string, color: string, vector: vec3, scale: nonnegative, length: vectorLength,
      anchor: choice('centerOfMass', 'point'), origin: vec3, heads: choice('tip', 'both'),
    }, ['name', 'color', 'vector']), true, 'step', 'VibeMolVectors.setArrow', envelope),
    command('vectors.remove', 'Remove a named vector set or free arrow', object({ name: string }, ['name']),
      true, 'step', 'VibeMolVectors.remove', envelope),
    command('vectors.clear', 'Clear all atom vector sets and free arrows', object(),
      true, 'step', 'VibeMolVectors.clear', envelope),
    command('vectors.show', 'Show selected or all vector sets and free arrows', object({ names: nonemptyStrings }),
      true, 'none', 'vmVectorDisplay.request', { ...envelope, args: input => [input, true] }),
    command('vectors.hide', 'Hide selected or all vector sets and free arrows', object({ names: nonemptyStrings }),
      true, 'none', 'vmVectorDisplay.request', { ...envelope, args: input => [input, false] }),
  ];
  const resultVector = object({
    quantity: choice('forces', 'dipole', 'transitionDipole'), state: index, from: index, to: index,
  }, ['quantity']);
  const resultsDefinitions = [
    command('vibrations.list', 'List the active vibrational modes and playback settings', object(),
      false, 'none', 'VibeMolResults.listVibrations', envelope),
    command('vibrations.set', 'Set the active vibrational mode and playback settings', object({
      mode: index, amplitude: { ...nonnegative, maximum: 8 }, speed: { type: 'number', minimum: 0.1, maximum: 30 },
      playing: boolean, arrows: boolean,
    }), true, 'none', 'VibeMolResults.setVibration', envelope),
    command('results.describe', 'Describe the active VibeMol results file', object(),
      false, 'none', 'VibeMolResults.describe', envelope),
    command('results.show', 'Show a force, dipole or transition dipole from the active results', resultVector,
      true, 'none', 'VibeMolResults.show', envelope),
    command('results.hide', 'Hide a force, dipole or transition dipole from the active results', resultVector,
      true, 'none', 'VibeMolResults.hide', envelope),
  ];
  const angle = { type: 'number', minimum: -360, maximum: 360 };
  const measurementAtoms = object({ atomIds: array(string, { minItems: 2, maxItems: 4 }) }, ['atomIds']);
  const registryGapDefinitions = [
    command('measure.list', 'List measurements of the focused structure', object(),
      false, 'none', 'VibeMolMeasure.list', envelope),
    command('measure.value', 'Compute a distance, angle or dihedral without storing it', measurementAtoms,
      false, 'none', 'VibeMolMeasure.value', envelope),
    command('measure.add', 'Add one measurement by ordered atom IDs', measurementAtoms,
      true, 'step', 'VibeMolMeasure.add', envelope),
    command('measure.remove', 'Remove one measurement', object({ id: string }, ['id']),
      true, 'step', 'VibeMolMeasure.remove', envelope),
    command('measure.clear', 'Clear measurements of the focused structure', object(),
      true, 'step', 'VibeMolMeasure.clear', envelope),
    command('measure.configure', 'Set measurement display units and decimal places', object({
      units: choice('angstrom', 'bohr'), decimals: { type: 'integer', minimum: 0, maximum: 6 },
    }), true, 'step', 'VibeMolMeasure.configure', envelope),
    command('surfaces.list', 'List grid and orbital surfaces in all scenes', object(),
      false, 'none', 'VibeMolSurfaces.list', envelope),
    command('surfaces.configure', 'Set visibility, isovalue, opacity or colours of one surface', object({
      // Smallest positive double. The registry supports inclusive bounds only.
      id: string, visible: boolean, iso: { type: 'number', minimum: 5e-324 },
      autoIso: boolean, enclosedPercent, opacity: { type: 'number', minimum: 0.05, maximum: 1 },
      colorScheme: choice('emory', 'national', 'bright', 'electron', 'tableau', 'orbital', 'orbital-bright', 'custom'), posColor: string, negColor: string,
    }, ['id']), true, 'step', 'VibeMolSurfaces.configure', envelope),
    command('scene.list', 'List workspace scenes and their sources', object(),
      false, 'none', 'VibeMolScenes.list', envelope),
    command('looks.list', 'List built-in and saved looks and the active style and colors', object(),
      false, 'none', 'VibeMolAppearanceLooks.describe', envelope),
    command('figure.targets', 'List Figure panels and rendering limits', object(),
      false, 'none', 'VibeMolFigure.targets', envelope),
    command('view.pose', 'Set or orbit the camera pose', object({
      position: vec3, target: vec3, up: vec3, zoom: nonnegative, reset: boolean,
      orbit: object({ azimuth: angle, elevation: angle }, ['azimuth', 'elevation']),
    }), true, 'none', 'VibeMolOrbitals.setPose', envelope),
    command('scene.look', 'Read the effective style, sizes and colors of a scene', object({ key: string }, ['key']),
      false, 'none', 'VibeMolScenes.look', envelope),
    command('scene.setLook', 'Set or inherit the style, sizes and colors of a scene', object({
      key: string, colors: { type: ['string', 'null'] }, style: { type: ['string', 'null'] },
      atomScale: { type: ['number', 'null'], minimum: 0.6, maximum: 1.6 },
      bondScale: { type: ['number', 'null'], minimum: 0.6, maximum: 1.6 },
      elementColors: array(object({ element: { type: ['string', 'integer'] }, color: { type: ['string', 'null'] } }, ['element', 'color'])),
    }, ['key']), true, 'step', 'VibeMolScenes.setLook', envelope),
    command('scene.setVisible', 'Show or hide one scene without changing focus', object({ key: string, visible: boolean }, ['key', 'visible']),
      true, 'none', 'VibeMolScenes.setVisible', envelope),
    command('scene.activate', 'Focus a scene and optionally show it alone', object({
      key: string, solo: boolean,
    }, ['key']), true, 'none', 'VibeMolScenes.activate', envelope),
    command('looks.apply', 'Apply a built-in style or color scheme', object({ style: string, colors: string }),
      true, 'step', 'VibeMolAppearanceLooks.applyLook', envelope),
    command('figure.export', 'Export a Figure grid as PNG or SVG', object({
      targets: array(object({ id: string, label: string }, ['id'])),
      cols: { type: 'integer', minimum: 1, maximum: 12 }, gutter: { type: 'integer', minimum: 0, maximum: 1000 },
      border: boolean, camera: choice('current', 'fit'), sharedIso: boolean, iso: nonnegative, sharedLook: boolean,
      widthIn: { type: 'number', minimum: 0.1, maximum: 40 }, dpi: { type: 'number', minimum: 36, maximum: 2400 },
      width: { type: 'integer', minimum: 16, maximum: 32767 }, background: choice('transparent', 'look', 'white', 'scene'),
      format: choice('png', 'svg'), labelPosition: choice('below', 'overlay'),
      fontPt: { type: 'number', minimum: 4, maximum: 48 },
    }), false, 'none', 'VibeMolFigure.export', envelope),
    command('files.importExample', 'Load a bundled example', object({
      id: choice('sample-cube', 'methane-valence-orbitals', 'two-component-cubes'), clearFirst: boolean,
    }, ['id']), true, 'reset', 'VibeMolEmbed.importExample', envelope),
    command('files.importPubChem', 'Load a PubChem structure by name or CID', object({
      query: string, cid: orbitalIndex, clearFirst: boolean,
    }), true, 'reset', 'VibeMolEmbed.importPubChem', envelope),
    command('session.clear', 'Clear all loaded files and history', object(),
      true, 'reset', 'VibeMolSession.clear', envelope),
    command('orbitals.configureGrid', 'Set orbital grid spacing or padding in angstroms', object({
      spacing: { type: 'number', minimum: 0.12, maximum: 1.2 }, padding: { type: 'number', minimum: 0.5, maximum: 8 },
    }), true, 'none', 'VibeMolOrbitals.configureGrid', envelope),
    command('vibrations.reset', 'Stop vibrations and restore the equilibrium geometry', object(),
      true, 'none', 'VibeMolResults.resetVibration', envelope),
  ];
  const productEnvelopeIds = new Set([...step3bDefinitions, ...resultsDefinitions, ...registryGapDefinitions].map(definition => definition.id));

  const element = { type: ['string', 'integer'] };
  const entryKind = choice('fragment', 'molecule');
  const bondOrder = { type: 'integer', minimum: 1, maximum: 4 };
  // The Edit API checks which fields belong to each operation.
  const buildRequest = object({
    system: systemRef,
    operation: choice('placeAtom', 'placeCatalog', 'growAtom', 'attachFragment', 'replaceHydrogen',
      'fuseFragment', 'insertSelection'),
    hydrogens: choice('preserve', 'adjust'), warnings: choice('reject', 'allow'),
    element, position: vec3, coordination: string, entryId: string, entryKind, quaternion: quat,
    anchor: predicate, hydrogen: predicate, host: predicate, direction: vec3,
    bondOrder, attachPolicy: choice('append', 'replace_h', 'smart'), ligandType: choice('L', 'X'),
    spinAngle: number, envelope: data,
  }, ['system', 'operation', 'hydrogens', 'warnings']);

  const catalogWaitMs = 10000;
  async function waitForCatalog() {
    let timeout;
    try {
      await Promise.race([
        global.VibeMolFragments.ready(),
        new Promise(resolve => { timeout = setTimeout(resolve, catalogWaitMs); }),
      ]);
    } finally {
      clearTimeout(timeout);
    }
  }

  function buildArgs(input) {
    const { system } = input;
    return [system.new === true && Object.keys(system).length === 1 ? { ...input, system: 'new' } : input];
  }

  const buildDefinitions = [
    command('build.catalog', 'List the Build catalog fragments and molecules', object(),
      false, 'none', 'VibeMolEdit.listBuildCatalog', { args: noArgs, before: waitForCatalog }),
    command('build.sites', 'List open attachment sites on an anchor atom', object({
      system: object({ systemId: string, fingerprint: string }, ['systemId', 'fingerprint']),
      anchor: predicate, element, entryId: string, entryKind, bondOrder, geometryId: string, frameQuaternion: quat,
    }, ['system', 'anchor', 'bondOrder']), false, 'none', 'VibeMolEdit.listBuildSites', { before: waitForCatalog }),
    command('build.validate', 'Check a Build request without applying it', buildRequest,
      false, 'none', 'VibeMolEdit.validateBuild', { args: buildArgs, before: waitForCatalog }),
    command('build.apply', 'Apply a Build request', buildRequest,
      true, 'step', 'VibeMolEdit.applyBuild', { args: buildArgs, before: waitForCatalog }),
    {
      id: 'edit.translate', title: 'Move selected atoms by a vector',
      params: object({ selector: predicate, delta: vec3 }, ['selector', 'delta']),
      mutates: true, undo: 'step', target: 'VibeMolEdit.translate',
      run({ selector, delta }, api) {
        const resolved = api.call('VibeMolEdit.resolveSelection', selector);
        return resolved.ok === true ? api.call('VibeMolEdit.translate', resolved.value, delta) : resolved;
      },
    },
    {
      id: 'edit.copySelection', title: 'Copy selected atoms as a selection envelope',
      params: object({ selector: predicate }, ['selector']),
      mutates: false, undo: 'none', target: 'VibeMolEdit.copySelection',
      run({ selector }, api) {
        const resolved = api.call('VibeMolEdit.resolveSelection', selector);
        return resolved.ok === true ? api.call('VibeMolEdit.copySelection', resolved.value) : resolved;
      },
    },
  ];
  const buildIds = new Set(buildDefinitions.map(definition => definition.id));

  // Value outcomes preserve the Edit API's full readback, including the
  // fingerprint for the next request and the mutation status on refusal.
  function editReceipt(result) {
    if (result?.ok === true) {
      const { ok, ...receipt } = result;
      return { ok, value: receipt };
    }
    if (result?.ok === false && result.error) {
      const details = { ...result.error, mutation: result.mutation };
      return { ok: false, error: { code: 'rejected', message: details.message, details } };
    }
    return { ok: false, error: { code: 'failed', message: 'Malformed Edit API receipt' } };
  }

  const definitions = [
    {
      id: 'app.info', title: 'Get the app and command registry versions',
      params: object(), mutates: false, undo: 'none', target: 'VibeMolAssets.version',
      run: (_, api) => ({
        appVersion: api.read('VibeMolAssets.version'),
        commandVersion: api.read('VibeMolCommands.version'),
      }),
    },
    command('files.load', 'Load embedded files (may prompt for XYZ units)', object({
      files: array(object({ name: string, mimeType: string, text: string, base64: string }, ['name']), { minItems: 1 }),
      options: object({ clearFirst: boolean, targetSceneKey: string, newScenes: boolean, extras: data,
        units: choice('prompt', 'angstrom', 'bohr') }),
    }, ['files']), true, 'reset', 'VibeMolEmbed.loadFiles', {
      ...envelope, report: true, args: ({ files, options }) => [files, options],
    }),
    command('session.export', 'Export the workspace session as text',
      object({ maxBytes: { type: 'integer', minimum: 1 } }), false, 'none', 'VibeMolSession.exportText'),
    command('session.import', 'Open a workspace session from text', object({ text: string }, ['text']),
      true, 'reset', 'VibeMolSession.importText', { args: ({ text }) => [text] }),
    command('structure.export', 'Export the active structure as text', object(), false, 'none',
      'VibeMolStructure.exportActiveText', { args: noArgs }),
    command('preset.export', 'Export the current preset', object({ name: string, persistScope: string }),
      false, 'none', 'VibeMolPreset.export'),
    command('preset.import', 'Import a preset', object({
      preset: data, options: object({ mode: choice('strict', 'relaxed'), afterApply: boolean, applyBuilder: boolean }),
    }, ['preset']), true, 'step', 'VibeMolPreset.import', {
      ...envelope, report: true, args: ({ preset, options }) => [preset, options],
    }),
    command('edit.enter', 'Enter Edit mode', object({ tool: choice('transform', 'build') }), true, 'none', 'VibeMolEdit.enter', envelope),
    command('edit.context', 'Get the current Edit context', object(), false, 'none', 'VibeMolEdit.context', { ...envelope, args: noArgs }),
    command('edit.getSelection', 'Get the current atom selection', object(), false, 'none', 'VibeMolEdit.getSelection', { ...envelope, args: noArgs }),
    {
      id: 'edit.setSelection', title: 'Set the atom selection from a predicate',
      params: object({
        selector: predicate,
        options: object({ mode: choice('replace', 'add', 'remove', 'toggle') }),
      }, ['selector']),
      mutates: true, undo: 'none', target: 'VibeMolEdit.setSelection', outcome: 'envelope',
      run({ selector, options }, api) {
        const resolution = api.call('VibeMolEdit.resolveSelection', selector);
        if (resolution?.ok !== true || !Object.hasOwn(resolution, 'ok')
          || !Object.hasOwn(resolution, 'value') || Object.hasOwn(resolution, 'error')) return resolution;
        return api.call('VibeMolEdit.setSelection', resolution.value, options);
      },
    },
    command('edit.clearSelection', 'Clear the current atom selection', object(), true, 'none', 'VibeMolEdit.clearSelection', { ...envelope, args: noArgs }),
    command('calculations.ready', 'Load the Calculations reference bases', object(), false, 'none', 'VibeMolCalculations.ready', { args: noArgs }),
    {
      id: 'calculations.selectShell', title: 'Toggle assignment of a whole shell on an atom',
      params: object({ index, shell: string }, ['index', 'shell']), mutates: true, undo: 'none',
      target: 'VibeMolCalculations.selectShell', outcome: 'envelope', run: toggleShell,
    },
    command('calculations.state', 'Get the Calculations state', object(), false, 'none', 'VibeMolCalculations.state', { args: noArgs }),
    {
      id: 'calculations.configure', title: 'Configure the Calculations options',
      params: object({
        reference: string, charge: number, ms: number, basis: string, auxiliary: string, minao: string,
        method: string, sigma: number, cutoff: number, docc: number, uocc: number, total: number,
        totalFollowsSelection: boolean, diagonalize: boolean,
        cas: array({ type: ['integer', 'null'], minimum: 0 }, { minItems: 2, maxItems: 2 }),
      }),
      mutates: true, undo: 'none', target: 'VibeMolCalculations.configure', outcome: 'envelope', run: configure,
    },
    command('forte2.export', 'Export forte2 input selections', object({
      system: object({ systemId: string, fingerprint: string }, ['systemId', 'fingerprint']),
      fragment: predicate,
      avas: object({
        planes: array(object({ kind: choice('piPlane'), seed: data }, ['kind', 'seed']), { maxItems: 40 }),
      }),
    }), false, 'none', 'VibeMolForte2.export', envelope),
    command('history.undo', 'Undo the most recent action', object(), true, 'navigate', 'VibeMolHistory.undo', { args: noArgs }),
    command('history.redo', 'Redo the most recently undone action', object(), true, 'navigate', 'VibeMolHistory.redo', { args: noArgs }),
    command('history.state', 'Read Undo and Redo availability', object(), false, 'none', 'VibeMolHistory.state', { args: noArgs }),
    ...step3bDefinitions,
    ...resultsDefinitions,
    ...registryGapDefinitions,
    ...buildDefinitions,
  ];

  const { list, describe, run: runCommand } = global.VibeMolCommandRegistry.createCommandRegistry(definitions, {
    vmVectorDisplay,
  });
  async function run(id, params) {
    const result = await runCommand(id, params);
    if (result.ok && buildIds.has(id)) return editReceipt(result.value);
    if (result.ok || result.error.code !== 'rejected') return result;
    if (id === 'files.load') {
      const failure = result.error.details?.resultsFailure;
      if (failure) return { ...result, error: { code: failure.code, message: failure.message, details: failure } };
    }
    if (!productEnvelopeIds.has(id)) return result;
    // These reviewed product envelopes distinguish validation, availability,
    // and execution failures. The older commands keep their rejection shapes.
    const productError = result.error.details;
    const productCode = productError?.code;
    const code = productCode === 'APPLY_FAILED' ? 'failed' : productCode;
    if (registryGapDefinitions.some(definition => definition.id === id)
        && ['invalid-params', 'not-available', 'failed', 'rejected'].includes(code)) {
      return { ok: false, error: { code, message: productError.message, details: productError.details } };
    }
    if (!['invalid-params', 'not-available', 'failed'].includes(code)) return result;
    const details = code === 'not-available' && productError.path === 'surfaces'
      && productError.details?.surfacesSuppressed === true ? productError.details : productError;
    return { ...result, error: { ...result.error, code, details } };
  }
  global.VibeMolCommands = Object.freeze({ kind, version, list, describe, run });
})(window);
