"""Transparent surfaces blend in true front-to-back order, on screen and in every export."""

import base64
import json
import math
import os
from pathlib import Path
import time

from build_commands import marker
from history_commands import run
from scene_element_colors import workspace

ROOT = Path(__file__).resolve().parents[2]
SIZE = {'width': 480, 'height': 400}
BLUE, BROWN = '#102060', '#703010'

# Compare two overlapping surfaces with the exact blend of each surface alone, in
# 0-255 colour levels, and read colours from a picture.
PIXELS = """
window.__orderedScenes = new Set();
{
    const update = THREE.Object3D.prototype.updateMatrixWorld;
    THREE.Object3D.prototype.updateMatrixWorld = function (force) {
        if (this.isScene) __orderedScenes.add(this);
        return update.call(this, force);
    };
}
window.__orderedPixels = async data => {
    const bitmap = await createImageBitmap(await (await fetch('data:image/png;base64,' + data)).blob());
    const canvas = new OffscreenCanvas(bitmap.width, bitmap.height), context = canvas.getContext('2d');
    context.drawImage(bitmap, 0, 0);
    return context.getImageData(0, 0, bitmap.width, bitmap.height);
};
window.__orderedBlend = async (...pictures) => {
    const [f, b, t, frontMask, backMask] = (await Promise.all(pictures.map(__orderedPixels))).map(image => image.data);
    const linear = v => (v /= 255) <= 0.04045 ? v/12.92 : ((v + 0.055)/1.055)**2.4;
    const display = v => 255*(v <= 0.0031308 ? 12.92*v : 1.055*v**(1/2.4) - 0.055);
    // Two layers at 50% cover 75%. Edges, the atom and the axes cover something else.
    const twoLayers = (mask, i) => Math.abs(mask[i+3]/255 - 0.75) < 0.01;
    const differences = [];
    for (let i = 0; i < f.length; i += 4) {
        if (!twoLayers(frontMask, i) || !twoLayers(backMask, i)) continue;
        // The other 25% is the white background, or the surface behind.
        for (let k = i; k < i + 3; k++) {
            differences.push(Math.abs(display(linear(f[k]) - 0.25 + 0.25*linear(b[k])) - t[k]));
        }
    }
    differences.sort((x, y) => x - y);
    return {count: differences.length, median: differences[differences.length >> 1],
        most: differences[Math.floor(0.95*differences.length)]};
};
// The surfaces beside the atom in the middle.
window.__orderedColour = async data => {
    const {data: pixels, width, height} = await __orderedPixels(data);
    const i = 4*(width*(height >> 1) + (width >> 1) + 16);
    return [...pixels.subarray(i, i + 4)];
};
// The mean colour and share of a transparent picture that one surface alone covers.
window.__orderedAlone = async data => {
    const {data: pixels, width, height} = await __orderedPixels(data), sum = [0, 0, 0];
    let count = 0;
    for (let i = 0; i < pixels.length; i += 4) {
        if (Math.abs(pixels[i+3]/255 - 0.75) > 0.01) continue;
        sum.forEach((_, k) => { sum[k] += pixels[i+k]; });
        count++;
    }
    return {count, colour: sum.map(v => v/count)};
};
// Playwright would call a function that the script returns.
null;
"""


def blob(name, z):
    """One closed surface centred at (0, 0, z) in bohr."""
    n, h = 30, 0.5
    origin = -0.5*(n - 1)*h
    lines = [name, 'blob', f'1 {origin} {origin} {origin}']
    lines += [f'{n} ' + ' '.join(str(h if i == j else 0) for j in range(3)) for i in range(3)]
    axis = [origin + i*h for i in range(n)]
    values = [f'{2*math.exp(-0.35*(x*x + y*y + (w - z)**2)):.5E}' for x in axis for y in axis for w in axis]
    return {'name': name, 'text': '\n'.join(lines + ['1 1 0 0 0', ' '.join(values)]) + '\n'}


def call(p, command, **params):
    return run(p, command, params)


def picture(p, visible, **options):
    for sid in p.ordered_ids.values():
        call(p, 'surfaces.configure', id=sid, visible=sid in visible)
    return call(p, 'view.snapshot', **SIZE, **options)['dataBase64']


def look_from(p, side):
    call(p, 'view.pose', position=[0, 0, side*9], target=[0, 0, 0], up=[0, 1, 0])


