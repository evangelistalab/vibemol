#!/usr/bin/env python3
"""Measure command and interface history in serial fresh browser contexts."""

import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'tests/e2e')]

from helpers import run_http_server, wait_for_presented_state
from assertion_contract import numbers_close
from playwright.sync_api import sync_playwright
from run_browser_shards_parallel import monitor_load

DIRECTORY = ROOT / 'docs/maintenance'
FIXTURES = {
    'xyz': ROOT / 'assets/fragments/water.xyz',
    'molden': ROOT / 'python/tests/data/cyclopropene_sa2cas43.molden',
    'results': ROOT / 'tests/fixtures/results/cyclopropene_sa2cas43.vibemol.json',
    'water': ROOT / 'tests/fixtures/results/water_rhf_ccpvdz.vibemol.json',
}
ACTIVE_MODE = {
    'view': '#modeDisplayBtn', 'measure': '#modeMeasureBtn',
    'edit': '#modeEditBtn', 'calculations': '#modeCalculationsBtn',
}
HISTORY_KEYS = {'undo': 'ControlOrMeta+z', 'redo': 'ControlOrMeta+Shift+z'}
UNAVAILABLE_BUTTONS = 'unavailable (no control)'
ARROW = {'name': 'census-arrow', 'color': '#AA2277', 'vector': [1, 0, 0], 'scale': 1}
ATOMS = {'name': 'census-set', 'color': '#8866AA', 'scale': 1, 'values': [[1, 0, 0]] * 3}
COMPONENT = {'quantity': 'forces', 'state': 1}


def json_text(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False)


def record(value):
    print(json_text(value), flush=True)


def fixture(name):
    path = FIXTURES[name]
    return {'name': path.name, 'text': path.read_text(encoding='utf-8')}


def run(page, name, params=None):
    output = page.evaluate('([id, params]) => VibeMolCommands.run(id, params)', [name, params or {}])
    if not output['ok'] or isinstance(output['value'], dict) and output['value'].get('ok') is False:
        raise AssertionError({'command': name, 'output': output})
    return output['value']


def load(page, *files, clear=True):
    return run(page, 'files.load', {'files': list(files), 'options': {'clearFirst': clear}})


def settle(page):
    wait_for_presented_state(page, '() => Boolean(window.VibeMolCommands)')


def select_mode(page, mode):
    page.locator(ACTIVE_MODE[mode]).click()
    settle(page)


def setup_mode(page, mode):
    run(page, 'view.setMode', {'mode': mode})
    settle(page)


def mode_of(page):
    # Edit context requires a structure. The mode buttons also identify the
    # active mode at the empty-state drop surface and in session recovery.
    modes = [name for name, selector in ACTIVE_MODE.items()
             if page.locator(selector).get_attribute('aria-checked') == 'true']
    if len(modes) != 1:
        raise AssertionError({'activeModeButtons': modes})
    return modes[0]


def focus_canvas(page):
    page.locator('#canvas').focus()
    assert page.locator('#canvas').evaluate('el => el === document.activeElement')


@contextmanager
def page_at(browser, url, study=True):
    context = browser.new_context(viewport={'width': 1512, 'height': 1000})
    try:
        page = context.new_page()
        page.on('dialog', lambda dialog: dialog.dismiss())
        page.goto(url + ('?appearanceStudy=1' if study else ''), wait_until='domcontentloaded')
        page.wait_for_function('() => window.VibeMolCommands && window.VibeMolSession && window.VibeMolWorkbench')
        yield page
    finally:
        context.close()


def measurement_buttons(page):
    panel = page.locator('#measurementsPanel')
    return {action: {
        'enabled': panel.locator(f'[data-action="{action}"]').is_enabled(),
        'label': panel.locator(f'[data-action="{action}"]').inner_text(),
    } for action in HISTORY_KEYS}


