"""The Glass finish: its light, cover and order against the formulas, looks, colours per orbital and sessions."""

import json
import math
import os
from pathlib import Path
import time

from build_commands import marker
from history_commands import run, state
from ordered_surfaces import PIXELS, settings
from scene_element_colors import workspace

ROOT = Path(__file__).resolve().parents[2]
BOHR = 0.529177210903
WIDTH, HEIGHT = 480, 400
LIGHTS = [(1, (1, 1, 1.414)), (0.6, (-1.732, -1, 3.464)), (0.5, (1.732, -1, 3.464))]
EXPONENT, ISO = 0.05, 1
FAR = -7
RADIUS = math.sqrt(math.log(2/ISO)/EXPONENT)*BOHR


def call(p, command, **params):
    return run(p, command, params)


def blob(name, z, sign=1):
    """One round lobe of radius RADIUS (angstrom), centred at (0, 0, z) in bohr."""
    n, h = 41, 0.6
    origin = -0.5*(n - 1)*h
    lines = [name, 'blob', f'1 {origin} {origin} {origin}']
    lines += [f'{n} ' + ' '.join(str(h if i == j else 0) for j in range(3)) for i in range(3)]
    axis = [origin + i*h for i in range(n)]
    values = [f'{sign*2*math.exp(-EXPONENT*(x*x + y*y + (w - z)**2)):.5E}' for x in axis for y in axis for w in axis]
    return {'name': name, 'text': '\n'.join(lines + ['1 1 0 0 0', ' '.join(values)]) + '\n'}


def rgb(color):
    return [int(color[i:i+2], 16)/255 for i in (1, 3, 5)]


def sheet(glass, color, opacity, normal):
    """Colour and cover of one lobe, seen along z, from the description of the finish."""
    lit = [(weight, max(0, sum(a*b for a, b in zip(normal, direction))/math.hypot(*direction)))
           for weight, direction in LIGHTS]
    soft = glass['strength']*sum(weight*c**glass['softness'] for weight, c in lit)
    shine = glass['gloss']*sum(weight*(glass['ring']*c**16 + 1.2*c**64) for weight, c in lit)
    shown = [min(1, max(0, channel*soft + shine)) for channel in rgb(color)]
    return shown, min(1, max(0, opacity*soft/max(normal[2], 0.1)))


def over(layers):
    """Blend front to back over white, in the colours of the screen."""
    seen = [1, 1, 1]
    for shown, cover in reversed(layers):
        seen = [cover*a + (1 - cover)*b for a, b in zip(shown, seen)]
    return [255*v for v in seen]


def glass_of(p):
    return p.evaluate("()=>VibeMolAppearanceLooks.snapshot().settings['appearance.rendering'].material.glass")


def set_glass(p, **patch):
    p.evaluate("glass => VibeMolAppearanceLooks.edit('material', {glass})", patch)


def surfaces(p):
    return call(p, 'surfaces.list')['surfaces']


def pixels(p, *places):
    """The colours at these distances (angstrom) right of the middle, in an orthographic view 6 angstrom high."""
    data = call(p, 'view.snapshot', width=WIDTH, height=HEIGHT)['dataBase64']
    return p.evaluate("""async ([data, places]) => {
        const {data: pixels, width, height} = await __orderedPixels(data);
        return places.map(x => {
            const i = 4*(width*(height >> 1) + (width >> 1) + x);
            return [0, 1, 2].map(c => (pixels[i - 4 + c] + pixels[i + c])/2);
        });
    }""", [data, [round(x*HEIGHT/6) for x in places]])


def compare(case, expected, seen, **details):
    marker('glass', case=case, expected=expected, seen=seen, **details)
    assert max(abs(a - b) for a, b in zip(expected, seen)) <= 4, (case, expected, seen, details)


def look_along_z(p):
    call(p, 'view.set', projection='orthographic')
    call(p, 'view.pose', position=[0, 0, 30], target=[0, 0, 0], up=[0, 1, 0], zoom=1)
    half = p.evaluate("""()=>{
        let half = null;
        const project = THREE.OrthographicCamera.prototype.updateProjectionMatrix;
        THREE.OrthographicCamera.prototype.updateProjectionMatrix = function () {
            if (Math.abs(this.position.z - 30) < 1e-6 && this.top > 1) half = this.top/this.zoom;
            return project.call(this);
        };
        try { VibeMolOrbitals.setPose({zoom: 1}); } finally { THREE.OrthographicCamera.prototype.updateProjectionMatrix = project; }
        return half;
    }""")
    call(p, 'view.pose', zoom=half/3)


