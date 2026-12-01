import React, { useState } from 'react';
import { X, Calculator, Layers, RefreshCw, Download, Save, History } from 'lucide-react';

const PROFILE_OPTIONS = [
  { id: 'pakistan_user_provided_v1', label: 'Pakistan · PKR · user-provided' },
  { id: 'international_usd_user_provided_v1', label: 'International · USD · user-provided' },
];

export default function MaterialCostModal({
  isOpen,
  onClose,
  estimate,
  boq,
  plot,
  rateProfileId,
  onRateProfileChange,
  manualRateOverrides,
  onManualRateChange,
  onRecalculate,
  onDownload,
  onSaveSnapshot,
  onLoadVersions,
  versions,
  disclaimer,
}) {
  const [format, setFormat] = useState('json');
  const [rateKey, setRateKey] = useState('bricks');
  if (!isOpen || !estimate) return null;

  const pricedItems = boq?.priced_items || [];
  const labourItems = boq?.labour_items || [];
  const rateRows = boq?.rate_table || [];
  const assumptions = boq?.assumptions || [];
  const warnings = boq?.warnings || [];
  const totals = boq?.totals || {};
  const currency = totals.currency || 'PKR';
  const total = totals.total ?? estimate.estimated_cost_pkr ?? 0;
  const totalPkr = totals.total_pkr ?? estimate.estimated_cost_pkr ?? 0;
  const totalUsd = totals.total_usd ?? estimate.estimated_cost_usd ?? 0;
  const selectedRateRow = rateRows.find((row) => row.rate_key === rateKey) || rateRows[0];
  const currentRateKey = selectedRateRow?.rate_key || '';

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl shadow-2xl border border-slate-200 w-full max-w-5xl overflow-hidden flex flex-col max-h-[92vh]">
        <div className="px-6 py-4 bg-slate-900 text-white flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <div className="p-2 rounded-lg bg-emerald-500/20 text-emerald-400"><Calculator className="w-5 h-5" /></div>
            <div>
              <h3 className="font-bold text-base">Canonical Geometry-Based BOQ</h3>
              <p className="text-xs text-slate-400">
                Plot {plot?.width}'x{plot?.length}' · {estimate.covered_area_sqft || 0} sq ft covered · preliminary estimate
              </p>
            </div>
          </div>
          <button onClick={onClose} className="p-1.5 text-slate-400 hover:text-white rounded-lg"><X className="w-5 h-5" /></button>
        </div>

        <div className="p-6 overflow-y-auto space-y-5">
          <div className="grid grid-cols-3 gap-4">
            <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-200">
              <span className="text-xs font-semibold text-emerald-700 uppercase block mb-1">Estimate Total ({currency})</span>
              <div className="text-2xl font-black text-emerald-950">{currency} {Math.round(total).toLocaleString('en-PK')}</div>
              <span className="text-[11px] text-emerald-600">Materials {Math.round(totals.material_subtotal || 0)} · Labour {Math.round(totals.labour_subtotal || 0)}</span>
            </div>
            <div className="p-4 rounded-xl bg-blue-50 border border-blue-200">
              <span className="text-xs font-semibold text-blue-700 uppercase block mb-1">PKR Equivalent</span>
              <div className="text-2xl font-black text-blue-950">Rs. {Math.round(totalPkr).toLocaleString('en-PK')}</div>
              <span className="text-[11px] text-blue-600">USD ${Math.round(totalUsd).toLocaleString()}</span>
            </div>
            <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
              <span className="text-xs font-semibold text-slate-600 uppercase block mb-1">Version / Source</span>
              <div className="text-sm font-bold text-slate-900">{boq?.estimator_version || 'nakshai.boq.v1'}</div>
              <span className="text-[11px] text-slate-500 break-all">{boq?.created_at || 'Not generated yet'} · {String(boq?.cbm_fingerprint || '').slice(0, 16) || 'no fingerprint'}</span>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            <div className="p-4 bg-slate-50 border border-slate-200 rounded-xl">
              <label className="text-[11px] font-bold uppercase text-slate-500 block mb-1">Regional rate profile</label>
              <select value={rateProfileId} onChange={(event) => onRateProfileChange?.(event.target.value)} className="w-full text-xs border border-slate-200 rounded-lg px-2 py-1.5 bg-white">
                {PROFILE_OPTIONS.map((profile) => <option key={profile.id} value={profile.id}>{profile.label}</option>)}
              </select>
              <span className="text-[10px] text-amber-700 block mt-1">User-provided rates; not market verified.</span>
            </div>
            <div className="p-4 bg-slate-50 border border-slate-200 rounded-xl">
              <label className="text-[11px] font-bold uppercase text-slate-500 block mb-1">Manual rate adjustment</label>
              <div className="flex gap-2">
                <select value={currentRateKey} onChange={(event) => setRateKey(event.target.value)} className="min-w-0 flex-1 text-xs border border-slate-200 rounded-lg px-2 py-1.5 bg-white">
                  {rateRows.map((row) => <option key={row.rate_key} value={row.rate_key}>{row.description}</option>)}
                </select>
                <input type="number" min="0" step="0.01" value={manualRateOverrides?.[currentRateKey] ?? selectedRateRow?.rate ?? ''} onChange={(event) => onManualRateChange?.(currentRateKey, event.target.value)} className="w-24 text-xs border border-slate-200 rounded-lg px-2 py-1.5" />
              </div>
              <span className="text-[10px] text-slate-500 block mt-1">{selectedRateRow?.unit || 'unit'} · rate changes never alter quantities</span>
            </div>
            <div className="p-4 bg-slate-50 border border-slate-200 rounded-xl flex flex-col gap-2">
              <button onClick={onRecalculate} className="text-xs px-3 py-2 bg-blue-600 text-white rounded-lg flex items-center justify-center gap-1.5"><RefreshCw className="w-3.5 h-3.5" />Recalculate</button>
              <div className="flex gap-2">
                <select value={format} onChange={(event) => setFormat(event.target.value)} className="flex-1 text-xs border border-slate-200 rounded-lg px-2 py-1.5 bg-white">
                  <option value="json">JSON</option>
                  <option value="csv">CSV</option>
                </select>
                <button onClick={() => onDownload?.(format)} className="text-xs px-3 py-2 bg-emerald-600 text-white rounded-lg flex items-center gap-1.5"><Download className="w-3.5 h-3.5" />Download</button>
              </div>
            </div>
          </div>

          <div>
            <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-3 flex items-center gap-1.5"><Layers className="w-4 h-4" />Quantity and price lines</h4>
            <div className="overflow-x-auto border border-slate-200 rounded-xl">
              <table className="min-w-full text-[11px]">
                <thead className="bg-slate-100 text-slate-600">
                  <tr><th className="text-left px-2 py-2">Item</th><th className="text-left px-2 py-2">Qty</th><th className="text-left px-2 py-2">Unit</th><th className="text-left px-2 py-2">Rate</th><th className="text-left px-2 py-2">Subtotal</th><th className="text-left px-2 py-2">Source</th></tr>
                </thead>
                <tbody>
                  {pricedItems.map((item) => (
                    <tr key={`q-${item.key}`} className="border-t border-slate-100">
                      <td className="px-2 py-1.5">{item.description}</td>
                      <td className="px-2 py-1.5">{item.quantity}</td>
                      <td className="px-2 py-1.5">{item.unit}</td>
                      <td className="px-2 py-1.5">{item.rate}</td>
                      <td className="px-2 py-1.5">{item.subtotal}</td>
                      <td className="px-2 py-1.5">{item.quantity_source} · {item.source_entity_ids.slice(0, 2).join(', ') || 'n/a'}</td>
                    </tr>
                  ))}
                  {labourItems.map((item) => (
                    <tr key={`l-${item.key}`} className="border-t border-slate-100 bg-slate-50">
                      <td className="px-2 py-1.5">{item.description}</td>
                      <td className="px-2 py-1.5">{item.quantity}</td>
                      <td className="px-2 py-1.5">{item.unit}</td>
                      <td className="px-2 py-1.5">{item.rate}</td>
                      <td className="px-2 py-1.5">{item.subtotal}</td>
                      <td className="px-2 py-1.5">labour allowance</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="p-4 bg-slate-50 rounded-xl border border-slate-200">
              <h4 className="text-xs font-bold uppercase text-slate-600 mb-2">Visible assumptions</h4>
              <ul className="list-disc pl-4 space-y-1 text-[11px] text-slate-700">
                {assumptions.map((note) => <li key={note}>{note}</li>)}
              </ul>
            </div>
            <div className="p-4 bg-amber-50 rounded-xl border border-amber-200">
              <h4 className="text-xs font-bold uppercase text-amber-800 mb-2">Validation warnings</h4>
              <ul className="list-disc pl-4 space-y-1 text-[11px] text-amber-900">
                {warnings.length ? warnings.map((note) => <li key={note}>{note}</li>) : <li>No warnings.</li>}
              </ul>
            </div>
          </div>

          <div className="p-4 bg-slate-50 rounded-xl border border-slate-200">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
              <h4 className="text-xs font-bold uppercase text-slate-600 flex items-center gap-1.5"><History className="w-4 h-4" />Estimate versions</h4>
              <div className="flex gap-2">
                <button onClick={onLoadVersions} className="text-[10px] px-2 py-1 bg-white border border-slate-200 rounded-md">Load versions</button>
                <button onClick={onSaveSnapshot} className="text-[10px] px-2 py-1 bg-blue-600 text-white rounded-md flex items-center gap-1"><Save className="w-3 h-3" />Save version</button>
              </div>
            </div>
            <div className="text-[11px] text-slate-700 space-y-1">
              {(versions || []).length ? versions.map((version) => (
                <div key={version.snapshot_id} className="flex justify-between gap-2 border-t border-slate-200 pt-1">
                  <span className="truncate">{version.snapshot_id}</span>
                  <span>{version.created_at} · {version.totals?.total} {version.totals?.currency}</span>
                </div>
              )) : <p>No saved versions loaded.</p>}
            </div>
          </div>

          {disclaimer && <div className="text-[11px] text-amber-800 bg-amber-50 border border-amber-200 rounded-lg p-3">{disclaimer}</div>}
        </div>
      </div>
    </div>
  );
}
