"""Keep each original Looks case and its evidence source in exactly one part."""

import ast
from collections import Counter
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[2]
ORIGINAL = '928be9df7a5197659a48445ddd6a1f9e79c0d907'
ORDERED_GLASS_EDITS = [
    ("==['Physical','Smooth (Phong)','Toon']",
     "==['Physical','Smooth (Phong)','Toon','Glass']"),
    ("'toon':['ink','toon']}",
     "'toon':['ink','toon'],'glass':['glass','glass-shiny']}"),
    ("defaults={'physical':'basic','phong':'classic','toon':'toon'}",
     "defaults={'physical':'basic','phong':'classic','toon':'toon','glass':'glass'}"),
    ("for model in ['phong','toon','physical']:",
     "for model in ['phong','toon','glass','physical']:"),
    ("            assert page.locator('#appearanceMaterialEmission').is_visible()\n",
     "            assert page.locator('#appearanceMaterialEmission').is_visible()==(model!='glass')\n            assert page.locator('input[name=glassGloss]').is_visible()==(model=='glass')\n"),
    ("for look in ['toon','kit','opal',",
     "for look in ['toon','kit','glass','opal',"),
    ("==['Basic','Classic','Ink','Kit','Opal','Porcelain','Toon']",
     "==['Basic','Classic','IBOView','IBOView, shiny','Ink','Kit','Opal','Porcelain','Toon']"),
    ('seven presets, shared material',
     'nine presets, shared material'),
    (',mesh.userData.vmWboit?.accumMaterial.uuid,mesh.userData.vmWboit?.revealMaterial.uuid',
     ',...Object.values(mesh.userData.vmWboit?.passes || {}).map(mat=>mat.uuid)'),
    ('        const cache=mesh.userData.vmWboit;\n        return [cache.accumMaterial,cache.revealMaterial].map(mat=>mat.userData.vmWboitPass.uniforms.uWboitAlpha.value);\n',
     '        return Object.values(mesh.userData.vmWboit.passes).map(mat=>mat.userData.vmWboitPass.uniforms.uWboitAlpha.value);\n'),
    ('reusable surface/WBOIT materials',
     'reusable surface and transparent-pass materials'),
    ("            assert mats and all(mat['type']==shaders[expected['model']] for mat in mats),(look['id'],slot,mats)\n",
     "            glass='glass' in expected\n            assert mats and all(mat['type']==shaders['phong' if glass else expected['model']] for mat in mats),(look['id'],slot,mats)\n            if glass:continue\n"),
    ('seven exact preset materials',
     'nine exact preset materials'),
]


class LooksSplitTests(unittest.TestCase):
    def test_case_and_checkpoint_union_is_exact(self):
        def old(path):
            return subprocess.check_output(['git', 'show', ORIGINAL + ':' + path], cwd=ROOT, text=True)

        shared = 'tests/e2e/looks.py'
        original_source = old(shared)
        original = ast.parse(original_source)
        original_main = next(node for node in original.body if isinstance(node, ast.FunctionDef) and node.name == 'main')
        original_cases = next(node.iter for node in ast.walk(original_main)
                              if isinstance(node, ast.For) and isinstance(node.iter, ast.List))
        manifest_path = 'tests/baselines/browser-suite.json'
        manifest = json.loads((ROOT / manifest_path).read_text())
        part_names = [suite for suite in manifest['suites'] if suite.startswith('tests/e2e/looks_')]
        self.assertEqual(len(part_names), 3)
        cases = []
        markers = Counter()
        for part in part_names:
            tree = ast.parse((ROOT / part).read_text())
            inventory = next(node.value for node in tree.body if isinstance(node, ast.Assign)
                             and node.targets[0].id == 'CASES')
            cases.extend(node.id for node in inventory.elts)
            markers.update(manifest['checkpointCounts'].get(part, {}))
        self.assertEqual(Counter(cases), Counter(node.id for node in original_cases.elts))
        self.assertEqual(len(cases), len(set(cases)))
        self.assertEqual(markers, Counter(json.loads(old(manifest_path))['checkpointCounts'].get(shared, {})))

        # Looks has legacy non-JSON comparand logs as well; pin the original bodies.
        def cases_in(module):
            return {node.name: ast.dump(node) for node in module.body
                    if isinstance(node, ast.FunctionDef) and node.name not in ('main', 'run_cases')}

        # All 15 native Looks Undo actions moved to the shared toolbar in 0.10.24.
        old_click = "page.locator('#lookUndo').click()"
        self.assertEqual(original_source.count(old_click), 15)
        source = original_source.replace(old_click, "page.locator('#undoBtn').click()")
        # Glass and ordered transparent surfaces (0.15.0) changed these lines and no others.
        for before, after in ORDERED_GLASS_EDITS:
            with self.subTest(before=before):
                self.assertEqual(source.count(before), 1)
            source = source.replace(before, after)
        expected = ast.parse(source)
        self.assertEqual(cases_in(ast.parse((ROOT / shared).read_text())), cases_in(expected))
