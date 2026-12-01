export const M9_REVISION_CONFLICT_MESSAGE = 'This project changed on the server. Reload the latest revision before saving again.';

export function normalizeRevision(response, fallback = null) {
  const value = response?.revision ?? response?.project?.revision;
  if (value === undefined || value === null || value === '') return fallback;
  const parsed = Number(value);
  return Number.isFinite(parsed) && parsed > 0 ? parsed : fallback;
}

export function buildRevisionAwareSavePayload({ projectName, plot, rooms, doors, windows, materialEstimate, boqEstimate, rateProfileId, manualRateOverrides, bylawsPack, bylawsReport, complianceReport, complianceDisclaimer, vastuReport, impactSummary, buildingType, floors, prompt, planId, cbm, estimateVersions, expectedRevision, warnings, disclaimer }) {
  const payload = {
    id: planId || cbm?.project_id,
    title: projectName,
    description: prompt || `${buildingType} ${floors} floor(s) plan`,
    plot,
    rooms,
    doors,
    windows,
    material_estimate: materialEstimate,
    boq_estimate: boqEstimate,
    rate_profile_id: rateProfileId,
    manual_rate_overrides: manualRateOverrides,
    bylaws_pack: bylawsPack,
    bylaws_report: bylawsReport,
    compliance_report: complianceReport,
    compliance_disclaimer: complianceDisclaimer,
    vastu_report: vastuReport,
    impact_summary: impactSummary,
    warnings: warnings || [],
    disclaimer,
    cbm,
    boq_versions: estimateVersions || [],
  };
  if (expectedRevision !== null && expectedRevision !== undefined) {
    payload.revision = expectedRevision;
  }
  return payload;
}

export function buildProjectUpdateRequest({ title, floorPlanData, expectedRevision }) {
  const request = { title, floor_plan_data: floorPlanData };
  if (expectedRevision !== null && expectedRevision !== undefined) {
    request.expected_revision = expectedRevision;
  }
  return request;
}

export function isRevisionConflict(error) {
  const message = String(error?.message || '');
  const status = error?.status;
  return status === 409 || /revision conflict|expected_revision/i.test(message);
}

export function shouldClearStoredSession(message) {
  return /401|invalid token|could not validate credentials|not authenticated/i.test(String(message || ''));
}
