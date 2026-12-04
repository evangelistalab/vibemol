"""Approved section inventories and independent evidence for split browser suites."""

import ast
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re

PREMERGE = 'tests/e2e/premerge.py'
PREMERGE_BROWSER_SECTIONS = (
    'atomic_identity', 'scene_creation', 'molecule_styles', 'orbital_reference_presets', 'imports',
    'psi4_frequencies', 'cfour_frequencies', 'xyz_units', 'clipboard_roundtrip', 'clipboard_edit_selection',
    'persistence', 'batch_export', 'orbital_group_appearance', 'molden_group_appearance',
    'molden_browsing', 'molden_fractional_occupations', 'arithmetic', 'synchronized_trajectories',
    'run_commands', 'run_embed_bridge',
)
PREMERGE_SECTIONS = (*PREMERGE_BROWSER_SECTIONS, 'edit_api_matrix', 'edit_testing_matrix')
SECTION_SOURCES = {PREMERGE: {
    **{section: (PREMERGE, section) for section in PREMERGE_BROWSER_SECTIONS[1:]},
    'atomic_identity': ('tests/e2e/atomic_identity.py', 'run'),
    'edit_api_matrix': ('tests/e2e/edit_api.py', 'run_matrix'),
    'edit_testing_matrix': ('tests/e2e/edit_testing_adapters.py', 'run_matrix'),
}}


def expected_entry_points(plan, manifest):
    parts = plan.get('parts', {})
    assert set(parts) <= set(SECTION_SOURCES), 'Suite does not support parts'
    entries = set(manifest['suites']) - parts.keys()
    for suite, groups in parts.items():
        assert suite in manifest['suites'] and len(groups) >= 2
        known = SECTION_SOURCES[suite]
        totals = Counter()
        sections = []
        for name, group in groups.items():
            assert re.fullmatch(r'[a-z][a-z0-9-]*', name), f'Invalid part name: {name}'
            assert group['sections'], f'Empty part: {name}'
            sections.extend(group['sections'])
            counts = group['checkpointCounts']
            assert all(type(n) is int and n > 0 for n in counts.values()), (name, counts)
            totals.update(counts)
            entries.add(f'{suite}#{name}')
        assert Counter(sections) == Counter(known.keys()), f'Missing or duplicate sections: {suite}'
        assert totals == manifest.get('checkpointCounts', {}).get(suite, {}), (suite, dict(totals))
    return entries


def spec(plan, entry):
    path, _, part = entry.partition('#')
    return plan['parts'][path][part] if part else None


def suite_path(entry):
    return entry.split('#', 1)[0]


def artifact_folder(entry):
    path, _, part = entry.partition('#')
    return Path(path).stem + ('--' + part if part else '')


def section_hashes(suite, sections, read_source):
    hashes = {}
    parsed = {}
    for name in sections:
        path, function = SECTION_SOURCES[suite][name]
        if path not in parsed:
            source = read_source(path)
            parsed[path] = (source, ast.parse(source))
        source, tree = parsed[path]
        nodes = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == function]
        assert len(nodes) == 1, (path, function)
        hashes[name] = hashlib.sha256(ast.get_source_segment(source, nodes[0]).encode()).hexdigest()
    return hashes


def completed_sections(log, sections, *, successful):
    starts, completions = [], []
    for line in log.splitlines():
        prefix, _, payload = line.partition(' ')
        if prefix == '[premerge-section-start]':
            starts.append(json.loads(payload)['section'])
        if prefix == '[premerge-section-completion]':
            record = json.loads(payload)
            elapsed = record['wallTimeSeconds']
            assert type(elapsed) in (float, int) and math.isfinite(elapsed) and elapsed >= 0, record
            completions.append(record)
    done = [r['section'] for r in completions]
    assert starts == sections[:len(starts)], ('Unexpected section starts', starts, sections)
    assert done == starts[:len(done)], ('Unexpected section completions', done, starts)
    if successful:
        assert done == starts == sections, ('Incomplete successful part', starts, done, sections)
    return completions


def select(assignments, selected):
    return {name: matches for name, entries in assignments.items()
            if (matches := [entry for entry in entries
                            if entry in selected or suite_path(entry) in selected])}
