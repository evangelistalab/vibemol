"""Interactive orbital grids. Observe actual worker replies before the app receives them."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import time

from history_commands import run

FIXTURES = Path(__file__).resolve().parents[1] / 'fixtures/results'
LATTICE = 'water_lattice_5x4x3.molden'
WATER = 'water_rhf_ccpvdz_psi4.molden'
PENDING = '#moldenInspectorBody .vm-list-popover__row--pending'

# Hold delivery of real replies so pending, superseded and cleared selections
# are observable regardless of how quickly the browser finishes the grid.
OBSERVE = """() => {
  const p = window.gridProbe = {workers: [], posted: [], replies: [], errors: [], held: [], synchronous: []};
  const digest = async data => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', data)),
    x => x.toString(16).padStart(2, '0')).join('');
  let api;
  Object.defineProperty(window, 'VibeMolMoldenGrid', {configurable:true, get:()=>api, set:original=>{
    api = Object.freeze({...original, evaluate(inputs) {
      const data = original.evaluate(inputs);
      p.synchronous.push(digest(data));
      return data;
    }});
  }});
  const Native = window.Worker;
  window.Worker = class extends Native {
    constructor(url, ...args) {
      super(url, ...args);
      if (!String(url).includes('molden-grid-worker.js')) return;
      p.workers.push(String(url));
      for (const type of ['error','messageerror']) this.addEventListener(type, e=>p.errors.push([type,e.message]));
      this.addEventListener('message', event => {
        event.stopImmediatePropagation();
        const {id, data} = event.data;
        p.replies.push({id, float:data instanceof Float32Array, length:data?.length});
        const hash = digest(data);
        p.held.push(async () => {
          const sha = await hash;
          this.onmessage(event);
          return sha;
        });
      });
      this.postMessage = message => {
        const {id, inputs} = message;
        try {
          super.postMessage(message);
          p.posted.push({id, row:inputs.moIndex, shape:inputs.nxyz});
        } catch (e) {
          p.errors.push(['postMessage',String(e)]);
          throw e;
        }
      };
    }
  };
}"""


def marker(name, **fields):
    print(f'[{name}] ' + json.dumps(dict(monotonicSeconds=time.monotonic(), **fields)), flush=True)


def check(label, actual, expected):
    marker('molden-grid', case=label, actual=actual, expected=expected)
    assert actual == expected, (label, actual, expected)


@contextmanager
def workspace(browser, url, observer, filename=LATTICE, *, disable=False):
    context = browser.new_context(viewport={'width': 1440, 'height': 1000})
    try:
        page = context.new_page()
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        script = '(' + observer + ')(); (' + OBSERVE + ')();'
        page.add_init_script(script + (' delete window.Worker;' if disable else ''))
        page.goto(url)
        page.wait_for_function('() => window.VibeMolTesting && window.VibeMolCommands')
        page.locator('#fileInput').set_input_files(FIXTURES / filename)
        row(page, 0).wait_for(state='visible')
        check('lazy load', builds(page), [])
        yield page
        check('page and worker errors', errors + page.evaluate('gridProbe.errors'), [])
        check('no outstanding replies', page.evaluate('gridProbe.held.length'), 0)
    finally:
        context.close()


def row(page, index):
    return page.locator(f'#moldenInspectorBody tr[data-row-index="{index}"]')


def builds(page):
    return page.evaluate('() => __moldenGridBuilds.map(b => b.index)')


def worker_count(page):
    return page.evaluate('gridProbe.workers.length')


def visible_indices(page):
    return page.evaluate("""() => VibeMolTesting.getSceneGraphSnapshot().scenes.flatMap(s=>s.layers)
        .filter(l=>l.kind==='cube').flatMap((l,i)=>l.effectiveVisible ? [i+1] : [])""")


def visible(page, index):
    page.wait_for_function("""i => {
      const state = VibeMolTesting.getSceneGraphSnapshot();
      const layers = state.scenes.flatMap(s => s.layers).filter(l => l.kind === 'cube');
      const drawn = VibeMolTesting.getSurfaceMaterialSnapshot().filter(m => m.visible);
      return layers[i].id === state.activeLayerId && layers[i].effectiveVisible
        && layers.filter(l => l.effectiveVisible).length === 1
        && drawn.some(m => m.sceneLayerId === layers[i].id)
        && !document.querySelector('#moldenInspectorBody .vm-list-popover__row--pending');
    }""", arg=index)
    check('visible row', visible_indices(page), [index + 1])


def reply(page, index):
    page.wait_for_function('() => gridProbe.held.length || gridProbe.errors.length')
    state = page.evaluate('''() => {
        const {workers, posted, replies, errors} = gridProbe;
        return {workers, posted, replies, errors};
    }''')
    marker('molden-grid', **state)
    assert not state['errors'] and len(state['workers']) == 1 and state['posted']
    assert len(state['posted']) == len(state['replies'])
    post = state['posted'][-1]
    check('posted row', post['row'], index)
    nx, ny, nz = post['shape']
    check('reply', state['replies'][-1], dict(id=post['id'], float=True, length=nx * ny * nz))
    check('pending row', page.locator(PENDING).get_attribute('data-row-index'), str(index))
    return post['shape']


def deliver(page):
    return page.evaluate('() => gridProbe.held.shift()()')


def run_molden_grid_cases(browser, url, observer):
    started = time.monotonic()
    load = os.getloadavg()[0]
    with workspace(browser, url, observer) as page:
        row(page, 0).click()
        check('default lattice', reply(page, 0), [54, 50, 38])
        check('still pending before publication', builds(page), [])
        worker_hash = deliver(page)
        visible(page, 0)
        check('one worker build', builds(page), [0])
        check('no main-thread evaluation', page.evaluate('gridProbe.synchronous.length'), 0)

        row(page, 1).click()
        row(page, 2).click()
        row(page, 3).click()
        check('one in flight', page.evaluate('gridProbe.posted.map(x=>x.row)'), [0, 1])
        page.wait_for_function('() => gridProbe.held.length === 1')
        deliver(page)
        reply(page, 3)
        check('last queued wins', page.evaluate('gridProbe.posted.map(x=>x.row)'), [0, 1, 3])
        check('superseded grid only cached', builds(page), [0, 1])
        check('superseded row never activated', visible_indices(page), [1])
        deliver(page)
        visible(page, 3)
        row(page, 1).click()
        visible(page, 1)
        check('cache hit', builds(page), [0, 1, 3])
        check('no second post on hit', page.evaluate('gridProbe.posted.length'), 3)

        step = page.locator('#moldenGridStep')
        step.fill('0.20')
        step.press('Enter')
        fine = reply(page, 1)
        deliver(page)
        visible(page, 1)
        configured = run(page, 'orbitals.configureGrid', {'spacing': 0.20})
        check('fine grid', [configured['spacing'], configured['grid']], [0.20, fine])
        assert configured['points'] == fine[0] * fine[1] * fine[2] > 360000, configured
        row(page, 2).click()
        reply(page, 2)
        before = builds(page)
        run(page, 'session.clear')
        deliver(page)
        page.evaluate('() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        check('clear discards late grid', builds(page), before)
        check('clear leaves no scene', page.evaluate('VibeMolTesting.getSceneGraphSnapshot().scenes.length'), 0)
        check('clear leaves no surface', page.evaluate('VibeMolTesting.getSurfaceMaterialSnapshot().filter(m=>m.visible).length'), 0)
        check('only worker evaluations', page.evaluate('gridProbe.synchronous.length'), 0)

    with workspace(browser, url, observer) as page:
        run(page, 'orbitals.show', {'indices': [1]})
        visible(page, 0)
        check('command synchronous', worker_count(page), 0)
        check('command bytes vs worker reply', page.evaluate('() => Promise.all(gridProbe.synchronous)'), [worker_hash])

    with workspace(browser, url, observer, disable=True) as page:
        check('worker unavailable', page.evaluate('typeof window.Worker'), 'undefined')
        row(page, 0).click()
        visible(page, 0)
        check('no worker constructed', worker_count(page), 0)
        check('fallback bytes vs worker reply', page.evaluate('() => Promise.all(gridProbe.synchronous)'), [worker_hash])

    with workspace(browser, url, observer, WATER) as page:
        row(page, 0).click()
        visible(page, 0)
        check('water builds', builds(page), [0])
        check('water stays synchronous', worker_count(page), 0)
    marker('molden-grid-completion', workerSha256=worker_hash, load=[load, os.getloadavg()[0]],
           wallTimeSeconds=round(time.monotonic() - started, 3))
