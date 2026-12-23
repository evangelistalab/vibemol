"""Track A. Compare product commands with the controls in fresh workspaces."""

from base64 import b64encode, b64decode
from contextlib import contextmanager
import json
import math
from pathlib import Path
import time
from urllib.parse import urlparse

from assertion_contract import numbers_close
from history_commands import ARROW, EMPTY, fixture, load, run, state

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = {
    'sample-cube': ('#emptyStateSampleBtn', ['sample.cube']),
    'methane-valence-orbitals': ('#emptyStateMethaneBtn', [
        f'{group}_{i}.cube' for group in ('canonical', 'localized') for i in range(1, 5)]),
    'two-component-cubes': ('#emptyState2cBtn', [f'orbital_{i}.2ccube' for i in range(9)]),
}
CLASSES = {
    'scene.list': 'none', 'looks.list': 'none', 'figure.targets': 'none',
    'view.pose': 'none', 'scene.activate': 'none', 'looks.apply': 'step', 'figure.export': 'none',
    'files.importExample': 'reset', 'files.importPubChem': 'reset', 'session.clear': 'reset',
    'orbitals.configureGrid': 'none', 'vibrations.reset': 'none',
}


def marker(name, **fields):
    print(f'[{name}] ' + json.dumps(dict(monotonicSeconds=time.monotonic(), **fields), sort_keys=True), flush=True)


def compare(case, actual, expected):
    marker('registry-gaps', case=case, actual=actual, expected=expected)
    assert actual == expected, case


def command(page, name, params=None, *, refusal=None, steps=1):
    before = state(page)
    response = page.evaluate('args => VibeMolCommands.run(...args)', [name, params or {}])
    after = state(page)
    value = response.get('value')
    summary = {**value, 'dataBase64': len(value['dataBase64'])} if isinstance(value, dict) and 'dataBase64' in value else value
    marker('registry-gaps', command=name, params=params, before=before, after=after, expectedError=refusal,
           value=summary, error=response.get('error'))
    if refusal:
        assert not response['ok'] and response['error']['code'] == refusal, response
        assert before == after, (before, after)
        return response['error']
    assert response['ok'], response
    json.dumps(value, allow_nan=False)
    if CLASSES[name] == 'reset':
        assert after == EMPTY, after
    elif CLASSES[name] == 'step' and steps:
        assert after['undo'] == before['undo'] + steps and after['redo'] == 0, after
        assert after['nextUndo'] == ('Color scheme' if steps == 2 or 'style' not in params else 'Look')
    else:
        assert before == after, (before, after)
    return value


def seed(page):
    load(page, fixture('xyz'))
    for name in ('one', 'two'):
        run(page, 'vectors.setArrow', {**ARROW, 'name': name})
    run(page, 'history.undo')
    compare('seed both stacks', state(page), dict(undo=1, redo=1, nextUndo='Vectors', nextRedo='Vectors'))


def replay(route):
    url = urlparse(route.request.url)
    if url.path.endswith('/name/benzene/cids/JSON'):
        name = 'cids.json'
    elif url.path.endswith('/cid/241/conformers/JSON'):
        name = 'conformers.json'
    elif url.path.endswith('/cid/241/SDF') and url.query == 'record_type=3d':
        name = 'benzene.sdf'
    elif '/cid/241/property/' in url.path:
        name = 'properties.json'
    else:
        raise AssertionError('Unrecorded PubChem request: ' + route.request.url)
    route.fulfill(status=200, body=(ROOT/'tests/fixtures/characterize/pubchem'/name).read_bytes(),
                  content_type='chemical/x-mdl-sdfile' if name.endswith('.sdf') else 'application/json',
                  headers={'Access-Control-Allow-Origin': '*'})