def settings(p, values):
    result = p.evaluate("s => VibeMolPreset.import({kind:'vibemol.preset', presetVersion:1, settings:s})", values)
    assert result['ok'], result


def setup(p):
    p.evaluate(PIXELS)
    call(p, 'files.load', files=[blob('blue.cube', -1.2), blob('brown.cube', 1.2)], options={'clearFirst': True})
    p.ordered_ids = {row['name']: row['id'] for row in call(p, 'surfaces.list')['surfaces']}
    settings(p, {'molecule.feature.shadows': False})
    p.evaluate("()=>VibeMolAppearanceLooks.edit('lighting', {toneMapping:'none'})")
    for name, color in [('blue.cube', BLUE), ('brown.cube', BROWN)]:
        call(p, 'surfaces.configure', id=p.ordered_ids[name], iso=1.45, opacity=0.5, visible=True, posColor=color)


def exact_blend(p):
    """Against the blend computed from each surface alone, whichever is in front."""
    blue, brown = p.ordered_ids['blue.cube'], p.ordered_ids['brown.cube']
    for projection in ['perspective', 'orthographic']:
        call(p, 'view.set', projection=projection)
        for side, front, back in [(1, brown, blue), (-1, blue, brown)]:
            look_from(p, side)
            pictures = [picture(p, ids) for ids in ([front], [back], [front, back])]
            pictures += [picture(p, ids, transparent=True) for ids in ([front], [back])]
            result = p.evaluate('p => __orderedBlend(...p)', pictures)
            marker('ordered-surfaces', case='exact blend', projection=projection, side=side, **result)
            assert result['count'] > 3_000 and result['median'] <= 1 and result['most'] <= 3, result
    call(p, 'view.set', projection='perspective')


def front_wins(p, label, draw, opacity=255):
    """The nearer surface sets the colour. Averaging gives both views the same colour."""
    seen = {}
    for side in (1, -1):
        look_from(p, side)
        seen[side] = p.evaluate('d => __orderedColour(d)', draw())
        red, _, blue, alpha = seen[side]
        assert side*(red - blue) > 12 and alpha == opacity, (label, seen)
    marker('ordered-surfaces', case=label, colours=seen)


def every_picture(p):
    both = list(p.ordered_ids.values())

    def snapshot(**options):
        return lambda: picture(p, both, **options)
    front_wins(p, 'snapshot', snapshot())
    # Four layers at 50% leave 1/16 of the background.
    front_wins(p, 'transparent background', snapshot(transparent=True), opacity=239)
    call(p, 'view.set', projection='orthographic')
    front_wins(p, 'orthographic', snapshot())
    call(p, 'view.set', projection='perspective')
    settings(p, {'render.dof.enabled': True, 'render.dof.blurAmount': 2})
    front_wins(p, 'depth of field', snapshot())
    settings(p, {'render.dof.enabled': False})
    p.evaluate("()=>VibeMolAppearanceLooks.edit('lighting', {toneMapping:'aces'})")
    front_wins(p, 'ACES tone mapping', snapshot())
    p.evaluate("()=>VibeMolAppearanceLooks.edit('lighting', {toneMapping:'none'})")

    targets = [dict(id=row['id']) for row in call(p, 'figure.targets')['targets'] if row['id'] in both]
    assert len(targets) == 2

    # One panel draws one target: its front and back faces, in its own look.
    look_from(p, 1)
    panel = call(p, 'figure.export', targets=targets[:1], width=480, camera='current', background='transparent',
                 sharedLook=False)['dataBase64']
    shown = p.evaluate('d => __orderedAlone(d)', panel)
    marker('ordered-surfaces', case='Figure', panel=shown)
    red, _, blue = shown['colour']
    assert shown['count'] > 500 and blue - red > 40, shown