def history_shortcut(page, action, history):
    focus_canvas(page)
    page.keyboard.press(HISTORY_KEYS[action])
    if history == 'measurements':
        # The panel updates its enabled state after its next synchronization.
        settle(page)
        return measurement_buttons(page)
    # The keyboard handler applies the step in the keydown task. Read its
    # status after every dispatch, including two identical consecutive labels.
    return page.locator('#hint').evaluate('el => (el.querySelector(".vm-edit-tool-status") || el).textContent')


def walk_history(page, history, observe=None):
    mode = mode_of(page)
    if (history == 'measurements') != (mode == 'measure'):
        raise AssertionError({'history': history, 'mode': mode})
    result = {'mode': mode, 'controlsAfter': measurement_buttons(page) if history == 'measurements' else UNAVAILABLE_BUTTONS}
    for action in HISTORY_KEYS:
        labels = []
        if history == 'measurements':
            before = measurement_buttons(page)
            while before[action]['enabled']:
                labels.append(before[action]['label'])
                before = history_shortcut(page, action, history)
                if len(labels) > 40:
                    raise AssertionError({'history': history, 'action': action, 'labels': labels})
            exhausted = before[action]
        else:
            verb = action.capitalize()
            for _ in range(201):
                message = history_shortcut(page, action, history)
                if message == f'Nothing to {action}.':
                    exhausted = message
                    break
                if not message.startswith(verb + ': '):
                    raise AssertionError({'mode': mode, 'action': action, 'message': message})
                labels.append(message.removeprefix(verb + ': '))
            else:
                raise AssertionError({'history': history, 'action': action, 'labels': labels})
        result[action] = {'labels': labels, 'steps': len(labels), 'exhausted': exhausted}
        if observe is not None:
            result[action]['state'] = observe()
    result['controlsRestored'] = measurement_buttons(page) if history == 'measurements' else UNAVAILABLE_BUTTONS
    return result


def public_state(page, readers):
    state = {}
    for name in readers:
        if name == 'session.export':
            value = json.loads(run(page, name))
        elif name == 'view.set':
            value = run(page, name, {})
        else:
            value = page.evaluate('id => VibeMolCommands.run(id, {})', name)
        state[name] = value
    return state


def readback_diff(left, right, path='$'):
    if type(left) is not type(right):
        return [{'path': path, 'interface': left, 'command': right}]
    if isinstance(left, dict):
        different = []
        for key in sorted(left.keys() | right.keys()):
            if key in left and key in right:
                different.extend(readback_diff(left[key], right[key], f'{path}.{key}'))
            else:
                different.append({'path': f'{path}.{key}', 'interface': left.get(key), 'command': right.get(key),
                                  'absentFrom': 'command' if key in left else 'interface'})
        return different
    if isinstance(left, list) and len(left) == len(right):
        return [item for i, (a, b) in enumerate(zip(left, right))
                for item in readback_diff(a, b, f'{path}[{i}]')]
    return [] if left == right else [{'path': path, 'interface': left, 'command': right}]


EXPORT_CLOCKS = {
    '$.session.export.savedAt',
    '$.session.export.preset.meta.createdAt',
    '$.session.export.preset.meta.updatedAt',
}
CAMERA_PATHS = (
    '$.view.set.',
    '$.session.export.view.position[', '$.session.export.view.target[', '$.session.export.view.up[',
    '$.session.export.view.quaternion[', '$.session.export.view.zoom',
    '$.session.export.preset.settings.view.camera.', '$.session.export.preset.settings.view.target.',
)


def annotate_difference(row):
    path, left, right = row['path'], row['interface'], row['command']
    if path in EXPORT_CLOCKS and isinstance(left, str) and isinstance(right, str):
        return {**row, 'comparison': 'export clock'}
    if path.startswith(CAMERA_PATHS) and type(left) in (int, float) and type(right) in (int, float) and numbers_close(left, right):
        return {**row, 'comparison': 'shared live camera tolerance'}
    return {**row, 'comparison': 'different state'}


