"""The percentage that a surface encloses: panel, commands, Undo, sessions and Figure."""

from base64 import b64decode
import hashlib
import json
import math
import os
from pathlib import Path
import time

from build_commands import marker
from history_commands import fixture, run, state
from measure_surface_commands import call, panel, surface
from scene_element_colors import workspace

DASH = '\u2014'
FIELD = 'input[name="enclosedPercent"]'
# Atoms (Z, x, y, z) in bohr and terms n z^3/pi exp(-2 z r), as in the unit tests.
WATER = [(8, 0, 0, 0.221665), (1, 0, 1.430901, -0.886659), (1, 0, -1.430901, -0.886659)]
TERMS = {1: [(1, 1.2)], 8: [(2, 7.7), (6, 2.2)]}
READ = ('iso', 'autoIso', 'enclosedPercent', 'enclosedMeasured')


def density(x, y, z):
    return sum(n*zeta**3/math.pi*math.exp(-2*zeta*math.dist((x, y, z), atom[1:]))
               for atom in WATER for n, zeta in TERMS[atom[0]])


def water_cube():
    h, n = 0.2/0.529177210903, (41, 49, 44)
    origin = (-20*h, -1.430901 - 20*h, -0.886659 - 20*h)
    lines = ['Water', 'Model density', f'{len(WATER)} ' + ' '.join(f'{x:.6f}' for x in origin)]
    lines += [f'{n[i]} ' + ' '.join(f'{h if i == j else 0:.6f}' for j in range(3)) for i in range(3)]
    lines += [f'{atom[0]} {atom[0]:.6f} ' + ' '.join(f'{x:.6f}' for x in atom[1:]) for atom in WATER]
    values = [f'{density(origin[0]+i*h, origin[1]+j*h, origin[2]+k*h):.5E}'
              for i in range(n[0]) for j in range(n[1]) for k in range(n[2])]
    return {'name': 'water-density.cube', 'text': '\n'.join(lines + [' '.join(values)]) + '\n'}


def field(p):
    row = p.locator(FIELD).evaluate('e => ({value:e.value, readOnly:e.readOnly, disabled:e.disabled, tip:e.dataset.tooltip})')
    marker('enclosed-percent', field=row)
    return row


def size(p, sid):
    return p.evaluate("""id => {
        const g = __colorGraph.getLayerById(id).posMesh.geometry;
        g.computeBoundingBox();
        const {min, max} = g.boundingBox;
        return ['x', 'y', 'z'].map(axis => max[axis] - min[axis]);
    }""", sid)


def numbers(row):
    return {key: row[key] for key in READ}


def set_percent(p, value):
    p.evaluate("()=>VibeMolWorkbench.open('inspector')")
    p.locator('#inspectorObjectTab').click()
    p.locator(FIELD).fill(value)
    p.locator(FIELD).press('Enter')


