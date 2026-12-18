// Match the page's evaluator version. Only the newly computed array is transferred.
const gridUrl = new URL('./molden-grid.js', self.location.href);
gridUrl.search = self.location.search;
importScripts(gridUrl.href);

self.onmessage = ({ data: { id, inputs } }) => {
  const data = self.VibeMolMoldenGrid.evaluate(inputs);
  self.postMessage({ id, data }, [data.buffer]);
};
