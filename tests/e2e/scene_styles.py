"""Rendered Structure styles, including non-focused motion and Figure panels."""
import json
import math
import os
from pathlib import Path
import time

from build_commands import marker
from history_commands import load, run, session, settle, state
from scene_element_colors import (assert_pose, camera, look, refuse, scenes, set_look,
                                  visible, workspace)


# Use single bonds so a LatheGeometry identifies a real Kit collar. Measure
# both end planes in the same coordinate system as the displayed spheres.
def molecule(x, frames=1):
    return {'name': f'methane{x}.xyz', 'text': ''.join(
        f'5\nMethane {i}\nC {x} 0 0\nH {x+0.63} 0.63 {0.63+i/100}\n'
        f'H {x-0.63} -0.63 0.63\nH {x+0.63} -0.63 -0.63\nH {x-0.63} 0.63 -0.63\n'
        for i in range(frames))}


OBSERVE = """() => {
  window.__meshState = layer => {
    const atoms = layer.renderAtomGroup.children.filter(m => m.userData.type === 'atom');
    const bonds = layer.renderBondGroup.children.filter(m => Number.isInteger(m.userData.i));
    const radius = m => m.geometry.parameters.radius * m.scale.x;
    const finish = m => [m.material.type, m.material.color.getHexString(), m.material.shininess,
      m.material.roughness, m.material.metalness, m.material.clearcoat, m.material.emissiveIntensity];
    return {
      atoms: atoms.map(m => ({at:m.position.toArray(), radius:radius(m), finish:finish(m),
        outline:m.children.some(child => child.userData.type === 'atomOutline')})),
      bonds: bonds.map(m => {
        const {i,j} = m.userData;
        const attr = m.geometry.attributes.position;
        // Split-colour cylinders lose their primitive type on toNonIndexed().
        // Read the actual radius of each vertex ring, ignoring centre vertices.
        const rings = new Map();
        for (let v=0; v<attr.count; v++) {
          const y=attr.getY(v), radius=Math.hypot(attr.getX(v),attr.getZ(v));
          rings.set(y,Math.max(radius,rings.get(y) || 0));
        }
        const levels = [...rings.keys()].sort((a,b)=>a-b), lo=levels[0], hi=levels.at(-1);
        const ends = [lo, hi].map(y=>new THREE.Vector3(0,y,0).multiply(m.scale)
          .applyQuaternion(m.quaternion).add(m.position));
        return {i,j,finish:finish(m),kind:m.geometry.type, profile:levels.map(y=>rings.get(y)),
          position:m.position.toArray(), rotation:m.quaternion.toArray(), scale:m.scale.toArray(),
          attached:[i,j].every(k => ends.some(p=>p.distanceTo(atoms[k].position) <= radius(atoms[k])))};
      })
    };
  };
  window.__structures = () => __colorGraph.getScenes().map(s=>__colorGraph.getLayerById(s.moleculeLayerId));
}"""


def setup(p, frames=1):
    load(p, molecule(-3.25, frames), molecule(3.25))
    a, b = (s['key'] for s in scenes(p))
    visible(p, b, True)
    p.evaluate(OBSERVE)
    return a, b


def meshes(p):
    # Compare the buffers as bytes in addition to checking the physical readbacks.
    return p.evaluate("""async () => Promise.all(__structures().map(async layer=>{
      const blocks=[];
      for (const group of [layer.renderAtomGroup,layer.renderBondGroup]) group.traverse(m=>{
        if(!m.isMesh) return;
        for(const a of [m.geometry.index,...Object.values(m.geometry.attributes)]) if(a) blocks.push(a.array);
        blocks.push(new Float64Array([...m.position.toArray(),...m.quaternion.toArray(),...m.scale.toArray()]));
      });
      const state=__meshState(layer);
      const bytes=await new Blob(blocks).arrayBuffer();
      state.sha256=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),
        b=>b.toString(16).padStart(2,'0')).join('');
      return state;
    }))""")


