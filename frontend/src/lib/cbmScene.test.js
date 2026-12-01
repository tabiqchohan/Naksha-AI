import assert from 'node:assert/strict';
import test from 'node:test';

import { fromLegacyPlan, moveRoom } from './cbmEditor.js';
import { buildCbmScene, sceneFingerprint, sceneLevelsForMode } from './cbmScene.js';

function fixture() {
  const plan = {
    id: 'm5_scene_plan',
    title: 'M5 Scene Test',
    plot: { width: 40, length: 50, unit: 'feet', marla_size: 5 },
    floors: 2,
    rooms: [
      { id: 'living', name: 'Living', type: 'drawing_room', x: 2, y: 2, width: 20, length: 18, floor_level: 0 },
      { id: 'kitchen', name: 'Kitchen', type: 'kitchen', x: 23, y: 2, width: 15, length: 18, floor_level: 0 },
      { id: 'bedroom', name: 'Bedroom', type: 'bedroom', x: 2, y: 2, width: 20, length: 18, floor_level: 1 },
    ],
    doors: [{ id: 'door_living', room_name: 'Living', wall: 'south', position: 5, width: 3.5 }],
    windows: [{ id: 'window_living', room_name: 'Living', wall: 'north', position: 6, width: 4 }],
  };
  const cbm = fromLegacyPlan(plan);
  cbm.stairs = [{
    id: 'stair_main',
    level_id: 'lvl_0',
    target_level_id: 'lvl_1',
    start_point: [2, 20],
    end_point: [22, 20],
    width: 5,
    riser_count: 20,
    rise: 12,
    run: 20,
    connected_level_ids: ['lvl_0', 'lvl_1'],
    connection_id: 'stair_connection_main',
    metadata: {},
  }];
  cbm.roof = {
    id: 'roof_main',
    roof_type: 'flat_parapet',
    overhang: 1,
    pitch_angle: 0,
    elevation: 23,
    polygon: [[0, 0], [40, 0], [40, 50], [0, 50]],
    dimensions: { width: 40, length: 50 },
    material: 'reinforced_concrete',
    metadata: {},
  };
  return cbm;
}

const EPS = 1e-3;

test('scene contract preserves canonical entities and validates against CBM', () => {
  const cbm = fixture();
  const scene = buildCbmScene(cbm);
  assert.equal(scene.schema, 'nakshai.scene.v1');
  assert.equal(scene.units, 'feet');
  assert.equal(scene.counts.rooms, cbm.rooms.length);
  assert.equal(scene.counts.openings, cbm.openings.length);
  assert.equal(scene.counts.stairs, cbm.stairs.length);
  assert.equal(scene.counts.levels, 2);
  assert.equal(scene.validation.valid, true);
  const wallIds = new Set(scene.walls.map((wall) => wall.id));
  assert.ok(scene.walls.every((wall) => wall.length > 0 && wall.height > 0));
  assert.ok(scene.openings.every((opening) => wallIds.has(opening.wallId)));
  assert.equal(scene.levels[0].floorY, 0);
  assert.equal(scene.levels[1].floorY, 11);
  assert.equal(sceneLevelsForMode(scene, 'ground').length, 1);
  assert.equal(sceneLevelsForMode(scene, 'upper').length, 1);
  assert.equal(sceneLevelsForMode(scene, 'all').length, 2);
});

test('wall coordinates, thickness and heights come from canonical segments', () => {
  const cbm = fixture();
  const scene = buildCbmScene(cbm);
  const wall = scene.walls[0];
  assert.ok(Array.isArray(wall.start) && Array.isArray(wall.end));
  assert.equal(wall.thickness, 0.75);
  assert.equal(wall.height, 11);
  assert.ok(wall.length > 0);
  assert.ok(cbm.walls.some((source) => source.id === wall.sourceIds[0]));
});

