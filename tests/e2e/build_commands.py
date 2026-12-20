"""Track A2. Compare command receipts and Undo with the public Edit API."""

from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
import secrets
import time

from assertion_contract import numbers_close


def marker(name, **fields):
    print(f'[{name}] ' + json.dumps(dict(monotonicSeconds=time.monotonic(), **fields), sort_keys=True), flush=True)


def compare(case, actual, expected):
    marker('build-commands', case=case, actual=actual, expected=expected)
    assert actual == expected, case


def catalog_at_ready(page, url):
    """Issue the first requests in the ready handler, before any browser-side waits."""
    load = os.getloadavg()[0]
    page.goto(url + 'tests/fixtures/embed-bridge.html')
    page.evaluate("""({url, token}) => {
        const frame = document.createElement('iframe');
        const samples = window.buildSamples = {times: {}, results: {}};
        function send(name, key, command) {
            frame.contentWindow.postMessage({channel: 'vibemol.embed', v: 1, token, kind: 'request',
                id: name + '.' + key, command, params: {}}, location.origin);
        }
        function sample(name) {
            samples.times[name] = performance.now();
            send(name, 'before', 'history.state');
            send(name, 'catalog', 'build.catalog');
        }
        addEventListener('message', ({source, origin, data}) => {
            if (source !== frame.contentWindow || origin !== location.origin || data?.token !== token
                || data.channel !== 'vibemol.embed' || data.v !== 1) return;
            if (data.kind === 'ready') {
                samples.info = data.info;
                sample('ready');
                setTimeout(() => sample('later'), 10000);
            } else if (data.kind === 'response') {
                samples.results[data.id] = data.result;
                const [name, key] = data.id.split('.');
                if (key === 'catalog') {
                    samples.times[name + 'Reply'] = performance.now();
                    send(name, 'after', 'history.state');
                }
            }
        });
        frame.src = url + '?embed=commands#vmtoken=' + token;
        document.body.append(frame);
    }""", dict(url=url, token=secrets.token_hex(24)))
    try:
        page.wait_for_function('() => Object.keys(buildSamples.results).length === 6')
    finally:
        samples = page.evaluate('() => buildSamples')
        marker('build-commands', case='catalog at ready and after 10 seconds', load=[load, os.getloadavg()[0]], **samples)
    results = samples['results']
    catalogs = []
    for name in ('ready', 'later'):
        for key in ('before', 'catalog', 'after'):
            compare(name + '.' + key + ' succeeded', results[name + '.' + key]['ok'], True)
        compare(name + ' catalog history', results[name + '.after'], results[name + '.before'])
        catalogs.append(results[name + '.catalog']['value']['value'])
    compare('catalog sizes', len(catalogs[0]), len(catalogs[1]))
    compare('catalog at ready', catalogs[0], catalogs[1])
    compare('manifest fusion entry', any(row['entryId'] == 'fusionphenyl' and row['fusion'] for row in catalogs[0]), True)
    for kind, entry in (('fragment', 'methyl'), ('molecule', 'benzene')):
        compare(kind + ' default', any(row['entryKind'] == kind and row['entryId'] == entry for row in catalogs[0]), True)


@contextmanager
def workspace(browser, dialog=None):
    context = browser.new_context(viewport={'width': 1120, 'height': 780})
    errors = []
    page = context.new_page()

    def unexpected(dialog):
        errors.append([dialog.type, dialog.message])
        dialog.dismiss()

    page.on('dialog', dialog or unexpected)
    page.on('pageerror', lambda error: errors.append(str(error)))
    try:
        yield page
        compare('unexpected dialogs and page errors', errors, [])
    finally:
        context.close()