def append_measurement(browser, url):
    with page_at(browser, url) as page:
        water = fixture('xyz')
        load(page, water)
        select_mode(page, 'measure')
        before = measurement_buttons(page)
        for index in (0, 1):
            pick_atom(page, index)
        panel = page.locator('#measurementsPanel')
        rows_added = panel.locator('tbody tr').all_inner_texts()
        after_add = measurement_buttons(page)
        assert len(rows_added) == 1 and after_add['undo']['enabled'], (rows_added, after_add)
        select_mode(page, 'view')
        load(page, {'name': 'census-helium.xyz', 'text': '1\nHelium\nHe 0 0 0\n'}, clear=False)
        page.locator('.vm-outliner-row[data-depth="0"]').filter(has_text=water['name']).click()
        select_mode(page, 'measure')
        rows_before_undo = panel.locator('tbody tr').all_inner_texts()
        assert water['name'] in panel.locator('[data-active]').text_content(), rows_before_undo
        assert rows_before_undo == rows_added, (rows_before_undo, rows_added)
        history = walk_history(page, 'measurements', lambda: panel.locator('tbody tr').all_inner_texts())
        evidence = {'mode': mode_of(page), 'initialControls': before, 'controlsAfterAdd': after_add,
                    'rowsBeforeUndo': rows_before_undo, 'rowsAfterRedo': panel.locator('tbody tr').all_inner_texts(),
                    'preLoadMeasurementUndone': history['undo']['steps'] > 0 and not history['undo']['state'],
                    'history': history}
        record({'measurementsAppendLoad': evidence})
        return evidence


def pick_atom(page, index):
    # Read the existing projection helper; perform a native click.
    point = page.evaluate('i => VibeMolTesting.projectActiveAtomToClient(i)', index)
    assert point['visible'], point
    page.mouse.click(point['x'], point['y'])
    settle(page)


def full_preset(page):
    preset = run(page, 'preset.export')
    preset['settings']['global.showAxes'] = not preset['settings']['global.showAxes']
    return preset