def live_view(p):
    """The viewport stops after the last filled layer, and shows the same picture."""
    p.evaluate("""() => {
        const canvas = [...document.querySelectorAll('canvas')].sort((a, b) => b.width*b.height - a.width*a.height)[0];
        const gl = canvas.getContext('webgl2'), begin = gl.beginQuery, read = gl.getQueryParameter;
        let asked = 0, all = false;
        gl.beginQuery = function (...args) { asked++; return begin.apply(this, args); };
        // A card that finds something in every layer keeps the view at all layers.
        gl.getQueryParameter = function (...args) { return all || read.apply(this, args); };
        const frame = () => new Promise(resolve => requestAnimationFrame(resolve));
        window.__liveView = async full => {
            all = full;
            const layers = [];
            for (let i = 0; i < 16; i++) {
                asked = 0;
                await frame();
                if (asked) layers.push(asked);
            }
            return {layers, picture: canvas.toDataURL().split(',')[1]};
        };
        window.__livePictures = async (a, b) => {
            const [x, y] = await Promise.all([a, b].map(__orderedPixels));
            return x.data.reduce((most, v, i) => Math.max(most, Math.abs(v - y.data[i])), 0);
        };
    }""")
    picture(p, list(p.ordered_ids.values()))
    # Beside each other, then behind each other: two and four faces, and a look for one more.
    for position, up, drawn in [([9, 0, 0], [0, 1, 0], 3), ([0, 0, 9], [0, 1, 0], 5)]:
        call(p, 'view.pose', position=position, target=[0, 0, 0], up=up)
        live = p.evaluate('() => __liveView(false)')
        full = p.evaluate('() => __liveView(true)')
        most = p.evaluate('([a, b]) => __livePictures(a, b)', [live['picture'], full['picture']])
        marker('ordered-surfaces', case='live view', layers=live['layers'], all=full['layers'], difference=most)
        assert live['layers'][-1] == drawn and full['layers'][-1] == 8 and most <= 1, (live['layers'], full['layers'], most)
    p.evaluate('() => __liveView(false)')


def passes(p):
    return p.evaluate("""ids => ids.map(id => {
        const layer = __colorGraph.getLayerById(id), mesh = layer.posMesh;
        return Object.keys(mesh?.userData.vmWboit?.passes || {}).sort();
    })""", list(p.ordered_ids.values()))


def averaging_with_clouds(p):
    """A cloud overlaps itself, so a view that shows one still averages."""
    picture(p, list(p.ordered_ids.values()))
    assert passes(p) == [['peel'], ['peel']]
    first = p.ordered_ids['blue.cube']
    p.evaluate("()=>VibeMolWorkbench.open('inspector')")
    p.locator(f'.vm-outliner-row[data-id="{first}"]').click()
    p.locator('#renderMode').evaluate("""el => {
        el.value = 'cloud';
        el.dispatchEvent(new Event('input', {bubbles:true}));
        el.dispatchEvent(new Event('change', {bubbles:true}));
    }""")
    p.wait_for_function('()=>VibeMolTesting.getWboitSnapshot().cloudRenderableCount > 0')
    picture(p, list(p.ordered_ids.values()))
    snapshot = p.evaluate('()=>VibeMolTesting.getWboitSnapshot()')
    assert snapshot['active'] and not snapshot['fallback'], snapshot
    second = passes(p)[1]
    marker('ordered-surfaces', case='cloud and surface', passes=second, clouds=snapshot['cloudRenderableCount'])
    assert second == ['accum', 'reveal'], second


def split_view(p):
    """Each half of the alpha/beta view peels its own surfaces and stays in its half."""
    path = 'assets/data/2ccubes/orbital_0.2ccube'
    call(p, 'files.load', files=[{'name': 'orbital_0.2ccube', 'text': (ROOT / path).read_text()}],
         options={'clearFirst': True})
    settings(p, {'twoComponent.mode': 'alphaBetaPhase', 'surface.opacity': 0.5})
    p.wait_for_function('()=>VibeMolTesting.getWboitSnapshot().transparentSurfaceCount >= 2')
    data = call(p, 'view.snapshot', **SIZE)['dataBase64']
    halves = p.evaluate("""async data => {
        const {data: pixels, width} = await __orderedPixels(data), counts = [0, 0];
        for (let i = 0; i < pixels.length; i += 4) {
            const range = Math.max(...pixels.subarray(i, i+3)) - Math.min(...pixels.subarray(i, i+3));
            if (range > 40) counts[(i/4) % width < width/2 ? 0 : 1]++;
        }
        return counts;
    }""", data)
    names = p.evaluate("""()=>{
        const names = new Set();
        __orderedScenes.forEach(scene => scene.traverse(o => Object.keys(o.userData.vmWboit?.passes || {}).forEach(n => names.add(n))));
        return [...names];
    }""")
    snapshot = p.evaluate('()=>VibeMolTesting.getWboitSnapshot()')
    marker('ordered-surfaces', case='alpha/beta view', coloured=halves, passes=names)
    assert min(halves) > 200 and names == ['peel'] and snapshot['active'] and not snapshot['fallback']


