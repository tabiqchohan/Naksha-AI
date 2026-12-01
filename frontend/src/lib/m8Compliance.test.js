import test from 'node:test';
import assert from 'node:assert/strict';
import {
  M8_COMPLIANCE_DISCLAIMER,
  M8_DEFAULT_JURISDICTION,
  buildCbmComplianceRequest,
  canDisplayComplianceClaim,
  normalizeComplianceReport,
  summarizeCompliance,
} from './m8Compliance.js';

const sampleReport = {
  project_id: 'm8_test',
  pack_id: 'pakistan_generic',
  pack_name: 'Pakistan Generic Residential (Concept)',
  jurisdiction_id: 'pakistan_generic',
  jurisdiction_name: 'Pakistan Generic Residential (Concept)',
  jurisdiction_status: 'SUPPORTED',
  overall_status: 'NOT_DETERMINED',
  compliance_determinable: false,
  legal_approval_claimed: false,
  checks: [
    {
      rule_id: 'M8-SETBACK-FRONT',
      jurisdiction_id: 'pakistan_generic',
      category: 'setback',
      title: 'Front setback',
      status: 'PASS',
      actual: '10 ft',
      required: '>= 5 ft',
      explanation: 'Measured from canonical CBM.',
      source_reference: 'UNVERIFIED concept baseline',
      effective_date: 'NOT VERIFIED',
      provenance: 'user_configured_provisional',
      rule_version: 'nakshai.bylaws.rules.v1',
    },
    {
      rule_id: 'M8-COVERAGE-GROUND',
      jurisdiction_id: 'pakistan_generic',
      category: 'coverage',
      title: 'Ground coverage',
      status: 'FAIL',
      actual: '90%',
      required: '<= 75%',
      explanation: 'Measured from canonical CBM.',
      source_reference: 'UNVERIFIED concept baseline',
      effective_date: 'NOT VERIFIED',
      provenance: 'user_configured_provisional',
      rule_version: 'nakshai.bylaws.rules.v1',
    },
    {
      rule_id: 'M8-VENT-HABITABLE-OPENING',
      jurisdiction_id: 'pakistan_generic',
      category: 'ventilation',
      title: 'Ventilation',
      status: 'NOT_EVALUATED',
      actual: 'NOT PROVIDED',
      required: 'Each room has an opening',
      explanation: 'No rooms available.',
      source_reference: 'UNVERIFIED concept baseline',
      effective_date: 'NOT VERIFIED',
      provenance: 'user_configured_provisional',
      rule_version: 'nakshai.bylaws.rules.v1',
    },
  ],
  missing_rules: ['M8-VENT-HABITABLE-OPENING'],
  notes: ['Provisional only'],
  disclaimer: M8_COMPLIANCE_DISCLAIMER,
};

test('M8 compliance request wraps CBM without mutating jurisdiction', () => {
  const cbm = { schema_version: '1.1.0', project_id: 'm8_test' };
  assert.deepEqual(buildCbmComplianceRequest(cbm, 'dha_lahore'), { cbm, pack_id: 'dha_lahore' });
  assert.deepEqual(buildCbmComplianceRequest(cbm), { cbm, pack_id: M8_DEFAULT_JURISDICTION });
});

test('M8 normalizer preserves provenance and suppresses false compliance claims', () => {
  const normalized = normalizeComplianceReport(sampleReport);
  assert.equal(normalized.displayStatus, 'NOT_DETERMINED');
  assert.equal(normalized.complianceDeterminable, false);
  assert.equal(normalized.legalApprovalClaimed, false);
  assert.equal(normalized.checks[0].ruleId, 'M8-SETBACK-FRONT');
  assert.equal(normalized.checks[0].sourceReference, 'UNVERIFIED concept baseline');
  assert.equal(normalized.checks[0].effectiveDate, 'NOT VERIFIED');
  assert.equal(normalized.checks[0].provenance, 'user_configured_provisional');
  assert.equal(canDisplayComplianceClaim(sampleReport), false);
});

test('M8 unsupported jurisdiction normalizes to NOT EVALUATED', () => {
  const normalized = normalizeComplianceReport({
    project_id: 'm8_test',
    jurisdiction_id: 'unknown_authority',
    jurisdiction_status: 'UNSUPPORTED',
    overall_status: 'NOT_EVALUATED',
    compliance_determinable: false,
    checks: [],
    missing_rules: ['M8-SETBACK-FRONT'],
  });
  assert.equal(normalized.displayStatus, 'NOT_EVALUATED');
  assert.deepEqual(normalized.missingRules, ['M8-SETBACK-FRONT']);
  assert.equal(normalized.disclaimer, M8_COMPLIANCE_DISCLAIMER);
});

test('M8 compliance summary counts statuses and missing rules', () => {
  const summary = summarizeCompliance(sampleReport);
  assert.equal(summary.PASS, 1);
  assert.equal(summary.FAIL, 1);
  assert.equal(summary.WARNING, 0);
  assert.equal(summary.NOT_EVALUATED, 1);
  assert.equal(summary.total, 3);
  assert.deepEqual(summary.missingRules, ['M8-VENT-HABITABLE-OPENING']);
});

test('M8 disclaimer states compliance assistance and no official approval', () => {
  assert.match(M8_COMPLIANCE_DISCLAIMER, /Compliance assistance only/);
  assert.match(M8_COMPLIANCE_DISCLAIMER, /not official approval/);
  assert.match(M8_COMPLIANCE_DISCLAIMER, /qualified professional/);
});