def prepare(page, name, action=None):
    orbital = name.startswith('orbitals.')
    results = name.startswith('results.') or name.startswith('vibrations.')
    if name == 'files.load' and action and action['target'].startswith('#emptyState'):
        return {'files': [fixture('xyz')], 'options': {'clearFirst': False}}
    source = 'molden' if orbital else 'results' if name.startswith('results.') else 'water' if results else 'xyz'
    load(page, fixture(source))
    settle(page)
    if name == 'files.load':
        return {'files': [{'name': 'census-helium.xyz', 'text': '1\nHelium\nHe 0 0 0\n'}],
                'options': {'clearFirst': False}}
    if name == 'session.import':
        saved = run(page, 'session.export')
        if action and action['target'] != '#recoverSessionBtn':
            load(page, {'name': 'before-import.xyz', 'text': '1\nHelium\nHe 0 0 0\n'})
        return {'text': saved}
    if name == 'preset.import':
        return {'preset': full_preset(page)}
    if name == 'edit.enter':
        if action and action.get('mode') == 'MODES.CALCULATIONS':
            setup_mode(page, 'calculations')
        if action and action.get('mode') == 'MODES.MEASURE':
            setup_mode(page, 'measure')
        return {'tool': 'transform'}
    if name in ('edit.setSelection', 'edit.clearSelection'):
        setup_mode(page, 'edit')
        selector = {'kind': 'labels', 'labels': ['O1']}
        if name == 'edit.clearSelection':
            run(page, 'edit.setSelection', {'selector': selector})
            return {}
        return {'selector': selector}
    if name.startswith('calculations.') or name == 'forte2.export':
        setup_mode(page, 'calculations')
        if name in ('calculations.selectShell', 'forte2.export'):
            run(page, 'calculations.ready')
        if name == 'forte2.export':
            run(page, 'calculations.selectShell', {'index': 0, 'shell': '2p'})
            run(page, 'calculations.configure', {'method': 'cumulative'})
            return {'avas': {}}
        if name == 'calculations.selectShell':
            if action:
                pick_atom(page, 0)
            return {'index': 0, 'shell': '2p'}
        if name == 'calculations.configure':
            if action:
                return {'charge': 1}
            return {'method': 'cumulative', 'sigma': 0.9}
    if name in ('orbitals.hide', 'orbitals.configure'):
        run(page, 'orbitals.show', {'indices': [1]})
    if name in ('orbitals.show', 'orbitals.hide'):
        return {'indices': [1]}
    if name == 'orbitals.configure':
        if action:
            page.evaluate("() => VibeMolWorkbench.open('displayInspector')")
            page.locator('#inspectorObjectTab').click()
        if action and action['target'] == '#iso':
            return {'indices': [1], 'iso': 0.04}
        return {'indices': [1], 'opacity': 0.55}
    if name == 'view.set':
        if action and action['target'] in ('#projectionPerspectiveBtn', '#projectionOrthographicBtn'):
            projection = 'perspective' if action['target'] == '#projectionPerspectiveBtn' else 'orthographic'
            start = 'orthographic' if projection == 'perspective' else 'perspective'
            run(page, 'view.set', {'projection': start})
            return {'projection': projection}
        return {'axis': '+x'}
    if name == 'view.setMode':
        if action:
            modes = {'MODES.DISPLAY': 'view', 'MODES.MEASURE': 'measure', 'MODES.EDIT': 'edit',
                     'MODES.CALCULATIONS': 'calculations', 'global': 'view'}
            starting = modes[action.get('mode', 'global').strip("'\"")]
            destination = {value: mode for mode, value in ACTIVE_MODE.items()}.get(action['target'])
            if action['source'] == 'shortcut':
                destination = 'view' if (action['label'] == 'v' or starting in ('measure', 'edit')
                    and ((starting == 'measure' and action['label'] == 'm')
                         or (starting == 'edit' and action['label'] == 'e'))) else {'e': 'edit', 'm': 'measure'}[action['label']]
            if starting == destination:
                starting = 'edit' if destination == 'view' else 'view'
            setup_mode(page, starting)
            return {'mode': destination}
        return {'mode': 'calculations'}
    if name == 'view.snapshot':
        return {'width': 128, 'height': 96}
    if name == 'vectors.setArrow':
        return ARROW
    if name == 'vectors.setAtoms':
        return ATOMS
    if name in ('vectors.remove', 'vectors.clear', 'vectors.show', 'vectors.hide'):
        # Seed through a file load so the measured operation starts with a
        # clean Edit history. The comment fixture preserves the same coordinates.
        xyz = fixture('xyz')
        xyz['text'] = '3\nVibeMolVectors=[{"name":"census","color":"#AA2277","scale":1}]\nO 0 0 0 1 0 0\nH 1 0 0 1 0 0\nH 0 1 0 1 0 0\n'
        load(page, xyz)
        vectors = run(page, 'vectors.list')['sets']
        assert len(vectors) == 1, vectors
        name_of_set = vectors[0]['name']
        if name == 'vectors.show':
            run(page, 'vectors.hide', {'names': [name_of_set]})
        if name in ('vectors.show', 'vectors.hide'):
            return {'names': [name_of_set]}
        return {'name': name_of_set} if name == 'vectors.remove' else {}
    if name == 'results.hide':
        run(page, 'results.show', COMPONENT)
    if name in ('results.show', 'results.hide'):
        if name == 'results.hide':
            # Start a fresh history with the shown result already in the workspace.
            run(page, 'session.import', {'text': run(page, 'session.export')})
        return COMPONENT
    if name == 'vibrations.set':
        if action:
            return {
                '#vibrationAmplitude': {'amplitude': 2}, '#vibrationSpeed': {'speed': 2},
                '#vibrationShowArrows': {'arrows': True}, '#vibrationPlayBtn': {'playing': True},
                '#vibrationModeTableBody': {'mode': 1, 'playing': True},
            }[action['target']]
        return {'amplitude': 2}
    return {}


DISPLAY = {'edit.enter', 'edit.setSelection', 'edit.clearSelection', 'orbitals.show', 'orbitals.hide',
           'results.hide', 'view.set', 'view.setMode', 'vectors.show', 'vectors.hide', 'vibrations.set'}