def whole_view(p):
    """Glass covers a small part of the view. The rest keeps its background and atoms."""
    atoms = {'name': 'far.xyz', 'text': '2\natoms beside the surface\nO 12 0 0\nO -12 0 0\n'}
    call(p, 'files.load', files=[atoms, blob('small.cube', 0)], options={'clearFirst': True})
    call(p, 'looks.apply', style='glass', colors='glass')
    for row in call(p, 'scene.list')['scenes']:
        call(p, 'scene.setVisible', key=row['key'], visible=True)
    call(p, 'view.pose', position=[0, 0, 60], target=[0, 0, 0], up=[0, 1, 0])
    p.wait_for_function('()=>VibeMolTesting.getWboitSnapshot().transparentSurfaceCount >= 1')
    frames = p.evaluate("""async () => {
        const canvas = [...document.querySelectorAll('canvas')].sort((a, b) => b.width*b.height - a.width*a.height)[0];
        const pictures = [];
        for (let i = 0; i < 12; i++) {
            await new Promise(resolve => requestAnimationFrame(resolve));
            pictures.push(canvas.toDataURL().split(',')[1]);
        }
        return pictures;
    }""")
    frames.append(call(p, 'view.snapshot', **SIZE)['dataBase64'])
    seen = p.evaluate("""async frames => Promise.all(frames.map(async frame => {
        const {data, width, height} = await __orderedPixels(frame);
        let clear = 0, left = 0, right = 0;
        for (let i = 0; i < data.length; i += 4) {
            const x = (i/4) % width / width;
            if (data[i+3] < 255) clear++;
            if (i/4 > 0.6*width*height) continue; // The axes below are red too.
            // Red oxygen, far from the surface in the middle.
            if (data[i] - data[i+1] > 80 && x < 0.4) left++;
            if (data[i] - data[i+1] > 80 && x > 0.6) right++;
        }
        return {corner: [...data.subarray(0, 4)], clear, left, right};
    }))""", frames)
    marker('ordered-surfaces', case='whole view', first=seen[0], snapshot=seen[-1])
    for frame in seen:
        assert frame['corner'] == [255]*4 and frame['clear'] == 0 and min(frame['left'], frame['right']) > 5, seen


def figure_colours(p):
    """Figure shows the colours of the viewport, and no look changes the chosen background."""
    call(p, 'files.load', files=[blob('ball.cube', 0)], options={'clearFirst': True})
    call(p, 'view.pose', position=[6, 5, 4], target=[0, 0, 0], up=[0, 0, 1])
    size = 400
    for look, background in [('basic', '#ffffff'), ('ink', None), ('opal', None), ('porcelain', None), ('glass', '#ffffff')]:
        call(p, 'looks.apply', style=look, colors=look)
        p.evaluate('() => VibeMolPreset.import({kind: "vibemol.preset", presetVersion: 1, settings: {"render.dof.enabled": false}})')
        for opacity in (1, 0.6):
            for row in call(p, 'surfaces.list')['surfaces']:
                call(p, 'surfaces.configure', id=row['id'], opacity=opacity)
            p.wait_for_timeout(200)
            shown = call(p, 'view.snapshot', width=size, height=size)['dataBase64']
            figure = call(p, 'figure.export', width=size, cols=1, gutter=0, camera='current', background='look',
                          sharedLook=False, sharedIso=False, format='png')['dataBase64']
            chosen = p.evaluate('() => VibeMolPreset.export().settings["global.backgroundColor"]')
            result = p.evaluate("""async ([shown, figure]) => {
                const [a, b] = await Promise.all([shown, figure].map(__orderedPixels)), at = (image, x, y) => (y*image.width + x)*4;
                const differences = [];
                // The upper two thirds have no axes and no label.
                for (let y = 1; y < a.height*0.66; y++) for (let x = 1; x < a.width - 1; x++) {
                    const i = at(a, x, y), j = at(b, x, y), level = k => a.data[k] + a.data[k+1] + a.data[k+2];
                    // An edge is smoothed differently in both.
                    if ([4, -4, a.width*4, -a.width*4].some(o => Math.abs(level(i + o) - level(i)) > 20)) continue;
                    differences.push(Math.max(...[0, 1, 2].map(c => Math.abs(a.data[i+c] - b.data[j+c]))));
                }
                differences.sort((p, q) => p - q);
                const hex = image => '#' + [...image.data.subarray(at(image, 2, 2), at(image, 2, 2) + 3)].map(v => v.toString(16).padStart(2, '0')).join('');
                return {pixels: differences.length, p99: differences[Math.floor(differences.length*0.99)], shown: hex(a), figure: hex(b)};
            }""", [shown, figure])
            marker('ordered-surfaces', case='figure colours', look=look, opacity=opacity, background=chosen, **result)
            assert result['pixels'] > 50000 and result['p99'] <= 2, (look, opacity, result)
            assert result['shown'] == result['figure'] == (background or chosen), (look, opacity, chosen, result)


