export const M7_ESTIMATE_FORMATS = ['json', 'csv'];

export const M7_RATE_PROFILE_IDS = {
  pakistan: 'pakistan_user_provided_v1',
  international: 'international_usd_user_provided_v1',
};

export function buildCbmEstimateRequest(cbm, options = {}) {
  const request = { cbm };
  if (options.assumptions) request.assumptions = options.assumptions;
  if (options.rateProfileId) request.rate_profile_id = options.rateProfileId;
  if (options.rateProfile) request.rate_profile = options.rateProfile;
  if (options.manualRateOverrides && Object.keys(options.manualRateOverrides).length) {
    request.manual_rate_overrides = options.manualRateOverrides;
  }
  if (options.projectId) request.project_id = options.projectId;
  if (options.saveSnapshot) request.save_snapshot = true;
  return request;
}

export function buildCbmEstimateDownloadRequest(cbm, format, options = {}) {
  if (!M7_ESTIMATE_FORMATS.includes(format)) {
    throw new Error(`Unsupported estimate format: ${format}`);
  }
  return { ...buildCbmEstimateRequest(cbm, options), format };
}

export function m7EstimateFilename(cbm, format) {
  if (!M7_ESTIMATE_FORMATS.includes(format)) {
    throw new Error(`Unsupported estimate format: ${format}`);
  }
  const safeId = String(cbm?.project_id || 'estimate').replace(/[^a-zA-Z0-9_-]/g, '_');
  return `nakshai_boq_${safeId}.${format}`;
}

export function quantitySignature(estimate) {
  const lines = estimate?.quantities?.line_items || [];
  return lines
    .map((item) => `${item.key}:${item.quantity}:${item.unit}`)
    .sort()
    .join('|');
}

export function estimateDownloadParity(estimate, downloaded) {
  return quantitySignature(estimate) === quantitySignature(downloaded);
}