def verify_style(row, style):
    marker('scene-styles', style=style, carbon=row['atoms'][0], bonds=row['bonds'])
    assert len(row['bonds']) == 4 and len(row['atoms']) == 5
    for bond in row['bonds']:
        assert bond['attached'], bond
        if style == 'kit':
            assert bond['kind'] == 'LatheGeometry' and max(bond['profile']) > min(bond['profile'])
        else:
            assert len(set(bond['profile'])) == 1 and bond['profile'][0] > 0
    for atom in row['atoms']:
        assert atom['outline'] == (style == 'toon')
        assert (atom['finish'][0] == 'MeshToonMaterial') == (style == 'toon')


def inherited_figure(p):
    return p.evaluate("""async ()=>{
      const image=await VibeMolFigure.compose({width:512,cols:2,camera:'fit',sharedLook:true});
      const bytes=await image.arrayBuffer();
      if(!bytes.byteLength) throw Error('Empty Figure');
      return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),
        b=>b.toString(16).padStart(2,'0')).join('');
    }""")


def drawing(p):
    a, b = setup(p)
    initial = meshes(p)
    pose = camera(p)
    control = inherited_figure(p)
    assert_pose(p, pose)
    result = set_look(p, b, style='kit', atomScale=0.8)
    assert result['atomScale'] == {'value': 0.8, 'source': 'scene'}
    assert result['bondScale'] == {'value': 1, 'source': 'scene'}
    assert result['styleRef'] == {'id': 'kit', 'name': 'Kit', 'kind': 'builtin'}
    assert result['styleSource'] == 'scene' and result['colorsSource'] == 'workspace'
    assert_pose(p, pose)
    history = state(p)
    assert history['undo'] == 1 and history['nextUndo'] == 'Appearance'
    for key in (b, a):
        run(p, 'scene.activate', {'key': key})
        left, right = meshes(p)
        verify_style(left, 'basic')
        verify_style(right, 'kit')
        assert left == initial[0]
    for change in ({'style': 'unknown'}, {'bondScale': 1.61}, {'atomScale': 0.59, 'style': 'toon'}):
        refuse(p, 'scene.setLook', {'key': b, **change})
        assert look(p, b) == result and meshes(p) == [left, right] and state(p) == history
    run(p, 'history.undo')
    assert meshes(p) == initial
    redo = state(p)
    set_look(p, b, style=None, atomScale=None)
    assert state(p) == redo and redo['redo'] == 1
    run(p, 'history.redo')
    set_look(p, b, style='kit', atomScale=0.8)
    assert state(p) == history and meshes(p) == [left, right]
    set_look(p, b, style='kit')
    unit = meshes(p)[1]
    for scale in (0.6, 1.6):
        set_look(p, b, atomScale=scale, bondScale=scale)
        first, current = meshes(p)
        verify_style(current, 'kit')
        assert first == initial[0]
        for atom, original in zip(current['atoms'], unit['atoms'], strict=True):
            assert math.isclose(atom['radius'], scale * original['radius'], rel_tol=1e-9, abs_tol=1e-12)
        assert current['bonds'][0]['profile'] != unit['bonds'][0]['profile']
    inherited = set_look(p, b, style=None)
    assert inherited['styleSource'] == 'workspace' and inherited['atomScale']['value'] == 1.6
    inherited = set_look(p, b, atomScale=None, bondScale=None)
    assert inherited['styleRef'] is None and meshes(p) == initial
    for name in ['atomScale', 'bondScale']:
        assert inherited[name] == {'value': 1, 'source': 'workspace'}
    assert_pose(p, pose)
    restored = inherited_figure(p)
    marker('scene-styles', controlFigure=control, inheritedFigure=restored)
    assert restored == control
    set_look(p, b, style='toon')
    first, toon = meshes(p)
    verify_style(first, 'basic')
    verify_style(toon, 'toon')
    run(p, 'looks.apply', {'style': 'kit'})
    first, unchanged = meshes(p)
    assert unchanged == toon
    verify_style(first, 'kit')
    p.evaluate("VibeMolAppearanceLooks.edit('material',{shininess:71})")
    refreshed = meshes(p)
    assert refreshed[1] == toon and refreshed[0] != first
    run(p, 'looks.apply', {'style': 'basic'})
    sizes = []
    for i in range(11):
        visible(p, b, bool(i % 2))
        sizes.append(p.evaluate('()=>__structures()[0].renderAtomGroup.parent.children.length'))
    marker('scene-styles', childCounts=sizes)
    assert sizes[:2] * 5 == sizes[:10] and sizes[0] == sizes[10]


