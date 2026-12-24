"""Exercise scene colours, visibility and framing through commands and the renderer."""
from contextlib import contextmanager
import json
import math
import os
from pathlib import Path
import time

from build_commands import marker
from history_commands import load, run, session, settle, state
from registry_gaps import pose_close
from step3b_product_apis import CANONICAL_TAGGED

CLASSES = {'scene.look': 'none', 'scene.setLook': 'step', 'scene.setVisible': 'none'}
GREY, GREEN = '#7f7f7f', '#00ff00'
CARBON = '.vm-scene-element[data-z="6"]'

# Observe the production controller, without adding any application test API.
OBSERVE = """(() => {
  let value;
  Object.defineProperty(window, 'VibeMolSceneGraph', {configurable:true, get:()=>value, set:api=>{
    value = Object.freeze({...api, createSceneGraphController(options) {
      const graph = api.createSceneGraphController(options);
      if (options?.disposeLayer) window.__colorGraph = graph;
      return graph;
    }});
  }});
  window.__colorGroups = (pieces = []) => __colorGraph.getScenes().filter(s => s.visible !== false).map(scene => {
    const layer = __colorGraph.getLayerById(scene.moleculeLayerId);
    const atoms = [];
    for (const m of layer.renderAtomGroup.children) {
      if (m.userData.type === 'atom') atoms[m.userData.index] = '#' + m.material.color.getHexString();
    }
    // A Kit connector carries the atom ids. Its shaft spans both, but each
    // LatheGeometry flange carries only one endpoint's solid vertex colour.
    function kitEnds(connector) {
      const {i, j} = connector.userData;
      const flanges = new Set();
      let shaft = false;
      for (const m of connector.children) {
        const a = m.geometry.getAttribute('color');
        if (!m.material.vertexColors || !a) return false;
        const colors = new Set();
        const color = m.material.color.clone();
        for (let k = 0; k < a.count; ++k) colors.add('#' + color.fromBufferAttribute(a, k).getHexString());
        const flange = m.geometry.type === 'LatheGeometry';
        const mapped = [i, j].filter(id => colors.has(atoms[id]));
        pieces.push({layer:layer.id, piece:flange ? 'flange' : 'shaft', vertices:a.count,
                     before:[0], after:mapped, colors:mapped.map(id => atoms[id])});
        if (flange) {
          if (colors.size !== 1 || mapped.length !== 1 || flanges.has(mapped[0])) return false;
          flanges.add(mapped[0]);
        } else {
          if (shaft || mapped.length !== 2) return false;
          shaft = true;
        }
      }
      return shaft && flanges.has(i) && flanges.has(j) ? 'gradient' : false;
    }
    // C is atom zero. Each incident gradient must reach its actual carbon colour.
    const bonds = layer.renderBondGroup.children.filter(m => m.userData.i === 0 || m.userData.j === 0)
      .flatMap(m => {
        if (m.userData.connectorStyle === 'kitCurved' && m.children.some(child => child.material.vertexColors))
          return kitEnds(m);
        if (m.isGroup) return m.children.map(child => '#' + child.material.color.getHexString());
        const a = m.geometry.getAttribute('color');
        if (!m.material.vertexColors) return '#' + m.material.color.getHexString();
        if (!a) return false;
        const color = m.material.color.clone();
        for (let i = 0; i < a.count; ++i) {
          if ('#' + color.fromBufferAttribute(a, i).getHexString() === atoms[0]) return 'gradient';
        }
        return false;
      });
    return {atoms, bonds};
  });
})()"""


@contextmanager
def workspace(browser, url, routes=None):
    page = browser.new_page(viewport={'width': 1440, 'height': 940})
    errors = []
    try:
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.add_init_script(OBSERVE)
        for pattern, handler in (routes or {}).items():
            page.route(pattern, handler)
        page.goto(url + '?appearanceStudy=1', wait_until='domcontentloaded')
        page.wait_for_function('()=>window.VibeMolCommands && window.VibeMolAppearanceLooks')
        yield page
        assert not errors, errors
    finally:
        page.context.close()


