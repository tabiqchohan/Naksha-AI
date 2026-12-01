import assert from 'node:assert/strict';
import test from 'node:test';

import {
  canonicalizeWalls,
  commitHistory,
  createHistory,
  createOpening,
  createRoom,
  deleteRoom,
  fromLegacyPlan,
  moveRoom,
  moveWall,
  polygonBounds,
  redoHistory,
  resizeRoom,
  toLegacyPlan,
  undoHistory,
  updateOpening,
  updateRoom,
  updateSiteDimensions,
  validateCbmDraft,
  wallLength,
} from './cbmEditor.js';

function baseDraft() {
  return {
    id: 'editor_fixture',
    title: 'Editor Fixture',
    floors: 1,
    plot: { width: 50, length: 60 },
    rooms: [
      { id: 'room_living', name: 'Living Room', type: 'living_room', x: 5, y: 5, width: 20, length: 15, floor_level: 0 },
      { id: 'room_kitchen', name: 'Kitchen', type: 'kitchen', x: 25, y: 5, width: 15, length: 15, floor_level: 0 },
    ],
    doors: [{ id: 'door_1', room_name: 'Living Room', wall: 'north', position: 4, width: 3.5 }],
    windows: [{ id: 'window_1', room_name: 'Kitchen', wall: 'north', position: 4, width: 4 }],
  };
}

function assertValid(cbm) {
  const result = validateCbmDraft(cbm);
  assert.deepEqual(result.errors, []);
  assert.equal(result.is_valid, true);
}

test('legacy boundary adapter round-trips stable room identifiers and CBM geometry', () => {
  const cbm = fromLegacyPlan(baseDraft());
  assertValid(cbm);
  assert.equal(cbm.rooms.length, 2);
  assert.equal(cbm.openings.length, 2);

  const legacy = toLegacyPlan(cbm);
  assert.equal(legacy.rooms.length, 2);
  assert.equal(legacy.doors.length, 1);
  assert.equal(legacy.windows.length, 1);
  assert.deepEqual(legacy.rooms.map((room) => room.id).sort(), ['room_kitchen', 'room_living']);
  assert.equal(legacy.plot.width, 50);
  assert.equal(legacy.plot.length, 60);
});

test('room creation produces valid canonical walls and preserves existing rooms', () => {
  const cbm = fromLegacyPlan(baseDraft());
  const created = createRoom(cbm, { name: 'Bedroom', roomType: 'bedroom', width: 10, length: 10 });
  assertValid(created.cbm);
  assert.equal(created.cbm.rooms.length, 3);
  assert.equal(created.cbm.rooms[0].id, 'room_living');
  assert.equal(created.cbm.rooms.find((room) => room.id === created.roomId).metadata.editor_created, true);
});

test('room movement preserves room identity and rejects out-of-bound candidates through validation', () => {
  const cbm = fromLegacyPlan(baseDraft());
  const moved = moveRoom(cbm, 'room_living', 0, 1);
  assertValid(moved.cbm);
  assert.equal(moved.cbm.rooms.find((room) => room.id === 'room_living').id, 'room_living');

  const invalid = structuredClone(cbm);
  invalid.rooms[0].polygon = [[60, 60], [70, 60], [70, 70], [60, 70]];
  assert.ok(validateCbmDraft(invalid).errors.some((error) => error.includes('outside')));
});

test('room resize updates dimensions and area from canonical polygon bounds', () => {
  const cbm = fromLegacyPlan(baseDraft());
  const resized = resizeRoom(cbm, 'room_living', { minX: 5, minY: 40, width: 18, length: 12 });
  assertValid(resized.cbm);
  const room = resized.cbm.rooms.find((candidate) => candidate.id === 'room_living');
  const bounds = polygonBounds(room.polygon);
  assert.equal(bounds.width, 18);
  assert.equal(bounds.length, 12);
  assert.equal(room.area_sqft, 216);
});

test('room name and type edits update canonical properties without changing geometry', () => {
  const cbm = fromLegacyPlan(baseDraft());
  const before = structuredClone(polygonBounds(cbm.rooms[0].polygon));
  const updated = updateRoom(cbm, 'room_living', { name: 'Family Lounge', roomType: 'family_lounge' });
  const room = updated.cbm.rooms.find((candidate) => candidate.id === 'room_living');
  assertValid(updated.cbm);
  assert.equal(room.name, 'Family Lounge');
  assert.equal(room.room_type, 'family_lounge');
  assert.deepEqual(polygonBounds(room.polygon), before);
});

test('site dimension changes scale canonical geometry and preserve validity', () => {
  const cbm = fromLegacyPlan(baseDraft());
  const resized = updateSiteDimensions(cbm, 60, 90);
  assertValid(resized);
  assert.equal(resized.site.plot_width, 60);
  assert.equal(resized.site.plot_length, 90);
  assert.deepEqual(resized.site.boundary[2], [60, 90]);
  const room = resized.rooms.find((candidate) => candidate.id === 'room_living');
  assert.equal(polygonBounds(room.polygon).minX, 6);
  assert.equal(polygonBounds(room.polygon).minY, 60);
  assert.throws(() => updateSiteDimensions(cbm, 0, 90), /positive/);
});

test('room deletion removes dependent openings and keeps remaining model valid', () => {
  const cbm = fromLegacyPlan(baseDraft());
  const before = cbm.openings.length;
  const deleted = deleteRoom(cbm, 'room_living');
  assertValid(deleted.cbm);
  assert.equal(deleted.cbm.rooms.length, 1);
  assert.ok(deleted.cbm.openings.length <= before);
  assert.ok(deleted.cbm.openings.every((opening) => deleted.cbm.walls.some((wall) => wall.id === opening.wall_id)));
});