def shading(p):
    """Both phases show their outside, in the colour and cover of the description."""
    call(p, 'files.load', files=[blob('plus.cube', 0), blob('minus.cube', 0, -1)], options={'clearFirst': True})
    ids = {row['name']: row['id'] for row in surfaces(p)}
    for look in ['glass', 'glass-shiny']:
        call(p, 'looks.apply', style=look, colors=look)
        set_glass(p, depthFade=0)
        look_along_z(p)
        glass = glass_of(p)
        for name, key in [('plus.cube', 'posColor'), ('minus.cube', 'negColor')]:
            for row in ids.values():
                call(p, 'surfaces.configure', id=row, visible=row == ids[name], iso=ISO)
            color = next(row[key] for row in surfaces(p) if row['id'] == ids[name])
            places = (0.5, 1, 1.5)
            for x, seen in zip(places, pixels(p, *places)):
                normal = (x/RADIUS, 0, math.sqrt(1 - (x/RADIUS)**2))
                compare('shading', over([sheet(glass, color, 0.6, normal)]), seen, look=look, lobe=name, x=x)


def order_and_fade(p):
    """Two lobes blend in the colours of the screen, front to back. Far ones fade."""
    call(p, 'looks.apply', style='glass', colors='glass')
    call(p, 'files.load', files=[blob('far.cube', FAR), blob('near.cube', 4.5)], options={'clearFirst': True})
    rows = {row['name']: row for row in surfaces(p)}
    assert [(row['colorScheme'], row['posColor']) for row in rows.values()] == [('orbital', '#334b80'), ('orbital', '#b55505')]
    set_glass(p, depthFade=0)
    look_along_z(p)
    for row in rows.values():
        call(p, 'surfaces.configure', id=row['id'], iso=ISO, visible=True)
    glass, x = glass_of(p), 0.8
    normal = (x/RADIUS, 0, math.sqrt(1 - (x/RADIUS)**2))
    near, far = [sheet(glass, rows[name]['posColor'], 0.6, normal) for name in ('near.cube', 'far.cube')]
    compare('two lobes', over([near, far]), *pixels(p, x))

    # The camera shows the front of the far lobe this far behind the atom at the middle.
    behind = -FAR*BOHR - RADIUS*normal[2]
    call(p, 'surfaces.configure', id=rows['near.cube']['id'], visible=False)
    set_glass(p, depthFade=1)
    fade = min(1, max(0, (behind - 0.5)/11.64))
    shown, cover = far
    compare('depth fade', over([([c + fade*(1 - c) for c in shown], cover)]), *pixels(p, x), fade=fade)


def smooth_edges(p):
    """An exported edge has steps between the lobe and the background."""
    call(p, 'looks.apply', style='basic', colors='basic')
    row = surfaces(p)[0]
    call(p, 'surfaces.configure', id=row['id'], opacity=0.5, visible=True)
    data = call(p, 'view.snapshot', width=WIDTH, height=HEIGHT, transparent=True)['dataBase64']
    counts = p.evaluate("""async data => {
        const {data: pixels} = await __orderedPixels(data), count = {partial: 0, inside: 0};
        for (let i = 3; i < pixels.length; i += 4) {
            if (pixels[i] > 20 && pixels[i] < 110) count.partial++;
            if (Math.abs(pixels[i] - 191) < 3) count.inside++;
        }
        return count;
    }""", data)
    marker('glass', case='smooth edges', **counts)
    assert counts['inside'] > 5_000 and counts['partial'] > 60, counts