def expected_steps(command):
    return int(command['mutates'] and command['id'] not in DISPLAY)


def history_after_command(page):
    start = mode_of(page)
    if start != 'measure':
        edit = walk_history(page, 'edit')
        setup_mode(page, 'measure')
        measurements = walk_history(page, 'measurements')
    else:
        measurements = walk_history(page, 'measurements')
        setup_mode(page, 'view')
        edit = walk_history(page, 'edit')
    return start, {'edit': edit, 'measurements': measurements}


def lands_in(histories):
    histories_with_steps = [name for name, history in histories.items() if history['undo']['steps']]
    if len(histories_with_steps) > 1:
        raise AssertionError({'bothHistoriesChanged': histories})
    return histories_with_steps[0] if histories_with_steps else 'none'


def signature(value):
    return sha256(json_text(value).encode()).hexdigest()


def observe_command(browser, url, command):
    name = command['id']
    with page_at(browser, url) as page:
        params = prepare(page, name)
        before = {'mode': mode_of(page), 'editControls': UNAVAILABLE_BUTTONS}
        value = run(page, name, params)
        mode, history = history_after_command(page)
        steps = sum(entry['undo']['steps'] for entry in history.values())
        redos = sum(entry['redo']['steps'] for entry in history.values())
        evidence = {'command': name, 'historyBefore': before, 'modeAfter': mode, 'history': history,
                    'landsIn': lands_in(history), 'expectedUndoSteps': expected_steps(command),
                    'undoInconsistency': steps != expected_steps(command) or steps != redos,
                    'readbackSha256': signature(value)}
        record(evidence)
        return evidence


def upload(page, selector, name, text):
    page.locator(selector).set_input_files({'name': name, 'mimeType': 'text/plain', 'buffer': text.encode()})


def wait_file_load(page):
    page.evaluate('() => VibeMolSession.exportText()')
    settle(page)


def orbitals_surface_eye(page):
    graph = json.loads(run(page, 'session.export'))['graph']
    layers = [layer for scene in graph['scenes'] for layer in scene['layers']]
    orbital = next(layer for layer in layers if layer.get('moldenMoIndex') == 0)
    row = page.locator(f'.vm-outliner-row[data-id="{orbital["id"]}"]')
    if not row.is_visible():
        parent = page.locator(f'.vm-outliner-row[data-id="{orbital["parentId"]}"] .vm-outliner-row__twisty')
        parent.click()
    row.locator('.vm-outliner-row__eye').click()


def change_number(page, selector, value, event='change'):
    field = page.locator(selector)
    field.fill(str(value))
    if event != 'input':
        field.press('Tab')


