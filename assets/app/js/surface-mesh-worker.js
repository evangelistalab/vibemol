// All three scripts must come from the same release as this worker.
for (const path of ['../../vendor/js/isosurface.bundle.js', './element-utils.js', './volume-geometry.js']) {
  const url = new URL(path, self.location.href);
  url.search = self.location.search;
  importScripts(url.href);
}

self.onmessage = ({ data: { id, grid, level } }) => {
  const [, ny, nz] = grid.nxyz;
  grid.idx = (i, j, k) => (i * ny + j) * nz + k;
  const { positions, normals, indices } = self.computeIsosurfaceArrays(grid, level);
  self.postMessage({ id, positions, normals, indices }, [positions.buffer, normals.buffer, indices.buffer]);
};