def colours_per_orbital(p):
    """Every surface has its own pair, in the panel, the commands, Undo and later files."""
    call(p, 'files.load', files=[blob(f'{i}.cube', 0) for i in range(3)], options={'clearFirst': True})
    palette = p.evaluate("()=>VibeMolLooks.surfaceColorSchemes")
    basic = [(row['colorScheme'], row['posColor'], row['negColor']) for row in surfaces(p)]
    assert len(set(basic)) == 1
    before = state(p)

    def pairs(scheme):
        rows = surfaces(p)
        assert all(row['colorScheme'] == scheme for row in rows), rows
        return [palette[scheme]['pairs'].index([row['posColor'], row['negColor']]) for row in rows]
    call(p, 'looks.apply', style='glass', colors='glass')
    assert pairs('orbital') == [0, 1, 2] and state(p)['undo'] == before['undo'] + 1
    call(p, 'files.load', files=[blob('3.cube', 0)], options={'clearFirst': False})
    marker('glass', case='later file', rows=[(row['name'], row['posColor']) for row in surfaces(p)])
    assert pairs('orbital') == [0, 1, 2, 3], 'each file is a scene, and all count'
    call(p, 'files.load', files=[blob(f'{i}.cube', 0) for i in range(3)], options={'clearFirst': True})
    assert pairs('orbital') == [0, 1, 2]
    call(p, 'looks.apply', style='glass-shiny', colors='glass-shiny')
    assert pairs('orbital-bright') == [0, 1, 2]
    call(p, 'history.undo')
    assert pairs('orbital') == [0, 1, 2]

    # A pinned colour stays through a change of look. Its old pair becomes free.
    ids = [row['id'] for row in surfaces(p)]
    call(p, 'surfaces.configure', id=ids[0], posColor='#123456')
    call(p, 'surfaces.configure', id=ids[2], colorScheme='emory')
    row = call(p, 'surfaces.configure', id=ids[2], colorScheme='orbital')
    assert [row['posColor'], row['negColor']] == palette['orbital']['pairs'][0]
    p.evaluate("()=>VibeMolWorkbench.open('inspector')")
    p.locator(f'.vm-outliner-row[data-id="{ids[0]}"]').click()
    p.locator('#schemeSelect').evaluate("e=>{e.value='orbital';e.dispatchEvent(new Event('change',{bubbles:true}))}")
    assert pairs('orbital') == [2, 1, 0]
    marker('glass', case='colours per orbital', pairs=pairs('orbital'))


def editor_and_session(p):
    """The editor changes Glass as one step. A saved session restores the same picture."""
    p.evaluate("()=>VibeMolAppearanceLooks.openStudio()")
    assert p.locator('#appearanceMaterialFamily').input_value() == 'glass'
    row = p.locator('input[name="glassGloss"]')
    before, start = state(p), glass_of(p)
    row.evaluate("e=>{e.value='0.9';e.dispatchEvent(new Event('change',{bubbles:true}))}")
    assert glass_of(p) == {**start, 'gloss': 0.9} and state(p)['undo'] == before['undo'] + 1
    p.locator('#appearanceMaterialFamily').evaluate("e=>{e.value='phong';e.dispatchEvent(new Event('change',{bubbles:true}))}")
    assert glass_of(p) is None and row.evaluate("e=>e.closest('.vm-field-row').hidden")
    call(p, 'history.undo')
    assert glass_of(p) == {**start, 'gloss': 0.9}
    p.evaluate("()=>VibeMolAppearanceLooks.closeStudio()")

    def readback():
        return [glass_of(p), [(row['id'], row['colorScheme'], row['posColor'], row['opacity']) for row in surfaces(p)]]
    saved, view = readback(), call(p, 'view.snapshot', width=WIDTH, height=HEIGHT)['dataBase64']
    text = p.evaluate('()=>VibeMolSession.exportText()')
    call(p, 'looks.apply', style='kit', colors='kit')
    assert glass_of(p) is None
    assert p.evaluate('text=>VibeMolSession.importText(text)', text)['ok']
    assert readback() == saved, (readback(), saved)
    marker('glass', case='session', same=call(p, 'view.snapshot', width=WIDTH, height=HEIGHT)['dataBase64'] == view)

    # Without the Glass part, as an older version reads it, the session still opens.
    older = json.loads(text)
    settings_of = older['preset']['settings'] if 'preset' in older else older['appearance']['settings']
    del settings_of['appearance.rendering']['material']['glass']
    assert p.evaluate('text=>VibeMolSession.importText(text)', json.dumps(older))['ok']
    assert glass_of(p) is None and readback()[1] == saved[1]


def run_glass_cases(browser, url):
    start = time.monotonic()
    marker('glass-start', load=os.getloadavg()[0])
    with workspace(browser, url) as p:
        messages = []
        p.on('console', lambda m: messages.append(m.text) if 'WebGL' in m.text or 'WBOIT' in m.text else None)
        p.evaluate(PIXELS)
        settings(p, {'global.showAxes': False})
        shading(p)
        order_and_fade(p)
        smooth_edges(p)
        colours_per_orbital(p)
        editor_and_session(p)
        assert not [text for text in messages if 'ReadPixels' not in text], messages
    marker('glass-completion', elapsedSeconds=time.monotonic()-start, load=os.getloadavg()[0])


if __name__ == '__main__':
    from helpers import run_http_server
    from playwright.sync_api import sync_playwright
    with run_http_server(ROOT) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            run_glass_cases(browser, url)
        finally:
            browser.close()