def xyz(x, frames=1):
    return {'name': f'c{x}.xyz', 'text': ''.join(
        f'4\nSample {i}\nC {x} 0 0\nO {x+1.4} 0 0\nN {x-1.4} 0 0\nH {x} 1.08 {i/100}\n'
        for i in range(frames))}


def scenes(p):
    return run(p, 'scene.list')['scenes']


def visible(p, key, value):
    result = run(p, 'scene.setVisible', dict(key=key, visible=value))
    assert result == next(row for row in scenes(p) if row['key'] == key) and result['visible'] is value


def setup(p, frames=1):
    load(p, xyz(-2, frames), xyz(2))
    a, b = [s['key'] for s in scenes(p)]
    visible(p, b, True)
    return a, b


def look(p, key):
    return run(p, 'scene.look', {'key': key})


def swatch(color, element='C'):
    return dict(element=element, color=color)


def set_look(p, key, **options):
    result = run(p, 'scene.setLook', dict(key=key, **options))
    assert result == look(p, key)
    return result


def groups(p):
    data, pieces = p.evaluate('() => {const pieces = []; return [__colorGroups(pieces), pieces]}')
    if pieces:
        marker('scene-element-colors', kitBondPieces=pieces)
    return data


def verify_groups(data, expected, bonds=('gradient', 'gradient')):
    assert [row['atoms'][0] for row in data] == expected, data
    for row, end in zip(data, bonds, strict=True):
        assert row['bonds'] and set(row['bonds']) == {end}, data


def refuse(p, name, params, code='invalid-params'):
    reply = p.evaluate('([id, options])=>VibeMolCommands.run(id, options)', [name, params])
    marker('scene-element-colors', command=name, refusal=reply)
    assert not reply['ok'] and reply['error']['code'] == code, reply
    return reply['error'].get('details', {})


def camera(p):
    return p.evaluate('VibeMolFigure.viewport()')


def assert_pose(p, before):
    pose_close('scene colours preserve camera', camera(p),
               {k: before[k] for k in ('position', 'quaternion', 'target', 'zoom')})


def selection(p):
    return p.evaluate('() => __colorGraph.getState().selectedLayerIds')


# Exact 8d13482f command readbacks at workspace()'s 1440 x 940 viewport.
# Reset restores the load-time camera, which has an extra controls update.
BENZENE_FIT = dict(position=[5.940297404946896, 5.940295804946897, 5.940295804946894],
                   target=[1.599999999990498e-06, 0, 0], up=[0, 0, 1],
                   near=5.062617536284574, far=15.515170744480992, zoom=1)
BENZENE_RESET = dict(BENZENE_FIT, position=[5.940297404946895, 5.940295804946893, 5.940295804946894],
                     near=5.062617536284572, far=15.515170744480988)


def ring(name, offset):
    lines = (Path(__file__).resolve().parents[2] / 'assets/fragments' / f'{name}.xyz').read_text().splitlines()
    atoms = [line.split() for line in lines[2:] if line.strip()]
    xyz = [[float(x) for x in row[1:]] for row in atoms]
    center = [(min(v) + max(v)) / 2 for v in zip(*xyz)]
    text = [str(len(atoms)), name]
    for (elem, *_), (x, y, z) in zip(atoms, xyz):
        text.append(f'{elem} {x-center[0]+offset:.8f} {y-center[1]:.8f} {z-center[2]:.8f}')
    return {'name': name + '.xyz', 'text': '\n'.join(text) + '\n'}


def check_framing(p, label, count):
    settle(p)
    points = p.evaluate('() => readDepthBounds().atoms.map(atom => atom.ndc)')
    marker('scene-framing', case=label, atoms=len(points), expected=count, clipCoordinates=points)
    assert len(points) == count and all(abs(v) <= 1 for point in points for v in point), points


