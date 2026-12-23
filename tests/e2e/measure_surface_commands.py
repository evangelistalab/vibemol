"""Measurements and individual grid surfaces through the same paths as the controls."""

from base64 import b64decode
import hashlib
import json
import math
import os
from pathlib import Path
import time

from build_commands import marker
from history_commands import fixture, pick_atom, select_mode, state
from scene_element_colors import workspace
from scene_styles import meshes

CLASSES = {
    'measure.list': 'none', 'measure.value': 'none', 'measure.add': 'step', 'measure.remove': 'step',
    'measure.clear': 'step', 'measure.configure': 'step', 'surfaces.list': 'none', 'surfaces.configure': 'step',
}


def call(p, command, *, step=None, refusal=None, **params):
    before = state(p)
    result = p.evaluate('([id, params]) => VibeMolCommands.run(id, params)', [command, params])
    after = state(p)
    marker('measure-surface', command=command, params=list(params), before=before, after=after,
           expectedStep=step, error=result.get('error'))
    assert result['ok'] == (refusal is None), result
    if refusal:
        assert result['error']['code'] == refusal, result
    if command in ('files.load', 'files.importExample'):
        assert after['undo'] == after['redo'] == 0
    elif command in ('history.undo', 'history.redo'):
        source, dest = ('undo', 'redo') if command == 'history.undo' else ('redo', 'undo')
        assert after[source] == before[source] - 1 and after[dest] == before[dest] + 1
        assert result['value']['label'] == before['next' + source.title()]
    elif step:
        assert after == dict(undo=before['undo']+1, redo=0, nextUndo=step, nextRedo=None), after
    else:
        assert before == after, (before, after)
    return result['error'] if refusal else result['value']


def geometry(p, source):
    call(p, 'files.load', files=[source], options={'clearFirst': True})
    volume = json.loads(call(p, 'structure.export'))['volume']
    assert volume['units'] == 'angstrom'
    points = [tuple(atom[k] for k in 'xyz') for atom in volume['atoms']]
    return [atom['id'] for atom in call(p, 'edit.context')['atoms']], points


def subtract(a, b):
    return tuple(x-y for x, y in zip(a, b))


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return y*w-z*v, z*u-x*w, x*v-y*u


def value(p, ids, kind, expected):
    row = call(p, 'measure.value', atomIds=ids)
    marker('measure-surface', row=row, expected=expected)
    assert row['type'] == kind and row['atomIds'] == ids
    assert abs(row['value'] - expected) <= 1e-9
    return row


def measurements(p):
    ids, points = geometry(p, fixture('xyz'))
    o, h, other = points
    oh = math.dist(o, h)
    distance = value(p, ids[:2], 'distance', oh)
    ordered = [ids[1], ids[0], ids[2]]
    angle = math.acos(dot(subtract(h, o), subtract(other, o)) / (oh * math.dist(o, other)))
    expected = value(p, ordered, 'angle', math.degrees(angle))
    assert call(p, 'measure.list')['entries'] == []
    assert call(p, 'measure.add', step='Angle', atomIds=ordered) == dict(expected, added=True)
    assert call(p, 'measure.add', atomIds=ordered) == dict(expected, added=False)
    assert call(p, 'measure.list')['entries'] == [expected]
    call(p, 'history.undo')
    assert call(p, 'measure.list')['entries'] == []
    call(p, 'history.redo')
    assert call(p, 'measure.list')['entries'] == [expected]
    assert call(p, 'measure.remove', id=expected['id'], step='Delete measurement')['entries'] == []
    for atoms, error in [([ids[0], 'missing'], 'rejected'), ([ids[0]]*2, 'rejected'),
                         (ids+['x', 'y'], 'invalid-params')]:
        for name in ('measure.add', 'measure.value'):
            call(p, name, atomIds=atoms, refusal=error)
    select_mode(p, 'measure')
    for i in (0, 1):
        pick_atom(p, i)
    panel = p.locator('#measurementsPanel tbody .vm-mono')
    rows = call(p, 'measure.list')['entries']
    assert rows == [distance] and panel.all_text_contents() == [distance['label']], rows
    updated = call(p, 'measure.configure', units='bohr', decimals=6, step='Measurement display')
    row, = updated['entries']
    assert updated['units'] == 'bohr' and updated['decimals'] == 6
    assert row['value'] == distance['value'] and row['label'] == f'{oh / 0.529177210903:.6f} Bohr'
    assert panel.all_text_contents() == [row['label']]
    call(p, 'measure.configure', units='bohr', decimals=6)
    assert not call(p, 'measure.clear', step='Clear measurements')['entries']
    call(p, 'measure.clear')
    ids, (a, b, c, d) = geometry(p, {'name': 'torsion.xyz', 'text':
        '4\nTorsion\nH 0 1 0\nC 0 0 0\nC 1.5 0 0\nF 1.5 0.6 -1.1\n'})
    axis = subtract(c, b)
    n1, n2 = cross(subtract(b, a), axis), cross(axis, subtract(d, c))
    expected = math.atan2(dot(cross(n1, n2), axis)/math.hypot(*axis), dot(n1, n2))
    value(p, ids, 'dihedral', math.degrees(expected))


