import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { loadGlobalModules, REPO_ROOT } from './load-global-module.mjs';

const context = loadGlobalModules(['assets/app/js/parsers.js', 'assets/app/js/autoiso.js'], { globals: { addEventListener() {} } });
const PHASE_MODES = ['alphaPhase', 'betaPhase', 'alphaBetaPhase', 'totalBloch'];
const auto = context.VibeMolAutoIso.createAutoIsoController({
  isPhaseLikeComponent: mode => PHASE_MODES.includes(mode), targetFraction: 0.85, histogramBins: 512, maxSamples: 650000,
});
const quantity = (vol, isOrbital) => auto.getGridProfile(vol, 'alphaRe', isOrbital).quantity;
const isoAt = (vol, percent, isOrbital) => auto.getEnclosingIso(vol, 'alphaRe', percent, isOrbital);
const enclosed = (vol, iso, isOrbital) => auto.getEnclosedPercent(vol, 'alphaRe', iso, isOrbital);
const near = (actual, expected, tolerance, label) => assert.ok(Math.abs(actual - expected) <= tolerance, `${label}: ${actual}, expected ${expected} +- ${tolerance}`);

// Model densities: terms n z^3/pi exp(-2 z r), with r in bohr.
const BOHR = 0.529177210903;
const TERMS = { 1: [[1, 1.2]], 6: [[2, 5.7], [4, 1.6]], 8: [[2, 7.7], [6, 2.2]], 28: [[2, 27.7], [8, 11.8], [8, 5.2], [10, 2.6]] };
const atom = (Z, x, y, z) => ({ Z, x, y, z });
const corners = [[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]];
const WATER = [atom(8, 0, 0, 0.221665), atom(1, 0, 1.430901, -0.886659), atom(1, 0, -1.430901, -0.886659)];
const NICO4 = [atom(28, 0, 0, 0), ...corners.map(v => atom(6, ...v.map(x => 2.005321 * x))), ...corners.map(v => atom(8, ...v.map(x => 3.250189 * x)))];
const HYDROGEN = [atom(1, 0, 0, 0)];

// Sample f on a cubic grid that reaches 4 A beyond the atoms. A shift of 0 puts
// the first atom on a grid point, 0.5 between points.
function sample(atoms, spacing, shift, f, padding = 4) {
  const h = spacing / BOHR, origin = [], nxyz = [];
  for (const axis of ['x', 'y', 'z']) {
    const first = atoms[0][axis], positions = atoms.map(a => a[axis]);
    const low = Math.floor((Math.min(...positions) - first - padding / BOHR) / h);
    const high = Math.ceil((Math.max(...positions) - first + padding / BOHR) / h);
    origin.push(first + (low + shift) * h);
    nxyz.push(high - low + 1);
  }
  const [nx, ny, nz] = nxyz, data = new Float32Array(nx * ny * nz);
  const idx = (i, j, k) => (i * ny + j) * nz + k;
  for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) for (let k = 0; k < nz; k++) {
    data[idx(i, j, k)] = f(origin[0] + i * h, origin[1] + j * h, origin[2] + k * h);
  }
  return { atoms, units: 'bohr', origin, axes: [[h, 0, 0], [0, h, 0], [0, 0, h]], nxyz, data, idx };
}
const density = atoms => (x, y, z) => atoms.reduce((sum, a) => {
  const r = Math.hypot(x - a.x, y - a.y, z - a.z);
  return TERMS[a.Z].reduce((s, [n, zeta]) => s + n * zeta ** 3 / Math.PI * Math.exp(-2 * zeta * r), sum);
}, 0);
const orbital1s = (x, y, z) => Math.exp(-Math.hypot(x, y, z)) / Math.sqrt(Math.PI);
const orbital2p = (x, y, z) => z * Math.exp(-Math.hypot(x, y, z) / 2) / Math.sqrt(32 * Math.PI);
const edit = (vol, f) => ({ ...vol, data: vol.data.map(f) });

test('orbital isovalues at 85% keep the exact 0.13 numbers', () => {
  const recorded = JSON.parse(fs.readFileSync(new URL('./fixtures/autoiso-0.13.json', import.meta.url)));
  const read = file => fs.readFileSync(path.join(REPO_ROOT, file), 'utf8');
  const cubes = Object.entries(recorded.cubes);
  assert.equal(cubes.length, 11);
  for (const [file, iso] of cubes) {
    const vol = context.VibeMolParsers.parseCube(read(file));
    assert.equal(quantity(vol), 'orbital', file);
    assert.equal(isoAt(vol, 85), iso, file);
  }
  const [plus, minus] = recorded.difference.files.map(file => context.VibeMolParsers.parseCube(read(file)));
  const difference = edit(plus, (value, i) => value - minus.data[i]);
  assert.equal(quantity(difference), 'signed');
  assert.equal(isoAt(difference, 85), recorded.difference.iso);
  const spinor = context.VibeMolParsers.parseTwoComponentCube(read(recorded.spinor.file));
  assert.deepEqual(Object.keys(recorded.spinor.isovalues), ['alphaRe', ...PHASE_MODES]);
  for (const [mode, iso] of Object.entries(recorded.spinor.isovalues)) {
    assert.equal(auto.getEnclosingIso(spinor, mode, 85), iso, mode);
    assert.equal(auto.getGridProfile(spinor, mode).quantity, 'orbital');
  }
});

test('an orbital surface encloses the requested share of the electron', () => {
  const vol = sample(HYDROGEN, 0.15, 0.5, orbital1s, 6);
  for (const percent of [50, 85, 95]) {
    // The sphere r = -ln(iso sqrt(pi)) holds 1 - exp(-2r)(1 + 2r + 2r^2).
    const r = -Math.log(isoAt(vol, percent) * Math.sqrt(Math.PI));
    near(100 * (1 - Math.exp(-2 * r) * (1 + 2 * r + 2 * r * r)), percent, 1, `1s at ${percent}%`);
  }
});

