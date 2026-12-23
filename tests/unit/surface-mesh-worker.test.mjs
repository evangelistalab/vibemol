import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
import { loadGlobalModules } from './load-global-module.mjs';

const root = new URL('../../', import.meta.url);
const files = ['assets/vendor/js/isosurface.bundle.js', 'assets/app/js/element-utils.js', 'assets/app/js/volume-geometry.js'];

test('worker transfers identical position, normal and index buffers without a DOM or THREE', () => {
  const page = loadGlobalModules(files, { globals: { THREE: {
    BufferAttribute: class { constructor(array) { this.array = array; } },
    BufferGeometry: class {
      setAttribute(name, attr) { this[name] = attr.array; }
      setIndex(attr) { this.index = attr.array; }
    },
  } } });
  const location = new URL('assets/app/js/surface-mesh-worker.js?v=test', root);
  const imports = [];
  let reply;
  const worker = vm.createContext({ URL, location,
    importScripts(href) {
      const url = new URL(href);
      imports.push(href);
      vm.runInContext(readFileSync(url, 'utf8'), worker);
    },
    postMessage(message, transfer) {
      assert.deepEqual([...transfer], [message.positions.buffer, message.normals.buffer, message.indices.buffer]);
      reply = structuredClone(message, { transfer });
    },
  });
  worker.self = worker;
  vm.runInContext(readFileSync(location, 'utf8'), worker);
  assert.deepEqual(imports, files.map(path => new URL(path + '?v=test', root).href));
  const grid = { nxyz: [4, 5, 6], axes: [[1, 0, 0], [0, 1.1, 0], [0, 0.1, 1]],
    origin: [-1, 0, 2], data: Float32Array.from({ length: 120 }, (_, i) => Math.sin(i)) };
  for (const level of [0.2, -0.2]) {
    const original = page.VibeMolVolumeGeometry.makeIsosurface({ ...grid, idx: (i, j, k) => i * 30 + j * 6 + k }, level);
    worker.onmessage({ data: { id: level, grid: structuredClone(grid), level } });
    assert.equal(reply.id, level);
    assert.ok(reply.indices.length > 0);
    for (const [name, attr] of [['positions', 'position'], ['normals', 'normal'], ['indices', 'index']]) {
      assert.deepEqual(Buffer.from(reply[name].buffer), Buffer.from(original[attr].buffer), name);
    }
  }
});
