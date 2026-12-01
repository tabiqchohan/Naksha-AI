export const M6_EXPORT_KINDS = Object.freeze({
  pdf: { path: '/plans/cbm-export-pdf', extension: 'pdf' },
  dxf: { path: '/plans/cbm-export-dxf', extension: 'dxf' },
  image: { path: '/plans/cbm-export-image', extension: 'png' },
  project: { path: '/plans/cbm-export-project', extension: 'json' },
});

export function cbmExportFilename(cbm, kind) {
  const definition = M6_EXPORT_KINDS[kind];
  if (!definition) throw new Error(`Unsupported M6 export kind: ${kind}`);
  const projectId = cbm?.project_id || cbm?.id || 'blueprint';
  const safeId = String(projectId).replace(/[^a-zA-Z0-9_-]+/g, '_');
  return `nakshai_architectural_${safeId}.${definition.extension}`;
}

export function buildCbmExportRequest(cbm) {
  if (!cbm || typeof cbm !== 'object') throw new Error('A canonical building model is required.');
  return { cbm };
}
