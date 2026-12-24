"""Short agent guidance attached to registry-provided titles."""

INSTRUCTIONS = """Load a file with local_open_files, or send text with files_load.
Inspect the workspace with scene_list, results_describe and orbitals_list.
Present orbitals in View mode with view_setMode and orbitals_show.
Capture with view_snapshot or figure_export. Use local_save_export to write files.
Build with edit_enter, edit_context, build_validate and build_apply."""

BUILD = (
    "Call edit_enter with tool 'build', then edit_context, build_validate and build_apply. "
    "Use system {new: true} for a new molecule or {systemId, fingerprint} from the current "
    "context for an existing one. Each validation and write requires hydrogens "
    "('preserve' or 'adjust') and warnings ('reject' or 'allow'). Use the receipt's context "
    "for the next write. MODE_REQUIRED means enter Edit. For STALE_CONTEXT read edit_context "
    "again and review the request. SOURCE_NOT_EDITABLE requires a static molecule. "
    "Never automatically retry APPLY_FAILED or APPLIED_MISMATCH."
)
BUILD_FIELDS = """Required fields by operation (/ means or)
placeAtom element,position
placeCatalog entryId,entryKind,position,quaternion
growAtom element,anchor,direction/position,bondOrder,attachPolicy
attachFragment entryId,anchor,direction,bondOrder,attachPolicy
replaceHydrogen anchor,hydrogen,bondOrder,element/entryId
fuseFragment entryId,host,bondOrder
insertSelection envelope,position,quaternion
Metals need direction. Omit entryKind for replaceHydrogen.
Check summary.formula before continuing."""
SELECTOR = (
    "Use selector {kind: 'all'}, {kind: 'element', element: 'C'}, {kind: 'labels', "
    "labels: ['C1']}, or {kind: 'ids', ids: [...]}. Labels count from 1 within each "
    "element. Other kinds include fragment (instanceId, role, optional members), component "
    "or piPlane (seed), union or intersection (selectors), and difference (left, right). "
    "Use edit_context for stable IDs. Raw atom indices are not predicates."
)

NOTES = {
    "measure_add": "Use edit_context to find atom IDs. Pass two, three or four distinct IDs in atomIds. "
                   "An angle is centred on the second atom. A repeated measurement returns added=false. "
                   "Use view_setMode with measure to see labels.",
    "measure_value": "Pass two to four ordered atom IDs from edit_context. Returns the value in angstroms "
                     "or degrees without saving it. Use measure_add to keep it.",
    "surfaces_configure": "Get the id from surfaces_list. Use iso for a positive threshold, or enclosedPercent "
                          "(1 to 99) for a surface that holds that share of the electrons. Use opacity from "
                          "0.05 to 1 and posColor or negColor for a custom hex colour. Set visible to false "
                          "to hide just that surface.",
    "scene_setLook": "Load two structures from separate files. Get keys with scene_list, reveal each with "
                     "scene_setVisible, then call scene_setLook on the second with style kit, atomScale 0.8 "
                     "and elementColors "
                     "[{\"element\":\"C\",\"color\":\"#00ff00\"}]. Check scene_look and capture both with "
                     "view_snapshot. Choose a built-in or saved style ID from looks_list. The scene copies "
                     "the style and both sizes, then applies any explicit atomScale and bondScale "
                     "from 0.60 to 1.60. Set style to null to inherit without resetting sizes. "
                     "Set a size, color or colors to null to inherit it.",
    "build_catalog": "Inspect value for entryId, entryKind, attachModes and fusion support. " + BUILD,
    "build_sites": "Use an existing system, one anchor, bondOrder and element or entryId. "
                   "Pass the chosen direction into the Build request. " + BUILD,
    "build_validate": "Inspect value.predicted without committing. " + BUILD + "\n" + BUILD_FIELDS,
    "build_apply": "Send the same fields as the validated request. " + BUILD + "\n" + BUILD_FIELDS,
    "edit_setSelection": "Call edit_enter first. " + SELECTOR,
    "edit_translate": "Enter Edit and supply delta in angstroms. " + SELECTOR,
    "edit_copySelection": "Use the returned value as the insertSelection envelope. " + SELECTOR,
    "files_load": "Supply text or base64 with a name. Set options.units to angstrom or bohr for XYZ "
                  "to avoid a confirmation. Use local_open_files for paths.",
    "orbitals_show": "Surfaces are hidden outside View mode. Call view_setMode with mode 'view' first. "
                     "Use one to eight distinct one-based indices from orbitals_list.",
    "figure_export": "Get panel IDs from figure_targets. Use local_save_export to write PNG or SVG.",
    "view_snapshot": "Defaults to the canvas size. The viewport sets the page size. "
                     "Set width and height explicitly for exact dimensions, 1–4096 pixels each. "
                     "Encoded images are limited to 40 MB.",
}