def apply_interface(page, action, name, params):
    target = action['target']
    if name == 'files.load':
        item, = params['files']
        if action['event'] == 'drop':
            transfer = page.evaluate_handle('item => {const dt = new DataTransfer(); dt.items.add(new File([item.text], item.name)); return dt}', item)
            try:
                assert page.locator(target).is_visible(), action
                page.locator(target).dispatch_event('drop', {'dataTransfer': transfer})
            finally:
                transfer.dispose()
        else:
            upload(page, target, item['name'], item['text'])
        wait_file_load(page)
    elif name == 'preset.import':
        upload(page, target, 'census-preset.json', json_text(params['preset']))
        wait_file_load(page)
    elif name == 'session.import':
        if target == '#recoverSessionBtn':
            page.locator(target).click()
            page.locator('#sessionRecoveryPrompt').wait_for(state='hidden')
        else:
            upload(page, target, 'census.vibemol-session', params['text'])
        wait_file_load(page)
    elif name in ('view.setMode', 'edit.enter'):
        if action['source'] == 'shortcut':
            focus_canvas(page)
            page.keyboard.press(action['label'])
        else:
            page.locator(target).click()
    elif name == 'edit.setSelection':
        pick_atom(page, 0)
    elif name == 'edit.clearSelection':
        canvas = page.locator('#canvas').bounding_box()
        page.mouse.click(canvas['x'] + 15, canvas['y'] + 15)
    elif name == 'calculations.selectShell':
        page.get_by_role('checkbox', name='2p shell', exact=True).click()
    elif name == 'calculations.configure':
        page.evaluate("() => VibeMolWorkbench.open('subspacePanel')")
        change_number(page, '#avas-charge', params['charge'])
    elif name.startswith('orbitals.'):
        if name == 'orbitals.configure':
            change_number(page, target, params.get('iso', params.get('opacity')), action['event'])
        elif target == '#moldenInspectorBody':
            page.evaluate("() => VibeMolWorkbench.open('moldenInspector')")
            page.locator(f'{target} tr[data-row-index="0"]').click()
        else:
            orbitals_surface_eye(page)
    elif name.startswith('results.'):
        panel = page.locator('#resultsPanel')
        if not panel.is_visible():
            page.locator('#workbenchPanelsBtn').click()
            page.get_by_role('menuitemcheckbox', name='Results', exact=True).click()
        description = run(page, 'results.describe')
        state = next(item for item in description['states'] if item['index'] == COMPONENT['state'])
        toggle = panel.get_by_role('checkbox', name=state['vectors']['forces']['name'], exact=True)
        toggle.set_checked(name == 'results.show')
    elif name.startswith('vectors.'):
        name_of_set = params.get('name') or ('Vectors' if action.get('vectorGroup') else params['names'][0])
        verb = {'vectors.show': 'Show', 'vectors.hide': 'Hide', 'vectors.remove': 'Remove'}[name]
        page.get_by_role('button', name=f'{verb} {name_of_set}', exact=True).click()
    elif name == 'vibrations.set':
        page.evaluate("() => VibeMolWorkbench.open('vibrationPanel')")
        if target == '#vibrationModeTableBody':
            page.locator(f'{target} tr[data-mode-index="1"]').click()
        elif target == '#vibrationShowArrows':
            page.locator(target).check()
        elif target == '#vibrationPlayBtn':
            page.locator(target).click()
        else:
            change_number(page, target, next(iter(params.values())))
    elif name == 'view.set':
        if 'projection' in params:
            page.evaluate("() => VibeMolWorkbench.open('viewPanel')")
            page.locator(target).click()
        else:
            page.locator('#viewAxisXBtn').click()
    else:
        raise AssertionError({'unimplementedInterface': action['id'], 'command': name})


def pair_readers(name):
    family = name.split('.')[0]
    readers = ['session.export', 'edit.context']
    family_readers = {
        'calculations': ['calculations.state'], 'edit': ['edit.getSelection'],
        'orbitals': ['orbitals.list'], 'vectors': ['vectors.list'],
        'results': ['results.describe', 'vectors.list'], 'vibrations': ['vibrations.list'], 'view': ['view.set'],
    }
    return readers + family_readers.get(family, [])


def measure_pair_side(browser, url, action, name, interface):
    recovery = action['target'] == '#recoverSessionBtn'
    with page_at(browser, url, study=not recovery) as page:
        params = prepare(page, name, action)
        if recovery:
            page.wait_for_function('() => VibeMolRecovery.getState().ready')
            assert page.evaluate('() => VibeMolRecovery.flush({force:true})')
            page.reload()
            page.locator('#sessionRecoveryPrompt').wait_for(state='visible')
        settle(page)
        initial_mode = mode_of(page)
        if interface:
            apply_interface(page, action, name, params)
        else:
            run(page, name, params)
        settle(page)
        state = public_state(page, pair_readers(name))
        after_mode, history = history_after_command(page)
        return {'initialMode': initial_mode, 'modeAfter': after_mode,
                'initialEditControls': UNAVAILABLE_BUTTONS, 'history': history, 'landsIn': lands_in(history)}, state


