import assert from 'node:assert/strict';
import test from 'node:test';

import {
  M7_ESTIMATE_FORMATS,
  buildCbmEstimateDownloadRequest,
  buildCbmEstimateRequest,
  estimateDownloadParity,
  m7EstimateFilename,
  quantitySignature,
} from './m7Estimates.js';

const cbm = { project_id: 'm7 test/project', title: 'M7 Test' };

test('M7 estimate request keeps rate profile out of quantities and carries manual overrides', () => {
  const request = buildCbmEstimateRequest(cbm, {
    rateProfileId: 'international_usd_user_provided_v1',
    manualRateOverrides: { bricks: 0.08 },
    projectId: 'saved_123',
    saveSnapshot: true,
  });
  assert.equal(request.cbm, cbm);
  assert.equal(request.rate_profile_id, 'international_usd_user_provided_v1');
  assert.deepEqual(request.manual_rate_overrides, { bricks: 0.08 });
  assert.equal(request.project_id, 'saved_123');
  assert.equal(request.save_snapshot, true);
});

test('M7 download request supports json and csv only', () => {
  assert.deepEqual(M7_ESTIMATE_FORMATS, ['json', 'csv']);
  const request = buildCbmEstimateDownloadRequest(cbm, 'csv', { rateProfileId: 'pakistan_user_provided_v1' });
  assert.equal(request.format, 'csv');
  assert.equal(request.rate_profile_id, 'pakistan_user_provided_v1');
  assert.throws(() => buildCbmEstimateDownloadRequest(cbm, 'pdf'));
});

test('M7 estimate filenames are safe and deterministic', () => {
  assert.equal(m7EstimateFilename(cbm, 'json'), 'nakshai_boq_m7_test_project.json');
  assert.equal(m7EstimateFilename(cbm, 'csv'), 'nakshai_boq_m7_test_project.csv');
});

test('M7 download parity compares only quantities', () => {
  const estimate = { quantities: { line_items: [{ key: 'bricks', quantity: 1000, unit: 'nos' }] } };
  const sameQuantitiesDifferentRates = {
    quantities: { line_items: [{ key: 'bricks', quantity: 1000, unit: 'nos' }] },
    totals: { total: 99999 },
  };
  assert.equal(quantitySignature(estimate), 'bricks:1000:nos');
  assert.equal(estimateDownloadParity(estimate, sameQuantitiesDifferentRates), true);
});