def errors_and_reads(page):
    valid = {
        'scene.activate': {'key': 'a'}, 'looks.apply': {'style': 'basic'}, 'figure.export': {'width': 180},
        'files.importExample': {'id': 'sample-cube'}, 'files.importPubChem': {'cid': 241},
        'orbitals.configureGrid': {'spacing': 0.25},
    }
    # Exercise late binding even for commands that are available in an empty workspace.
    for name in CLASSES:
        command(page, name, {'unknown': True}, refusal='invalid-params')
        page.evaluate("""id => {
          const ns = VibeMolCommands.describe(id).target.split('.')[0];
          window.__gapTarget = {ns, api:window[ns]}; window[ns] = undefined;
        }""", name)
        try:
            command(page, name, valid.get(name), refusal='not-available')
        finally:
            page.evaluate('() => { window[__gapTarget.ns] = __gapTarget.api; delete window.__gapTarget; }')
    compare('empty scenes', command(page, 'scene.list'), {'scenes': []})
    command(page, 'figure.export', refusal='not-available')
    command(page, 'orbitals.configureGrid', {'spacing': 0.2}, refusal='not-available')
    command(page, 'vibrations.reset', refusal='not-available')
    seed(page)
    expected = page.evaluate("""() => {
        const {styleRef,colorsRef,styleModified,colorsModified,label} = VibeMolAppearanceLooks.snapshot();
        const saved = VibeMolAppearanceLooks.snapshot().saved.map(({id,name})=>({id,name}));
        return {looks:VibeMolAppearanceLooks.list(),saved,active:{styleRef,colorsRef,styleModified,colorsModified,label}};
    }""")
    compare('looks readback', command(page, 'looks.list'), expected)
    compare('figure readback', command(page, 'figure.targets'),
            page.evaluate('() => ({targets:VibeMolFigure.listTargets(), limits:VibeMolFigure.limits()})'))


def scene_pair(page, ui):
    for p in (page, ui):
        load(p, fixture('xyz'))
        load(p, {'name': 'helium.xyz', 'text': '1\nHe\nHe 0 0 0\n'}, clear=False)
    scenes = command(page, 'scene.list')['scenes']
    compare('outliner structure order', [row['atoms'] for row in scenes], [3, 1])
    rows = ui.locator('.vm-outliner-row[data-depth="0"]')
    rows.first.locator('.vm-outliner-row__twisty').click()
    compare('outliner after collapse', rows.locator('.vm-outliner-row__name').all_text_contents(),
            [row['name'] for row in scenes])
    rows.first.locator('.vm-outliner-row__twisty').click()
    key = scenes[0]['key']
    bad = command(page, 'scene.activate', {'key': 'missing'}, refusal='invalid-params')
    compare('valid scene keys', bad['details']['expected'], [row['key'] for row in scenes])
    actual = command(page, 'scene.activate', {'key': key})
    ui.locator('.vm-outliner-row[data-depth="0"]').first.click()
    compare('same scene click', actual, command(ui, 'scene.list')['scenes'][0])
    compare('same scene list', command(page, 'scene.list'), command(ui, 'scene.list'))
    run(page, 'edit.enter')
    before = command(page, 'scene.list')
    refusal = command(page, 'scene.activate', {'key': scenes[1]['key'], 'solo': True}, refusal='not-available')
    compare('Edit refusal', refusal['details'], {'mode': 'edit'})
    compare('Edit refusal keeps scene focus and visibility', command(page, 'scene.list'), before)
    run(page, 'view.setMode', {'mode': 'view'})
    command(page, 'scene.activate', {'key': key, 'solo': True})
    compare('solo visibility', [row['visible'] for row in command(page, 'scene.list')['scenes']], [True, False])


def pose_close(label, actual, expected):
    for key, wanted in expected.items():
        value = actual[key]
        marker('registry-gaps', case=label, field=key, actual=value, expected=wanted)
        if isinstance(wanted, str):
            assert value == wanted
        else:
            pairs = zip(value, wanted, strict=True) if isinstance(wanted, list) else [(value, wanted)]
            assert all(numbers_close(a, b, rel_tol=1e-9, abs_tol=1e-12) for a, b in pairs)