def surface(p):
    row, = call(p, 'surfaces.list')['surfaces']
    assert row['id'] in {target['id'] for target in call(p, 'figure.targets')['targets']}
    return row


def snapshot(p):
    image = b64decode(call(p, 'view.snapshot', width=384, height=320)['dataBase64'])
    assert image.startswith(b'\x89PNG\r\n\x1a\n')
    return hashlib.sha256(image).hexdigest()


def panel(p, name, value):
    p.locator('#' + name).evaluate("""(input, value) => {
        if (input.type === 'checkbox') input.checked = value;
        else input.value = value;
        input.dispatchEvent(new Event('change', {bubbles:true}));
    }""", value)


# The scene_styles fixture has single bonds. The cube also has curved Kit
# connectors, where the geometry belongs to the shaft and two flanges.
# Keep meshes()'s byte comparison and read the finish of each actual mesh.
OBSERVE = """() => {
  window.__structures = () => __colorGraph.getScenes().map(s=>__colorGraph.getLayerById(s.moleculeLayerId));
  window.__meshState = layer => {
    function pieces(group) {
      const result = [];
      group.traverse(m => {
        if (!m.isMesh) return;
        const {material: mat, geometry} = m;
        result.push([geometry.type, m.visible, mat.type, mat.color.getHexString(), mat.vertexColors,
          mat.opacity, mat.shininess, mat.roughness, mat.metalness, mat.clearcoat, mat.emissiveIntensity]);
      });
      return result;
    }
    return {atoms:pieces(layer.renderAtomGroup), bonds:pieces(layer.renderBondGroup)};
  };
}"""


def cube(p):
    call(p, 'files.importExample', id='sample-cube')
    first = surface(p)
    assert first['kind'] == 'cube' and first['grid'] == [79, 74, 57] and first['visible']
    key, sid = first['sceneKey'], first['id']
    call(p, 'scene.setLook', key=key, style='kit', step='Appearance')
    p.evaluate(OBSERVE)
    original = meshes(p)
    marker('measure-surface', atoms=len(original[0]['atoms']), bonds=len(original[0]['bonds']),
           meshHash=original[0]['sha256'])
    assert original[0]['atoms'] and original[0]['bonds']
    look = call(p, 'scene.look', key=key)
    before = snapshot(p)
    change = dict(iso=0.033, opacity=0.63, posColor='#33bb55')
    row = call(p, 'surfaces.configure', id=sid, step='Appearance', **change)
    assert row['enclosedMeasured'] < first['enclosedMeasured']
    assert row == dict(first, **change, colorScheme='custom', enclosedMeasured=row['enclosedMeasured']) == surface(p), row
    after = snapshot(p)
    marker('measure-surface', before=before, after=after, first=first, changed=row)
    assert before != after
    assert call(p, 'scene.look', key=key) == look
    assert meshes(p) == original
    call(p, 'surfaces.configure', id=sid, **change)
    call(p, 'history.undo')
    assert surface(p) == first
    call(p, 'history.redo')
    assert surface(p) == row
    call(p, 'history.undo')
    for name, v in change.items():
        panel(p, name, v)
    observed = surface(p)
    marker('measure-surface', panel=observed, command=row)
    assert observed == row
    call(p, 'history.undo')
    call(p, 'surfaces.configure', id=sid, posColor=change['posColor'], step='Appearance')
    call(p, 'looks.apply', style='toon', step='Look')
    assert surface(p)['posColor'] == row['posColor']
    bad = call(p, 'surfaces.configure', id='unknown', visible=False, refusal='invalid-params')
    assert bad['details']['expected'] == [sid]
    for params in [dict(iso=0.04, autoIso=True), dict(iso=-1), dict(negColor='red'), dict(colorScheme='x')]:
        call(p, 'surfaces.configure', id=sid, visible=False, refusal='invalid-params', **params)
    assert surface(p)['visible']
    call(p, 'surfaces.configure', id=sid, iso=0.04, step='Isovalue')
    call(p, 'history.undo')
    auto = call(p, 'surfaces.configure', id=sid, autoIso=True)
    assert auto['autoIso'] and auto['iso'] != change['iso']
    mixed = call(p, 'surfaces.configure', id=sid, visible=False, autoIso=False, iso=0.05,
                 opacity=0.45, colorScheme='bright', step='Appearance')
    assert not mixed['visible'] and not mixed['autoIso'] and mixed['colorScheme'] == 'bright'
    call(p, 'history.undo')
    undone = surface(p)
    marker('measure-surface', auto=auto, mixed=mixed, undone=undone)
    assert undone == dict(auto, visible=False, autoIso=False)
    call(p, 'history.redo')
    assert surface(p) == mixed


