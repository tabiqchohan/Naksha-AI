export const M8_COMPLIANCE_DISCLAIMER = 'Compliance assistance only. Results are provisional, are not official approval or professional certification, and must be verified with the relevant authority and a qualified professional.';
export const M8_UNSUPPORTED_MESSAGE = 'Compliance cannot be evaluated for this jurisdiction. No rules from another jurisdiction were applied.';
export const M8_NOT_EVALUATED_MESSAGE = 'Not evaluated because a required rule or CBM input is unavailable.';
export const M8_DEFAULT_JURISDICTION = 'pakistan_generic';

const STATUS_ALIASES = {
  PASS: 'PASS',
  COMPLIANT: 'PASS',
  pass: 'PASS',
  FAIL: 'FAIL',
  NON_COMPLIANT: 'FAIL',
  fail: 'FAIL',
  WARNING: 'WARNING',
  warn: 'WARNING',
  NOT_EVALUATED: 'NOT_EVALUATED',
  NOT_DETERMINED: 'NOT_EVALUATED',
};

export function buildCbmComplianceRequest(cbm, jurisdictionId = M8_DEFAULT_JURISDICTION) {
  return { cbm, pack_id: jurisdictionId || M8_DEFAULT_JURISDICTION };
}

export function normalizeComplianceStatus(status) {
  return STATUS_ALIASES[status] || 'NOT_EVALUATED';
}

export function normalizeComplianceReport(report) {
  const checks = (report?.checks || []).map((check) => ({
    ruleId: check.rule_id || 'UNKNOWN_RULE',
    jurisdictionId: check.jurisdiction_id || report?.jurisdiction_id || M8_DEFAULT_JURISDICTION,
    category: check.category || 'general',
    title: check.title || check.rule_id || 'Unnamed rule',
    status: normalizeComplianceStatus(check.status),
    rawStatus: check.status || 'NOT_EVALUATED',
    actual: check.actual ?? 'NOT PROVIDED',
    required: check.required ?? 'NOT PROVIDED',
    explanation: check.explanation || 'No explanation was provided.',
    sourceReference: check.source_reference || 'SOURCE NOT PROVIDED',
    sourceType: check.source_type || 'unverified',
    documentIdentifier: check.document_identifier || null,
    sourceUrl: check.source_url || null,
    effectiveDate: check.effective_date || 'NOT VERIFIED',
    provenance: check.provenance || 'user_configured_provisional',
    ruleVersion: check.rule_version || 'NOT PROVIDED',
    inputSource: check.input_source || 'canonical_cbm',
    sourceEntityIds: check.source_entity_ids || [],
  }));

  const complianceDeterminable = Boolean(report?.compliance_determinable)
    && Boolean(report?.verified_source_backed);
  const rawOverallStatus = report?.overall_status || 'NOT_EVALUATED';
  const displayStatus = report?.jurisdiction_status === 'UNSUPPORTED'
    ? 'NOT_EVALUATED'
    : complianceDeterminable
      ? normalizeComplianceStatus(rawOverallStatus)
      : 'NOT_DETERMINED';

  return {
    projectId: report?.project_id || '',
    jurisdictionId: report?.jurisdiction_id || M8_DEFAULT_JURISDICTION,
    jurisdictionName: report?.jurisdiction_name || report?.pack_name || 'Unknown jurisdiction',
    jurisdictionStatus: report?.jurisdiction_status || 'UNSUPPORTED',
    packId: report?.pack_id || M8_DEFAULT_JURISDICTION,
    ruleSetVersion: report?.rule_set_version || 'NOT_AVAILABLE',
    overallStatus: rawOverallStatus,
    displayStatus,
    complianceDeterminable,
    legalApprovalClaimed: Boolean(report?.legal_approval_claimed),
    checks,
    missingRules: report?.missing_rules || [],
    notes: report?.notes || [],
    disclaimer: report?.disclaimer || M8_COMPLIANCE_DISCLAIMER,
  };
}

export function summarizeCompliance(report) {
  const normalized = normalizeComplianceReport(report);
  const counts = { PASS: 0, FAIL: 0, WARNING: 0, NOT_EVALUATED: 0 };
  for (const check of normalized.checks || []) {
    const status = normalizeComplianceStatus(check.status || check.rawStatus);
    counts[status] += 1;
  }
  return {
    ...counts,
    total: (normalized.checks || []).length,
    displayStatus: normalized.displayStatus || 'NOT_EVALUATED',
    jurisdictionStatus: normalized.jurisdictionStatus || 'UNSUPPORTED',
    missingRules: normalized.missingRules || [],
  };
}

export function canDisplayComplianceClaim(report) {
  const normalized = report?.checks ? report : normalizeComplianceReport(report);
  return Boolean(normalized.complianceDeterminable) && !normalized.legalApprovalClaimed;
}