def framing(p, projection):
    from camera_depth import observe

    observe(p)
    run(p, 'view.set', dict(projection=projection))
    load(p, ring('benzene', 0), ring('pyridine', 6.5))
    a, b = [s['key'] for s in scenes(p)]
    settle(p)
    single = run(p, 'view.set', dict(fit=True))
    restored = run(p, 'view.pose', dict(reset=True))
    marker('scene-single', fit=single, reset=restored, expectedFit=BENZENE_FIT, expectedReset=BENZENE_RESET)
    assert single == dict(BENZENE_FIT, projection=projection)
    assert restored == dict(BENZENE_RESET, projection=projection)

    before = camera(p)
    visible(p, b, True)
    assert_pose(p, before)
    fitted = run(p, 'view.set', dict(fit=True))
    check_framing(p, 'both rings', 23)
    for focus in (a, b):
        assert run(p, 'scene.activate', dict(key=focus))['active']
        pose_close('fit with ' + focus, run(p, 'view.set', dict(fit=True)), fitted)
        run(p, 'view.set', dict(axis='+x'))
        pose_close('reset with ' + focus, run(p, 'view.pose', dict(reset=True)), fitted)
        check_framing(p, 'command reset ' + focus, 23)
        run(p, 'view.set', dict(axis='-y'))
        p.evaluate("() => VibeMolWorkbench.open('viewPanel')")
        p.locator('#viewReset').click()
        p.evaluate("() => VibeMolWorkbench.close('viewPanel')")
        settle(p)
        pose_close('button reset with ' + focus, run(p, 'view.set'), fitted)
        check_framing(p, 'button reset ' + focus, 23)

    run(p, 'scene.activate', dict(key=a))
    before = camera(p)
    visible(p, b, False)
    assert_pose(p, before)
    pose_close('back to benzene', run(p, 'view.pose', dict(reset=True)), single)
    check_framing(p, 'benzene alone', 12)

    visible(p, b, True)
    visible(p, a, False)
    hidden_fit = run(p, 'view.set', dict(fit=True))
    run(p, 'view.set', dict(axis='+x'))
    hidden_reset = run(p, 'view.pose', dict(reset=True))
    assert [(s['active'], s['visible']) for s in scenes(p)] == [(True, False), (False, True)]
    check_framing(p, 'pyridine with hidden focus', 11)
    load(p, ring('pyridine', 6.5))
    assert len(scenes(p)) == 1 and scenes(p)[0]['active']
    alone = run(p, 'view.set', dict(fit=True))
    marker('scene-hidden-focus', fit=hidden_fit, reset=hidden_reset, focused=alone)
    assert hidden_fit == hidden_reset == alone


def surface_framing(p):
    # A surface far beyond both molecules forces a wider fit without moving the atom centre.
    from camera_depth import observe

    observe(p)
    header = ['Off-centre surface', 'Angstrom', '1 17 -1 -1', '-11 0.2 0 0', '-11 0 0.2 0',
              '-11 0 0 0.2', '6 0 6.5 0 0']
    values = [math.exp(-0.3 * (x*x + y*y + z*z))
              for x in range(-5, 6) for y in range(-5, 6) for z in range(-5, 6)]
    cube = {'name': 'outer.cube', 'text': '\n'.join(header + [' '.join(map(str, values))]) + '\n'}
    load(p, ring('benzene', 0), cube)
    a, b = scenes(p)
    visible(p, b['key'], True)
    assert scenes(p)[0]['active'] and a['active']
    fitted = run(p, 'view.set', dict(fit=True))
    check_framing(p, 'benzene and cube carbon', 13)
    result = p.evaluate("""() => {
      const atoms = new THREE.Box3();
      const layers = __colorGraph.listRenderableLayers();
      for (const layer of layers) if (layer.renderAtomGroup) atoms.expandByObject(layer.renderAtomGroup);
      const surface = __colorGraph.listRenderableLayers(__colorGraph.getScenes()[1]).find(l => l.posMesh);
      const mesh = surface.posMesh, positions = mesh.geometry.attributes.position;
      const point = new THREE.Vector3();
      let maxClip = 0;
      for (let i = 0; i < positions.count; ++i) {
        point.fromBufferAttribute(positions, i).applyMatrix4(mesh.matrixWorld).project(depthCamera);
        maxClip = Math.max(maxClip, Math.abs(point.x), Math.abs(point.y), Math.abs(point.z));
      }
      return {vertices: positions.count, maxClip, center: atoms.getCenter(point).toArray()};
    }""")
    marker('scene-surface-fit', pose=fitted, **result)
    assert result['vertices'] > 0 and result['maxClip'] <= 1, result
    pose_close('centre uses atoms only', fitted, dict(target=result['center']))



