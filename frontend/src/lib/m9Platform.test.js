import test from 'node:test';
import assert from 'node:assert/strict';
import {
  M9_REVISION_CONFLICT_MESSAGE,
  buildProjectUpdateRequest,
  buildRevisionAwareSavePayload,
  isRevisionConflict,
  normalizeRevision,
  shouldClearStoredSession,
} from './m9Platform.js';

const base = {
  projectName: 'Test House',
  plot: { width: 30, length: 45 },
  rooms: [],
  doors: [],
  windows: [],
  materialEstimate: {},
  boqEstimate: null,
  rateProfileId: 'pakistan',
  manualRateOverrides: {},
  bylawsPack: 'pakistan_generic',
  bylawsReport: null,
  complianceReport: null,
  vastuReport: null,
  impactSummary: null,
  buildingType: 'house',
  floors: 1,
  prompt: 'test',
  planId: 'proj_1',
  cbm: { project_id: 'proj_1' },
  estimateVersions: [],
};

test('M9 normalizer accepts only positive server-confirmed revisions', () => {
  assert.equal(normalizeRevision({ revision: 4 }), 4);
  assert.equal(normalizeRevision({ project: { revision: 3 } }), 3);
  assert.equal(normalizeRevision({}), null);
  assert.equal(normalizeRevision({ revision: 0 }), null);
});

test('M9 save payload carries expected revision without mutating CBM', () => {
  const payload = buildRevisionAwareSavePayload({ ...base, expectedRevision: 7 });
  assert.equal(payload.revision, 7);
  assert.equal(payload.cbm.project_id, 'proj_1');
  assert.equal(payload.boq_versions.length, 0);
});

test('M9 update request includes expected revision only when present', () => {
  assert.deepEqual(
    buildProjectUpdateRequest({ title: 'New', floorPlanData: { revision: 2 }, expectedRevision: 2 }),
    { title: 'New', floor_plan_data: { revision: 2 }, expected_revision: 2 },
  );
  assert.equal('expected_revision' in buildProjectUpdateRequest({ title: 'New', floorPlanData: {} }), false);
});

test('M9 conflict and stale-session detection are explicit', () => {
  const conflict = new Error('Project revision conflict');
  conflict.status = 409;
  assert.equal(isRevisionConflict(conflict), true);
  assert.equal(isRevisionConflict(new Error('network down')), false);
  assert.equal(M9_REVISION_CONFLICT_MESSAGE.includes('latest revision'), true);
  assert.equal(shouldClearStoredSession('401 Unauthorized'), true);
  assert.equal(shouldClearStoredSession('Invalid token'), true);
  assert.equal(shouldClearStoredSession('403 Access forbidden'), false);
});