def density_cases(p):
    first = surface(p)
    assert first['quantity'] == 'density' and not first['autoIso'] and first['enclosedPercent'] == 95
    shown = field(p)
    assert shown['readOnly'] and shown['value'] == '93' and 'electrons' in shown['tip'], shown
    assert round(first['enclosedMeasured']) == 93

    sid = first['id']
    auto = call(p, 'surfaces.configure', id=sid, autoIso=True)
    assert abs(auto['iso']/0.013898 - 1) < 0.05 and abs(auto['enclosedMeasured'] - 95) < 1e-6, auto
    assert field(p) == dict(field(p), value='95', readOnly=False, disabled=False)

    # The panel: one step, a larger surface, exact Undo and Redo.
    before, small = state(p), size(p, sid)
    set_percent(p, '98')
    wide = surface(p)
    assert wide['enclosedPercent'] == 98 and wide['iso'] < auto['iso'] and abs(wide['iso']/0.0038485 - 1) < 0.05
    assert all(a > b for a, b in zip(size(p, sid), small))
    assert state(p)['undo'] == before['undo'] + 1 and state(p)['nextUndo'] == 'Isovalue'
    call(p, 'history.undo')
    assert surface(p) == auto and field(p)['value'] == '95'
    call(p, 'history.redo')
    assert surface(p) == wide and field(p)['value'] == '98'
    set_percent(p, '98')
    set_percent(p, 'none')
    assert surface(p) == wide and state(p)['undo'] == before['undo'] + 1 and field(p)['value'] == '98'
    call(p, 'history.undo')

    # The command: the same numbers and the same step.
    assert call(p, 'surfaces.configure', id=sid, step='Isovalue', enclosedPercent=98) == wide
    assert call(p, 'surfaces.configure', id=sid, enclosedPercent=98) == wide
    set_percent(p, '')
    assert surface(p) == auto
    set_percent(p, '250')
    assert surface(p)['enclosedPercent'] == 99
    assert call(p, 'surfaces.configure', id=sid, step='Isovalue', enclosedPercent=None) == auto
    mixed = call(p, 'surfaces.configure', id=sid, step='Appearance', enclosedPercent=90, opacity=0.5)
    assert mixed['enclosedPercent'] == 90 and mixed['opacity'] == 0.5
    call(p, 'history.undo')
    assert surface(p) == dict(auto, opacity=first['opacity'])

    for bad in [dict(enclosedPercent=90, iso=0.02), dict(enclosedPercent=90, autoIso=False),
                dict(enclosedPercent=0), dict(enclosedPercent=100), dict(enclosedPercent='90')]:
        call(p, 'surfaces.configure', id=sid, refusal='invalid-params', **bad)
    assert surface(p) == auto

    # By hand the field only reports. The chosen percentage waits for Auto-iso.
    call(p, 'surfaces.configure', id=sid, step='Isovalue', enclosedPercent=97)
    panel(p, 'autoIsoBtn', False)
    depth = state(p)
    for iso, share in [(0.002, 98.8), (0.05, 88.4)]:
        panel(p, 'iso', iso)
        row, shown = surface(p), field(p)
        assert not row['autoIso'] and row['enclosedPercent'] == 97 and abs(row['enclosedMeasured'] - share) < 1, row
        assert shown['readOnly'] and abs(float(shown['value']) - row['enclosedMeasured']) <= 0.5, shown
    assert field(p)['value'] == '89' and state(p)['undo'] == depth['undo'] + 2
    panel(p, 'autoIsoBtn', True)
    assert field(p)['value'] == '97' and surface(p)['enclosedPercent'] == 97

    # From a hand-set isovalue, one step turns Auto-iso on and Undo turns it off.
    manual = call(p, 'surfaces.configure', id=sid, step='Isovalue', iso=0.02)
    call(p, 'surfaces.configure', id=sid, step='Isovalue', enclosedPercent=98)
    call(p, 'history.undo')
    assert surface(p) == manual


def session_cases(p):
    sid = surface(p)['id']
    call(p, 'surfaces.configure', id=sid, step='Isovalue', enclosedPercent=98)
    saved = surface(p)
    document = json.loads(call(p, 'session.export'))

    def reopen(version, **changes):
        document['appVersion'] = version
        for layer in document['graph']['scenes'][0]['layers']:
            if layer['kind'] == 'cube':
                layer.update(changes)
                for key in [key for key, value in changes.items() if value is None]:
                    del layer[key]
        run(p, 'session.import', {'text': json.dumps(document)})
        row = surface(p)
        marker('enclosed-percent', session=version, row=row)
        return row

    assert numbers(reopen('0.14.0')) == numbers(saved)
    # 0.13 weighted a density by its square. The saved picture stays, also after a redraw.
    old = reopen('0.13.1', enclosedPercent=None, iso=0.8)
    assert old['iso'] == 0.8 and not old['autoIso'] and old['enclosedPercent'] == 95
    call(p, 'surfaces.configure', id=old['id'], visible=False)
    assert numbers(call(p, 'surfaces.configure', id=old['id'], visible=True)) == numbers(old)
    # A pending isovalue was never drawn, so the new rule applies.
    pending = reopen('0.13.1', autoIso=True, autoIsoEnabled=True, isoPending=True)
    assert pending['autoIso']


