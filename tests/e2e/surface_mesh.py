"""Check real mesh transfers and the geometry the renderer consumes."""
from base64 import b64decode
from contextlib import contextmanager
import os
import time

from molden_grid import FIXTURES, LATTICE, PENDING, WATER, marker, row, run, visible

OBSERVE = """() => {
  const probe = window.meshProbe = {workers: [], posted: [], replies: [], errors: [], draws: [],
    comparisons: [], outstanding: 0, peak: 0, held: [], hold: false, throws: 0};
  const arrays = g => [g.attributes.position.array, g.attributes.normal.array, g.index.array];
  const digest = async a => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', a)),
    x => x.toString(16).padStart(2, '0')).join('');
  let geometry, api;
  Object.defineProperty(window, 'VibeMolVolumeGeometry', {configurable:true, get:()=>api, set:original=>{
    geometry = original;
    api = Object.freeze({...original, makeIsosurface(vol, level, prepared) {
      const g = original.makeIsosurface(vol, level, prepared);
      probe.draws.push({level, id:prepared?.id ?? null, from: !prepared ? 'main' : prepared.id ? 'worker' : 'reused'});
      return g;
    }});
  }});
  const pending = new Map();
  window.Worker = class extends Worker {
    constructor(url, ...args) {
      super(url, ...args);
      if (!String(url).includes('surface-mesh-worker.js')) return;
      probe.workers.push(String(url));
      for (const type of ['error','messageerror']) this.addEventListener(type, e=>probe.errors.push([type,e.message]));
      this.postMessage = (msg, transfer) => {
        if (probe.failPost) { probe.throws++; throw new Error('mesh post blocked'); }
        const {id, grid, level} = structuredClone(msg);
        super.postMessage(msg, transfer);
        probe.peak = Math.max(probe.peak, ++probe.outstanding);
        probe.posted.push({id, level, count:grid.data.length});
        pending.set(id, grid);
      };
      this.addEventListener('message', event => {
        const {id, positions, normals, indices} = event.data;
        const grid = pending.get(id);
        pending.delete(id);
        const [, ny, nz] = grid.nxyz;
        grid.idx = (i,j,k) => (i*ny+j)*nz+k;
        const {level} = probe.posted.find(post => post.id === id);
        const g = geometry.makeIsosurface(grid, level);
        const expected = Promise.all(arrays(g).map(digest));
        const actual = Promise.all([positions,normals,indices].map(digest));
        probe.comparisons.push(Promise.all([expected,actual]));
        g.dispose();
        probe.replies.push({id, valid: positions instanceof Float32Array && normals instanceof Float32Array
          && indices instanceof Uint32Array && positions.length === normals.length && positions.length > 0
          && positions.length % 3 === 0 && indices.length > 0 && indices.length % 3 === 0
          && indices.every(i=>i<positions.length/3)});
        if (probe.hold) {
          event.stopImmediatePropagation();
          probe.held.push(()=>{ probe.outstanding--; this.onmessage(event); });
        } else probe.outstanding--;
      });
    }
  };
}"""


@contextmanager
def workspace(browser, url, filename=LATTICE, *, disable=False):
    ctx = browser.new_context(viewport={'width': 1440, 'height': 1000})
    try:
        p = ctx.new_page()
        errors = []
        p.on('pageerror', lambda e: errors.append(str(e)))
        p.add_init_script('(' + OBSERVE + ')();' + ('delete window.Worker;' if disable else ''))
        p.goto(url)
        p.wait_for_function('() => window.VibeMolCommands && window.VibeMolTesting')
        p.locator('#fileInput').set_input_files(FIXTURES / filename)
        row(p, 0).wait_for(state='visible')
        config = run(p, 'orbitals.configureGrid', {'spacing': 0.20})
        assert (config['points'] >= 250000) == (filename == LATTICE), config
        yield p
        data = p.evaluate('async () => ({...meshProbe, comparisons:await Promise.all(meshProbe.comparisons)})')
        marker('surface-mesh', **data, pageErrors=errors)
        assert not errors and not data['errors'] and not data['held']
        assert [r['id'] for r in data['replies']] == [r['id'] for r in data['posted']]
        assert data['peak'] <= 1 and data['outstanding'] == 0, data
        assert all(r['valid'] for r in data['replies'])
        for expected, actual in data['comparisons']:
            assert expected == actual, (expected, actual)
    finally:
        ctx.close()


def sources(draws):
    return {d['from'] for d in draws}


def change_iso(p, value):
    p.locator('#iso').evaluate("""(e, v) => {
        if(e.disabled) throw Error('manual iso disabled');
        e.value = v;
        e.dispatchEvent(new Event('input', {bubbles:true}));
    }""", value)