def catalog_fallback(page, url, stalled):
    attempts = []

    def intercept(route):
        attempts.append(route)
        if not stalled:
            route.abort()

    page.route('**/assets/fragments/library.json*', intercept)
    page.goto(url, wait_until='domcontentloaded')
    load = os.getloadavg()[0]
    result = page.evaluate("""async () => {
        const before = await VibeMolCommands.run('history.state');
        const builtins = VibeMolEdit.listBuildCatalog();
        const start = performance.now();
        const reply = await VibeMolCommands.run('build.catalog');
        const elapsedMs = performance.now() - start;
        const after = await VibeMolCommands.run('history.state');
        return {before, after, builtins, reply, elapsedMs};
    }""")
    marker('build-commands', case='manifest fallback', stalled=stalled, intercepted=len(attempts),
           load=[load, os.getloadavg()[0]], **result)
    compare('manifest requests', len(attempts), 1)
    compare('built-in list available', result['builtins']['ok'], True)
    catalog = result['builtins']['value']
    compare('built-in methyl', any(row['entryId'] == 'methyl' for row in catalog), True)
    compare('built-in catalog', result['reply'], {'ok': True, 'value': {'value': catalog}})
    compare('history available', result['before']['ok'], True)
    compare('fallback history', result['after'], result['before'])
    if stalled:
        compare('ten-second limit', 9000 <= result['elapsedMs'] < 11000, True)
        attempts[0].abort()
    else:
        compare('failed fetch releases wait before timeout', result['elapsedMs'] < 10000, True)
    compare('failed manifest status', page.evaluate('() => VibeMolFragments.ready()'),
            {'loaded': False, 'count': len(catalog)})


def catalog_cases(browser, url):
    with workspace(browser) as page:
        catalog_at_ready(page, url)
    for stalled in (False, True):
        with workspace(browser) as page:
            catalog_fallback(page, url, stalled)


CLASSES = {'build.catalog': 'none', 'build.sites': 'none', 'build.validate': 'none',
           'build.apply': 'step', 'edit.translate': 'step', 'edit.copySelection': 'none'}
EMPTY = {'undo': 0, 'redo': 0, 'nextUndo': None, 'nextRedo': None}
CARBON = {'kind': 'labels', 'labels': ['C1']}
DIRECTION = [1, 0, 0]
IDENTITY = [0, 0, 0, 1]


def digest(value):
    text = value if isinstance(value, str) else json.dumps(value, allow_nan=False, sort_keys=True)
    return hashlib.sha256(text.encode()).hexdigest()


def exact(case, actual, expected):
    marker('build-commands', case=case, actualSha256=digest(actual), expectedSha256=digest(expected))
    if actual != expected:
        compare(case, actual, expected)


def snapshot(page):
    result = page.evaluate("""async () => {
        const run = VibeMolCommands.run;
        return {history: await run('history.state'), structure: await run('structure.export'),
                context: await run('edit.context')};
    }""")
    if not result['history']['ok']:
        raise AssertionError(result)
    return {**result, 'history': result['history']['value']}


def direct(page, name, params):
    # Resolve inside this page so the product sees its original identity token.
    return page.evaluate("""([name, request]) => {
        const api = VibeMolEdit;
        if (name === 'build.catalog') return api.listBuildCatalog();
        if (name === 'build.sites') return api.listBuildSites(request);
        if (name === 'edit.translate' || name === 'edit.copySelection') {
            const selection = api.resolveSelection(request.selector);
            if (!selection.ok) return selection;
            return name === 'edit.translate' ? api.translate(selection.value, request.delta)
                                             : api.copySelection(selection.value);
        }
        if (request.system.new) request.system = 'new';
        return name === 'build.apply' ? api.applyBuild(request) : api.validateBuild(request);
    }""", [name, params])