def motion_and_figure(p):
    a, b = setup(p, 25)
    set_look(p, a, style='kit')
    run(p, 'scene.activate', {'key': b})
    first, other = meshes(p)
    assert next(s for s in scenes(p) if s['active'])['key'] == b
    p.evaluate("""()=>{
      window.__start=__colorGraph.getScenes()[0].trajectory.frameIndex;
      document.getElementById('trajectoryPlayBtn').click();
    }""")
    p.wait_for_function('()=>__colorGraph.getScenes()[0].trajectory.frameIndex !== __start')
    p.evaluate("document.getElementById('trajectoryPlayBtn').click()")
    moved, same = meshes(p)
    assert moved['atoms'] != first['atoms'] and same == other
    assert moved['bonds'] != first['bonds']
    verify_style(moved, 'kit')
    a, b = setup(p)
    set_look(p, b, style='kit')
    before = meshes(p)
    for shared in (True, False):
        panels = p.evaluate("""async sharedLook=>{
          const panels=[];
          const image=await VibeMolFigure.compose({width:512,cols:2,camera:'fit',sharedLook,
            onPanel:({layerId})=>panels.push(__meshState(__colorGraph.getLayerById(layerId)))});
          if(!image.size) throw Error('Empty Figure');
          return panels;
        }""", shared)
        assert len(panels) == 2
        for row, style in zip(panels, ['basic', 'kit'], strict=True):
            verify_style(row, style)
        assert meshes(p) == before


def inspector_and_copy(p, browser, url):
    from look_references import save
    a, b = setup(p)
    p.evaluate("VibeMolWorkbench.open('inspector')")
    ids = [look(p, key)['structureLayerId'] for key in (a, b)]
    rows = [p.locator(f'.vm-outliner-row[data-id="{id_}"]') for id_ in ids]
    rows[0].click()
    rows[1].click(modifiers=['Meta'])
    group = p.locator('.vm-scene-look')
    chooser = group.locator('.vm-scene-style')
    assert chooser.locator('option').count() == 1 + len(run(p, 'looks.list')['looks'])
    chooser.select_option('kit')
    assert state(p)['undo'] == 1
    assert all(look(p, key)['styleRef']['id'] == 'kit' for key in (a, b))
    for name in ('atom', 'bond'):
        slider = group.get_by_label('Scene ' + name + ' size', exact=True)
        slider.fill('0.8')
        assert all(look(p, key)[name + 'Scale']['value'] == 0.8 for key in (a, b))
        group.get_by_role('button', name='Inherit ' + name + ' size').click()
        assert slider.input_value() == '1'
        assert all(look(p, key)[name + 'Scale']['source'] == 'workspace' for key in (a, b))
    assert state(p)['undo'] == 5
    rows[1].click()
    p.evaluate('VibeMolAppearanceLooks.openStudio()')
    run(p, 'looks.apply', {'style': 'kit', 'colors': 'kit'})
    p.locator('#lookSaveDetails').evaluate('el=>el.open=true')
    alias = save(p, 'Local kit')
    assert run(p, 'looks.list')['saved'] == [{'id': alias, 'name': 'Local kit'}]
    p.locator('#inspectorObjectTab').click()
    chooser.select_option(alias)
    info = look(p, b)
    assert info['styleRef'] == {'kind': 'user', 'id': alias, 'name': 'Local kit'} and not info['styleModified']
    copied = meshes(p)[1]
    p.locator('#inspectorLookTab').click()
    p.evaluate("VibeMolAppearanceLooks.edit('geometry',{atomScaleMain:1.3})")
    for action in ('Update', 'Delete'):
        p.locator('#look' + action).click()
        info = look(p, b)
        marker('scene-styles', action=action, readback=info)
        assert info['styleModified'] and meshes(p)[1] == copied
        p.locator('#inspectorObjectTab').click()
        label = chooser.locator('option:checked').inner_text()
        marker('scene-styles', action=action, selectedStyle=label)
        assert label == 'Local kit (copy)'
        p.locator('#inspectorLookTab').click()
    assert not run(p, 'looks.list')['saved']
    saved = session(p)
    with workspace(browser, url) as fresh:
        assert not run(fresh, 'looks.list')['saved']
        fresh.evaluate(OBSERVE)
        run(fresh, 'session.import', {'text': json.dumps(saved)})
        assert look(fresh, b) == info and meshes(fresh)[1] == copied
        assert session(fresh)['graph']['scenes'] == saved['graph']['scenes']


