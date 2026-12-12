(function (global) {
  'use strict';

  function check(document, { mode, capabilities } = {}, readRecords) {
    const format = global.VibeMolResultsFormat;
    const defaultProfile = document?.version === 2 ? format.BROWSER_CAPABILITIES : format.BROWSER_CORE_CAPABILITIES;
    const report = new global.VibeMolResultsReport.Report(document, {
      mode, capabilities: capabilities === undefined ? defaultProfile : capabilities,
    });
    const validation = global.VibeMolResultsShape;
    const { shape, model } = document?.version === 1 ? validation.validateLegacyShape(document, report)
      : { shape: validation.validateShape(document, report), model: document };
    const transitionGaps = readRecords ? new Map() : undefined;
    let propertySchemas;
    if (!report.fatal) {
      const relations = global.VibeMolResultsRelations.validateRelations(model, shape);
      const containment = global.VibeMolResultsContainment;
      containment.containStructure(relations);
      global.VibeMolResultsInvariants.evaluateInvariants(relations, transitionGaps);
      containment.containReferences(relations);
      if (readRecords && document?.version === 2) propertySchemas = relations.propertySchemas;
    }
    // The report remains the public contract. Record construction also needs the
    // containment decisions, decoded buffers and the gaps the checks actually used.
    if (readRecords) readRecords({
      fatal: report.fatal,
      usable: path => report.usable(path),
      decode: (value, path) => shape.value(path, value),
      transitionGaps,
      ...(propertySchemas ? { propertySchemas } : {}),
    });
    return report.result();
  }

  const own = (value, field) => Object.hasOwn(value, field);
  const diagnosticPath = path => '$' + path.map(item => typeof item === 'number' ? `[${item}]` : `.${item}`).join('');

  function readResultsFields(value, path, fields, reader) {
    return Object.fromEntries(fields.filter(field => own(value, field) && reader.usable(path.concat(field)))
      .map(field => [field, reader.decode(value[field], path.concat(field))]));
  }

  function readResultsRows(values, path, reader, project) {
    if (!Array.isArray(values) || !reader.usable(path)) return [];
    return values.flatMap((value, i) => {
      const at = path.concat(i);
      return reader.usable(at) ? [project(value, at, i)] : [];
    });
  }

  function resultsMarks(report) {
    const marks = new Map();
    for (const { path, status, reason, code } of report.checks) {
      if (status === 'verified') continue;
      if (status === 'unverified' && marks.has(path)) continue;
      marks.set(path, { status, ...(reason ? { reason } : {}), ...(code ? { code } : {}) });
    }
    for (const { path, code } of report.rejected) marks.set(path, { status: 'rejected', code });
    return marks;
  }

  function displayFieldMarks(value, path, fields, reader, marks) {
    const output = {};
    for (const field of fields) {
      const at = path.concat(field);
      const mark = marks.get(diagnosticPath(at));
      if (mark) output[field] = mark;
      else if (own(value, field) && !reader.usable(at)) output[field] = { status: 'unverified', reason: 'missing-input' };
    }
    return output;
  }

  function readResultState(value, path, reader, marks, sectors, version) {
    const fields = ['index', 'label', 'energy', 'multiplicity', 'sector', 'displayEnergy', 'gradient', 'gradientOf', 'dipole', 'dipoleStage'];
    const row = readResultsFields(value, path, fields, reader);
    const sector = sectors.get(row.sector);
    if (row.multiplicity === undefined && sector?.multiplicity !== undefined) row.multiplicity = sector.multiplicity;
    if (Array.isArray(value.energies) && reader.usable(path.concat('energies'))) {
      row.energies = readResultsRows(value.energies, path.concat('energies'), reader, (entry, at) => ({
        ...readResultsFields(entry, at, ['id', 'stage', 'kind', 'value', 'label', 'components'], reader),
        marks: displayFieldMarks(entry, at, ['stage', 'value', 'components'], reader, marks),
      }));
    }
    const configPath = path.concat('configurations');
    if (version === 2 && own(value, 'configurations') && reader.usable(configPath)) {
      const config = value.configurations;
      const configFields = ['set', 'rows', 'basis', 'entries', 'representedWeight', 'truncation', 'totalCount'];
      const marksByField = displayFieldMarks(config, configPath, configFields, reader, marks);
      const mark = marks.get(diagnosticPath(configPath));
      if (mark) marksByField.configurations = mark;
      row.configurations = { ...readResultsFields(config, configPath, configFields, reader), marks: marksByField };
    }
    row.marks = displayFieldMarks(value, path, fields, reader, marks);
    return row;
  }

  function readResultTransition(value, path, index, reader, marks) {
    const fields = ['from', 'to', 'dipole', 'dipoleImag', 'oscillatorStrength', 'gap', 'stage', 'gauge'];
    const row = readResultsFields(value, path, fields, reader);
    const excitationEh = reader.transitionGaps.get(index) ?? null;
    row.gap = excitationEh === null ? null : row.gap ?? { value: excitationEh };
    row.excitationEh = excitationEh;
    row.marks = displayFieldMarks(value, path, fields, reader, marks);
    return row;
  }

  function readResultProperties(doc, reader, marks) {
    const fields = ['property', 'values', 'state', 'ensemble', 'stage', 'set', 'rows', 'space', 'pictureChange', 'measure', 'label'];
    const properties = doc.properties;
    return readResultsRows(properties?.entries, ['properties', 'entries'], reader, (entry, path, index) => {
      const schema = reader.propertySchemas.get(index);
      if (!schema) return null;

      const { owner, shape, unit, convention, originDependent } = schema;
      const values = readResultsFields(entry, path, fields, reader);
      if (!own(values, 'values')) return null;
      if (originDependent) {
        const origin = own(entry, 'origin') ? readResultsFields(entry, path, ['origin'], reader).origin
          : own(properties, 'dipoleOrigin') ? readResultsFields(properties, ['properties'], ['dipoleOrigin'], reader).dipoleOrigin
          : [0, 0, 0];
        if (origin !== undefined) values.origin = origin;
      }
      const markFields = originDependent ? fields.concat('origin') : fields;
      return { owner, shape: shape.slice(), unit, convention, custom: schema.custom === true, ...values,
        marks: displayFieldMarks(entry, path, markFields, reader, marks) };
    }).filter(Boolean);
  }

  function readResultDisplay(doc, reader, report) {
    const marks = resultsMarks(report);
    const sectors = new Map(readResultsRows(doc.sectors, ['sectors'], reader,
      (value, path) => [value.id, readResultsFields(value, path, ['multiplicity'], reader)]));
    const stages = readResultsRows(doc.stages, ['stages'], reader,
      (value, path) => readResultsFields(value, path, ['id', 'method', 'label'], reader));
    const states = readResultsRows(doc.states, ['states'], reader,
      (value, path) => readResultState(value, path, reader, marks, sectors, doc.version));
    const transitions = readResultsRows(doc.transitions, ['transitions'], reader,
      (value, path, index) => readResultTransition(value, path, index, reader, marks));
    const spectrumFields = ['id', 'density', 'space', 'stage', 'label', 'occupations'];
    const spectra = doc.version === 2 ? { spectra: readResultsRows(doc.orbitals?.spectra, ['orbitals', 'spectra'], reader,
      (value, path) => ({
        ...readResultsFields(value, path, spectrumFields, reader),
        marks: displayFieldMarks(value, path, ['stage', 'occupations'], reader, marks),
      })) } : {};
    const properties = doc.version === 2 ? { properties: readResultProperties(doc, reader, marks) } : {};
    return { version: 2, report, stages, states, transitions, ...spectra, ...properties,
      structure: readResultsFields(doc.structure, ['structure'], ['atomicNumbers', 'coordinates', 'charge'], reader) };
  }

  function read(document) {
    let reader;
    const report = global.VibeMolResultsFormat.check(document, { mode: 'interactive' }, result => { reader = result; });
    const display = reader.fatal ? null : readResultDisplay(document, reader, report);
    return { reader, report, display };
  }

  global.VibeMolResultsCore = Object.freeze({
    check,
    read,
    BROWSER_CORE_CAPABILITIES: global.VibeMolResultsReport.BROWSER_CORE_CAPABILITIES,
    BROWSER_CAPABILITIES: global.VibeMolResultsReport.BROWSER_CAPABILITIES,
  });
})(typeof window !== 'undefined' ? window : globalThis);