def invoke(page, name, params, *, refusal=None, member=False):
    before = snapshot(page)
    if member:
        raw = direct(page, name, params)
        result = {'ok': raw.pop('ok'), 'value': raw}
    else:
        result = page.evaluate('args => VibeMolCommands.run(...args)', [name, params])
    after = snapshot(page)
    marker('build-commands', command=name, member=member, params=params if name != 'files.load' else [f['name'] for f in params['files']],
           before=before['history'],
           after=after['history'], expectedError=refusal, ok=result['ok'], error=result.get('error'),
           resultSha256=digest(result), structureSha256=digest(after['structure']), contextSha256=digest(after['context']))
    if refusal:
        compare(name + ' refusal', result['ok'], False)
        error = result['error']
        compare('registry code', error['code'], 'invalid-params' if refusal == 'invalid-params' else 'rejected')
        if name in CLASSES and refusal != 'invalid-params':
            compare('product code', error['details']['code'], refusal)
            compare('refusal mutation', error['details']['mutation']['state'], 'none')
        exact(name + ' atomic refusal', after, before)
        return error, after
    if not result['ok']:
        raise AssertionError((name, result))
    old, new = before['history'], after['history']
    if CLASSES.get(name) == 'step':
        compare(name + ' mutation', result['value']['mutation']['state'], 'applied')
        compare(name + ' depths', [new['undo'], new['redo']], [old['undo'] + 1, 0])
        compare(name + ' exported', after['structure']['ok'], True)
        exact(name + ' current context', result['value']['context'], after['context']['value'])
    elif name in ('session.clear', 'files.load'):
        compare(name + ' resets stacks', new, EMPTY)
    elif name in ('history.undo', 'history.redo'):
        sign = 1 if name == 'history.redo' else -1
        compare(name + ' depths', [new['undo'], new['redo']], [old['undo'] + sign, old['redo'] - sign])
        compare(name + ' label', result['value']['label'], old['nextRedo' if sign == 1 else 'nextUndo'])
    elif name in CLASSES:
        exact(name + ' leaves state unchanged', after, before)
    else:
        compare(name + ' unchanged history', new, old)
    return result['value'], after


def paired(pages, name, params):
    result, state = invoke(pages[0], name, params)
    reference, other = invoke(pages[1], name, params, member=name in CLASSES)
    exact(name + ' receipt', result, reference)
    exact(name + ' structure text', state['structure'], other['structure'])
    exact(name + ' context', state['context'], other['context'])
    compare(name + ' history', state['history'], other['history'])
    return result, state


def header(context):
    return {key: context[key] for key in ('systemId', 'fingerprint')}


def build(pages, operation, system, *, hydrogens='preserve', **fields):
    request = dict(operation=operation, system=system, hydrogens=hydrogens, warnings='allow', **fields)
    check, _ = paired(pages, 'build.validate', request)
    compare(operation + ' validation mutation', check['mutation']['state'], 'none')
    result, state = paired(pages, 'build.apply', request)
    compare(operation + ' applied', result['value']['operation'], operation)
    compare(operation + ' predicted summary', check['value']['summary'], result['value']['summary'])
    compare(operation + ' predicted removals', result['value']['removed'], check['value']['removed'])
    return result, state


@contextmanager
def pair(browser, url):
    with workspace(browser) as client, workspace(browser) as api:
        for page in (client, api):
            # Date stamps on structure exports and fragment operations must also compare byte for byte.
            open_app(page, url)
        # Case 11 requires matching starting data. The direct Edit member
        # reads the current catalog synchronously, even during manifest load.
        statuses = [page.evaluate('() => VibeMolFragments.ready()') for page in (client, api)]
        compare('loaded comparison catalogs', [s['loaded'] for s in statuses], [True, True])
        exact('starting catalogs', direct(client, 'build.catalog', {}), direct(api, 'build.catalog', {}))
        yield client, api


def new_carbon(pages, hydrogens='adjust'):
    paired(pages, 'session.clear', {})
    mode, empty = paired(pages, 'edit.enter', {'tool': 'build'})
    compare('entered Build', mode, {'mode': 'edit', 'tool': 'build'})
    compare('empty workspace', empty['context']['error']['details']['code'], 'NO_SYSTEM')
    result, state = build(pages, 'placeAtom', {'new': True}, element='C', position=[0, 0, 0], hydrogens=hydrogens)
    atoms = result['context']['atoms']
    compare('created molecule', sorted(atom['element'] for atom in atoms),
            ['C', 'H', 'H', 'H', 'H'] if hydrogens == 'adjust' else ['C'])
    return result, state


def molecular_graph(context):
    atoms = {atom['id']: atom for atom in context['atoms']}
    valence = dict.fromkeys(atoms, 0)
    edges = []
    for bond in context['bonds']:
        if bond['kind'] == 'blocked':
            continue
        a, b = bond['a'], bond['b']
        valence[a] += bond['order']
        valence[b] += bond['order']
        edges.append([*sorted([atoms[a]['element'], atoms[b]['element']]), bond['order']])
    return dict(atoms=sorted(atom['element'] for atom in atoms.values()), bonds=sorted(edges),
                valence=sorted([atom['element'], valence[key]] for key, atom in atoms.items()))


