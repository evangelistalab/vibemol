"""Chronological history contracts exercised in the existing Premerge command phase."""

from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools/census'))
from census_probe import (ARROW, COMPONENT, annotate_difference, fixture, focus_canvas,
                          load, mode_of, page_at, pick_atom, prepare, readback_diff, run,
                          select_mode, settle)

EMPTY = {'undo': 0, 'redo': 0, 'nextUndo': None, 'nextRedo': None}
CLASS_COUNTS = {'none': 29, 'step': 6, 'reset': 2, 'navigate': 2}
SECOND_STRUCTURE = '2\nhydrogen\nH 0 0 0\nH 0 0 0.74\n'


def check(case, actual, expected):
    row = {'case': case, 'actual': actual, 'expected': expected}
    print('[history] ' + json.dumps(row, sort_keys=True), flush=True)
    assert actual == expected, row


def session(page):
    return page.evaluate('() => VibeMolSession.export()')


def same_session(case, expected, actual):
    differences = [annotate_difference(row) for row in readback_diff(expected, actual, '$.session.export')]
    check(case, [row for row in differences if row['comparison'] == 'different state'], [])


def state(page):
    return run(page, 'history.state')


def edit_step(page, label, action):
    before, before_depth = session(page), state(page)['undo']
    action()
    after = session(page)
    check(label + ' adds one step', state(page)['undo'], before_depth + 1)
    check(label + ' Undo label', run(page, 'history.undo'), {'label': label})
    same_session(label + ' Undo', before, session(page))
    check(label + ' Redo label', run(page, 'history.redo'), {'label': label})
    same_session(label + ' Redo', after, session(page))


def command_classes(browser, url):
    with page_at(browser, url) as page:
        definitions = page.evaluate('() => VibeMolCommands.list()')
    # The next phase exercises the new commands with their native controls and
    # recorded network inputs. Keep the original 39-command inventory exact.
    from measure_surface_commands import CLASSES as measure_surface_classes
    check('Measurement and surface Undo inventory',
          {row['id']: row['undo'] for row in definitions if row['id'] in measure_surface_classes}, measure_surface_classes)
    from scene_element_colors import CLASSES as scene_classes
    check('Scene look Undo inventory', {row['id']: row['undo'] for row in definitions if row['id'] in scene_classes}, scene_classes)
    from build_commands import CLASSES as build_classes
    from registry_gaps import CLASSES
    check('Track A Undo inventory', {row['id']: row['undo'] for row in definitions if row['id'] in CLASSES}, CLASSES)
    check('Track A2 Undo inventory', {row['id']: row['undo'] for row in definitions if row['id'] in build_classes}, build_classes)
    counts = Counter(row['undo'] for row in definitions)
    check('complete Undo inventory', counts, {'none': 46, 'step': 15, 'reset': 5, 'navigate': 2})
    definitions = [row for row in definitions if row['id'] not in CLASSES and row['id'] not in build_classes and row['id'] not in scene_classes
                   and row['id'] not in measure_surface_classes]
    check('original Undo inventory', Counter(row['undo'] for row in definitions), CLASS_COUNTS)
    labels = {'preset.import': 'Preset', 'orbitals.configure': 'Orbitals'}
    for descriptor in definitions:
        name, kind = descriptor['id'], descriptor['undo']
        with page_at(browser, url) as page:
            params = prepare(page, name)
            if kind in ('reset', 'navigate'):
                run(page, 'vectors.setArrow', ARROW)
                if name == 'history.redo':
                    run(page, 'history.undo')
            before = state(page)
            if kind == 'step':
                edit_step(page, labels.get(name, 'Vectors'), lambda: run(page, name, params))
                continue
            result = run(page, name, params)
            after = state(page)
            if kind == 'reset':
                check(name + ' empties both stacks', after, EMPTY)
            elif kind == 'navigate':
                check(name + ' applied label', result, {'label': 'Vectors'})
                check(name + ' moves one entry', (after['undo'], after['redo']),
                      (before['redo'], before['undo']))
            else:
                check(name + ' leaves history alone', after, before)
    return dict(counts)


def measurements(page, filename):
    source = next(source for source in session(page)['sources'] if source['name'] == filename)
    return source['recordState'].get('measurements', {}).get('entries', [])


def add_distance(page):
    select_mode(page, 'measure')
    for index in (0, 1):
        pick_atom(page, index)


def active_atoms(page):
    return page.evaluate('() => VibeMolStructure.exportActive().volume.atoms')