def visibility(p):
    load(p, xyz(-4), xyz(0), xyz(4))
    keys = [s['key'] for s in scenes(p)]
    for key in keys:
        visible(p, key, True)
    before, pose, selected, history = scenes(p), camera(p), selection(p), state(p)
    visible(p, keys[1], False)
    hidden = scenes(p)
    assert hidden == [before[0], dict(before[1], visible=False), before[2]]
    visible(p, keys[1], True)
    assert scenes(p) == before and selection(p) == selected and state(p) == history
    assert_pose(p, pose)
    eye = p.locator('.vm-outliner-row[data-depth="0"] .vm-outliner-row__eye').nth(1)
    eye.click()
    assert scenes(p) == hidden
    eye.click()
    assert scenes(p) == before and state(p) == history
    marker('scene-element-colors', eyeHistory=history, selection=selected)
    run(p, 'scene.activate', {'key': keys[2], 'solo': True})
    assert [(s['active'], s['visible']) for s in scenes(p)] == [(False, False), (False, False), (True, True)]


def command_and_inspector(p):
    a, b = setup(p)
    initial, pose, rows, selected = groups(p), camera(p), scenes(p), selection(p)
    verify_groups(initial, [GREY, GREY])
    result = set_look(p, b, elementColors=[swatch(GREEN)])
    styled = groups(p)
    marker('scene-element-colors', initial=initial, styled=styled, readback=result)
    verify_groups(styled, [GREY, GREEN])
    assert [s['atoms'][1:] for s in styled] == [s['atoms'][1:] for s in initial]
    assert scenes(p) == rows and selection(p) == selected
    assert_pose(p, pose)
    assert state(p)['undo'] == 1 and state(p)['nextUndo'] == 'Appearance'
    run(p, 'history.undo')
    assert groups(p) == initial and 'sceneLook' not in json.dumps(session(p))
    redo = state(p)
    set_look(p, b, elementColors=[swatch(None)])
    assert redo['redo'] == 1 and state(p) == redo
    run(p, 'history.redo')
    assert groups(p) == styled
    run(p, 'history.undo')
    p.evaluate("VibeMolWorkbench.open('inspector')")
    def row(key):
        return p.locator('.vm-outliner-row[data-id="' + look(p, key)['structureLayerId'] + '"]')

    row(b).click()
    assert p.locator('.vm-scene-element strong').all_text_contents() == ['H', 'C', 'N', 'O']
    control = p.locator(CARBON + ' input')
    assert control.input_value() == GREY and p.locator(CARBON + ' span').inner_text() == 'Inherited'
    control.evaluate("""el=>{for (const color of ['#001100','#00aa00','#00ff00']) {
        el.value=color; el.dispatchEvent(new Event('input', {bubbles:true}));
    }}""")
    assert state(p) == redo and groups(p) == initial
    control.dispatch_event('change')
    assert state(p)['undo'] == 1 and state(p)['nextUndo'] == 'Appearance'
    assert look(p, b) == result and groups(p) == styled
    assert p.locator(CARBON + ' span').inner_text() == 'Set'
    row(a).click()
    run(p, 'history.undo')
    assert groups(p) == initial
    run(p, 'history.redo')
    assert groups(p) == styled
    row(b).click(modifiers=['Meta'])
    p.wait_for_function('()=>VibeMolWorkbenchHost.properties.snapshot().selected.length===2')
    assert p.locator(CARBON + ' span').inner_text() == 'Mixed', selection(p)
    control.evaluate("el=>{el.value='#405060';el.dispatchEvent(new Event('change',{bubbles:true}))}")
    verify_groups(groups(p), ['#405060'] * 2)
    assert state(p)['undo'] == 2
    run(p, 'history.undo')
    assert groups(p) == styled
    saved = session(p)
    run(p, 'session.clear')
    run(p, 'session.import', {'text': json.dumps(saved)})
    assert groups(p) == styled and look(p, b) == result
    p.evaluate('VibeMolWorkbenchHost.properties.resetOptions()')
    assert 'sceneLook' not in json.dumps(session(p))
    set_look(p, b, elementColors=[swatch(GREEN)])
    load(p, xyz(2))
    assert 'sceneLook' not in json.dumps(session(p))