def pose_and_looks(page, ui):
    for p in (page, ui):
        seed(p)
    for bad in ({'up': [0, 0, 0]}, {'position': [1, 0, 0], 'target': [0, 0, 0], 'up': [1, 0, 0]},
                {'position': [1, 2, 3], 'target': [1, 2, 3]}, {'zoom': 0}, {'reset': True, 'zoom': 1},
                {'orbit': {'azimuth': 361, 'elevation': 0}}):
        command(page, 'view.pose', bad, refusal='invalid-params')
    initial = {'position': [6, 2, 3], 'target': [1, 2, 3], 'up': [0, 0, 1], 'zoom': 1.5}
    for elevation in (30, 90, 125):
        request = {**initial, 'orbit': {'azimuth': 60, 'elevation': elevation}}
        az, el = math.radians(60), math.radians(elevation)
        radial = [math.cos(az)*math.cos(el), math.sin(az)*math.cos(el), math.sin(el)]
        up = [-math.cos(az)*math.sin(el), -math.sin(az)*math.sin(el), math.cos(el)]
        pose_close('spherical orbit', command(page, 'view.pose', request), {
            'position': [t+5*x for t, x in zip(initial['target'], radial)], 'up': up,
            'target': initial['target'], 'zoom': initial['zoom']})
    command(ui, 'view.pose', request)
    ui.locator('#viewReset').evaluate('button => button.click()')
    pose_close('same reset', command(page, 'view.pose', {'reset': True}), run(ui, 'view.set'))
    command(page, 'looks.apply', {'style': 'opal', 'colors': 'unknown'}, refusal='invalid-params')
    ui.evaluate('VibeMolAppearanceLooks.openStudio()')
    listed = command(page, 'looks.list')
    compare('Studio built-ins', sorted(ui.locator('#lookGallery .vm-look-card').evaluate_all(
        'cards=>cards.map(card=>card.dataset.look)')), sorted(row['id'] for row in listed['looks'] if not row['experimental']))
    compare('Studio active label', ui.locator('#lookCurrentName').text_content(), listed['active']['label'])
    for params, steps in [({'style': 'opal'}, 1), ({'colors': 'ink'}, 1),
                          ({'style': 'classic', 'colors': 'classic'}, 1), ({'style': 'opal', 'colors': 'basic'}, 2)]:
        if params.get('style') == params.get('colors'):
            ui.locator('.vm-look-card[data-look="classic"]').click()
        else:
            for field, selector in [('style', '#lookPreset'), ('colors', '#lookColorPreset')]:
                if field in params:
                    ui.locator(selector).select_option(params[field])
        applied = command(page, 'looks.apply', params, steps=steps)
        compare('native Look', applied['active'], command(ui, 'looks.list')['active'])
        compare('native Look history', state(page), state(ui))
    command(page, 'looks.apply', {'colors': 'basic'}, steps=0)


def legacy_look_pair(page, ui):
    ui.locator('#displayInspectorBtn').click()
    ui.locator('#appearanceLookPreset').select_option('toon')
    applied = command(page, 'looks.apply', {'style': 'toon'})
    compare('legacy Style preset', applied['active'], command(ui, 'looks.list')['active'])
    compare('legacy Look history', state(page), state(ui))
    ui.locator('#styleStudioBtn').click()
    listed = command(page, 'looks.list')
    compare('legacy Studio active label', ui.locator('#lookCurrentName').text_content(), listed['active']['label'])
    compare('legacy Studio styles', sorted(ui.locator('#lookPreset option').evaluate_all(
        "options=>options.map(item=>item.value).filter(Boolean)")), sorted(
            row['id'] for row in listed['looks'] if not row['experimental']))