def native_ethanol(page, url, expected):
    from edit_tool import arm, close_build
    from helpers import wait_for_presented_state
    from smoke import find_atom_click_point, project_active_atom

    page.goto(url + '?appearanceStudy=1')
    page.locator('#modeEditBtn').click()
    arm(page, 'carbon')
    page.locator('#editAddAdjustHydrogens').check()
    close_build(page)
    page.mouse.move(690, 370)
    page.wait_for_function('()=>VibeMolTesting.getEditBuildState().gestureVoidPreviewVisible')
    page.mouse.click(690, 370)

    def confirm(formula):
        page.locator('#canvas').focus()
        page.keyboard.press('Enter')
        wait_for_presented_state(page, '()=>true')
        context = page.evaluate('()=>VibeMolEdit.context().value')
        compare('native Build ' + formula, molecular_graph(context), expected[formula])
        return context

    context = confirm('CH4')
    for label, formula in [('C1', 'C2H6'), ('C2', 'C2H6O')]:
        if label == 'C2':
            arm(page, 'oxygen')
            close_build(page)
        wait_for_presented_state(page, '()=>true')
        anchor = next(a for a in context['atoms'] if a['label'] == label)
        x, y = find_atom_click_point(page, anchor['index'])
        page.mouse.move(x, y)
        # Drag to the terminal H furthest from the anchor in screen space.
        neighbors = {end for b in context['bonds'] if anchor['id'] in (b['a'], b['b'])
                     for end in (b['a'], b['b'])}
        targets = [project_active_atom(page, a['index']) for a in context['atoms']
                   if a['id'] in neighbors and a['element'] == 'H']
        target = max(targets, key=lambda t: (t[0] - x)**2 + (t[1] - y)**2)
        page.mouse.down()
        page.mouse.move(*target, steps=6)
        wait_for_presented_state(page, '()=>true')
        page.mouse.up()
        context = confirm(formula)


def ethanol(browser, url):
    with pair(browser, url) as pages:
        methane, _ = new_carbon(pages)
        ethane, _ = build(pages, 'replaceHydrogen', header(methane['context']), element='C', anchor=CARBON,
                          hydrogen={'kind': 'labels', 'labels': ['H1']}, bondOrder=1, hydrogens='adjust')
        context = ethane['context']
        second = next(atom for atom in context['atoms'] if atom['label'] == 'C2')
        query = dict(system=header(context), anchor={'kind': 'ids', 'ids': [second['id']]}, element='O', bondOrder=1)
        for name in ('build.validate', 'build.apply'):
            error, _ = invoke(pages[0], name, dict(query, operation='growAtom', attachPolicy='smart',
                                                  hydrogens='adjust', warnings='allow'), refusal='INVALID_REQUEST')
            compare('direction refusal', error['message'], 'Missing required fields: direction (or position).')
            compare('missing placement', error['details']['details']['actual'], {'missing': ['direction']})
        sites = paired(pages, 'build.sites', query)[0]['value']
        # Open sites provide directions. At a saturated carbon use the direction
        # from C2 to a terminal hydrogen returned by the same site query.
        direction = (sites['sites'][0]['direction'] if sites['sites'] else
                     [x - y for x, y in zip(sites['replacements'][0]['position'], second['position'])])
        result, _ = build(pages, 'growAtom', **query, direction=direction, attachPolicy='smart', hydrogens='adjust')
        marker('build-commands', case='ethanol intermediates', methane=molecular_graph(methane['context']),
               ethane=molecular_graph(context), sites=sites, direction=direction)
        compare('ethanol C2H6O and normal valences', molecular_graph(result['context']),
                dict(atoms=['C', 'C'] + ['H'] * 6 + ['O'],
                     bonds=[['C', 'C', 1]] + [['C', 'H', 1]] * 5 + [['C', 'O', 1], ['H', 'O', 1]],
                     valence=[['C', 4]] * 2 + [['H', 1]] * 6 + [['O', 2]]))
        graphs = {}
        for receipt, count, formula in [(methane, 5, 'CH4'), (ethane, 8, 'C2H6'), (result, 9, 'C2H6O')]:
            compare('Build summary', receipt['value']['summary'], dict(atoms=count, formula=formula, charge=0))
            graphs[formula] = molecular_graph(receipt['context'])
    with workspace(browser) as page:
        native_ethanol(page, url, graphs)