const grids = [['water', WATER, 0], ['water', WATER, 0.5], ['Ni(CO)4', NICO4, 0], ['Ni(CO)4', NICO4, 0.5]]
  .map(([name, atoms, shift]) => ({ name, label: `${name}, shift ${shift}`, vol: sample(atoms, 0.2, shift, density(atoms)) }));
const EXACT_ISO = { water: [0.07712, 0.039635, 0.013898, 0.0038485], 'Ni(CO)4': [0.29305, 0.16284, 0.061966, 0.019003] };
const EXACT_SHARE = { water: [98.8, 96.1, 88.4, 74.4], 'Ni(CO)4': [99.7, 98.9, 95.7, 88.5] };

test('density isovalues match the exact ones, also with a nucleus on a grid point', () => {
  for (const { name, label, vol } of grids) {
    assert.equal(quantity(vol), 'density', label);
    [85, 90, 95, 98].forEach((percent, i) => {
      const exact = EXACT_ISO[name][i];
      near(isoAt(vol, percent), exact, (percent < 95 ? 0.15 : 0.05) * exact, `${label} at ${percent}%`);
    });
  }
});

test('the share at a hand-set isovalue matches the exact one', () => {
  for (const { name, label, vol } of grids) {
    [0.002, 0.01, 0.05, 0.2].forEach((iso, i) => near(enclosed(vol, iso), EXACT_SHARE[name][i], 1, `${label} at ${iso}`));
    near(enclosed(vol, isoAt(vol, 95)), 95, 1e-9, label);
  }
  for (const shift of [0, 0.5]) {
    const vol = sample(HYDROGEN, 0.2, shift, orbital1s);
    [[0.01, 98.7], [0.02, 96.2], [0.05, 86.2], [0.1, 67.2]].forEach(([iso, share]) =>
      near(enclosed(vol, iso), share, iso < 0.1 ? 1 : 2, `1s shift ${shift} at ${iso}`));
    near(enclosed(vol, isoAt(vol, 95)), 95, 1, '1s round trip');
  }
});

test('the share runs from 100 at zero to 0 above the maximum and never rises', () => {
  for (const vol of [grids[0].vol, sample(HYDROGEN, 0.3, 0.5, orbital1s)]) {
    const max = Math.max(...vol.data);
    assert.equal(enclosed(vol, 0), 100);
    assert.equal(enclosed(vol, max * 1.0001), 0);
    const shares = Array.from({ length: 200 }, (_, i) => enclosed(vol, max * 10 ** (-5 + i / 40)));
    assert.ok(shares.every((share, i) => share >= 0 && share <= 100 && (i === 0 || share <= shares[i - 1])));
  }
});

test('a density of only some electrons counts its own total', () => {
  // One doubly occupied orbital on the atoms of water holds two of ten electrons.
  const partial = edit(sample(WATER, 0.2, 0.5, (x, y, z) => orbital1s(x, y, z - WATER[0].z), 6), value => 2 * value * value);
  assert.equal(quantity(partial), 'density');
  near(auto.getGridProfile(partial, 'alphaRe').total, 2, 0.02, 'electrons');
  assert.equal(auto.getGridProfile(grids[2].vol, 'alphaRe').total, 84);
  near(auto.getGridProfile({ ...edit(partial, value => value), atoms: [] }, 'alphaRe').total, 2, 0.02, 'without atoms');
});

test('the numbers tell orbitals, densities and signed grids apart', () => {
  const nodeless = sample(HYDROGEN, 0.2, 0.5, orbital1s);
  assert.equal(quantity(nodeless), 'orbital');
  assert.equal(quantity(sample(HYDROGEN, 0.4, 0.5, orbital2p, 9)), 'orbital');
  const water = grids[1].vol;
  let index = 0;
  assert.equal(quantity(edit(water, value => (++index % 1000 ? value : -1e-8))), 'density');
  assert.equal(quantity(edit(water, (value, i) => (i % 2 ? value : -value))), 'signed');
  // A diffuse orbital cut off by its box is still an orbital when its file says so.
  const cut = sample(HYDROGEN, 0.2, 0.5, orbital2p, 1);
  assert.equal(quantity(cut), 'signed');
  assert.equal(quantity(cut, true), 'orbital');
  assert.equal(isoAt(cut, 70), isoAt(cut, 70, true));
});

test('grid units do not change what a surface encloses', () => {
  const { vol } = grids[1];
  const angstrom = { ...edit(vol, value => value), units: 'angstrom', axes: vol.axes.map(axis => axis.map(x => x * BOHR)) };
  near(isoAt(angstrom, 95), isoAt(vol, 95), 1e-9, 'isovalue');
});

test('one table per buffer and component serves every request', () => {
  const vol = sample(HYDROGEN, 0.3, 0.5, orbital1s);
  assert.equal(auto.getGridProfile(vol, 'alphaRe'), auto.getGridProfile({ ...vol }, 'alphaRe'));
  assert.notEqual(auto.getGridProfile(vol, 'alphaRe'), auto.getGridProfile({ ...vol, data: vol.data.slice() }, 'alphaRe'));
  // A spinor swaps its data array when another raw component is chosen.
  const spinor = { ...vol, isTwoComponent: true, alphaRe: vol.data, alphaIm: vol.data, betaRe: vol.data.map(x => x / 2), betaIm: vol.data };
  const first = isoAt(spinor, 85);
  near(isoAt({ ...spinor, data: spinor.betaRe }, 85), first / 2, 1e-7, 'half the amplitude');
});