def chronology(browser, url, keyboard):
    with page_at(browser, url) as page:
        sample = fixture('xyz')
        load(page, sample)
        initial_atoms = active_atoms(page)
        initial_look = run(page, 'preset.export')['settings']['appearance.rendering']
        select_mode(page, 'edit')
        moved = page.evaluate("""() => {
          const requested = VibeMolEdit.resolveSelection({kind: 'labels', labels: ['O1']});
          return requested.ok ? VibeMolEdit.translate(requested.value, [0.25, 0, 0]) : requested;
        }""")
        check('Edit move accepted', moved['ok'], True)
        check('Edit adds one step', state(page)['undo'], 1)
        moved_atoms = active_atoms(page)
        assert moved_atoms != initial_atoms
        add_distance(page)
        distance = measurements(page, sample['name'])
        check('Distance captured', len(distance), 1)
        select_mode(page, 'view')
        page.evaluate("() => VibeMolWorkbench.open('displayInspector')")
        page.locator('#inspectorLookTab').click()
        page.locator('#lookPreset').select_option('ink')
        check('Edit, Distance, Look depth', state(page)['undo'], 3)
        check('Look label', state(page)['nextUndo'], 'Look')
        applied_look = run(page, 'preset.export')['settings']['appearance.rendering']
        assert initial_look != applied_look

        def advance(redo=False):
            if keyboard:
                focus_canvas(page)
                page.keyboard.press('ControlOrMeta+Shift+z' if redo else 'ControlOrMeta+z')
            else:
                page.locator('#redoBtn' if redo else '#undoBtn').click()
            settle(page)
            check('history action keeps View', mode_of(page), 'view')

        expected = [(moved_atoms, distance, initial_look), (moved_atoms, [], initial_look),
                    (initial_atoms, [], initial_look), (moved_atoms, [], initial_look),
                    (moved_atoms, distance, initial_look), (moved_atoms, distance, applied_look)]
        observed = []
        for index, expected_state in enumerate(expected):
            advance(index >= 3)
            row = (active_atoms(page), measurements(page, sample['name']),
                   run(page, 'preset.export')['settings']['appearance.rendering'])
            check('chronology ' + str(index), row, expected_state)
            observed.append(row)

        advance()
        check('Undo makes Redo available', state(page)['redo'], 1)
        run(page, 'vectors.setArrow', ARROW)
        check('new mutation clears Redo', state(page)['redo'], 0)
        return observed


def load_history(browser, url):
    with page_at(browser, url) as page:
        source = fixture('xyz')
        load(page, source)
        add_distance(page)
        original = measurements(page, source['name'])
        load(page, {'name': 'append.xyz', 'text': SECOND_STRUCTURE}, clear=False)
        check('append installs a separate structure', sorted(row['name'] for row in session(page)['sources']),
              sorted([source['name'], 'append.xyz']))
        check('append load clears both stacks', state(page), EMPTY)
        page.locator('.vm-outliner-row[data-depth="0"]').filter(has_text=source['name']).click()
        select_mode(page, 'measure')
        focus_canvas(page)
        page.keyboard.press('ControlOrMeta+z')
        check('post-load shortcut keeps earlier distances', measurements(page, source['name']), original)

        run(page, 'vectors.setArrow', ARROW)
        preset = {'kind':'vibemol.preset','presetVersion':1,'settings':{'global.backgroundColor':'#32365c'}}
        page.evaluate("""({xyz, preset}) => {
          const dt = new DataTransfer();
          dt.items.add(new File([xyz], 'dropped-history.xyz'));
          dt.items.add(new File([JSON.stringify(preset)], 'dropped-history.preset.json'));
          document.querySelector('#drop').dispatchEvent(new DragEvent('drop', {dataTransfer:dt, bubbles:true}));
        }""", {'xyz':'1\nhelium\nHe 0 0 0\n', 'preset':preset})
        page.wait_for_function("""async () => {
          const saved = await VibeMolSession.export();
          return saved.sources.some(source => source.name === 'dropped-history.xyz')
            && saved.preset.settings['global.backgroundColor'] === '#32365c';
        }""")
        check('structure and preset in the same drop leave history empty', state(page), EMPTY)