def picking_and_preview(p):
    from edit_tool import arm, close_build
    run(p, 'looks.apply', {'style': 'basic', 'colors': 'basic'})
    a, b = setup(p)
    run(p, 'scene.activate', {'key': b})
    run(p, 'view.set', {'projection': 'orthographic'})
    run(p, 'view.pose', {'position': [3.25, 0, 9], 'target': [3.25, 0, 0], 'up': [0, 1, 0]})
    offset = None
    for scale in (0.6, 1.6):
        set_look(p, b, style='kit', atomScale=scale)
        run(p, 'view.setMode', {'mode': 'measure'})
        settle(p)
        # Orthographic front view. The first H is 0.63 A to the right of C.
        point, h = p.evaluate('()=>[0,1].map(i=>VibeMolTesting.projectActiveAtomToClient(i))')
        target = meshes(p)[1]['atoms'][0]
        radius = target['radius'] * (h['x'] - point['x']) / 0.63
        if offset is None:
            offset = radius - 1
        assert 0 < offset < radius
        p.mouse.click(point['x'] + offset, point['y'])
        selected = p.evaluate('()=>VibeMolTesting.getMeasurementSnapshot().atomIndices')
        marker('scene-styles', scale=scale, radius=radius, offset=offset, selected=selected)
        assert selected == [0]
        p.keyboard.press('Escape')
        run(p, 'view.setMode', {'mode': 'view'})
    run(p, 'edit.enter', {'tool': 'build'})
    arm(p)
    close_build(p)
    p.mouse.move(690, 370)
    p.wait_for_function('()=>VibeMolTesting.getEditBuildState().gestureVoidPreviewVisible')
    preview = p.evaluate("""()=>{
      let root=__structures()[1].renderAtomGroup;
      while(root.parent) root=root.parent;
      const data=[];
      root.traverseVisible(m=>{
        if(m.material?.userData?.vmAppearanceZ === 6 && m.material.transparent && m.material.opacity < 1)
          data.push([m.material.type,m.material.shininess,m.geometry.parameters.radius*m.scale.x]);
      });
      return data;
    }""")
    marker('scene-styles', preview=preview, carbon=target)
    assert preview == [[target['finish'][0], target['finish'][2], target['radius']]]


def run_scene_style_cases(browser, url):
    start = time.monotonic()
    marker('scene-styles-start', load=os.getloadavg()[0])
    with workspace(browser, url) as p:
        drawing(p)
        motion_and_figure(p)
        inspector_and_copy(p, browser, url)
    with workspace(browser, url) as p:
        picking_and_preview(p)
    marker('scene-styles-completion', elapsedSeconds=time.monotonic() - start, load=os.getloadavg()[0])


if __name__ == '__main__':
    from helpers import run_http_server
    from playwright.sync_api import sync_playwright
    with run_http_server(Path(__file__).resolve().parents[2]) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            run_scene_style_cases(browser, url)
        finally:
            browser.close()