def orbital_cube(p):
    call(p, 'files.importExample', id='sample-cube', clearFirst=True)
    row = call(p, 'surfaces.configure', id=surface(p)['id'], autoIso=True)
    assert row['quantity'] == 'orbital' and row['iso'] == 0.044056908769719086, row
    assert field(p)['value'] == '85' and 'electron in this orbital' in field(p)['tip']
    document = json.loads(call(p, 'session.export'))
    document['appVersion'] = '0.13.1'
    run(p, 'session.import', {'text': json.dumps(document)})
    assert numbers(surface(p)) == numbers(row)


def deferred_orbitals(p):
    def orbitals():
        rows = {row['name']: row for row in call(p, 'surfaces.list')['surfaces']}
        return rows['MO 10'], rows['MO 11'], rows

    call(p, 'files.load', files=[fixture('molden')], options={'clearFirst': True})
    call(p, 'orbitals.show', indices=[10])
    shown, hidden, rows = orbitals()
    assert shown['quantity'] == hidden['quantity'] == 'orbital' and hidden['enclosedPercent'] == 85
    assert [name for name, row in rows.items() if row['enclosedMeasured'] is not None] == ['MO 10']
    group = p.evaluate('id => __colorGraph.getLayerById(id).parentId', shown['id'])
    p.locator(f'.vm-outliner-row[data-id="{group}"]').click()
    assert field(p)['value'] == DASH and field(p)['readOnly']
    panel(p, 'autoIsoBtn', True)
    assert field(p)['value'] == '85'
    depth = state(p)
    set_percent(p, '70')
    shown, hidden, rows = orbitals()
    assert {row['enclosedPercent'] for row in rows.values()} == {70} and state(p)['undo'] == depth['undo'] + 1
    # No other grid was evaluated by the read-out, the list or the edit.
    assert [name for name, row in rows.items() if row['enclosedMeasured'] is not None] == ['MO 10']
    assert abs(shown['enclosedMeasured'] - 70) < 1, shown
    call(p, 'orbitals.show', indices=[11])
    late = orbitals()[1]
    assert abs(late['enclosedMeasured'] - 70) < 1, late
    result = call(p, 'orbitals.configure', step='Orbitals', indices=[11, 12], enclosedPercent=90)['orbitals']
    marker('enclosed-percent', configured=result)
    assert [row['enclosedPercent'] for row in result] == [90, 90]
    assert abs(result[0]['enclosedMeasured'] - 90) < 1 and result[1]['enclosedMeasured'] is None
    call(p, 'orbitals.configure', refusal='invalid-params', indices=[11], enclosedPercent=90, iso=0.02)
    call(p, 'history.undo')
    assert orbitals()[1] == late


def figure(p):
    def picture():
        image = call(p, 'figure.export', format='png', widthIn=2, dpi=100, sharedIso=False, camera='current')
        return hashlib.sha256(b64decode(image['dataBase64'])).hexdigest()

    call(p, 'files.load', files=[water_cube()], options={'clearFirst': True})
    sid = surface(p)['id']
    pictures = {}
    for percent in (80, 98):
        iso = call(p, 'surfaces.configure', id=sid, step='Isovalue', enclosedPercent=percent)['iso']
        automatic = picture()
        # The same number by hand only switches Auto-iso off, which is no step.
        call(p, 'surfaces.configure', id=sid, iso=iso)
        pictures[percent] = automatic, picture()
    marker('enclosed-percent', figures=pictures)
    assert all(a == b for a, b in pictures.values()) and pictures[80] != pictures[98]


def run_enclosed_percent_cases(browser, url):
    start = time.monotonic()
    marker('enclosed-percent-start', load=os.getloadavg()[0])
    with workspace(browser, url) as p:
        call(p, 'files.load', files=[water_cube()], options={'clearFirst': True})
        density_cases(p)
        session_cases(p)
        orbital_cube(p)
        deferred_orbitals(p)
        figure(p)
    marker('enclosed-percent-completion', elapsedSeconds=time.monotonic()-start, load=os.getloadavg()[0])


if __name__ == '__main__':
    from helpers import run_http_server
    from playwright.sync_api import sync_playwright
    with run_http_server(Path(__file__).resolve().parents[2]) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            run_enclosed_percent_cases(browser, url)
        finally:
            browser.close()