def figures(page):
    from figure import compose, PNG_ALPHA
    seed(page)
    options = {'targets': [{'id': command(page, 'figure.targets')['targets'][0]['id'], 'label': 'π'}],
               'width': 224, 'camera': 'current', 'background': 'transparent'}
    panel = page.locator('#figurePanel')
    was_open = panel.is_visible()
    actual = command(page, 'figure.export', options)
    data, result = compose(page, options)
    expected = b64encode(data).decode()
    compare('composer dimensions and pixels', page.evaluate('''async ([a,b]) => {
        const pixels = async encoded => {
          const blob = await (await fetch('data:image/png;base64,' + encoded)).blob();
          const image = await createImageBitmap(blob);
          const canvas = document.createElement('canvas');
          canvas.width = image.width; canvas.height = image.height;
          const ctx = canvas.getContext('2d'); ctx.drawImage(image,0,0); image.close();
          return {data:ctx.getImageData(0,0,canvas.width,canvas.height).data, width:canvas.width, height:canvas.height,
                  alpha:await (''' + PNG_ALPHA + ''')(blob)};
        };
        const x=await pixels(a), y=await pixels(b);
        return [x.width,x.height,y.width,y.height,x.data.length === y.data.length &&
          x.data.every((byte,index)=>byte===y.data[index]),JSON.stringify(x.alpha)===JSON.stringify(y.alpha)];
    }''', [actual['dataBase64'], expected]), [actual['width'], actual['height']]*2 + [True, True])
    camera = result['cams'][0]
    panel_pose, = actual['panels']
    pose_close('Figure panel', panel_pose, dict(options['targets'][0], **{
        key: camera[key] for key in ('position', 'quaternion', 'zoom')}))
    svg = command(page, 'figure.export', {**options, 'format': 'svg'})
    compare('SVG type', svg['mime'], 'image/svg+xml')
    assert 'π' in b64decode(svg['dataBase64']).decode('utf-8')
    for bad in ({'width': 9000}, {'targets': options['targets']*129}, {'iso': 0}):
        command(page, 'figure.export', bad, refusal='invalid-params')
    compare('Figure panel stays closed', panel.is_visible(), was_open)
    # Hold only the PNG encoding callback of an actual panel preview.
    page.evaluate("""() => {
        const proto=HTMLCanvasElement.prototype, original=proto.toBlob;
        proto.toBlob=function(callback,...args){
          proto.toBlob=original;
          return original.call(this,blob=>{window.__releasePreview=()=>callback(blob)},...args);
        };
        VibeMolFigure.open();
    }""")
    page.wait_for_function("()=>!!window.__releasePreview && document.querySelector('#figurePanel [data-refresh]').disabled")
    try:
        error = command(page, 'figure.export', options, refusal='not-available')
        compare('pending preview is busy', error['details'], {'busy': True})
    finally:
        page.evaluate('()=>window.__releasePreview()')
    page.wait_for_function("""()=> !document.querySelector('#figurePanel [data-refresh]').disabled
        && document.querySelector('#figurePanel img').naturalWidth>0""")
    compare('Figure preview still open', panel.is_visible(), True)
    previous = panel.locator('img').get_attribute('src')
    panel.locator('[data-refresh]').click()
    page.wait_for_function("""old => !document.querySelector('#figurePanel [data-refresh]').disabled
        && document.querySelector('#figurePanel img').src !== old""", arg=previous)
    refreshed = command(page, 'figure.targets')
    compare('refreshed panel targets', panel.locator('[data-target]').evaluate_all(
        'rows=>rows.map(row=>[row.dataset.target,row.querySelector("input[type=text]").title])'),
        [[row['id'], row['name']] for row in refreshed['targets']])
    compare('refreshed panel limits', refreshed['limits'], page.evaluate('() => VibeMolFigure.limits()'))


def clear_pair(page, ui):
    for p in (page, ui):
        seed(p)
        run(p, 'edit.enter')
    prompts = []
    ui.once('dialog', lambda d: (prompts.append(d.type), d.accept()))
    ui.locator('#clearBtn').click()
    compare('Clear prompts once', prompts, ['confirm'])
    compare('clear counts', command(page, 'session.clear'), {'cleared': {'scenes': 1, 'structures': 1}})
    for p in (page, ui):
        compare('cleared history', state(p), EMPTY)
        compare('cleared scenes', command(p, 'scene.list'), {'scenes': []})
        compare('back to View', p.locator('#modeDisplayBtn').evaluate("el=>el.classList.contains('active')"), True)


def example_pair(page, ui, name):
    button, names = EXAMPLES[name]
    ui.locator(button).click()
    ui.wait_for_function('() => VibeMolTesting.getSceneGraphSnapshot().scenes.length > 0')
    value = command(page, 'files.importExample', {'id': name})
    compare('load receipt', value, {'ok': True, 'loadedCount': len(names), 'loadedNames': names})
    def read(p):
        return [{**row, 'sources': [{k: s[k] for k in ('name', 'kind')} for s in row['sources']]}
                for scene in command(p, 'scene.list')['scenes']
                for row in [{k: v for k, v in scene.items() if k != 'key'}]]
    compare('same bundled example', read(page), read(ui))
    if name == 'sample-cube':
        seed(page)
        compare('replacement clears both stacks', command(page, 'files.importExample', {'id': name}), value)