def growth_cases(browser, url):
    with pair(browser, url) as pages:
        carbon, _ = new_carbon(pages)
        grown, _ = build(pages, 'growAtom', header(carbon['context']), element='O', anchor=CARBON,
                         direction=DIRECTION, bondOrder=1, attachPolicy='replace_h')
        compare('oxygen replaces one H', [grown['value']['policy'], len(grown['value']['removed'])], ['replace_h', 1])
        compare('added oxygen', [a['element'] for a in grown['context']['atoms'] if a['id'] in grown['value']['created']], ['O'])
        query = dict(system=header(grown['context']), anchor=CARBON, element='F', bondOrder=1)
        sites, _ = paired(pages, 'build.sites', query)
        marker('build-commands', case='saturated carbon', sites=sites['value'])
        compare('remaining C-H replacement sites', len(sites['value']['replacements']), 3)
        # Open a valence on carbon for a directional site query.
        open_carbon, _ = new_carbon(pages, 'preserve')
        query['system'] = header(open_carbon['context'])
        sites, _ = paired(pages, 'build.sites', query)
        marker('build-commands', case='open carbon', sites=sites['value'])
        compare('open site available', bool(sites['value']['sites']), True)
        direction = sites['value']['sites'][0]['direction']
        added, _ = build(pages, 'growAtom', **query, direction=direction, attachPolicy='append')
        position = next(atom['position'] for atom in added['context']['atoms'] if atom['element'] == 'F')
        check_vector('growth at returned site', position, sites['value']['sites'][0]['position'])


def check_vector(case, actual, expected):
    marker('build-commands', case=case, actual=actual, expected=expected)
    assert len(actual) == len(expected) == 3 and all(numbers_close(a, b) for a, b in zip(actual, expected)), case


def navigate(pages, action, expected):
    _, state = paired(pages, 'history.' + action, {})
    exact(action + ' restores structure text', state['structure'], expected['structure'])
    for key in ('atoms', 'bonds'):
        exact(action + ' restores ' + key, state['context']['value'][key], expected['context']['value'][key])
    return state['context']['value']


def attachments(browser, url):
    with pair(browser, url) as pages:
        carbon, initial = new_carbon(pages)
        context = carbon['context']
        first_h = next(a for a in context['atoms'] if a['label'] == 'H1')
        for operation, fields in [
            ('attachFragment', dict(entryId='methyl', attachPolicy=policy, direction=first_h['position']))
            for policy in ('replace_h', 'smart')
        ] + [
            ('replaceHydrogen', dict(hydrogen={'kind': 'ids', 'ids': [first_h['id']]}, **payload))
            for payload in ({'element': 'F'}, {'entryId': 'methyl'})
        ]:
            applied, after = build(pages, operation, header(context), anchor=CARBON, bondOrder=1, **fields)
            compare(operation + ' policy', applied['value']['policy'], 'replace_h')
            compare(operation + ' removed ID', applied['value']['removed'], [first_h['id']])
            if 'element' in fields:
                compare('fluorine present', 'F' in [a['element'] for a in applied['context']['atoms']], True)
            else:
                compare('methyl placed', applied['applied']['fragmentOps'][-1]['entryId'], 'methyl')
            navigate(pages, 'undo', initial)
            navigate(pages, 'redo', after)
            context = navigate(pages, 'undo', initial)
        carbon, initial = new_carbon(pages, 'preserve')
        applied, after = build(pages, 'attachFragment', header(carbon['context']), anchor=CARBON, bondOrder=1,
                               entryId='methyl', attachPolicy='append', direction=DIRECTION)
        compare('append policy', applied['value']['policy'], 'append')
        compare('append removed IDs', applied['value']['removed'], [])
        navigate(pages, 'undo', initial)
        navigate(pages, 'redo', after)