def figure_scene_looks(p):
    """A panel can show its scene as that look shows it alone: with its own background, lights, shadows and fog."""
    call(p, 'files.load', files=[blob('one.cube', -3.5)], options={'clearFirst': True})
    for name, x in (('two.cube', 0), ('three.cube', 3.5)):
        call(p, 'files.load', files=[blob(name, x)], options={'clearFirst': False, 'newScenes': True})
    keys = [scene['key'] for scene in call(p, 'scene.list')['scenes']]
    call(p, 'view.pose', position=[22, 6, 5], target=[0, 0, 0], up=[0, 0, 1])
    # Glass is first: its palette gives each orbital the next colours.
    size, looks = 300, ('glass', 'opal', 'ink')
    ids = [target['id'] for target in call(p, 'figure.targets')['targets']]

    def figure(background, targets=ids, **options):
        return call(p, 'figure.export', targets=[{'id': i, 'label': 'Label'} for i in targets], width=size*len(targets), cols=3,
                    gutter=0, camera='current', background=background, sharedIso=False, **options)['dataBase64']

    # Each file alone in the workspace look.
    alone = []
    for look, target in zip(looks, ids):
        call(p, 'looks.apply', style=look, colors=look)
        alone.append(figure('look', [target]))
    chosen = p.evaluate("ids => ids.map(id => VibeMolLooks.builtins.find(l => l.id === id).settings['global.backgroundColor'])", looks)
    # The third scene follows the workspace.
    for key, look in zip(keys[:2], looks):
        call(p, 'scene.setLook', key=key, style=look, colors=look)
    held = lambda: (call(p, 'view.snapshot', width=size, height=size)['dataBase64'],
                    p.evaluate('() => JSON.stringify(VibeMolPreset.export().settings)'))
    before = held()
    compare = """async ([figure, alone, size]) => {
        const whole = await __orderedPixels(figure), results = [];
        for (const [index, picture] of alone.entries()) {
            const one = await __orderedPixels(picture);
            let most = 0;
            for (let y = 0; y < one.height; y++) for (let x = 0; x < size; x++) for (let c = 0; c < 4; c++) {
                most = Math.max(most, Math.abs(one.data[(y*size + x)*4 + c] - whole.data[(y*whole.width + index*size + x)*4 + c]));
            }
            const hex = y => '#' + [...one.data.subarray((y*size + 2)*4, (y*size + 2)*4 + 3)].map(v => v.toString(16).padStart(2, '0')).join('');
            results.push({most, panel: hex(2), label: hex(one.height - 3)});
        }
        return results;
    }"""
    result = p.evaluate(compare, [figure('scene'), alone, size])
    marker('ordered-surfaces', case='figure scene looks', backgrounds=chosen, panels=result)
    for row, background in zip(result, chosen):
        # The panel and its label are drawn on the look's exact background.
        assert row == {'most': 0, 'panel': background, 'label': background}, (chosen, result)
    assert held() == before
    # The other choices are what they were: one background, and the lights of the workspace.
    one = p.evaluate(compare, [figure('look'), alone, size])
    assert one[1]['most'] > 50 and one[2]['most'] == 0, one
    failed = p.evaluate("""() => VibeMolFigure.compose({width: 600, cols: 3, background: 'scene', _forceThrowOnPanel: 2})
        .then(() => 'no failure', error => error.message)""")
    assert failed == 'Forced figure capture failure.' and held() == before, failed
    svg = base64.b64decode(figure('scene', format='svg')).decode()
    assert [f'fill="{background}"' in svg for background in chosen] == [True]*3, chosen


