import assert from 'node:assert/strict';
import test from 'node:test';

import { disposeObject3D } from './threeDisposal.js';

test('disposeObject3D releases geometries, materials and material textures', () => {
  const calls = [];
  const makeDisposable = (label) => ({ dispose: () => calls.push(label) });
  const root = {
    traverse(callback) {
      callback({
        geometry: makeDisposable('geometry'),
        material: {
          map: makeDisposable('map'),
          dispose: () => calls.push('material'),
        },
      });
      callback({
        material: [makeDisposable('material_a'), makeDisposable('material_b')],
      });
    },
  };
  disposeObject3D(root);
  assert.deepEqual(calls, ['geometry', 'map', 'material', 'material_a', 'material_b']);
});

test('disposeObject3D tolerates missing roots and empty objects', () => {
  assert.doesNotThrow(() => disposeObject3D(null));
  assert.doesNotThrow(() => disposeObject3D({ traverse: (callback) => callback({}) }));
});