def refusals_and_modes(p):
    a, b = setup(p)
    before, history = groups(p), state(p)
    for name, extra in [('scene.look', {}), ('scene.setLook', {'colors': 'kit'}), ('scene.setVisible', {'visible': True})]:
        assert refuse(p, name, dict(key='missing', **extra))['expected'] == [a, b]
    options = [s['id'] for s in run(p, 'looks.list')['looks']]
    assert refuse(p, 'scene.setLook', dict(key=b, colors='missing'))['expected'] == options
    for params in [{}, {'style': 'unknown-style'}, {'elementColors': [swatch('green')]},
                   {'elementColors': [swatch(GREEN, 'Qx')]},
                   {'colors': 'kit', 'elementColors': [swatch(GREEN), swatch(GREEN, 119)]}]:
        refuse(p, 'scene.setLook', dict(key=b, **params))
    assert state(p) == history and groups(p) == before
    values = set_look(p, b, elementColors=[swatch(GREEN), swatch('#ff0022', 8), swatch('#335577', 'Au')])
    assert values['elements'][-1] == dict(element='Au', Z=79, atoms=0, color='#335577', source='scene-element', active=True)
    assert groups(p)[1]['atoms'][:2] == [GREEN, '#ff0022'] and state(p)['undo'] == 1
    for index, mode in enumerate(('measure', 'calculations', 'view', 'edit')):
        run(p, 'view.setMode', {'mode': mode})
        color = f'#aa220{index}'
        assert set_look(p, b, elementColors=[swatch(color)])['elements'][1]['color'] == color
        if mode == 'edit':
            assert refuse(p, 'scene.setVisible', dict(key=a, visible=False), 'not-available')['mode'] == 'edit'
        marker('scene-element-colors', mode=mode, carbon=color)