test('wall canonicalization marks shared walls consistently', () => {
  const cbm = fromLegacyPlan(baseDraft());
  const walls = canonicalizeWalls(cbm, 'lvl_0');
  const shared = walls.find((wall) => wall.is_shared);
  assert.ok(shared);
  assert.ok(shared.owner_room_id);
  assert.equal(shared.shared_with_room_ids.length, 1);
  assert.equal(shared.shared_wall_id, shared.id);
  assertValid({ ...cbm, walls });
});

test('wall editing preserves canonical geometry and room relationships', () => {
  const cbm = fromLegacyPlan(baseDraft());
  const target = cbm.walls.find((wall) => wall.owner_room_id === 'room_living' && !wall.is_shared && Math.abs(wall.start[0] - 5) < 0.001 && Math.abs(wall.end[0] - 5) < 0.001);
  assert.ok(target);
  const before = polygonBounds(cbm.rooms.find((room) => room.id === 'room_living').polygon);
  const moved = moveWall(cbm, target.id, 1, 0);
  assertValid(moved.cbm);
  const after = polygonBounds(moved.cbm.rooms.find((room) => room.id === 'room_living').polygon);
  assert.equal(after.minX, before.minX + 1);
  assert.ok(moved.cbm.walls.some((wall) => wall.wall_type !== 'boundary' && wallLength(wall) > 0));
});

test('opening creation, movement, and resize maintain host-wall ownership', () => {
  const cbm = fromLegacyPlan(baseDraft());
  const host = cbm.walls.find((wall) => wall.owner_room_id === 'room_living' && wallLength(wall) >= 6);
  const created = createOpening(cbm, { wallId: host.id, openingType: 'door', width: 3 });
  assertValid(created.cbm);
  const opening = created.cbm.openings.find((item) => item.id === created.openingId);
  assert.equal(opening.wall_id, host.id);
  assert.equal(opening.level_id, host.level_id);

  const moved = updateOpening(created.cbm, created.openingId, { offset: 6 });
  assertValid(moved.cbm);
  assert.equal(moved.cbm.openings.find((item) => item.id === created.openingId).offset_from_start, 6);

  const resized = updateOpening(moved.cbm, created.openingId, { width: 4, height: 8 });
  assertValid(resized.cbm);
  assert.equal(resized.cbm.openings.find((item) => item.id === created.openingId).width, 4);
});

test('opening bounds validation rejects spans outside the host wall', () => {
  const cbm = fromLegacyPlan(baseDraft());
  const invalid = structuredClone(cbm);
  invalid.openings[0].offset_from_start = 999;
  const errors = validateCbmDraft(invalid).errors;
  assert.ok(errors.some((error) => error.includes('exceeds its host wall')));
});

test('invalid polygons, overlaps, level ownership, and stair relationships are rejected', () => {
  const cbm = fromLegacyPlan(baseDraft());

  const crossed = structuredClone(cbm);
  crossed.rooms[0].polygon = [[5, 40], [25, 40], [5, 55], [25, 55]];
  assert.ok(validateCbmDraft(crossed).errors.some((error) => error.includes('invalid polygon')));

  const overlapped = structuredClone(cbm);
  overlapped.rooms[1].polygon = [[10, 40], [30, 40], [30, 55], [10, 55]];
  assert.ok(validateCbmDraft(overlapped).errors.some((error) => error.includes('Room overlap')));

  const wrongLevel = structuredClone(cbm);
  wrongLevel.rooms[0].level_id = 'lvl_missing';
  assert.ok(validateCbmDraft(wrongLevel).errors.some((error) => error.includes('invalid level ownership')));

  const brokenStair = structuredClone(cbm);
  brokenStair.levels.push({ level_id: 'lvl_1', index: 1, name: 'First Floor', elevation: 11, height: 11 });
  brokenStair.stairs.push({
    id: 'stair_1',
    level_id: 'lvl_0',
    target_level_id: 'lvl_0',
    start_point: [5, 40],
    end_point: [10, 50],
    width: 3.5,
    connected_level_ids: ['lvl_0', 'lvl_9'],
  });
  const errors = validateCbmDraft(brokenStair).errors;
  assert.ok(errors.some((error) => error.includes('distinct levels')));
  assert.ok(errors.some((error) => error.includes('unknown level')));
});

test('level-specific edits do not alter rooms on another level', () => {
  const draft = baseDraft();
  draft.floors = 2;
  draft.rooms.push({ id: 'room_upper', name: 'Upper Bedroom', type: 'bedroom', x: 5, y: 5, width: 12, length: 12, floor_level: 1 });
  const cbm = fromLegacyPlan(draft);
  const upperBefore = structuredClone(cbm.rooms.find((room) => room.id === 'room_upper'));
  const moved = moveRoom(cbm, 'room_living', 0, 1);
  assertValid(moved.cbm);
  assert.deepEqual(moved.cbm.rooms.find((room) => room.id === 'room_upper'), upperBefore);
  assert.equal(toLegacyPlan(moved.cbm).rooms.find((room) => room.id === 'room_upper').floor_level, 1);
});

test('history undo and redo restore canonical CBM snapshots', () => {
  const cbm = fromLegacyPlan(baseDraft());
  const initial = createHistory(cbm);
  const created = createRoom(cbm, { name: 'Study', roomType: 'office', width: 8, length: 8 });
  const committed = commitHistory(initial, created.cbm);
  assert.equal(committed.present.rooms.length, 3);

  const undone = undoHistory(committed);
  assert.equal(undone.present.rooms.length, 2);
  assert.deepEqual(undone.present, initial.present);

  const redone = redoHistory(undone);
  assert.equal(redone.present.rooms.length, 3);
  assert.deepEqual(redone.present, committed.present);
});