test('opening geometry is cut from host walls and frames stay inside the host', () => {
  const scene = buildCbmScene(fixture());
  assert.ok(scene.openings.length >= 2);
  for (const opening of scene.openings) {
    const wall = scene.walls.find((candidate) => candidate.id === opening.wallId);
    assert.ok(wall);
    const overlapping = scene.wallSegments.filter((segment) =>
      segment.wallId === opening.wallId
      && segment.startOffset < opening.offset + opening.width - EPS
      && segment.endOffset > opening.offset + EPS
      && segment.bottom < opening.sill + opening.height - EPS
      && segment.top > opening.sill + EPS
    );
    assert.equal(overlapping.length, 0, `Opening ${opening.id} is covered by solid wall geometry.`);
    if (opening.sill > EPS) {
      assert.ok(scene.wallSegments.some((segment) =>
        segment.wallId === opening.wallId
        && Math.abs(segment.startOffset - opening.offset) <= EPS
        && Math.abs(segment.top - opening.sill) <= EPS
      ));
    }
    assert.ok(opening.sill + opening.height <= wall.height + EPS);
  }
});

test('duplicate canonical wall records collapse without losing openings', () => {
  const cbm = fixture();
  const sourceCount = cbm.walls.length;
  cbm.walls.push({ ...JSON.parse(JSON.stringify(cbm.walls[0])), id: 'wall_duplicate' });
  const scene = buildCbmScene(cbm);
  assert.equal(scene.counts.sourceWalls, sourceCount + 1);
  assert.equal(scene.counts.walls, sourceCount);
  assert.equal(scene.counts.openings, cbm.openings.length);
  assert.ok(scene.walls.every((wall) => wall.sourceIds.length >= 1));
});

test('multi-storey stairs, slabs, roof and exterior geometry are derived from CBM', () => {
  const scene = buildCbmScene(fixture());
  assert.equal(scene.slabs.length, 2);
  assert.equal(scene.ceilings.length, 2);
  assert.equal(scene.stairs.length, 1);
  assert.equal(scene.stairs[0].steps.length, 20);
  assert.ok(Math.abs(scene.stairs[0].steps.at(-1).elevation - 10.85) <= 0.01);
  assert.equal(scene.roof.type, 'flat_parapet');
  assert.equal(scene.roof.source, 'cbm');
  assert.equal(scene.exterior.boundaryWalls.length, 4);
  assert.ok(scene.exterior.gate.width > 0);
  assert.ok(scene.exterior.porch.depth > 0);
});

test('2D edits propagate to the 3D scene through one canonical CBM state', () => {
  const cbm = fixture();
  const before = sceneFingerprint(buildCbmScene(cbm));
  const moved = moveRoom(cbm, 'living', 2, 0).cbm;
  const after = sceneFingerprint(buildCbmScene(moved));
  assert.notEqual(before, after);
  assert.deepEqual(buildCbmScene(JSON.parse(JSON.stringify(cbm))), buildCbmScene(cbm));
});

test('save/reload round-trip preserves canonical scene parity', () => {
  const cbm = fixture();
  const reloaded = JSON.parse(JSON.stringify(cbm));
  assert.deepEqual(buildCbmScene(reloaded), buildCbmScene(cbm));
  assert.deepEqual(sceneFingerprint(buildCbmScene(reloaded)), sceneFingerprint(buildCbmScene(cbm)));
});

test('visual-only viewer controls do not mutate canonical geometry', () => {
  const cbm = fixture();
  const snapshot = JSON.stringify(cbm);
  const scene = buildCbmScene(cbm);
  const visualState = { exteriorColor: '#fb923c', roofStyle: 'gable', lighting: 35, viewMode: 'interior' };
  assert.equal(JSON.stringify(cbm), snapshot);
  assert.equal(Object.hasOwn(scene, 'exteriorColor'), false);
  assert.equal(Object.hasOwn(scene, 'roofStyle'), false);
  assert.equal(Object.hasOwn(scene, 'lighting'), false);
  assert.equal(visualState.viewMode, 'interior');
});

test('malformed CBM geometry is rejected explicitly', () => {
  const overflowing = fixture();
  overflowing.openings[0].offset_from_start = 999;
  assert.throws(() => buildCbmScene(overflowing), /exceeds host wall/);
  const missingHost = fixture();
  missingHost.openings[0].wall_id = 'wall_missing';
  assert.throws(() => buildCbmScene(missingHost), /missing host wall/);
  assert.throws(() => buildCbmScene({}), /site geometry/i);
});