def workspace_changes(p):
    a, b = setup(p)
    p.evaluate("VibeMolWorkbench.open('inspector')")
    p.locator('.vm-outliner-row[data-id="' + look(p, b)['structureLayerId'] + '"]').click()
    settings = 'VibeMolAppearanceLooks.snapshot().settings'
    workspace_before = p.evaluate(settings)
    p.locator('.vm-scene-scheme').select_option('kit')
    scheme = look(p, b)
    assert scheme['colorsRef'] == 'kit' and scheme['colorsSource'] == 'scene'
    assert p.evaluate(settings) == workspace_before
    # Kit uses uniform bonds (appearance-model.js legacy('kit')).
    kit = '#e7ebf2'
    verify_groups(groups(p), [GREY, '#1f2734'], ['gradient', kit])
    assert groups(p)[1]['atoms'] == [scheme['elements'][i]['color'] for i in (1, 3, 2, 0)]
    set_look(p, b, elementColors=[swatch(GREEN)])
    run(p, 'looks.apply', {'colors': 'toon'})
    changed = groups(p)
    assert changed[0]['atoms'][0] != GREY
    assert changed[1]['atoms'] == [GREEN] + [scheme['elements'][i]['color'] for i in (3, 2, 0)]
    p.locator('.vm-scene-scheme').select_option('')
    assert look(p, b)['colorsRef'] is None
    run(p, 'looks.apply', {'style': 'kit', 'colors': 'kit'})
    verify_groups(groups(p), ['#1f2734', GREEN], [kit] * 2)
    p.evaluate("VibeMolAppearanceLooks.openStudio()")
    p.locator('#studioElementColorEdit').evaluate('el=>el.click()')
    p.locator('#elementColorPicker').evaluate("el=>{el.value='#2468ab';el.dispatchEvent(new Event('change',{bubbles:true}))}")
    p.locator('#elementColorClose').evaluate('el=>el.click()')
    verify_groups(groups(p), ['#2468ab', GREEN], [kit] * 2)
    toggle = p.locator('#studioElementColors')
    toggle.evaluate('el=>el.click()')
    assert not look(p, b)['elements'][1]['active'] and p.locator(CARBON + ' input').is_disabled()
    assert groups(p)[1]['atoms'][0] != GREEN
    toggle.evaluate('el=>el.click()')
    assert look(p, b)['elements'][1]['active']
    verify_groups(groups(p), ['#2468ab', GREEN], [kit] * 2)
    p.locator(CARBON + ' button').evaluate('el=>el.click()')
    verify_groups(groups(p), ['#2468ab'] * 2, [kit] * 2)
    assert look(p, b)['elements'][1]['source'] == 'workspace'
    set_look(p, b, elementColors=[swatch('#2468ab')])
    run(p, 'looks.apply', {'colors': 'basic'})
    verify_groups(groups(p), [GREY, '#2468ab'])



def moving(p):
    a, b = setup(p, frames=25)
    set_look(p, b, elementColors=[swatch(GREEN)])
    for style, carbon, bond in [('basic', GREY, 'gradient'), ('kit', '#1f2734', '#e7ebf2')]:
        run(p, 'looks.apply', {'style': style, 'colors': style})
        for hidden in (False, True):
            visible(p, a, not hidden)
            p.evaluate("""() => {
              const traj = __colorGraph.getScenes()[0].trajectory;
              window.__frames = [];
              window.__previous = traj.frameIndex;
              document.getElementById('trajectoryPlayBtn').click();
            }""")
            p.wait_for_function("""hidden => {
              const index = __colorGraph.getScenes()[0].trajectory.frameIndex;
              if (index !== __previous) {
                __previous = index;
                __frames.push({index, groups: __colorGroups()});
              }
              return __frames.length >= 10;
            }""", arg=hidden)
            frames = p.evaluate("()=>{document.getElementById('trajectoryPlayBtn').click();return __frames}")
            marker('scene-element-colors', style=style, hidden=hidden, frames=[f['index'] for f in frames],
                   rendered=frames[-1]['groups'])
            for frame in frames:
                verify_groups(frame['groups'], [GREEN] if hidden else [carbon, GREEN], [bond] * (1 if hidden else 2))
            visible(p, a, True)
            verify_groups(groups(p), [carbon, GREEN], [bond] * 2)


def build_preview(p):
    from edit_tool import arm, close_build
    _, b = setup(p)
    run(p, 'scene.activate', {'key': b})
    set_look(p, b, elementColors=[swatch(GREEN)])
    run(p, 'edit.enter', {'tool': 'build'})
    arm(p)
    close_build(p)
    p.mouse.move(690, 370)
    p.wait_for_function('()=>VibeMolTesting.getEditBuildState().gestureVoidPreviewVisible')
    colors = p.evaluate("""() => {
        let root = __colorGraph.getLayerById(__colorGraph.getFocusedScene().moleculeLayerId).renderAtomGroup;
        while (root.parent) root = root.parent;
        const colors = [];
        root.traverseVisible(mesh=>{
          const m = mesh.material;
          if (m?.userData?.vmAppearanceZ === 6 && m.transparent && m.opacity < 1)
            colors.push('#' + m.color.getHexString());
        });
        return colors;
    }""")
    marker('scene-element-colors', buildPreview=colors)
    assert colors == [GREEN], colors