def scene_surfaces(p):
    """A surface shows its own colours and opacity, else its scene's look, else the workspace look."""
    # The same atom would put both files into one scene.
    call(p, 'files.load', files=[blob('left.cube', -3.5)], options={'clearFirst': True})
    call(p, 'files.load', files=[blob('right.cube', 3.5)], options={'clearFirst': False, 'newScenes': True})
    left, right = (scene['key'] for scene in call(p, 'scene.list')['scenes'])
    for key in (left, right):
        call(p, 'scene.setVisible', key=key, visible=True)
    call(p, 'view.pose', position=[22, 6, 0], target=[0, 0, 0], up=[0, 0, 1])

    def surfaces():
        """Colours, opacity and finish of each surface, as listed and as drawn."""
        rows = call(p, 'surfaces.list')['surfaces']
        drawn = p.evaluate("""ids => ids.map(id => {
            const layer = __colorGraph.getLayerById(id), {material} = layer.posMesh, {vmGlass, vmSurfaceStyle} = material.userData;
            return {color: '#' + material.color.getHexString(), opacity: material.opacity, finish: vmGlass ? 'glass' : material.type};
        })""", [row['id'] for row in rows])
        for row, mesh in zip(rows, drawn):
            assert (row['posColor'], row['opacity']) == (mesh['color'], mesh['opacity']), (row, mesh)
        return [(row['colorScheme'], row['posColor'], row['opacity'], mesh['finish']) for row, mesh in zip(rows, drawn)]

    builtin = lambda look: p.evaluate("""id => {const s = VibeMolLooks.builtins.find(l => l.id === id).settings;
        return [s['surface.colorScheme'], s['surface.posColor'], s['surface.opacity']]}""", look)
    clear = (*builtin('glass'), 'glass')
    call(p, 'looks.apply', style='opal', colors='opal')
    opal = (*builtin('opal'), 'MeshPhysicalMaterial')
    assert surfaces() == [opal, opal]

    # The clear lobes next to an Opal surface, on the exact background of Opal.
    call(p, 'scene.setLook', key=right, style='glass', colors='glass')
    assert surfaces() == [opal, clear]
    chosen = p.evaluate('() => VibeMolPreset.export().settings["global.backgroundColor"]')
    size = 400
    pictures = [call(p, 'view.snapshot', width=size, height=size)['dataBase64'],
                call(p, 'figure.export', width=size, cols=2, gutter=0, camera='current', background='look', sharedIso=False, format='png')['dataBase64']]
    corners = p.evaluate("""async pictures => Promise.all(pictures.map(async picture => {
        const {data, width} = await __orderedPixels(picture), i = (2*width + 2)*4;
        return '#' + [...data.subarray(i, i + 3)].map(v => v.toString(16).padStart(2, '0')).join('');
    }))""", pictures)
    marker('ordered-surfaces', case='scene surfaces', background=chosen, corners=corners, surfaces=surfaces())
    assert corners == [chosen, chosen]
    assert surfaces() == [opal, clear], 'A figure must restore the surfaces.'

    # The workspace changes only the surface that follows it. A surface's own colour stays.
    call(p, 'looks.apply', style='kit', colors='kit')
    kit = (*builtin('kit'), 'MeshPhongMaterial')
    assert surfaces() == [kit, clear], surfaces()
    second = call(p, 'surfaces.list')['surfaces'][1]['id']
    call(p, 'surfaces.configure', id=second, posColor='#00ff00')
    call(p, 'scene.setLook', key=right, style='porcelain', colors='porcelain')
    assert surfaces()[1][1:] == ('#00ff00', 1, 'MeshPhysicalMaterial')
    call(p, 'history.undo')
    call(p, 'history.undo')
    assert surfaces() == [kit, clear]
    call(p, 'history.redo')
    assert surfaces()[1][1:] == ('#00ff00', clear[2], 'glass')
    call(p, 'history.undo')

    # A new surface in this scene, and one in the other scene.
    p.evaluate("""([second, left]) => {
        const layer = __colorGraph.getLayerById(second), {record, cubeData} = layer, styleOverrides = {colors: false, opacity: false};
        __colorGraph.addCubeLayer(__colorGraph.getSceneForLayer(layer), {name: 'same', record, cubeData, styleOverrides});
        __colorGraph.addCubeLayer(__colorGraph.getScenes().find(scene => scene.sceneKey === left), {name: 'other', record, cubeData, styleOverrides});
    }""", [second, left])
    added = {row['name']: row for row in call(p, 'surfaces.list')['surfaces'] if row['name'] in ('same', 'other')}
    assert (added['same']['colorScheme'], added['same']['opacity']) == (clear[0], clear[2])
    assert added['other']['colorScheme'] != clear[0]
    p.evaluate("""ids => ids.forEach(id => __colorGraph.removeLayer(id))""", [row['id'] for row in added.values()])

    # A session keeps all of it. One from before 0.16 leaves the surfaces to the workspace.
    text = call(p, 'session.export')
    call(p, 'session.import', text=text)
    p.wait_for_function('() => __colorGraph.getScenes().length === 2 && !!__colorGraph.listLayers(__colorGraph.getScenes()[1]).find(l => l.posMesh)')
    assert surfaces() == [kit, clear]
    old = json.loads(text)
    for scene in old['graph']['scenes']:
        for layer in scene['layers']:
            settings = layer.get('sceneStyle', {}).get('settings')
            if settings:
                for key in ('surface.opacity', 'surface.colorScheme', 'surface.posColor', 'surface.negColor'):
                    del settings[key]
                del settings['appearance.rendering']['surfaceMaterial']
            if layer['kind'] == 'cube':
                layer.update(colorScheme=kit[0], posColor=kit[1], opacity=kit[2])
    call(p, 'session.import', text=json.dumps(old))
    p.wait_for_function('() => __colorGraph.getScenes().length === 2 && !!__colorGraph.listLayers(__colorGraph.getScenes()[1]).find(l => l.posMesh)')
    assert surfaces() == [kit, kit]
    call(p, 'looks.apply', style='opal', colors='opal')
    assert surfaces() == [opal, opal]
    right = call(p, 'scene.list')['scenes'][1]['key']
    assert call(p, 'scene.look', key=right)['styleModified'] is False
    call(p, 'scene.setLook', key=right, style=None, colors=None)
    assert surfaces() == [opal, opal]
    call(p, 'scene.setLook', key=right, style='glass', colors='glass')
    assert surfaces() == [opal, clear]