def fusion_and_copy(browser, url):
    with pair(browser, url) as pages:
        paired(pages, 'session.clear', {})
        paired(pages, 'edit.enter', {'tool': 'build'})
        catalog, _ = paired(pages, 'build.catalog', {})
        fusion = [entry['entryId'] for entry in catalog['value'] if entry['fusion'] and entry['entryKind'] == 'fragment']
        compare('fusion template', 'fusionphenyl' in fusion, True)
        ring, placed = build(pages, 'placeCatalog', {'new': True}, entryKind='molecule', entryId='benzene',
                             position=[0, 0, 0], quaternion=IDENTITY)
        carbons = {atom['id'] for atom in ring['context']['atoms'] if atom['element'] == 'C'}
        compare('benzene carbons', len(carbons), 6)
        bond = next(b for b in ring['context']['bonds'] if {b['a'], b['b']} <= carbons and b['kind'] == 'normal')
        host = {'kind': 'ids', 'ids': [bond['a'], bond['b']]}
        # Adjusting H would remove IDs still owned by the benzene operation.
        # Keep the validator's atomic refusal and use the Edit matrix's explicit
        # preserve policy for the successful fusion.
        fields = dict(entryId='fusionphenyl', host=host, bondOrder=bond['order'])
        target = header(ring['context'])
        adjust = dict(system=target, operation='fuseFragment', hydrogens='adjust', warnings='allow', **fields)
        error, _ = invoke(pages[0], 'build.validate', adjust, refusal='INVALID_CANDIDATE')
        raw = direct(pages[1], 'build.validate', adjust)
        exact('fusion provenance refusal', error['details'], {**raw['error'], 'mutation': raw['mutation']})
        exact('direct validation unchanged', snapshot(pages[1]), placed)
        fused, before = build(pages, 'fuseFragment', target, hydrogens='preserve', **fields)
        exact('fused host IDs', fused['applied']['fragmentOps'][-1]['hostBondAtomIds'], host['ids'])
        navigate(pages, 'undo', placed)
        context = navigate(pages, 'redo', before)
        fragment = next(group for group in context['fragments'] if group['entryId'] == 'fusionphenyl')
        selector = {'kind': 'fragment', 'role': 'owned', 'instanceId': fragment['instanceId']}
        copy, _ = paired(pages, 'edit.copySelection', {'selector': selector})
        envelope = copy['value']
        compare('selection envelope', [envelope['kind'], envelope['version']], ['vibemol.edit-selection', 1])
        compare('nonempty fragment', len(envelope['atoms']) > 0, True)
        inserted, middle = build(pages, 'insertSelection', header(context), envelope=envelope,
                                 position=[0, 6, 0], quaternion=[0, 0, 1, 0])
        atoms = inserted['context']['atoms']
        compare('inserted atom count', len(atoms), len(context['atoms']) + len(envelope['atoms']))
        selected = inserted['value']['created']
        compare('created IDs', len(selected), len(envelope['atoms']))
        translated, after = paired(pages, 'edit.translate', {'selector': {'kind': 'ids', 'ids': selected}, 'delta': DIRECTION})
        moved = translated['context']['atoms']
        compare('atom order', [a['id'] for a in moved], [a['id'] for a in atoms])
        for a, b in zip(atoms, moved):
            if a['id'] in selected:
                x, y, z = a['position']
                check_vector('translate ' + a['id'], b['position'], [x + 1, y, z])
            else:
                compare('stationary ' + a['id'], b['position'], a['position'])
        navigate(pages, 'undo', middle)
        navigate(pages, 'undo', before)
        navigate(pages, 'redo', middle)
        navigate(pages, 'redo', after)