def pixels(p, image, label):
    # The two structures lie on opposite sides of the image, or in
    # separate Figure panels. Count opaque green and neutral mid-tones.
    counts = p.evaluate("""async data => {
      const img = new Image();
      img.src = 'data:image/png;base64,' + data;
      await img.decode();
      const canvas = document.createElement('canvas');
      const w=canvas.width=img.width, h=canvas.height=img.height;
      const ctx=canvas.getContext('2d');
      ctx.drawImage(img,0,0);
      const rgba=ctx.getImageData(0,0,w,h).data;
      const green=[0,0], grey=[0,0];
      for (let i=0; i<rgba.length; i+=4) {
        if (rgba[i+3] !== 255) continue;
        const side=Number((i/4)%w >= w/2), r=rgba[i], g=rgba[i+1], b=rgba[i+2];
        if (g>2*r && g>2*b) green[side]++;
        if (g>50 && g<200 && Math.abs(r-g)<15 && Math.abs(b-g)<15) grey[side]++;
      }
      return {green,grey};
    }""", image['dataBase64'])
    marker('scene-element-colors', export=label, pixels=counts)
    assert counts['green'][0] == 0 and counts['green'][1] > 0 and counts['grey'][0] > 0, counts


def exports(p):
    # The green Y axis otherwise contributes pixels on the unstyled side.
    p.locator('#showAxes').evaluate('el => { if (el.checked) el.click(); }')
    _, b = setup(p)
    set_look(p, b, elementColors=[swatch(GREEN)])
    run(p, 'view.pose', {'position': [0, 0, 15], 'target': [0, 0, 0], 'up': [0, 1, 0]})
    before = groups(p)
    # Structure layers have NaN iso and opacity. Preserve them across the
    # Playwright boundary so exact equality can distinguish NaN from null.
    read_graph = f'() => ({CANONICAL_TAGGED})(VibeMolTesting.getSceneGraphSnapshot())'
    graph = p.evaluate(read_graph)
    pixels(p, run(p, 'view.snapshot', {'width': 640, 'height': 360, 'transparent': True}), 'snapshot')
    targets = [{'id': t['id']} for t in run(p, 'figure.targets')['targets']]
    assert len(targets) == 2, targets
    for shared in (True, False):
        image = run(p, 'figure.export', dict(targets=targets, width=512, cols=2, camera='fit',
                                              background='transparent', sharedLook=shared))
        pixels(p, image, f'Figure sharedLook={shared}')
        assert groups(p) == before
    error = p.evaluate("""async () => {
      try { await VibeMolFigure.compose({width:512,_forceThrowOnPanel:2}); }
      catch (e) { return e.message; }
    }""")
    assert 'Forced figure capture failure' in error, error
    assert graph == p.evaluate(read_graph)
    assert groups(p) == before and look(p, b)['elements'][1]['color'] == GREEN


def run_scene_element_color_cases(browser, url):
    start = time.monotonic()
    marker('scene-element-colors-start', load=os.getloadavg()[0])
    for case in (visibility, command_and_inspector, workspace_changes, refusals_and_modes,
                 moving, build_preview, exports, surface_framing):
        with workspace(browser, url) as page:
            case(page)
    for projection in ('perspective', 'orthographic'):
        with workspace(browser, url) as page:
            framing(page, projection)
    marker('scene-element-colors-completion', commands=sorted(CLASSES),
           elapsedSeconds=time.monotonic() - start, load=os.getloadavg()[0])


if __name__ == '__main__':
    from helpers import run_http_server
    from playwright.sync_api import sync_playwright
    with run_http_server(Path(__file__).resolve().parents[2]) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            run_scene_element_color_cases(browser, url)
        finally:
            browser.close()