def orbital(p):
    call(p, 'files.load', files=[fixture('molden')], options={'clearFirst': True})
    # scene-sources.reconcile registers hidden metadata for every MO on
    # import. Showing an existing layer must preserve its Figure target ID.
    registered = call(p, 'surfaces.list')['surfaces']
    assert not any(row['visible'] for row in registered)
    first, = [row for row in registered if row['name'] == 'MO 1']
    call(p, 'orbitals.show', indices=[1])
    visible = [row for row in call(p, 'surfaces.list')['surfaces'] if row['visible']]
    marker('measure-surface', registered=len(registered), first=first, visible=visible)
    assert first['enclosedMeasured'] is None and visible[0]['enclosedMeasured'] > 50
    assert visible == [dict(first, visible=True, enclosedMeasured=visible[0]['enclosedMeasured'])]

    # Remove the selected layer through the outliner, then exercise the
    # creation path in addOrbital as well as the reuse path above.
    p.keyboard.press('Delete')
    p.locator('.vm-outliner-context-menu__actions').get_by_role('button', name='Delete', exact=True).click()
    initial = call(p, 'surfaces.list')['surfaces']
    assert len(initial) == len(registered) - 1
    assert first['id'] not in {row['id'] for row in initial}
    call(p, 'orbitals.show', indices=[1])
    shown = call(p, 'surfaces.list')['surfaces']
    initial_ids = {row['id'] for row in initial}
    added = [row for row in shown if row['id'] not in initial_ids]
    marker('measure-surface', initial=len(initial), shown=len(shown), added=added)
    assert len(shown) == len(initial) + 1
    layer, = added
    assert layer['visible'] and layer['kind'] == 'molden' and layer['name'] == first['name']
    assert len(layer['grid']) == 3 and layer['id'] in {t['id'] for t in call(p, 'figure.targets')['targets']}
    hidden = call(p, 'surfaces.configure', id=layer['id'], visible=False)
    assert hidden == dict(layer, visible=False) and hidden in call(p, 'surfaces.list')['surfaces']

    # MO 2 has never been drawn, so Autoiso cannot assign its threshold.
    other, = [row for row in registered if row['name'] == 'MO 2']
    pending_isovalue(p, other['id'])


def pending_isovalue(p, sid):
    def pending():
        return p.evaluate('id => __colorGraph.getLayerById(id).isoPending', sid)

    auto = call(p, 'surfaces.configure', id=sid, autoIso=True)
    marker('measure-surface', auto=auto, pending=pending())
    assert not auto['visible'] and auto['autoIso'] and pending() is True
    manual = call(p, 'surfaces.configure', id=sid, iso=auto['iso'], step='Isovalue')
    marker('measure-surface', manual=manual, pending=pending())
    # The share is unknown only while the isovalue is pending.
    assert auto['enclosedMeasured'] is None
    assert manual == dict(auto, autoIso=False, enclosedMeasured=manual['enclosedMeasured']) and pending() is False
    assert call(p, 'surfaces.configure', id=sid, iso=manual['iso']) == manual
    call(p, 'history.undo')
    marker('measure-surface', undoPending=pending())
    assert pending() is True


def run_measure_surface_cases(browser, url):
    start = time.monotonic()
    marker('measure-surface-start', load=os.getloadavg()[0])
    with workspace(browser, url) as p:
        measurements(p)
    with workspace(browser, url) as p:
        cube(p)
    with workspace(browser, url) as p:
        orbital(p)
    marker('measure-surface-completion', elapsedSeconds=time.monotonic()-start, load=os.getloadavg()[0])


if __name__ == '__main__':
    from helpers import run_http_server
    from playwright.sync_api import sync_playwright
    with run_http_server(Path(__file__).resolve().parents[2]) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            run_measure_surface_cases(browser, url)
        finally:
            browser.close()
