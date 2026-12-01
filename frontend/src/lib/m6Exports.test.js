import test from 'node:test';
import assert from 'node:assert/strict';
import { M6_EXPORT_KINDS, buildCbmExportRequest, cbmExportFilename } from './m6Exports.js';

test('M6 export kinds map to canonical backend routes', () => {
  assert.equal(M6_EXPORT_KINDS.pdf.path, '/plans/cbm-export-pdf');
  assert.equal(M6_EXPORT_KINDS.dxf.path, '/plans/cbm-export-dxf');
  assert.equal(M6_EXPORT_KINDS.image.path, '/plans/cbm-export-image');
  assert.equal(M6_EXPORT_KINDS.project.path, '/plans/cbm-export-project');
});

test('cbmExportFilename is deterministic and sanitized', () => {
  assert.equal(cbmExportFilename({ project_id: 'proj 1' }, 'pdf'), 'nakshai_architectural_proj_1.pdf');
  assert.equal(cbmExportFilename({ id: 'abc' }, 'dxf'), 'nakshai_architectural_abc.dxf');
  assert.throws(() => cbmExportFilename({ project_id: 'x' }, 'unknown'));
});

test('buildCbmExportRequest wraps only the canonical model', () => {
  const cbm = { project_id: 'p1', levels: [], walls: [] };
  assert.deepEqual(buildCbmExportRequest(cbm), { cbm });
  assert.throws(() => buildCbmExportRequest(null));
});