def record_scope(browser, url):
    with page_at(browser, url) as page:
        source = fixture('xyz')
        load(page, {**source, 'name': 'scope-a.xyz'}, {'name': 'scope-b.xyz', 'text': SECOND_STRUCTURE})
        check('record scope starts with two scenes', sorted(row['name'] for row in session(page)['sources']),
              ['scope-a.xyz', 'scope-b.xyz'])
        page.locator('.vm-outliner-row[data-depth="0"]').filter(has_text='scope-a.xyz').click()
        add_distance(page)
        saved = measurements(page, 'scope-a.xyz')
        page.locator('.vm-outliner-row[data-depth="0"]').filter(has_text='scope-b.xyz').click()
        active = page.locator('#measurementsPanel [data-active]')
        check('measurement owner is inactive before Undo', active.inner_text().split(' · ')[0], 'Active: scope-b.xyz')
        check('record-scoped Undo label', run(page, 'history.undo'), {'label': 'Distance'})
        check('Undo activates measurement owner',
              active.inner_text().split(' · ')[0], 'Active: scope-a.xyz')
        check('record-scoped Undo removes its distance', measurements(page, 'scope-a.xyz'), [])
        check('record-scoped Redo label', run(page, 'history.redo'), {'label': 'Distance'})
        check('record-scoped Redo reapplies its distance', measurements(page, 'scope-a.xyz'), saved)


def preset(settings):
    return {'kind': 'vibemol.preset', 'presetVersion': 1, 'settings': settings}


def exact_appearance(browser, url):
    from looks import editor
    from premerge import cubes, load_cubes

    with browser.new_context(viewport={'width': 1440, 'height': 1000}) as context:
        page = context.new_page()
        page.goto(url + '?workspaceLab=0&appearanceStudy=1', wait_until='domcontentloaded')
        page.wait_for_function('() => window.VibeMolCommands && window.VibeMolSession && window.VibeMolTesting')
        load_cubes(page)
        layer = cubes(page)[0]
        page.locator(f'.vm-outliner-row[data-id="{layer["id"]}"]').click()
        editor(page)
        page.locator('#opacity').fill('0.42')
        page.locator('#opacity').press('Tab')
        check('initial cube override', (run(page,'preset.export')['settings']['surface.opacity'],cubes(page)[0]['opacity']), (1,0.42))
        edit_step(page, 'Preset', lambda: run(page,'preset.import',{'preset':preset({'surface.opacity':0.75})}))
        check('restored incoming preset and cube opacity', (run(page,'preset.export')['settings']['surface.opacity'],cubes(page)[0]['opacity']), (0.75,0.75))
        current = state(page)['undo']
        page.locator('#iso').fill('0.043')
        check('typed isovalue awaits commit', state(page)['undo'], current)
        page.locator('#iso').press('Tab')
        check('one typed isovalue step', state(page)['undo'], current + 1)
        check('typed isovalue label', state(page)['nextUndo'], 'Isovalue')
        current = state(page)['undo']
        page.locator('#opacityRange').evaluate("""el => {
          for (const value of [500, 600, 640]) {
            el.value = value;
            el.dispatchEvent(new Event('input', {bubbles:true}));
          }
          el.dispatchEvent(new Event('change', {bubbles:true}));
        }""")
        check('one opacity drag step', state(page)['undo'], current + 1)

    with page_at(browser, url) as page:
        load(page, fixture('water'))
        original = run(page, 'preset.export')['settings']
        patch = {'global.backgroundColor':'#343a56', 'view.camera.x':6.5, 'view.camera.y':4.7, 'view.camera.z':5.5,
                 'vibration.amplitude':1.25,'builder.transformCleanup.auto':not original['builder.transformCleanup.auto']}
        edit_step(page, 'Preset', lambda: run(page, 'preset.import', {'preset':preset(patch)}))
        restored = run(page, 'preset.export')['settings']
        check('full preset reverses vibration and builder fields',
              {key:restored[key] for key in ('vibration.amplitude','builder.transformCleanup.auto')},
              {key:patch[key] for key in ('vibration.amplitude','builder.transformCleanup.auto')})

    with page_at(browser, url) as page:
        load(page, fixture('molden'))
        run(page, 'orbitals.show', {'indices':[1]})
        edit_step(page, 'Orbitals', lambda: run(page, 'orbitals.configure', {'indices':[1],'iso':0.03,'opacity':0.52}))


def result_visibility(browser, url):
    with page_at(browser, url) as page:
        load(page, fixture('results'))
        for name in ['results.show', 'results.hide', 'results.show']:
            run(page, name, COMPONENT)
            check(name + ' starts no history', state(page), EMPTY)


def run_history_cases(browser, url):
    counts = command_classes(browser, url)
    check('toolbar and keyboard chronology', chronology(browser,url,False), chronology(browser,url,True))
    load_history(browser, url)
    record_scope(browser, url)
    exact_appearance(browser, url)
    result_visibility(browser, url)
    print('[history-command-completion] ' + json.dumps(
        {'classes':counts, 'chronologies':2, 'loadChecks':2, 'recordScope':1,
         'exactAppearance':3, 'coalescing':2, 'resultVisibility':3}, sort_keys=True), flush=True)
