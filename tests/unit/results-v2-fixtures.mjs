import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const corpus = new URL('../fixtures/results/v2/', import.meta.url);
export const read = file => JSON.parse(readFileSync(new URL(file, corpus), 'utf8'));

function arrayIndex(token, length, append = false) {
  if (token === '-' && append) return length;
  assert.match(token, /^(0|[1-9][0-9]*)$/);
  const index = Number(token);
  assert.ok(index < length || (append && index === length), { index, length });
  return index;
}

export function caseDocument(input) {
  assert.notEqual(Object.hasOwn(input, 'document'), Object.hasOwn(input, 'base'));
  let document = Object.hasOwn(input, 'document') ? input.document : read(input.base);
  for (const { op, path, value } of input.patch) {
    assert.ok(['add', 'replace', 'remove'].includes(op));
    if (path === '' && op !== 'remove') {
      document = value;
      continue;
    }
    assert.ok(path.startsWith('/'));
    const fields = path.slice(1).split('/').map(token => token.replace(/~1/g, '/').replace(/~0/g, '~'));
    const last = fields.pop();
    const parent = fields.reduce((owner, field) => Array.isArray(owner)
      ? owner[arrayIndex(field, owner.length)] : owner[field], document);
    if (Array.isArray(parent)) {
      const index = arrayIndex(last, parent.length, op === 'add');
      if (op === 'add') parent.splice(index, 0, value);
      else if (op === 'remove') parent.splice(index, 1);
      else parent[index] = value;
    } else if (op === 'remove') {
      assert.ok(Object.hasOwn(parent, last));
      delete parent[last];
    } else {
      if (op === 'replace') assert.ok(Object.hasOwn(parent, last));
      Object.defineProperty(parent, last, { value, configurable: true, writable: true, enumerable: true });
    }
  }
  return document;
}