def inexact_depth(browser, url):
    """A card that stores depths one step too near must not draw a face twice."""
    read = 'texelFetch(tPeelPrevious, vmPeelPixel, 0).r'
    source = (ROOT / 'assets/app/js/depth-peeling.js').read_text()
    assert source.count(read) == 1
    # Every second pixel, since a card is not wrong everywhere.
    step = f'({read} - (((vmPeelPixel.x + vmPeelPixel.y) & 1) == 0 ? 6.0e-8 : 0.0))'
    inexact = source.replace(read, step)
    routes = {'**/depth-peeling.js*': lambda route: route.fulfill(body=inexact, content_type='text/javascript')}
    with workspace(browser, url, routes=routes) as p:
        setup(p)
        look_from(p, 1)
        result = picture(p, list(p.ordered_ids.values()))
    with workspace(browser, url) as p:
        setup(p)
        look_from(p, 1)
        expected = picture(p, list(p.ordered_ids.values()))
        most = p.evaluate("""async ([a, b]) => {
            const [x, y] = await Promise.all([a, b].map(__orderedPixels));
            return x.data.reduce((most, v, i) => Math.max(most, Math.abs(v - y.data[i])), 0);
        }""", [result, expected])
    marker('ordered-surfaces', case='inexact depth', difference=most)
    assert most <= 1, most


def run_ordered_surface_cases(browser, url):
    start = time.monotonic()
    marker('ordered-surfaces-start', load=os.getloadavg()[0])
    with workspace(browser, url) as p:
        messages = []
        p.on('console', lambda m: messages.append(m.text) if 'WebGL' in m.text or 'WBOIT' in m.text else None)
        setup(p)
        exact_blend(p)
        every_picture(p)
        live_view(p)
        averaging_with_clouds(p)
        split_view(p)
        whole_view(p)
        figure_colours(p)
        scene_surfaces(p)
        figure_scene_looks(p)
        assert not [text for text in messages if 'ReadPixels' not in text], messages
    inexact_depth(browser, url)
    marker('ordered-surfaces-completion', elapsedSeconds=time.monotonic()-start, load=os.getloadavg()[0])


if __name__ == '__main__':
    from helpers import run_http_server
    from playwright.sync_api import sync_playwright
    with run_http_server(ROOT) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            run_ordered_surface_cases(browser, url)
        finally:
            browser.close()