def pubchem_pair(page, ui):
    for p in (page, ui):
        seed(p)
    ui.locator('#pubchemQuery').evaluate("element=>element.value='benzene'")
    ui.locator('#pubchemLoadBtn').click()
    ui.wait_for_function("() => document.querySelector('#pubchemLoadBtn').getAttribute('aria-busy')==='false'")
    command(page, 'files.importPubChem', {'cid': 241, 'query': 'benzene'}, refusal='invalid-params')
    value = command(page, 'files.importPubChem', {'query': 'benzene'})
    compare('same PubChem load', command(page, 'scene.list'), command(ui, 'scene.list'))
    compare('PubChem history', state(ui), EMPTY)
    active = next(s for s in command(ui, 'scene.list')['scenes'] if s['active'])
    compare('PubChem compound', [value[k] for k in ('cid', 'query', 'title', 'atoms', 'sceneKey')],
            [241, 'benzene', 'Benzene', 12, active['key']])
    compare('PubChem stored CID', value['metadata']['cid'], 241)
    # Force the controller's existing fallback, keeping the real app history and file loader.
    page.add_init_script("""(() => {
      let api;
      Object.defineProperty(window,'VibeMolPubChem',{configurable:true,get:()=>api,
        set:module=>{api={...module,createPubChemController:deps=>module.createPubChemController({...deps,
          handleSceneDropRecords:()=>{window.__fallback=true;return false;}})}}});
    })()""")
    page.reload(wait_until='domcontentloaded')
    page.wait_for_function('()=>window.VibeMolCommands')
    seed(page)
    fallback = command(page, 'files.importPubChem', {'cid': 241})
    compare('CID fallback', [page.evaluate('()=>window.__fallback'), fallback['cid'], fallback['atoms']], [True, 241, 12])


def grid_and_modes(page, ui):
    from premerge import MOLDEN
    for p in (page, ui):
        load(p, {'name': 'grid.molden', 'text': MOLDEN})
        run(p, 'orbitals.show', {'indices': [1]})
        run(p, 'vectors.setArrow', ARROW)
    for field, value in [('Step', '0.4'), ('Padding', '2.5')]:
        box = ui.locator('#moldenGrid' + field)
        box.fill(value)
        box.press('Enter')
        box.blur()
    command(page, 'orbitals.configureGrid', {'spacing': 0.11}, refusal='invalid-params')
    applied = command(page, 'orbitals.configureGrid', {'spacing': 0.4, 'padding': 2.5})
    compare('grid rendered', applied['rendered'], True)
    compare('grid point count', applied['points'], math.prod(applied['grid']))
    def read(p):
        p.wait_for_function("()=> !document.querySelector('#moldenInspectorBody .vm-list-popover__row--pending')")
        return [float(p.locator('#moldenGrid' + field).input_value()) for field in ('Step', 'Padding')] + [
            p.locator('#moldenGridSummary').inner_text()]
    compare('grid controls and summary', read(page), read(ui))
    compare('grid readback', read(ui)[:2], [applied['spacing'], applied['padding']])
    for p in (page, ui):
        load(p, fixture('water'))
        run(p, 'vectors.setArrow', ARROW)
        p.evaluate("() => VibeMolWorkbench.open('vibrationPanel')")
        run(p, 'vibrations.set', {'mode': 0, 'playing': True, 'amplitude': 1})
    ui.locator('#vibrationResetBtn').click()
    actual = command(page, 'vibrations.reset')
    compare('same vibration reset', actual, run(ui, 'vibrations.list'))
    compare('stopped playback', actual['playing'], False)
    atoms = '() => VibeMolStructure.exportActive().volume.atoms'
    compare('equilibrium geometry', page.evaluate(atoms), ui.evaluate(atoms))


def run_registry_gap_cases(browser, url):
    errors = []

    @contextmanager
    def workspace(*, legacy=False):
        # Workbench restores open panels from localStorage. A previous Figure
        # preview must not run in another case or in its paired UI workspace.
        context = browser.new_context(viewport={'width': 1120, 'height': 780})
        try:
            context.route('https://pubchem.ncbi.nlm.nih.gov/**', replay)
            context.on('weberror', lambda e: errors.append(str(e.error)))
            page = context.new_page()
            page.goto(url+'?appearanceStudy=1'+('&workspaceLab=0' if legacy else ''), wait_until='domcontentloaded')
            page.wait_for_function('()=>window.VibeMolCommands && window.VibeMolAppearanceLooks')
            yield page
        finally:
            context.close()

    for case in (errors_and_reads, figures):
        with workspace() as page:
            case(page)
    for case in (scene_pair, pose_and_looks, clear_pair, grid_and_modes, pubchem_pair):
        with workspace() as page, workspace() as ui:
            case(page, ui)
    with workspace(legacy=True) as page, workspace(legacy=True) as ui:
        legacy_look_pair(page, ui)
    for name in EXAMPLES:
        with workspace() as page, workspace() as ui:
            example_pair(page, ui, name)
    compare('page errors', errors, [])
    marker('registry-gaps-completion', commands=sorted(CLASSES), examples=sorted(EXAMPLES))