def observe_pair(browser, url, action, command):
    name = command['id']
    record({'beginPair': action['id'], 'command': name})
    ui, ui_state = measure_pair_side(browser, url, action, name, True)
    api, api_state = measure_pair_side(browser, url, action, name, False)
    diffs = [annotate_difference(row) for row in readback_diff(ui_state, api_state)]
    history_inconsistency = any(ui['history'][history][direction] != api['history'][history][direction]
                                for history in ('edit', 'measurements') for direction in HISTORY_KEYS)
    evidence = {
        'action': action['id'], 'command': name, 'interface': ui, 'commandSide': api,
        'readbacksEqual': all(row['comparison'] != 'different state' for row in diffs),
        'readbackDifferences': diffs,
        'interfaceStateSha256': signature(ui_state), 'commandStateSha256': signature(api_state),
        'undoInconsistency': history_inconsistency,
    }
    record(evidence)
    return evidence


def observe_pairs(browser, url, pairs):
    observed = []
    failures = []
    for action, command in pairs:
        try:
            observed.append(observe_pair(browser, url, action, command))
        except Exception as error:
            failure = {'action': action['id'], 'command': command['id'], 'error': str(error)}
            record({'pairFailure': failure})
            traceback.print_exc()
            failures.append(failure)
    return observed, failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--artifacts', type=Path, required=True)
    parser.add_argument('--output', type=Path, default=DIRECTORY / 'command-census-dynamic.json')
    parser.add_argument('--command', action='append', help='Collect diagnostics for selected commands only')
    parser.add_argument('--action', action='append', help='Collect diagnostics for selected interface action IDs')
    phase = parser.add_mutually_exclusive_group()
    phase.add_argument('--commands-only', action='store_true', help='Measure registry commands without their interface pairs')
    phase.add_argument('--pairs-only', action='store_true', help='Measure interface pairs only')
    parser.add_argument('--max-load', type=float, default=os.cpu_count())
    args = parser.parse_args()
    if not math.isfinite(args.max_load) or args.max_load < 0:
        parser.error('--max-load must be a finite nonnegative number')
    full_inventory = ROOT / 'out/test-artifacts/command-census/command-census-full.json'
    if not full_inventory.is_file():
        parser.error('run make census-full to generate the probe inventory')
    inventory = json.loads(full_inventory.read_text())
    initial_load, cores = os.getloadavg()[0], os.cpu_count()
    if not cores or initial_load > args.max_load:
        parser.error(f'one-minute load {initial_load:.2f} exceeds --max-load {args.max_load:g}')
    args.artifacts.mkdir(parents=True, exist_ok=True)
    commands = [row for row in inventory['commands'] if not args.command or row['id'] in args.command]
    mutating = {row['id']: row for row in commands if row['mutates']}
    pairs = [(action, mutating[row['command']]) for action in inventory['actions']
             for row in action.get('counterparts', [])
             if row['command'] in mutating and (not args.action or action['id'] in args.action)]
    if args.command and len(commands) != len(set(args.command)):
        parser.error('select existing, unique commands')
    if args.action and (not args.pairs_only or {action['id'] for action, _ in pairs} != set(args.action)):
        parser.error('--action requires --pairs-only and existing actions for the selected commands')
    with monitor_load(args.artifacts, initial_load, cores, 1), run_http_server(ROOT) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        try:
            evidence = {
                'format': 1,
                'commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                'browser': 'Chromium ' + browser.version,
                'fixtures': {key: {'file': str(path.relative_to(ROOT)), 'sha256': sha256(path.read_bytes()).hexdigest()}
                             for key, path in FIXTURES.items()},
                'measurementsAppendLoad': None if args.command or args.pairs_only else append_measurement(browser, url),
                'commands': [] if args.pairs_only else [observe_command(browser, url, command) for command in commands],
            }
            evidence['interfacePairs'], evidence['pairFailures'] = ([], []) if args.commands_only else observe_pairs(browser, url, pairs)
        finally:
            browser.close()
    evidence['loadGuard'] = json.loads((args.artifacts / 'run-summary.json').read_text())
    args.output.write_text(json.dumps(evidence, sort_keys=True, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return int(bool(evidence['pairFailures']))


if __name__ == '__main__':
    raise SystemExit(main())