def refusals(browser, url):
    from premerge import MOLDEN

    with workspace(browser) as page:
        open_app(page, url)
        request = dict(operation='placeAtom', element='C', position=[0, 0, 0],
                       system={'new': True}, hydrogens='preserve', warnings='allow')
        invoke(page, 'session.clear', {})
        invoke(page, 'build.apply', request, refusal='MODE_REQUIRED')
        invoke(page, 'edit.enter', {'tool': 'build'})
        first, _ = invoke(page, 'build.apply', request)
        stale = {**request, 'system': header(first['context']), 'position': [4, 0, 0]}
        second, _ = invoke(page, 'build.apply', stale)
        invoke(page, 'build.apply', stale, refusal='STALE_CONTEXT')
        attach = dict(system=header(second['context']), operation='attachFragment', hydrogens='preserve',
                      warnings='allow', entryId='methyl', anchor=CARBON, direction=DIRECTION, bondOrder=1,
                      attachPolicy='append')
        for change, code in [({'entryId': 'no-such-entry'}, 'CATALOG_NOT_FOUND'),
                             ({'position': [1, 0, 0]}, 'INVALID_REQUEST'), ({'bondOrder': 5}, 'invalid-params')]:
            error, _ = invoke(page, 'build.apply', {**attach, **change}, refusal=code)
            if code == 'invalid-params':
                compare('bond order schema path', error['details'][0]['path'], '$.bondOrder')
        missing = {'kind': 'ids', 'ids': ['missing-atom']}
        invoke(page, 'edit.translate', dict(selector=missing, delta=DIRECTION), refusal='ATOM_NOT_FOUND')
        invoke(page, 'edit.copySelection', dict(selector=missing), refusal='ATOM_NOT_FOUND')
        invoke(page, 'files.load', {'files': [{'name': 'grid.molden', 'text': MOLDEN}]})
        _, state = invoke(page, 'edit.enter', {'tool': 'build'})
        invoke(page, 'build.apply', {**request, 'system': header(state['context']['value'])}, refusal='SOURCE_NOT_EDITABLE')


def open_app(page, url):
    # Freeze only Date. Keep timers, performance.now and rendering live.
    page.clock.set_fixed_time(datetime(2026, 12, 19, tzinfo=timezone.utc))
    page.goto(url, wait_until='domcontentloaded')


def units_cases(browser, url):
    dialogs = []
    choice = None

    def respond(dialog):
        dialogs.append([dialog.type, dialog.message])
        if choice is True and dialog.type == 'confirm':
            dialog.accept()
        else:
            dialog.dismiss()

    water = {'name': 'water-bohr.xyz', 'text': '3\nBohr\nO 0 0 0\nH 1.8 0 0\nH -0.45 1.75 0\n'}
    vector = {'name': 'arrows.xyz', 'text': '1\nVibeMolVectors=[{"name":"F","color":"#118822","scale":1}]\nC 1 0 0 1 2 3\n'}
    with workspace(browser, respond) as page:
        open_app(page, url)
        for units, choice, converted in [('angstrom', None, False), ('bohr', None, True),
                                         ('prompt', True, True), ('prompt', False, False)]:
            dialogs.clear()
            outcome, state = invoke(page, 'files.load', dict(files=[water], options={'units': units}))
            marker('build-commands', case='unit prompt', units=units, accept=choice, dialogs=dialogs)
            compare('only expected prompts', [row[0] for row in dialogs], ['confirm'] if choice is not None else [])
            if dialogs:
                compare('prompt identifies input', water['name'] in dialogs[0][1], True)
            compare('input units and conversion', outcome['xyzUnits'],
                    [dict(name=water['name'], units='bohr' if converted else 'angstrom',
                          converted=converted, prompted=choice is not None)])
            scale = 0.529177210903 if converted else 1
            atoms = state['context']['value']['atoms']
            compare('water atoms', [a['element'] for a in atoms], ['O', 'H', 'H'])
            for atom, position in zip(atoms, [[0, 0, 0], [1.8, 0, 0], [-0.45, 1.75, 0]]):
                check_vector(units + ' ' + atom['label'], atom['position'], [x * scale for x in position])
        choice = None
        dialogs.clear()
        invoke(page, 'edit.enter', {'tool': 'transform'})
        invoke(page, 'edit.translate', {'selector': {'kind': 'all'}, 'delta': DIRECTION})
        for clear in (True, False):
            error, _ = invoke(page, 'files.load',
                              dict(files=[water, vector], options=dict(clearFirst=clear, units='bohr')), refusal='rejected')
            compare('conflicting input named', vector['name'] in error['details']['error'], True)
        compare('no additional dialogs', dialogs, [])


def run_build_command_cases(browser, url):
    marker('build-commands-start', load=os.getloadavg()[0])
    for case in (catalog_cases, growth_cases, ethanol, attachments, fusion_and_copy, refusals, units_cases):
        case(browser, url)
    marker('build-commands-completion', load=os.getloadavg()[0], commands=sorted(CLASSES))