def run_surface_mesh_cases(browser, url):
    start, load = time.monotonic(), os.getloadavg()[0]
    marker('surface-mesh-start', load=load)
    with workspace(browser, url) as p:
        row(p, 0).click()
        visible(p, 0)
        draws = p.evaluate('meshProbe.draws')
        assert draws and sources(draws) == {'worker'}, draws
        p.evaluate('meshProbe.hold=true')
        row(p, 1).click()
        p.wait_for_function('meshProbe.held.length === 1')
        assert p.locator(PENDING).count() == 1
        assert p.evaluate('VibeMolTesting.getSurfaceMaterialSnapshot().some(m=>m.visible)')
        assert p.evaluate('meshProbe.draws') == draws
        p.evaluate('meshProbe.hold=false; meshProbe.held.shift()()')
        visible(p, 1)
        p.evaluate('meshProbe.draws=[]; meshProbe.hold=true')
        change_iso(p, 0.031)
        p.wait_for_function('meshProbe.held.length === 1')
        for iso in (0.032, 0.033, 0.034):
            change_iso(p, iso)
        assert p.evaluate('meshProbe.outstanding') == 1
        assert p.evaluate('meshProbe.draws') == []
        p.evaluate('meshProbe.hold=false; meshProbe.held.shift()()')
        p.wait_for_function('meshProbe.draws.length >= 4')
        draws = p.evaluate('meshProbe.draws')
        assert [d['level'] for d in draws] == [0.031, -0.031, 0.034, -0.034], draws
        assert sources(draws) == {'worker'}, draws
        assert p.evaluate('meshProbe.workers.length') == 1

        # A snapshot cannot wait for the worker. Deliver the stale reply
        # afterwards and ensure it cannot replace the synchronous geometry.
        p.evaluate('meshProbe.draws=[]; meshProbe.hold=true')
        change_iso(p, 0.033)
        p.wait_for_function('meshProbe.held.length === 1')
        image = run(p, 'view.snapshot', {'width':384, 'height':320})
        assert b64decode(image['dataBase64']).startswith(b'\x89PNG\r\n\x1a\n')
        synchronous = p.evaluate('meshProbe.draws')
        assert synchronous and all(abs(d['level']) == 0.033 and d['from'] == 'main' for d in synchronous), synchronous
        p.evaluate('meshProbe.held.shift()()')
        assert p.evaluate('meshProbe.draws') == synchronous

        # Selection cancels both the held batch and its queued edit.
        p.evaluate('meshProbe.draws=[]; meshProbe.hold=true')
        change_iso(p, 0.035)
        p.wait_for_function('meshProbe.held.length === 1')
        change_iso(p, 0.036)
        row(p, 0).click()
        p.wait_for_function("document.querySelector('#moldenInspectorBody .vm-list-popover__row--pending')")
        p.evaluate('meshProbe.hold=false; meshProbe.held.shift()()')
        visible(p, 0)
        draws = p.evaluate('meshProbe.draws')
        assert [d['level'] for d in draws] == [0.02, -0.02], draws
        assert sources(draws) == {'worker'}, draws

    with workspace(browser, url) as p:
        shown = run(p, 'orbitals.show', {'indices': [1, 2, 3]})
        assert shown['visibleIndices'] == [1, 2, 3], shown
        before = p.evaluate('meshProbe.draws.splice(0)')
        assert len(before) == 6 and sources(before) == {'main'}, before

        # Only the edited surface is built again. The other two keep their arrays.
        change_iso(p, 0.031)
        p.wait_for_function('meshProbe.draws.length >= 6')
        draws = p.evaluate('meshProbe.draws.splice(0)')
        assert sorted((abs(d['level']), d['from']) for d in draws) == [(0.02, 'reused')]*4 + [(0.031, 'worker')]*2, draws
        assert [d['id'] for d in draws if d['id']] == p.evaluate('meshProbe.posted.map(post=>post.id)')

        # A repeated value, such as the change event after a drag, builds nothing.
        change_iso(p, 0.031)
        draws = p.evaluate('meshProbe.draws.splice(0)')
        assert len(draws) == 6 and sources(draws) == {'reused'}, draws

        # The same three surfaces built on the main thread give the same picture.
        size = {'width': 384, 'height': 320}
        reused = run(p, 'view.snapshot', size)
        surface = next(s for s in run(p, 'surfaces.list')['surfaces'] if s['visible'])
        for shown in (False, True):
            run(p, 'surfaces.configure', {'id': surface['id'], 'visible': shown})
        draws = p.evaluate('meshProbe.draws')
        assert len(draws) == 10 and sources(draws) == {'main'}, draws
        assert run(p, 'view.snapshot', size)['dataBase64'] == reused['dataBase64']

    with workspace(browser, url, WATER) as p:
        row(p, 0).click()
        visible(p, 0)
        assert p.evaluate('meshProbe.posted') == []

    with workspace(browser, url) as p:
        run(p, 'orbitals.show', {'indices': [1]})
        visible(p, 0)
        image = run(p, 'view.snapshot', {'width':384, 'height':320})
        assert b64decode(image['dataBase64']).startswith(b'\x89PNG\r\n\x1a\n')
        assert p.evaluate('meshProbe.posted') == []

    for disable in (True, False):
        with workspace(browser, url, disable=disable) as p:
            if not disable:
                p.evaluate('meshProbe.failPost=true')
            row(p, 0).click()
            visible(p, 0)
            assert p.evaluate('meshProbe.throws') == int(not disable)
            assert sources(p.evaluate('meshProbe.draws')) == {'main'}
    marker('surface-mesh-completion', seconds=time.monotonic()-start, load=[load,os.getloadavg()[0]])
