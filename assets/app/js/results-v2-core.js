(function (global) {
  'use strict';

  function check(document, options) {
    const report = new global.VibeMolResultsReport.Report(document, options);
    const validation = global.VibeMolResultsShape;
    const { shape, model } = document?.version === 1 ? validation.validateLegacyShape(document, report)
      : { shape: validation.validateShape(document, report), model: document };
    if (!report.fatal) {
      const relations = global.VibeMolResultsRelations.validateRelations(model, shape);
      const containment = global.VibeMolResultsContainment;
      containment.containStructure(relations);
      global.VibeMolResultsInvariants.evaluateInvariants(relations);
      containment.containReferences(relations);
    }
    return report.result();
  }

  global.VibeMolResultsCore = Object.freeze({
    check,
    BROWSER_CORE_CAPABILITIES: global.VibeMolResultsReport.BROWSER_CORE_CAPABILITIES,
  });
})(typeof window !== 'undefined' ? window : globalThis);
